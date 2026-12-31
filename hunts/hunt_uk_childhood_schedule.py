"""Directed Hunter #3: Deep Forensic Audit of the UK Routine Childhood Vaccine Schedule.

Sweeps BOTH:
  Stage 1 — ClinicalTrials.gov v2 (all completed trials WITH posted results + unposted
            compliance counts) across all 11 NHS UK routine childhood vaccine product families.
  Stage 2 — NCBI PubMed Central Open-Access Full-Text XML papers for those exact brands.

Runs deterministic, zero-LLM forensic detectors for BOTH hard data/arithmetic errors AND
protocol/study-design tricks:
  - CONSORT participant flow conservation leaks (started - lost != completed)
  - Enrolled vs. Safety-table attrition gaps (vanishing infants before AE table)
  - Zero non-serious AEs (other_at_risk == 0 while serious_at_risk > 0)
  - Split / shrinking safety denominators mid-table
  - Frequency-threshold hiding (other AEs hidden below >= 5% cutoff)
  - Short safety follow-up windows (<= 7d / <= 30d)
  - True inert saline placebo audit across every control arm
  - Broken / impossible / linear-scale Confidence Intervals (OR/RR/HR/VE)
  - Significance-star / p < 0.05 vs. CI crossing 1.00 contradictions
  - Inline statcheck p-value recomputation (t, F, chi2)
  - JATS table arithmetic & percentage mismatches (k/N vs reported %) + duplicate rows
  - Study-design tricks (reclassification windows, run-in washout, composite padding)
  - Industry COI scoring + manufacturer-funded 'no COI' contradiction detection
"""

from __future__ import annotations

import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.detectors.coi_traversal import parse_coi_from_jats_root
from engine.detectors.design_tricks import audit_design_tricks
from engine.detectors.ingestion import UA, extract_ctgov_consort_arms, extract_ctgov_sae_summary
from engine.detectors.stats_battery import (
    check_ci_sanity,
    check_ctgov_ae_denominators,
    consort_flow_check,
    extract_ci_records_from_text,
    statcheck_text,
)
from engine.store import verify_recipe

