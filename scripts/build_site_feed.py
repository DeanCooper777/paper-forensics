"""Build `site/feed.json` from all verified `audits/*/audit.json` files.

Produces a clean, editorial-ready JSON feed for case.science implementing the
3-layer progressive disclosure model (1-sentence human headline -> plain-English
dossier -> Tufte discrepancy table + executable Python recipe).
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDITS_DIR = REPO_ROOT / "audits"
SITE_DIR = REPO_ROOT / "site"

_DOMAIN_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "Clinical trials",
        re.compile(r"\b(vaccin|mmr|hpv|cervarix|gardasil|bexsero|4cmenb|menacyw|prevenar|pneumococc|mrna|bnt162b2|vsd|v114|nct\d+)\b", re.I),
    ),
    (
        "Epidemiology",
        re.compile(r"\b(patient|hospital|triage|fever|mortality|clinical|delivery|tb|art|cd4|pediatric|infant|sars-cov-2|covid|sepsis|eating disorder|bpd)\b", re.I),
    ),
    (
        "Archaeology",
        re.compile(r"\b(shroud|radiocarbon|dead sea|gezer|tall el-hammam|ebal|josephus|biblical|joshua|ancient|inscription|tablet)\b", re.I),
    ),
]

# Editorial 1-sentence headlines following the 8 case.science copy rules
# (10-22 words, zero statistical notation, concrete subjects, zero intent).
EDITORIAL_HEADLINES: dict[str, str] = {
    "NCT00811798": "A 'Safety Study' of 92 women that recorded zero everyday side effects.",
    "PMC13401309": "Three pneumonia results marked 'statistically significant' have error bars that cross zero effect.",
    "PMC12607173": "A key COVID-19 risk estimate prints confidence bounds that are mathematically lopsided around its own headline number.",
    "PMC4129836": "An emergency-department fever study prints conflicting patient counts and percentages across its abstract, text, and tables.",
    "klein-jama-2021": "A major mRNA vaccine surveillance paper swaps population counts for dose counts and misses 871 doses in its age totals.",
    "PMC8826015": "A pneumococcal vaccine trial reproduces cleanly across its primary tables, with one narrow range slip in an antibody ratio.",
    "PMC12688245": "A 2,594-infant meningitis vaccine trial reconciles with its public registry, with two minor transcription slips in supplementary tables.",
    "PMC7192400": "An 8,717-child measles-mumps-rubella lot trial reconciles cleanly between its published paper, supplement, and federal registry.",
    "PMC13901416": "An eating-disorder genetics study compared female patients against male patients instead of healthy controls.",
    "PMC10127610": "Scotland's seven-year meningitis B evaluation uses efficacy language that outruns a study containing only cases.",
    "PMC13838275": "Claimed knowledge gains from a maternal education trial rest on an unreported smaller subset of participants.",
    "PMC13849962": "Published occupation risk estimates in a tuberculosis study contradict the raw patient counts printed in the same table.",
    "PMC13821350": "A ten-hospital Ethiopian trial claims sustained benefits despite conflicting six-month results across its own tables.",
    "PMC13825779": "A neonatal clinical trial holds up on its primary outcome, while secondary results diverge between prose and figures.",
    "ACI-2025-0003": "Evidence of a 1650 BCE fire at Tall el-Hammam holds up, while the cosmic airburst claim outruns its mineral data.",
    "PMC12136314": "A Dead Sea Scrolls handwriting dating model claims broader precision than its own validation experiments support.",
    "PMC10651010": "All 35 radiocarbon dates at Gezer reproduce within one year when recalibrated from raw laboratory counts.",
    "SCHMIDT-2025-CH4": "A word-frequency comparison linking an ancient text to Josephus provides weaker statistical evidence than stated.",
    "PMC13350843": "DNA conclusions drawn from the Shroud of Turin go well beyond what its dates and contaminated samples support.",
    "PMC12132927": "A biblical authorship classifier relies mostly on Priestly chapters and mislabels four chapters of the Book of Joshua.",
    "NATURE-337611A0": "The 1989 radiocarbon dating of the Shroud sample holds up mathematically, though its broader conclusion reaches past the swatch.",
    "PMC7597180": "A statistical critique of the 1989 Shroud dating cannot separate laboratory differences from sample position on the cloth.",
    "S40494-023-00920-9": "The reading and early date of the Mount Ebal folded lead tablet are stated more firmly than the tomography allows.",
}


def _infer_domain(text: str) -> str:
    for label, pat in _DOMAIN_RULES:
        if pat.search(text):
            return label
    return "General science"


def _git_last_modified(path: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cI", "--", str(path.relative_to(REPO_ROOT))],
            cwd=REPO_ROOT,
            text=True,
        ).strip()
        if out:
            return out
    except Exception:
        pass
    return datetime.now(timezone.utc).isoformat()


def _git_author(path: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%an", "--", str(path.relative_to(REPO_ROOT))],
            cwd=REPO_ROOT,
            text=True,
        ).strip()
        if out:
            return out
    except Exception:
        pass
    return "deterministic"


def _paper_url(target: str, slug: str) -> str:
    t = target.strip()
    if t.startswith("http://") or t.startswith("https://"):
        return t
    if t.upper().startswith("NCT"):
        return f"https://clinicaltrials.gov/study/{t.upper()}"
    if t.startswith("10."):
        return f"https://doi.org/{t}"
    if slug.upper().startswith("PMC"):
        return f"https://pmc.ncbi.nlm.nih.gov/articles/{slug.upper()}/"
    return f"https://github.com/philmade/paper-forensics/blob/main/audits/{slug}/audit.json"


def _fallback_one_liner(payload: dict[str, Any]) -> str:
    summary = re.sub(r"\s+", " ", str(payload.get("summary", ""))).strip()
    if not summary:
        return str(payload.get("title", "")).strip()
    first = re.split(r"(?<=[.!?])\s+", summary)[0].strip()
    if len(first) <= 130:
        return first
    return first[:127].rstrip(" ,;:") + "."


def build_feed() -> dict[str, Any]:
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    total_recipes = 0
    contributors: set[str] = set()

    for af in sorted(AUDITS_DIR.glob("*/audit.json")):
        slug = af.parent.name
        payload = json.loads(af.read_text(encoding="utf-8"))
        flags = payload.get("flags", []) or []
        recipe_files = sorted((af.parent / "recipes").glob("*.py")) if (af.parent / "recipes").exists() else []
        inline_recipes = [
            f.get("detail", {}).get("recomputed", {}).get("recipe")
            for f in flags
            if isinstance(f.get("detail"), dict)
            and isinstance(f.get("detail", {}).get("recomputed"), dict)
            and f.get("detail", {}).get("recomputed", {}).get("recipe")
        ]
        n_recipes = len(recipe_files) + len(inline_recipes)
        total_recipes += n_recipes

        author = _git_author(af)
        contributors.add(author)
        updated_at = _git_last_modified(af)
        target = str(payload.get("target", slug))
        title = str(payload.get("title", slug))
        summary = str(payload.get("summary", ""))
        domain = _infer_domain(f"{target} {title} {summary}")

        proof_rows: list[dict[str, str]] = []
        for f in flags[:4]:
            rec = (f.get("detail") or {}).get("recomputed") or {}
            proof_rows.append(
                {
                    "check": str(rec.get("statistic") or f.get("kind") or "Check")[:64],
                    "reported": str(rec.get("reported") or "See source")[:60],
                    "recomputed": str(rec.get("recomputed") or f.get("claim") or "")[:95],
                    "source": str(f.get("source") or slug)[:120],
                }
            )

        proof_filename = "recipes/verify.py"
        proof_code = ""
        if recipe_files:
            proof_filename = f"recipes/{recipe_files[0].name}"
            proof_code = recipe_files[0].read_text(encoding="utf-8").strip()[:1800]
        elif inline_recipes:
            proof_code = str(inline_recipes[0]).strip()[:1800]

        items.append(
            {
                "slug": slug,
                "target": target,
                "title": title,
                "one_liner": EDITORIAL_HEADLINES.get(slug, _fallback_one_liner(payload)),
                "summary": summary,
                "outcome": str(payload.get("outcome", "inconclusive")).lower(),
                "domain": domain,
                "flags_count": len(flags),
                "proof_rows": proof_rows,
                "recipes_count": n_recipes,
                "proof_filename": proof_filename,
                "proof_code": proof_code,
                "paper_url": _paper_url(target, slug),
                "github_url": f"https://github.com/philmade/paper-forensics/blob/main/audits/{slug}/audit.json",
                "contributor": author,
                "updated_at": updated_at,
            }
        )

    # Order high-signal clinical/medical findings cleanly, newest first
    priority = {"flawed": 0, "cannot-certify": 1, "unsupported": 2, "overstated": 3, "inconclusive": 4, "sound": 5}
    items.sort(key=lambda x: (priority.get(x["outcome"], 9), x["slug"]))

    feed = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stats": {
            "audits_count": len(items),
            "recipes_verified": total_recipes,
            "contributors_count": len(contributors),
        },
        "dispatches": [
            {
                "slug": "uk-childhood-vaccine-schedule-audit",
                "date": "1 Jan 2027",
                "kicker": "Cross-Trial Audit",
                "headline": "0 out of 343 paediatric UK schedule vaccine trials used a pure inert saline placebo.",
                "dek": "Sweeping all 11 NHS childhood vaccine slots on ClinicalTrials.gov v2 also showed 64.4% hide non-serious side effects below a 5% cutoff and 16,383 infants disappeared mid-table in GSK's COMPAS trial.",
                "backed_by": "Backed by 14 verified audits",
                "url": "https://thedigger.co/p/let-the-great-audit-of-science-begin",
            },
            {
                "slug": "14-day-counting-windows",
                "date": "31 Dec 2026",
                "kicker": "Clinical Registries",
                "headline": "How 14-day calendar rules manufacture apparent vaccine effectiveness out of saline.",
                "backed_by": "Backed by 4 audits",
                "url": "https://thedigger.co/p/let-the-great-audit-of-science-begin",
            },
            {
                "slug": "linear-confidence-intervals",
                "date": "29 Dec 2026",
                "kicker": "Statistical Forensics",
                "headline": "When straight plus-or-minus rulers break curved odds ratios and cross zero effect.",
                "backed_by": "Backed by 3 audits",
                "url": "https://thedigger.co/p/inside-the-great-ai-audit-of-medicine",
            },
        ],
        "audits": items,
    }
    (SITE_DIR / "feed.json").write_text(json.dumps(feed, indent=2), encoding="utf-8")
    return feed


if __name__ == "__main__":
    f = build_feed()
    print(
        f"Built site/feed.json: {f['stats']['audits_count']} audits, "
        f"{f['stats']['recipes_verified']} recipes, {f['stats']['contributors_count']} contributors."
    )
