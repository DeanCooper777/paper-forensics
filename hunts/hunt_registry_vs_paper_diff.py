"""Directed Hunter #4: Registry-vs.-Publication SAE & Death Count Differ (UK Childhood Schedule).

For the largest completed UK routine childhood vaccine trials on ClinicalTrials.gov v2
that have linked peer-reviewed publications (PMID -> PMC open-access full-text XML):
  1. Extracts exact total deaths (`allCauseMortality` / `numDeaths`), total SAE affected,
     total SAE at-risk, and total Non-Serious AE at-risk from ClinicalTrials.gov v2.
  2. Resolves linked RESULT publications (PMID -> PMCID via NCBI ID Converter) and fetches
     full-text JATS XML from NCBI EFetch.
  3. Extracts reported death counts, SAE counts, and "vaccine-related SAE" downgrade counts
     from the published paper's Results/Safety sections and compares them side-by-side
     against the ClinicalTrials.gov v2 posted safety tables.
"""

from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.detectors.ingestion import UA

TARGET_QUERIES = [
    ("6-in-1 (Infanrix hexa / Vaxelis)", "Infanrix hexa OR Vaxelis"),
    ("Pneumococcal (Prevenar 13 / Synflorix)", '"Prevenar 13" OR "Prevnar 13" OR Synflorix'),
    ("Rotavirus (Rotarix)", "Rotarix"),
    ("MenB (Bexsero)", "Bexsero OR 4CMenB"),
    ("MMR / MMRV (Priorix / M-M-R II / ProQuad)", 'Priorix OR "M-M-R II" OR ProQuad'),
    ("HPV (Gardasil / Cervarix)", '"Gardasil 9" OR Gardasil OR Cervarix'),
    ("MenACWY (Nimenrix / Menveo)", "Nimenrix OR Menveo"),
]