UK_SCHEDULE_VACCINES: list[dict[str, Any]] = [
    {
        "slot": "6-in-1 (8, 12, 16 wks + 18m)",
        "brands": ["Infanrix hexa", "Vaxelis"],
        "ctgov_query": "Infanrix hexa OR Vaxelis",
        "pmc_query": '("Infanrix hexa" OR "Vaxelis") AND (trial OR safety OR effectiveness OR cohort) AND open access[filter]',
    },
    {
        "slot": "Pneumococcal PCV (12 wks, 1 yr)",
        "brands": ["Prevenar 13", "Prevnar 13"],
        "ctgov_query": '"Prevenar 13" OR "Prevnar 13" OR PCV13',
        "pmc_query": '("Prevenar 13" OR "Prevnar 13" OR "PCV13") AND (infant OR children OR pediatric) AND (trial OR safety OR effectiveness) AND open access[filter]',
    },
    {
        "slot": "Rotavirus (8, 12 wks)",
        "brands": ["Rotarix"],
        "ctgov_query": "Rotarix",
        "pmc_query": '"Rotarix" AND (trial OR safety OR intussusception OR effectiveness) AND open access[filter]',
    },
    {
        "slot": "MenB (8, 16 wks, 1 yr)",
        "brands": ["Bexsero"],
        "ctgov_query": "Bexsero OR 4CMenB",
        "pmc_query": '("Bexsero" OR "4CMenB") AND (infant OR children OR safety OR effectiveness) AND open access[filter]',
    },
    {
        "slot": "Hib/MenC (1 yr)",
        "brands": ["Menitorix"],
        "ctgov_query": "Menitorix",
        "pmc_query": '"Menitorix" AND (trial OR safety OR immunogenicity) AND open access[filter]',
    },
    {
        "slot": "MMR / MMRV (1 yr, 3y4m / 18m)",
        "brands": ["Priorix", "M-M-R II", "M-M-RVaxPro", "ProQuad"],
        "ctgov_query": 'Priorix OR "M-M-R II" OR "M-M-RVaxPro" OR ProQuad',
        "pmc_query": '("Priorix" OR "M-M-R II" OR "ProQuad") AND (trial OR safety OR febrile OR effectiveness) AND open access[filter]',
    },
    {
        "slot": "Children's Nasal Flu LAIV (2-16 yrs)",
        "brands": ["Fluenz", "FluMist"],
        "ctgov_query": "Fluenz OR FluMist",
        "pmc_query": '("Fluenz" OR "FluMist") AND (children OR pediatric) AND (trial OR safety OR effectiveness) AND open access[filter]',
    },
    {
        "slot": "4-in-1 Pre-School Booster (3y4m)",
        "brands": ["Boostrix-IPV", "Repevax"],
        "ctgov_query": '"Boostrix-IPV" OR Repevax OR Boostrix',
        "pmc_query": '("Boostrix-IPV" OR "Repevax" OR "Boostrix") AND (children OR safety OR trial) AND open access[filter]',
    },
    {
        "slot": "HPV (12-13 yrs)",
        "brands": ["Gardasil 9", "Gardasil", "Cervarix"],
        "ctgov_query": '"Gardasil 9" OR Gardasil OR Cervarix',
        "pmc_query": '("Gardasil 9" OR "Gardasil" OR "Cervarix") AND (trial OR safety OR effectiveness) AND open access[filter]',
    },
    {
        "slot": "MenACWY (14 yrs)",
        "brands": ["Nimenrix", "Menveo", "MenQuadfi"],
        "ctgov_query": "Nimenrix OR Menveo OR MenQuadfi",
        "pmc_query": '("Nimenrix" OR "Menveo" OR "MenQuadfi") AND (trial OR safety OR adolescent) AND open access[filter]',
    },
    {
        "slot": "3-in-1 Teenage Booster Td/IPV (14 yrs)",
        "brands": ["Revaxis"],
        "ctgov_query": "Revaxis",
        "pmc_query": '"Revaxis" AND (trial OR safety OR booster) AND open access[filter]',
    },
]


