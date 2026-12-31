"""Directed Hunter #2: Missing / Vanishing N=x Cohort Data & Safety Denominator Splits.

Sweeps 300 completed, industry-funded clinical trials WITH posted results on
ClinicalTrials.gov v2 (200 titled "Safety" + 100 industry vaccine trials) in
~10 seconds, running exact deterministic checks:
  2A. "Safety Study" trials omitting non-serious AEs (`serious_at_risk > 0` and `other_at_risk == 0`)
  2B. Split safety denominators inside the same arm (`|serious_at_risk - other_at_risk| > 5%`)
  2C. CONSORT participant flow conservation leaks (`enrolled - lost != completed`)

Every hit is verified by executing its attached Python Recipe in a subprocess.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.detectors.ingestion import UA, extract_ctgov_consort_arms, extract_ctgov_sae_summary
from engine.detectors.stats_battery import check_ctgov_ae_denominators, consort_flow_check
from engine.store import verify_recipe


def _fetch_ctgov_pages(params_base: dict[str, str], pages: int = 2) -> list[dict[str, Any]]:
    studies: list[dict[str, Any]] = []
    page_token = ""
    for _ in range(pages):
        p = dict(params_base)
        p["pageSize"] = "100"
        if page_token:
            p["pageToken"] = page_token
        url = "https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(p)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        data = json.loads(urllib.request.urlopen(req, timeout=30.0).read().decode("utf-8", errors="replace"))
        studies.extend(data.get("studies", []) or [])
        page_token = data.get("nextPageToken", "")
        if not page_token:
            break
    return studies


def run_cohort_hunt() -> dict[str, Any]:
    t0 = time.perf_counter()
    batches = [
        (
            "industry_safety_titled",
            {"query.titles": "Safety", "filter.overallStatus": "COMPLETED", "aggFilters": "results:with,funderType:industry"},
            2,
        ),
        (
            "industry_vaccines",
            {"query.intr": "vaccine", "filter.overallStatus": "COMPLETED", "aggFilters": "results:with,funderType:industry"},
            1,
        ),
    ]

    seen_ncts: set[str] = set()
    checked = 0
    zero_other_ae_hits: list[dict[str, Any]] = []
    split_ae_denom_hits: list[dict[str, Any]] = []
    consort_leak_hits: list[dict[str, Any]] = []

    for batch_name, params, pages in batches:
        for s in _fetch_ctgov_pages(params, pages=pages):
            ps = s.get("protocolSection", {})
            rs = s.get("resultsSection", {})
            if not rs:
                continue
            ident = ps.get("identificationModule", {})
            nct = ident.get("nctId", "")
            if not nct or nct in seen_ncts:
                continue
            seen_ncts.add(nct)
            checked += 1

            title = ident.get("briefTitle", "")
            sponsor = ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name", "")
            consort_arms = extract_ctgov_consort_arms(rs.get("participantFlowModule", {}))
            sae_summary = extract_ctgov_sae_summary(rs.get("adverseEventsModule", {}))
            sae_arms = sae_summary.get("arms", [])

            # 1. CONSORT participant flow leaks
            c_flags = consort_flow_check(consort_arms, source_prefix=f"{nct} :: CT.gov CONSORT")
            if c_flags:
                ok_n = sum(
                    1
                    for f in c_flags
                    if verify_recipe(f["detail"]["recomputed"]["recipe"])[0]
                )
                consort_leak_hits.append(
                    {
                        "nct": nct,
                        "sponsor": sponsor,
                        "batch": batch_name,
                        "title": title[:110],
                        "recipes_verified": f"{ok_n}/{len(c_flags)}",
                        "flags": [f["claim"] for f in c_flags[:3]],
                    }
                )

            # 2. SAE vs Other-AE denominator splits & zero-other-AE omissions
            ae_flags = check_ctgov_ae_denominators(sae_arms, source_prefix=f"{nct} :: CT.gov AEs")
            if ae_flags:
                ok_n = sum(
                    1
                    for f in ae_flags
                    if verify_recipe(f["detail"]["recomputed"]["recipe"])[0]
                )
                is_zero_other = any("other_at_risk=0" in f["claim"] for f in ae_flags)
                entry = {
                    "nct": nct,
                    "sponsor": sponsor,
                    "batch": batch_name,
                    "title": title[:110],
                    "ae_note": sae_summary.get("description", "")[:180],
                    "recipes_verified": f"{ok_n}/{len(ae_flags)}",
                    "flags": [f["claim"] for f in ae_flags[:3]],
                }
                if is_zero_other:
                    zero_other_ae_hits.append(entry)
                else:
                    split_ae_denom_hits.append(entry)

    out = {
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "unique_industry_trials_checked": checked,
        "safety_studies_omitting_non_serious_aes": len(zero_other_ae_hits),
        "split_ae_denominator_trials": len(split_ae_denom_hits),
        "consort_flow_leak_trials": len(consort_leak_hits),
        "top_zero_other_ae": zero_other_ae_hits[:12],
        "top_split_ae_denominators": split_ae_denom_hits[:12],
        "top_consort_leaks": consort_leak_hits[:12],
    }
    out_path = REPO_ROOT / "registry" / "hunt_missing_cohort_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_cohort_hunt(), indent=2))