def _http_get(url: str, timeout: float = 25.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _local(t: str) -> str:
    return t.split("}", 1)[-1] if "}" in t else t


def _txt(el: ET.Element | None) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def _pmid_to_pmcid(pmids: list[str]) -> dict[str, str]:
    if not pmids:
        return {}
    url = "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?" + urllib.parse.urlencode(
        {"ids": ",".join(pmids[:50]), "format": "json"}
    )
    try:
        data = json.loads(_http_get(url).decode("utf-8", errors="replace"))
        out: dict[str, str] = {}
        for rec in data.get("records", []) or []:
            if rec.get("pmid") and rec.get("pmcid"):
                out[str(rec["pmid"])] = str(rec["pmcid"])
        return out
    except Exception:
        return {}


_COUNT_KEYS = ("seriousNumAtRisk", "seriousNumAffected", "otherNumAtRisk", "otherNumAffected", "deathsNumAffected")


def _drop_pooled_groups(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove event groups whose every count is the sum of two or more other groups."""

    def counts(g: dict[str, Any]) -> tuple[int, ...]:
        return tuple(int(g.get(k) or 0) for k in _COUNT_KEYS)

    kept = list(groups)
    if len(kept) > 12:  # subset search is exponential; the caller reports these as unresolved
        return kept
    for g in sorted(groups, key=lambda x: int(x.get("seriousNumAtRisk") or 0), reverse=True):
        others = [o for o in kept if o is not g and int(o.get("seriousNumAtRisk") or 0) > 0]
        target = counts(g)
        if any(
            tuple(map(sum, zip(*(counts(o) for o in combo)))) == target
            for size in range(2, len(others) + 1)
            for combo in combinations(others, size)
        ):
            kept = [o for o in kept if o is not g]
    return kept


def _extract_ctgov_safety_totals(rs: dict[str, Any], enrollment: int | None = None) -> dict[str, Any]:
    """Total the posted safety counts without counting a participant twice.

    Event groups can overlap: pooled lots, later periods, extensions. If they add
    up to more people than were enrolled, pooled groups are removed. If they still
    do, `totals_reliable` is False and the sums must not be used as trial totals.
    """
    ae = rs.get("adverseEventsModule", {}) or {}
    all_groups = ae.get("eventGroups", []) or []

    def at_risk(gs: list[dict[str, Any]]) -> int:
        return max(sum(int(g.get(k) or 0) for g in gs) for k in ("seriousNumAtRisk", "otherNumAtRisk"))

    groups = all_groups
    if enrollment and at_risk(groups) > enrollment:
        groups = _drop_pooled_groups(groups)
    totals_reliable = bool(enrollment) and at_risk(groups) <= int(enrollment or 0)
    total_deaths = 0
    total_sae_aff = 0
    total_sae_risk = 0
    total_other_aff = 0
    total_other_risk = 0
    arm_rows: list[dict[str, Any]] = []

    for g in groups:
        d = int(g.get("deathsNumAffected") or 0)
        sa = int(g.get("seriousNumAffected") or 0)
        sr = int(g.get("seriousNumAtRisk") or 0)
        oa = int(g.get("otherNumAffected") or 0)
        orisk = int(g.get("otherNumAtRisk") or 0)
        total_deaths += d
        total_sae_aff += sa
        total_sae_risk += sr
        total_other_aff += oa
        total_other_risk += orisk
        arm_rows.append(
            {
                "arm": g.get("title", ""),
                "deaths": d,
                "sae_affected": sa,
                "sae_at_risk": sr,
                "other_affected": oa,
                "other_at_risk": orisk,
            }
        )

    return {
        "total_deaths": total_deaths,
        "total_sae_affected": total_sae_aff,
        "total_sae_at_risk": total_sae_risk,
        "total_other_affected": total_other_aff,
        "total_other_at_risk": total_other_risk,
        "frequency_threshold": ae.get("frequencyThreshold"),
        "totals_reliable": totals_reliable,
        "pooled_groups_removed": len(all_groups) - len(groups),
        "arms": arm_rows,
    }


def _is_review(root: ET.Element) -> bool:
    """True if JATS types the article as a review; a review can cite a trial's ID and arm sizes too."""
    article = next((e for e in root.iter() if _local(e.tag) == "article"), None)
    return article is not None and "review" in article.attrib.get("article-type", "")


def _is_primary_report(full_text: str, nct: str, arms: list[dict[str, Any]]) -> bool:
    """True if the paper cites the trial's NCT ID and at least two of its arm sizes.

    Registries also link reviews and methods papers, whose safety text says nothing
    about this trial. Single-arm trials need their one arm size.
    """
    if nct not in full_text:
        return False
    text = re.sub(r"(?<=\d)[,\s](?=\d{3}\b)", "", unicodedata.normalize("NFKC", full_text))
    sizes = {a["sae_at_risk"] for a in arms if a["sae_at_risk"] > 0}
    found = sum(bool(re.search(rf"(?<![\d.]){n}(?!\.?\d)", text)) for n in sizes)
    return found >= min(2, max(1, len(sizes)))


_RE_SAE = re.compile(r"\b(?:serious adverse events?|saes?)\b", re.I)
_RE_RELATED = re.compile(r"\brelated\b", re.I)
_RE_NOT_RELATED = re.compile(
    r"\b(?:no|none|not|neither|nor|never|zero|0|without|unrelated)\b|\bn[o']t\b", re.I
)
_RE_EXCEPTION = re.compile(r"\b(?:except|excluding|apart from|aside from|other than|aforementioned)\b", re.I)
_RE_NO_RELATED_SAE = re.compile(
    r"\bno (?:serious adverse events?|saes?) (?:were|was) (?:considered|deemed|judged|assessed)"
    r"|\bnone (?:of the (?:serious adverse events?|saes?) )?(?:were|was) (?:considered|deemed|judged|assessed) "
    r"(?:to be |as )?(?:vaccine[- ]?)?related"
    r"|\bno (?:vaccine|treatment)[- ]related (?:serious adverse events?|saes?)\b",
    re.I,
)


def _claims_no_related_sae(sentences: list[str]) -> bool:
    """True only if the text says no SAE was vaccine-related and never says one was."""
    denies = False
    for s in sentences:
        if not _RE_SAE.search(s):
            continue
        if _RE_NO_RELATED_SAE.search(s) and not _RE_EXCEPTION.search(s):
            denies = True
        elif (
            _RE_RELATED.search(s)
            and not _RE_NOT_RELATED.search(s)
            and re.search(r"\b(?:[1-9]\d*|one|two|three|four|five|six|seven|eight|nine|ten)\b", s, re.I)
        ):
            return False
    return denies


def _extract_paper_safety_snippets(full_text: str) -> dict[str, Any]:
    """Pull verbatim sentences mentioning deaths, SAEs, and 'not related' / 'unrelated' downgrades."""
    sents = re.split(r"(?<=[.!?])\s+", full_text)
    death_sents: list[str] = []
    sae_sents: list[str] = []
    unrelated_sents: list[str] = []

    for s in sents:
        if len(s) > 420:
            continue
        sl = s.lower()
        if re.search(r"\b(death|deaths|died|fatal|mortality|sids)\b", sl) and re.search(r"\b(\d+|no|none|zero|one|two|three)\b", sl):
            if len(death_sents) < 4:
                death_sents.append(s.strip())
        if re.search(r"\b(serious adverse event|saes?\b)", sl) and re.search(r"\b(\d+|no|none|related|unrelated)\b", sl):
            if len(sae_sents) < 5:
                sae_sents.append(s.strip())
        if re.search(r"\b(not\s+(?:considered|deemed|judged|thought)?\s*(?:to be\s+)?(?:vaccine[- ]?)?related|unrelated to (?:the )?(?:study )?vaccin|none (?:were|was) considered (?:to be )?(?:vaccine[- ]?)?related)\b", sl):
            if len(unrelated_sents) < 4:
                unrelated_sents.append(s.strip())

    # Check if paper explicitly claims zero/no deaths while registry has deaths > 0
    claims_no_deaths = any(
        re.search(r"\b(no deaths|zero deaths|0 deaths|no fatal|no participants died|no subjects died|no infants died)\b", s, re.I)
        for s in death_sents
    )
    claims_no_related_sae = _claims_no_related_sae(sents)

    return {
        "claims_no_deaths": claims_no_deaths,
        "claims_no_related_sae": claims_no_related_sae,
        "death_sentences": death_sents,
        "sae_sentences": sae_sents,
        "unrelated_downgrade_sentences": unrelated_sents,
    }


def run_diff() -> dict[str, Any]:
    t0 = time.perf_counter()
    candidates: dict[str, dict[str, Any]] = {}
    overlapping: list[str] = []

    for slot, q in TARGET_QUERIES:
        params = {
            "query.intr": q,
            "filter.overallStatus": "COMPLETED",
            "aggFilters": "results:with",
            "pageSize": "35",
        }
        url = "https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(params)
        try:
            data = json.loads(_http_get(url).decode("utf-8", errors="replace"))
            studies = data.get("studies", []) or []
        except Exception:
            studies = []

        for s in studies:
            ps = s.get("protocolSection", {}) or {}
            rs = s.get("resultsSection", {}) or {}
            nct = (ps.get("identificationModule", {}) or {}).get("nctId", "")
            if not nct or nct in candidates:
                continue
            enrolled = ((ps.get("designModule", {}) or {}).get("enrollmentInfo", {}) or {}).get("count")
            totals = _extract_ctgov_safety_totals(rs, enrolled)
            if totals["total_sae_at_risk"] < 400:
                continue
            if not totals["totals_reliable"]:
                if nct not in overlapping:
                    overlapping.append(nct)
                continue
            refs = (ps.get("referencesModule", {}) or {}).get("references", []) or []
            pmids = [str(r["pmid"]) for r in refs if r.get("pmid") and r.get("type") in {"RESULT", "DERIVED"}]
            if not pmids:
                pmids = [str(r["pmid"]) for r in refs if r.get("pmid")]
            if not pmids:
                continue
            candidates[nct] = {
                "nct": nct,
                "slot": slot,
                "sponsor": (ps.get("sponsorCollaboratorsModule", {}) or {}).get("leadSponsor", {}).get("name", ""),
                "title": (ps.get("identificationModule", {}) or {}).get("briefTitle", "")[:120],
                "pmids": pmids[:10],
                "ctgov_safety": totals,
            }
        time.sleep(0.2)

    # Sort largest trials first (by total_sae_at_risk)
    ranked = sorted(candidates.values(), key=lambda x: x["ctgov_safety"]["total_sae_at_risk"], reverse=True)

    # Batch convert PMIDs -> PMCIDs for top 45 largest trials
    all_pmids: list[str] = []
    for c in ranked[:45]:
        all_pmids.extend(c["pmids"])
    pmid_map: dict[str, str] = {}
    for i in range(0, len(all_pmids), 45):
        pmid_map.update(_pmid_to_pmcid(all_pmids[i : i + 45]))
        time.sleep(0.2)

    comparisons: list[dict[str, Any]] = []
    notable_flags: list[dict[str, Any]] = []

    for c in ranked[:45]:
        pmcid, root = "", None
        for cand in dict.fromkeys(pmid_map[p] for p in c["pmids"] if p in pmid_map):
            ef_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urllib.parse.urlencode(
                {"db": "pmc", "id": cand.replace("PMC", ""), "retmode": "xml"}
            )
            time.sleep(0.32)
            try:
                cand_root = ET.fromstring(_http_get(ef_url).decode("utf-8", errors="replace"))
            except Exception:
                continue
            if _is_review(cand_root):
                continue
            if _is_primary_report(_txt(cand_root), c["nct"], c["ctgov_safety"]["arms"]):
                pmcid, root = cand, cand_root
                break
        if root is None:
            continue

        paper_title = _txt(next((e for e in root.iter() if _local(e.tag) == "article-title"), None))
        journal = _txt(next((e for e in root.iter() if _local(e.tag) == "journal-title"), None))
        doi = ""
        for aid in root.iter():
            if _local(aid.tag) == "article-id" and aid.attrib.get("pub-id-type") == "doi":
                doi = _txt(aid)
                break

        full_text = _txt(root)
        paper_safety = _extract_paper_safety_snippets(full_text)
        ct = c["ctgov_safety"]

        flags: list[str] = []
        if ct["total_deaths"] > 0 and paper_safety["claims_no_deaths"]:
            flags.append(
                f"DEATH_DISCREPANCY: CT.gov reports {ct['total_deaths']} all-cause deaths across N={ct['total_sae_at_risk']}, while published paper text contains a 'no deaths' statement."
            )
        if ct["total_deaths"] > 0 and not paper_safety["death_sentences"]:
            flags.append(
                f"DEATHS_UNMENTIONED_IN_TEXT: CT.gov reports {ct['total_deaths']} deaths across N={ct['total_sae_at_risk']}, yet death/fatal/mortality is not reported with counts in paper prose."
            )
        if ct["total_sae_affected"] >= 50 and paper_safety["claims_no_related_sae"]:
            flags.append(
                f"SAE_DOWNGRADE_PATTERN: CT.gov reports {ct['total_sae_affected']} participants with SAEs ({ct['total_sae_affected']/ct['total_sae_at_risk']*100:.1f}% of N={ct['total_sae_at_risk']}), while published paper reports zero vaccine-related SAEs."
            )
        if ct["total_sae_at_risk"] > 0 and ct["total_other_at_risk"] < ct["total_sae_at_risk"] * 0.9:
            flags.append(
                f"SAFETY_SUBSET_OMISSION: CT.gov SAE N={ct['total_sae_at_risk']} vs Non-Serious AE N={ct['total_other_at_risk']}."
            )

        rec = {
            "nct": c["nct"],
            "pmcid": pmcid,
            "doi": doi,
            "slot": c["slot"],
            "sponsor": c["sponsor"],
            "journal": journal,
            "paper_title": paper_title[:120],
            "ctgov_deaths": ct["total_deaths"],
            "ctgov_sae_affected": ct["total_sae_affected"],
            "ctgov_sae_at_risk": ct["total_sae_at_risk"],
            "ctgov_other_at_risk": ct["total_other_at_risk"],
            "flags": flags,
            "paper_safety": paper_safety,
        }
        comparisons.append(rec)
        if flags:
            notable_flags.append(rec)

    out = {
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "large_trials_with_pmids": len(ranked),
        "trials_skipped_overlapping_event_groups": overlapping,
        "trials_matched_to_open_access_pmc": len(comparisons),
        "trials_with_discrepancy_or_downgrade_flags": len(notable_flags),
        "flagged_comparisons": notable_flags,
        "all_comparisons": comparisons,
    }
    out_path = REPO_ROOT / "registry" / "hunt_registry_vs_paper_diff_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    res = run_diff()
    print(
        json.dumps(
            {
                "elapsed_seconds": res["elapsed_seconds"],
                "large_trials_with_pmids": res["large_trials_with_pmids"],
                "trials_matched_to_open_access_pmc": res["trials_matched_to_open_access_pmc"],
                "trials_with_flags": res["trials_with_discrepancy_or_downgrade_flags"],
                "flagged_summary": [
                    {
                        "nct": r["nct"],
                        "pmcid": r["pmcid"],
                        "slot": r["slot"],
                        "sponsor": r["sponsor"],
                        "ctgov_deaths": r["ctgov_deaths"],
                        "ctgov_sae_affected": r["ctgov_sae_affected"],
                        "ctgov_sae_at_risk": r["ctgov_sae_at_risk"],
                        "flags": r["flags"],
                    }
                    for r in res["flagged_comparisons"]
                ],
            },
            indent=2,
        )
    )