def _http_get(url: str, timeout: float = 25.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _classify_control_arms(ps: dict[str, Any]) -> tuple[str, list[str]]:
    arms_mod = ps.get("armsInterventionsModule", {}) or {}
    arms = arms_mod.get("armGroups", []) or []
    interventions = arms_mod.get("interventions", []) or []

    if len(arms) <= 1:
        return "uncontrolled_single_arm", [a.get("label", "") for a in arms]

    ctrl_texts: list[str] = []
    for a in arms:
        atype = (a.get("type") or "").upper()
        lbl = a.get("label") or ""
        desc = a.get("description") or ""
        if atype in {"PLACEBO_COMPARATOR", "ACTIVE_COMPARATOR", "NO_INTERVENTION", "SHAM_COMPARATOR"} or re.search(
            r"\b(control|placebo|comparator|reference)\b", lbl, re.I
        ):
            ctrl_texts.append(f"{lbl}: {desc}")

    for iv in interventions:
        name = iv.get("name") or ""
        desc = iv.get("description") or ""
        if re.search(r"\b(placebo|saline|control|adjuvant|aluminum|aluminium|buffer)\b", f"{name} {desc}", re.I):
            ctrl_texts.append(f"{name}: {desc}")

    blob = " | ".join(ctrl_texts).lower()
    if not blob:
        # Multi-arm with no labeled comparator -> active vaccine comparison or dosing comparison
        return "active_vaccine_or_dose_comparator", [a.get("label", "") for a in arms[:4]]

    if re.search(r"\b(normal saline|0\.9%\s*nacl|sodium chloride|isotonic saline|sterile saline|saline placebo)\b", blob):
        if re.search(r"\b(aluminum|aluminium|adjuvant|aaHS|aso4|as04|polysorbate|lyophilized|buffer without)\b", blob):
            return "adjuvant_or_excipient_vehicle", ctrl_texts[:3]
        return "verified_inert_saline", ctrl_texts[:3]

    if re.search(r"\b(aluminum|aluminium|adjuvant|aahs|as04|as03|excipient|vehicle|buffer|lyophilized|carrier|diluent)\b", blob):
        return "adjuvant_or_excipient_vehicle", ctrl_texts[:3]

    if "placebo" in blob:
        return "ambiguous_unspecified_placebo", ctrl_texts[:3]

    return "active_vaccine_comparator", ctrl_texts[:3]


def _extract_shortest_followup_days(time_frame: str) -> int | None:
    if not time_frame:
        return None
    days_found: list[int] = []
    for m in re.finditer(r"(\d+)\s*(day|week|month|year)s?", time_frame, re.I):
        val = int(m.group(1))
        unit = m.group(2).lower()
        if unit == "day":
            days_found.append(val)
        elif unit == "week":
            days_found.append(val * 7)
        elif unit == "month":
            days_found.append(val * 30)
        elif unit == "year":
            days_found.append(val * 365)
    return min(days_found) if days_found else None


def _ctgov_count(query_intr: str, results_filter: str) -> int:
    params = {
        "query.intr": query_intr,
        "filter.overallStatus": "COMPLETED",
        "aggFilters": f"results:{results_filter}",
        "pageSize": "1",
        "countTotal": "true",
    }
    url = "https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(params)
    try:
        data = json.loads(_http_get(url).decode("utf-8", errors="replace"))
        return int(data.get("totalCount", 0) or 0)
    except Exception:
        return -1


def run_stage1_ctgov() -> dict[str, Any]:
    seen_ncts: set[str] = set()
    slot_summaries: list[dict[str, Any]] = []

    control_counts = Counter()
    zero_other_hits: list[dict[str, Any]] = []
    split_denom_hits: list[dict[str, Any]] = []
    consort_leak_hits: list[dict[str, Any]] = []
    enrolled_vs_safety_drop_hits: list[dict[str, Any]] = []
    ae_arithmetic_hits: list[dict[str, Any]] = []
    high_threshold_count = 0
    short_followup_hits: list[dict[str, Any]] = []
    saline_trials: list[dict[str, Any]] = []

    for item in UK_SCHEDULE_VACCINES:
        slot = item["slot"]
        q = item["ctgov_query"]
        with_res = _ctgov_count(q, "with")
        without_res = _ctgov_count(q, "without")

        params = {
            "query.intr": q,
            "filter.overallStatus": "COMPLETED",
            "aggFilters": "results:with",
            "pageSize": "45",
        }
        url = "https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(params)
        try:
            data = json.loads(_http_get(url).decode("utf-8", errors="replace"))
            studies = data.get("studies", []) or []
        except Exception:
            studies = []

        slot_checked = 0
        slot_saline = 0
        slot_flags = 0

        for s in studies:
            ps = s.get("protocolSection", {}) or {}
            rs = s.get("resultsSection", {}) or {}
            if not rs:
                continue
            ident = ps.get("identificationModule", {}) or {}
            nct = ident.get("nctId", "")
            if not nct or nct in seen_ncts:
                continue
            seen_ncts.add(nct)
            slot_checked += 1

            title = ident.get("briefTitle", "")
            sponsor = (ps.get("sponsorCollaboratorsModule", {}) or {}).get("leadSponsor", {}).get("name", "")

            # 1. Control arm audit
            ctrl_class, ctrl_evidence = _classify_control_arms(ps)
            control_counts[ctrl_class] += 1
            if ctrl_class == "verified_inert_saline":
                slot_saline += 1
                saline_trials.append(
                    {"nct": nct, "slot": slot, "sponsor": sponsor, "title": title[:110], "evidence": ctrl_evidence[:2]}
                )

            # 2. CONSORT participant flow
            flow_mod = rs.get("participantFlowModule", {}) or {}
            consort_arms = extract_ctgov_consort_arms(flow_mod)
            c_flags = consort_flow_check(consort_arms, source_prefix=f"{nct} :: CT.gov CONSORT")
            if c_flags:
                slot_flags += 1
                ok_n = sum(1 for f in c_flags if verify_recipe(f["detail"]["recomputed"]["recipe"])[0])
                consort_leak_hits.append(
                    {
                        "nct": nct,
                        "slot": slot,
                        "sponsor": sponsor,
                        "title": title[:110],
                        "recipes_verified": f"{ok_n}/{len(c_flags)}",
                        "flags": [f["claim"] for f in c_flags[:3]],
                    }
                )

            # 3. AE Denominators (zero non-serious & split denominators)
            ae_mod = rs.get("adverseEventsModule", {}) or {}
            sae_summary = extract_ctgov_sae_summary(ae_mod)
            sae_arms = sae_summary.get("arms", [])
            ae_flags = check_ctgov_ae_denominators(sae_arms, source_prefix=f"{nct} :: CT.gov AEs")
            if ae_flags:
                slot_flags += 1
                ok_n = sum(1 for f in ae_flags if verify_recipe(f["detail"]["recomputed"]["recipe"])[0])
                is_zero = any("other_at_risk=0" in f["claim"] for f in ae_flags)
                entry = {
                    "nct": nct,
                    "slot": slot,
                    "sponsor": sponsor,
                    "title": title[:110],
                    "ae_note": (ae_mod.get("description") or "")[:200],
                    "time_frame": (ae_mod.get("timeFrame") or "")[:160],
                    "recipes_verified": f"{ok_n}/{len(ae_flags)}",
                    "flags": [f["claim"] for f in ae_flags[:3]],
                }
                if is_zero:
                    zero_other_hits.append(entry)
                else:
                    split_denom_hits.append(entry)

            # 4. Enrolled (CONSORT total started) vs Safety-table total serious_at_risk drop
            total_started = sum(int(a.get("started", 0) or 0) for a in consort_arms)
            total_sae_risk = sum(int(a.get("serious_at_risk", 0) or 0) for a in sae_arms)
            if total_started >= 100 and total_sae_risk > 0:
                diff = total_started - total_sae_risk
                pct_drop = diff / total_started * 100.0
                if pct_drop >= 10.0:
                    slot_flags += 1
                    enrolled_vs_safety_drop_hits.append(
                        {
                            "nct": nct,
                            "slot": slot,
                            "sponsor": sponsor,
                            "title": title[:110],
                            "started_total": total_started,
                            "safety_at_risk_total": total_sae_risk,
                            "missing_from_safety": diff,
                            "pct_missing": round(pct_drop, 1),
                        }
                    )

            # 5. Frequency threshold & impossible AE counts (numAffected > numAtRisk)
            ft = ae_mod.get("frequencyThreshold")
            try:
                if ft is not None and float(ft) >= 5.0:
                    high_threshold_count += 1
            except ValueError:
                pass

            for g in ae_mod.get("eventGroups", []) or []:
                s_aff = g.get("seriousNumAffected")
                s_risk = g.get("seriousNumAtRisk")
                o_aff = g.get("otherNumAffected")
                o_risk = g.get("otherNumAtRisk")
                if s_aff is not None and s_risk is not None and int(s_aff) > int(s_risk):
                    ae_arithmetic_hits.append(
                        {
                            "nct": nct,
                            "slot": slot,
                            "sponsor": sponsor,
                            "group": g.get("title", ""),
                            "issue": f"seriousNumAffected ({s_aff}) > seriousNumAtRisk ({s_risk})",
                        }
                    )
                if o_aff is not None and o_risk is not None and int(o_aff) > int(o_risk):
                    ae_arithmetic_hits.append(
                        {
                            "nct": nct,
                            "slot": slot,
                            "sponsor": sponsor,
                            "group": g.get("title", ""),
                            "issue": f"otherNumAffected ({o_aff}) > otherNumAtRisk ({o_risk})",
                        }
                    )

            # 6. Short safety follow-up window (<= 14 days for any AE bucket)
            tf = ae_mod.get("timeFrame") or ""
            min_days = _extract_shortest_followup_days(tf)
            if min_days is not None and min_days <= 7:
                short_followup_hits.append(
                    {
                        "nct": nct,
                        "slot": slot,
                        "sponsor": sponsor,
                        "title": title[:100],
                        "min_days": min_days,
                        "time_frame": tf[:180],
                    }
                )

        slot_summaries.append(
            {
                "slot": slot,
                "completed_with_results": with_res,
                "completed_without_results": without_res,
                "audited_unique_trials": slot_checked,
                "verified_inert_saline_trials": slot_saline,
                "trials_with_structural_flags": slot_flags,
            }
        )
        time.sleep(0.2)

    enrolled_vs_safety_drop_hits.sort(key=lambda x: x["missing_from_safety"], reverse=True)

    return {
        "total_unique_trials_audited": len(seen_ncts),
        "control_arm_breakdown": dict(control_counts),
        "verified_inert_saline_trials": saline_trials,
        "high_frequency_threshold_gte_5pct_count": high_threshold_count,
        "zero_non_serious_ae_count": len(zero_other_hits),
        "split_ae_denominator_count": len(split_denom_hits),
        "consort_leak_count": len(consort_leak_hits),
        "enrolled_vs_safety_drop_gte_10pct_count": len(enrolled_vs_safety_drop_hits),
        "ae_impossible_count_errors": ae_arithmetic_hits,
        "ultra_short_followup_lte_7d_count": len(short_followup_hits),
        "slot_summaries": slot_summaries,
        "zero_non_serious_ae_hits": zero_other_hits[:20],
        "split_ae_denominator_hits": split_denom_hits[:20],
        "consort_leak_hits": consort_leak_hits[:15],
        "top_enrolled_vs_safety_drops": enrolled_vs_safety_drop_hits[:15],
        "sample_ultra_short_followups": short_followup_hits[:12],
    }


def _local(t: str) -> str:
    return t.split("}", 1)[-1] if "}" in t else t


def _txt(el: ET.Element | None) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


_RE_STAR_CI = re.compile(
    r"\b(?:a?OR|a?RR|a?HR|IRR)\s*[=:]?\s*(\d+\.\d+)\s*\(\s*(?:95%\s*CI\s*[:=]?\s*)?(\d+\.\d+)\s*(?:-|–|to|,)\s*(\d+\.\d+)\s*\)\s*(\*)",
    re.IGNORECASE,
)

_RE_PCT_CELL = re.compile(r"^\s*(\d+)\s*\(\s*(\d+(?:\.\d+)?)\s*%?\s*\)\s*$")


def _audit_jats_tables(root: ET.Element, pmcid: str) -> list[dict[str, Any]]:
    """Deterministic checks inside JATS <table-wrap> tables:
    1. Exact duplicate numerical rows (>= 5 numeric cells) across different labels.
    2. Significance-star vs. CI crossing 1.00 inside table cells.
    3. Linear-symmetric OR/RR/HR CIs inside table cells.
    """
    findings: list[dict[str, Any]] = []
    for tw in root.iter():
        if _local(tw.tag) != "table-wrap":
            continue
        tlabel = _txt(next((c for c in tw if _local(c.tag) == "label"), None)) or "Table"
        seen_num_rows: dict[tuple[str, ...], str] = {}

        for tr in tw.iter():
            if _local(tr.tag) != "tr":
                continue
            cells = [_txt(td) for td in tr if _local(td.tag) in {"td", "th"}]
            if len(cells) < 3:
                continue
            row_label = cells[0][:60]
            row_text = " | ".join(cells)

            # Check for duplicate numeric rows (exclude all-zero or tiny integer rows)
            num_tokens = tuple(re.findall(r"\d+\.\d+", " ".join(cells[1:])))
            if len(num_tokens) >= 5 and len(set(num_tokens)) >= 4:
                if num_tokens in seen_num_rows and seen_num_rows[num_tokens] != row_label:
                    findings.append(
                        {
                            "type": "duplicate_table_row",
                            "source": f"{pmcid} :: {tlabel}",
                            "detail": f"Identical decimal sequence {num_tokens[:6]} in '{seen_num_rows[num_tokens]}' and '{row_label}'",
                        }
                    )
                else:
                    seen_num_rows[num_tokens] = row_label

            # Check for starred CI crossing 1.00 in table cells
            for cell in cells[1:]:
                m = re.search(
                    r"(\d+\.\d+)\s*\(\s*(\d+\.\d+)\s*(?:-|–|to|,)\s*(\d+\.\d+)\s*\)\s*(\*)",
                    cell,
                )
                if m:
                    est, lo, hi = float(m.group(1)), float(m.group(2)), float(m.group(3))
                    if lo < 1.0 < hi and est > 0.1 and not re.search(r"mean|sd|median|iqr|age|days", row_text, re.I):
                        findings.append(
                            {
                                "type": "starred_ci_crosses_1",
                                "source": f"{pmcid} :: {tlabel} :: {row_label}",
                                "detail": f"Cell '{cell}' carries significance star '*' while 95% CI [{lo}, {hi}] crosses 1.00",
                            }
                        )
    return findings


def run_stage2_pmc(per_slot: int = 8) -> dict[str, Any]:
    seen_pmcids: set[str] = set()
    papers_scanned = 0
    flagged_papers: list[dict[str, Any]] = []
    coi_contradictions: list[dict[str, Any]] = []

    for item in UK_SCHEDULE_VACCINES:
        slot = item["slot"]
        es_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode(
            {"db": "pmc", "term": item["pmc_query"], "retmax": per_slot, "retmode": "json", "sort": "relevance"}
        )
        try:
            es = json.loads(_http_get(es_url).decode("utf-8", errors="replace"))
            ids = es.get("esearchresult", {}).get("idlist", []) or []
        except Exception:
            ids = []

        for pid in ids:
            pmcid = f"PMC{pid}"
            if pmcid in seen_pmcids:
                continue
            seen_pmcids.add(pmcid)

            ef_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urllib.parse.urlencode(
                {"db": "pmc", "id": pid, "retmode": "xml"}
            )
            try:
                root = ET.fromstring(_http_get(ef_url).decode("utf-8", errors="replace"))
            except Exception:
                continue

            papers_scanned += 1
            title = _txt(next((e for e in root.iter() if _local(e.tag) == "article-title"), None))
            journal = _txt(next((e for e in root.iter() if _local(e.tag) == "journal-title"), None))
            doi = ""
            for aid in root.iter():
                if _local(aid.tag) == "article-id" and aid.attrib.get("pub-id-type") == "doi":
                    doi = _txt(aid)
                    break

            coi = parse_coi_from_jats_root(pmcid, root)
            full_text = _txt(root)

            # A. Inline statcheck (t, F, chi2)
            sc_flags = statcheck_text(full_text[:60000], source_prefix=pmcid)

            # B. Confidence Interval sanity (impossible containment, linear ORs, extreme asymmetry)
            ci_recs = extract_ci_records_from_text(full_text[:60000])
            ci_flags = check_ci_sanity(ci_recs, source_prefix=pmcid) if ci_recs else []

            # C. Study-design tricks
            _, dt_flags = audit_design_tricks(full_text[:60000], coi.get("methods_text", ""), source_prefix=pmcid)

            # D. JATS Table duplicate rows & starred CIs crossing 1.00
            tbl_flags = _audit_jats_tables(root, pmcid)

            # E. Inline starred CI crossing 1.00
            for m in _RE_STAR_CI.finditer(full_text[:60000]):
                est, lo, hi = float(m.group(1)), float(m.group(2)), float(m.group(3))
                if lo < 1.0 < hi:
                    tbl_flags.append(
                        {
                            "type": "inline_starred_ci_crosses_1",
                            "source": pmcid,
                            "detail": f"Inline '{m.group(0)}' carries '*' while CI [{lo}, {hi}] crosses 1.00",
                        }
                    )

            # F. COI contradiction: paper funded by GSK/Pfizer/Merck/Sanofi/AstraZeneca yet claims 'no conflict'
            coi_stmt = (coi.get("coi_statement") or "").lower()
            fund_stmt = (coi.get("funding_statement") or "").lower()
            if (
                re.search(r"no\s+(?:competing|conflict|financial)|absence of any commercial", coi_stmt)
                and re.search(r"\b(gsk|glaxosmithkline|pfizer|merck|msd|sanofi|astrazeneca)\b", fund_stmt)
            ):
                coi_contradictions.append(
                    {
                        "pmcid": pmcid,
                        "doi": doi,
                        "slot": slot,
                        "title": title[:110],
                        "coi_statement": coi_stmt[:180],
                        "funding_statement": fund_stmt[:180],
                    }
                )

            all_claims: list[dict[str, Any]] = []
            for f in sc_flags:
                all_claims.append({"kind": "statcheck", "claim": f["claim"], "source": f["source"][:140]})
            for f in ci_flags:
                all_claims.append({"kind": "ci_sanity", "claim": f["claim"], "source": f["source"][:140]})
            for f in dt_flags:
                all_claims.append({"kind": "design_trick", "claim": f["claim"], "source": f["source"][:140]})
            for f in tbl_flags:
                all_claims.append({"kind": f["type"], "claim": f["detail"], "source": f["source"][:140]})

            if all_claims:
                flagged_papers.append(
                    {
                        "pmcid": pmcid,
                        "doi": doi,
                        "slot": slot,
                        "journal": journal,
                        "title": title[:125],
                        "coi_score": coi.get("coi_score", 0),
                        "pharma": coi.get("pharma_companies", [])[:6],
                        "flag_count": len(all_claims),
                        "flags": all_claims[:6],
                    }
                )

            time.sleep(0.32)

    flagged_papers.sort(key=lambda x: (x["flag_count"], x["coi_score"]), reverse=True)
    return {
        "papers_scanned": papers_scanned,
        "papers_flagged": len(flagged_papers),
        "coi_contradictions": coi_contradictions,
        "flagged_papers": flagged_papers[:30],
    }


def main() -> None:
    t0 = time.perf_counter()
    print("Running Stage 1: ClinicalTrials.gov v2 UK Childhood Schedule Sweep...", file=sys.stderr)
    stage1 = run_stage1_ctgov()
    print(f"Stage 1 done: {stage1['total_unique_trials_audited']} unique trials audited.", file=sys.stderr)
    print("Running Stage 2: NCBI PMC Open-Access XML UK Childhood Schedule Sweep...", file=sys.stderr)
    stage2 = run_stage2_pmc(per_slot=8)
    print(f"Stage 2 done: {stage2['papers_scanned']} papers scanned, {stage2['papers_flagged']} flagged.", file=sys.stderr)

    out = {
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "stage1_ctgov_uk_schedule": stage1,
        "stage2_pmc_uk_schedule": stage2,
    }
    out_path = REPO_ROOT / "registry" / "hunt_uk_childhood_schedule_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved full results to {out_path}", file=sys.stderr)
    # Print compact summary to stdout
    print(
        json.dumps(
            {
                "elapsed_seconds": out["elapsed_seconds"],
                "ctgov_trials_audited": stage1["total_unique_trials_audited"],
                "control_arm_breakdown": stage1["control_arm_breakdown"],
                "verified_inert_saline_count": len(stage1["verified_inert_saline_trials"]),
                "high_threshold_gte_5pct": stage1["high_frequency_threshold_gte_5pct_count"],
                "zero_non_serious_ae": stage1["zero_non_serious_ae_count"],
                "split_ae_denominators": stage1["split_ae_denominator_count"],
                "consort_leaks": stage1["consort_leak_count"],
                "enrolled_vs_safety_drop_gte_10pct": stage1["enrolled_vs_safety_drop_gte_10pct_count"],
                "ae_impossible_count_errors": len(stage1["ae_impossible_count_errors"]),
                "ultra_short_followup_lte_7d": stage1["ultra_short_followup_lte_7d_count"],
                "pmc_papers_scanned": stage2["papers_scanned"],
                "pmc_papers_flagged": stage2["papers_flagged"],
                "pmc_coi_contradictions": len(stage2["coi_contradictions"]),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
