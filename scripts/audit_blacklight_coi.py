"""COI, Funding, Institution & Topic Analyzer for Blacklight's Flagged Paper Corpus.

Downloads Blacklight Science's official Dec 2026 CSV:
  https://blacklight.science/posts/papers-report-rng-data/data/seeded_in_paper.csv

For each flagged paper (configurable --limit):
  1. Queries OpenAlex & Crossref for exact institutions, countries, funders, topics, and authors.
  2. Fetches NCBI PMC full-text JATS XML (when PMCID is available) and runs
     `engine/detectors/coi_traversal.py` to extract verbatim Competing Interests,
     pharma companies, payment types (lecture/personal/advisory/consultancy/grants/equity),
     and COI intensity scores.
  3. Aggregates patterns by funder, institution, country, topic, journal, and COI score,
     and saves both a JSON summary and SQLite records in `registry/audits.db`.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.detectors.coi_traversal import parse_coi_from_jats_root, save_coi_disclosure
from engine.detectors.ingestion import UA
from engine.store import DEFAULT_DB_PATH

BLACKLIGHT_CSV_URL = "https://blacklight.science/posts/papers-report-rng-data/data/seeded_in_paper.csv"
_RE_PMC = re.compile(r"(PMC\d+)")
_RE_DOI_PART = re.compile(r"(10\.\d{4,9}--[^/]+)")


def fetch_metascience_github_rows(max_pages: int = 5) -> list[dict[str, str]]:
    """Paginate Metascience-Observatory-Reproductions org repos to collect all flagged PMCIDs & DOIs."""
    rows: list[dict[str, str]] = []
    for page in range(1, max_pages + 1):
        url = f"https://api.github.com/orgs/Metascience-Observatory-Reproductions/repos?per_page=100&page={page}"
        try:
            batch = json.loads(_http_get(url, timeout=20.0).decode("utf-8", errors="replace"))
        except Exception:
            break
        if not isinstance(batch, list) or not batch:
            break
        for r in batch:
            name = r.get("name", "")
            m_pmc = _RE_PMC.search(name)
            pmcid = m_pmc.group(1) if m_pmc else ""
            doi = ""
            # Repo names encode DOI as 10.xxxx--suffix-<slug>
            if pmcid and f"{pmcid}-" in name:
                tail = name.split(f"{pmcid}-", 1)[1]
                if tail.startswith("10.") and "--" in tail:
                    # Trim trailing short descriptive slug after the DOI if possible
                    doi = tail.replace("--", "/")
            if pmcid or doi:
                rows.append({"pmcid": pmcid, "doi": doi, "repo": name, "description": r.get("description") or ""})
        if len(batch) < 100:
            break
    return rows


def _http_get(url: str, timeout: float = 20.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_blacklight_rows() -> list[dict[str, str]]:
    raw = _http_get(BLACKLIGHT_CSV_URL, timeout=30.0).decode("utf-8-sig", errors="replace")
    return list(csv.DictReader(io.StringIO(raw)))


def lookup_openalex_enrichment(doi: str = "", pmcid: str = "") -> dict[str, Any]:
    if pmcid:
        url = f"https://api.openalex.org/works/pmcid:{urllib.parse.quote(pmcid.upper())}"
    else:
        clean = doi.strip().removeprefix("https://doi.org/").removeprefix("http://doi.org/")
        url = f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(clean, safe='/')}"
    try:
        w = json.loads(_http_get(url, timeout=15.0).decode("utf-8", errors="replace"))
    except Exception as exc:
        return {"doi": doi, "pmcid": pmcid, "error": str(exc)}

    real_doi = str(w.get("doi") or "").removeprefix("https://doi.org/") or doi

    institutions: list[str] = []
    countries: list[str] = []
    for auth in w.get("authorships", []) or []:
        for inst in auth.get("institutions", []) or []:
            name = inst.get("display_name")
            cc = inst.get("country_code")
            if name and name not in institutions:
                institutions.append(name)
            if cc and cc not in countries:
                countries.append(cc)

    funders = [
        g.get("funder_display_name")
        for g in (w.get("grants", []) or [])
        if g.get("funder_display_name")
    ]
    topics = [
        t.get("display_name")
        for t in (w.get("topics", []) or [])[:3]
        if t.get("display_name")
    ]
    pmcid = ""
    ids = w.get("ids") or {}
    if ids.get("pmcid"):
        pmcid = str(ids["pmcid"]).rstrip("/").split("/")[-1].upper()

    return {
        "doi": real_doi,
        "title": w.get("title", ""),
        "year": w.get("publication_year"),
        "journal": ((w.get("primary_location") or {}).get("source") or {}).get("display_name", ""),
        "cited_by": w.get("cited_by_count", 0),
        "pmcid": pmcid,
        "institutions": institutions[:8],
        "countries": countries[:5],
        "funders": list(dict.fromkeys(funders))[:8],
        "topics": topics,
    }


def fetch_pmc_coi(pmcid: str) -> dict[str, Any]:
    clean = pmcid.upper().removeprefix("PMC")
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urllib.parse.urlencode(
        {"db": "pmc", "id": clean, "retmode": "xml"}
    )
    try:
        raw = _http_get(url, timeout=20.0).decode("utf-8", errors="replace")
        root = ET.fromstring(raw)
        return parse_coi_from_jats_root(f"PMC{clean}", root)
    except Exception as exc:
        return {"pmcid": f"PMC{clean}", "error": str(exc)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Analyze COI, funding, institutions, and topics across flagged papers")
    ap.add_argument("--source", choices=["metascience-github", "blacklight"], default="metascience-github")
    ap.add_argument("--limit", type=int, default=60, help="Number of flagged papers to enrich (0 = all)")
    ap.add_argument("--out", default="registry/flagged_papers_coi_analysis.json")
    args = ap.parse_args()

    if args.source == "blacklight":
        rows = fetch_blacklight_rows()
        source_label = BLACKLIGHT_CSV_URL
    else:
        rows = fetch_metascience_github_rows(max_pages=5)
        source_label = "https://github.com/Metascience-Observatory-Reproductions"

    print(f"Loaded {len(rows)} flagged papers from {source_label}")
    if not rows:
        return

    sample_keys = list(rows[0].keys())
    doi_col = next((k for k in sample_keys if "doi" in k.lower()), "")
    pmc_col = next((k for k in sample_keys if "pmc" in k.lower()), "")

    target_rows = rows if args.limit <= 0 else rows[: args.limit]
    inst_counts: Counter[str] = Counter()
    country_counts: Counter[str] = Counter()
    funder_counts: Counter[str] = Counter()
    topic_counts: Counter[str] = Counter()
    journal_counts: Counter[str] = Counter()
    pharma_counts: Counter[str] = Counter()
    payment_counts: Counter[str] = Counter()

    enriched: list[dict[str, Any]] = []
    coi_positive = 0
    declares_none = 0

    for idx, row in enumerate(target_rows, start=1):
        doi = (row.get(doi_col) or "").strip() if doi_col else ""
        pmcid = (row.get(pmc_col) or "").strip() if pmc_col else ""
        if not doi and not pmcid:
            continue

        oa = lookup_openalex_enrichment(doi=doi, pmcid=pmcid)
        if oa.get("doi"):
            doi = oa["doi"]
        if not pmcid and oa.get("pmcid"):
            pmcid = oa["pmcid"]

        coi: dict[str, Any] = {}
        if pmcid:
            coi = fetch_pmc_coi(pmcid)
            if "error" not in coi:
                save_coi_disclosure(
                    DEFAULT_DB_PATH,
                    investigation_id="blacklight-dec2026-coi-audit",
                    target=doi or pmcid,
                    pmcid=pmcid,
                    seed_author="BLACKLIGHT_SEEDED",
                    coi_data=coi,
                )
                if coi.get("pharma_companies"):
                    coi_positive += 1
                    for p in coi["pharma_companies"]:
                        pharma_counts[p] += 1
                if coi.get("declares_none"):
                    declares_none += 1
                for pt in coi.get("payment_types", []):
                    payment_counts[pt] += 1
            time.sleep(0.35)

        for x in oa.get("institutions", []):
            inst_counts[x] += 1
        for x in oa.get("countries", []):
            country_counts[x] += 1
        for x in oa.get("funders", []):
            funder_counts[x] += 1
        for x in oa.get("topics", []):
            topic_counts[x] += 1
        if oa.get("journal"):
            journal_counts[oa["journal"]] += 1

        enriched.append(
            {
                "doi": doi,
                "pmcid": pmcid,
                "title": oa.get("title", ""),
                "year": oa.get("year"),
                "journal": oa.get("journal", ""),
                "institutions": oa.get("institutions", []),
                "countries": oa.get("countries", []),
                "funders": oa.get("funders", []),
                "topics": oa.get("topics", []),
                "coi_score": coi.get("coi_score", 0),
                "pharma_companies": coi.get("pharma_companies", []),
                "payment_types": coi.get("payment_types", []),
                "declares_none": coi.get("declares_none", False),
                "coi_excerpt": str(coi.get("verbatim_coi", ""))[:300],
            }
        )
        if idx % 20 == 0:
            print(f"  processed {idx}/{len(target_rows)}...")

    summary = {
        "source": source_label,
        "total_flagged_in_source": len(rows),
        "papers_analyzed": len(enriched),
        "papers_with_pharma_coi": coi_positive,
        "papers_declaring_no_coi": declares_none,
        "top_journals": journal_counts.most_common(15),
        "top_institutions": inst_counts.most_common(20),
        "top_countries": country_counts.most_common(15),
        "top_funders": funder_counts.most_common(20),
        "top_topics": topic_counts.most_common(20),
        "top_pharma_coi": pharma_counts.most_common(20),
        "top_payment_types": payment_counts.most_common(10),
        "highest_coi_papers": sorted(enriched, key=lambda x: x["coi_score"], reverse=True)[:15],
    }

    out_path = REPO_ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved COI analysis to {out_path}")
    print(json.dumps({k: v for k, v in summary.items() if k != "highest_coi_papers"}, indent=2))


if __name__ == "__main__":
    main()
