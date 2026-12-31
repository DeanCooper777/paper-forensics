"""Offline tests for the registry-vs-paper hunt, using counts posted on ClinicalTrials.gov."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from hunts.hunt_registry_vs_paper_diff import (
    _extract_ctgov_safety_totals,
    _extract_paper_safety_snippets,
    _is_primary_report,
    _is_review,
)


def _results(rows: list[tuple[int, int, int, int, int]]) -> dict:
    keys = ("deathsNumAffected", "seriousNumAffected", "seriousNumAtRisk", "otherNumAffected", "otherNumAtRisk")
    return {"adverseEventsModule": {"eventGroups": [dict(zip(keys, r)) for r in rows]}}


# NCT01702428: three lots, the pooled lots, and the comparator
MMR = _results(
    [
        (0, 21, 1239, 1089, 1239),
        (0, 28, 1232, 1053, 1232),
        (0, 28, 1243, 1090, 1243),
        (0, 77, 3714, 3232, 3714),
        (0, 25, 1289, 1138, 1289),
    ]
)
# NCT03547167: two arms, each posted again for the period after the second vaccine
V114 = _results(
    [(4, 49, 1134, 934, 1134), (2, 12, 378, 298, 378), (0, 3, 1036, 771, 1036), (0, 3, 345, 258, 345)]
)
# NCT03537508: two separate arms
MENACYW = _results([(1, 99, 1727, 1471, 1727), (0, 38, 867, 746, 867)])


def test_pooled_group_is_not_counted_twice() -> None:
    t = _extract_ctgov_safety_totals(MMR, 5016)
    assert (t["total_sae_affected"], t["total_sae_at_risk"]) == (102, 5003)
    assert t["totals_reliable"] and t["pooled_groups_removed"] == 1


def test_overlapping_periods_are_reported_as_unreliable() -> None:
    assert not _extract_ctgov_safety_totals(V114, 1515)["totals_reliable"]


def test_missing_enrollment_is_unreliable() -> None:
    assert not _extract_ctgov_safety_totals(MENACYW, None)["totals_reliable"]


def test_separate_arms_are_summed() -> None:
    t = _extract_ctgov_safety_totals(MENACYW, 2627)
    assert (t["total_deaths"], t["total_sae_affected"], t["total_sae_at_risk"]) == (1, 137, 2594)
    assert t["totals_reliable"] and t["pooled_groups_removed"] == 0


def test_real_arm_that_equals_the_sum_of_others_is_kept() -> None:
    t = _extract_ctgov_safety_totals(_results([(0, 0, 100, 0, 100), (0, 0, 100, 0, 100), (0, 0, 200, 0, 200)]), 400)
    assert t["total_sae_at_risk"] == 400


# Sentences from PMC12688245
RELATED = "During the study, two participants experienced SAEs assessed as related to study vaccine by the investigator."
AESI = (
    "Thirteen participants experienced at least one AESI during the study; except for the aforementioned SAE, "
    "none were considered related to study vaccines by either the investigator or study sponsor."
)


def test_reported_related_saes_are_not_read_as_none() -> None:
    assert not _extract_paper_safety_snippets(f"{RELATED} {AESI}")["claims_no_related_sae"]
    assert not _extract_paper_safety_snippets(AESI)["claims_no_related_sae"]


def test_related_sae_elsewhere_overrides_a_denial() -> None:
    text = f"No SAEs were considered vaccine-related in the control group. {RELATED}"
    assert not _extract_paper_safety_snippets(text)["claims_no_related_sae"]


def test_plain_denial_is_detected() -> None:
    for text in (
        "None of the SAEs were considered related to vaccination.",
        "There were 12 SAEs; none were considered to be vaccine-related.",
        "No vaccine-related serious adverse events were reported.",
    ):
        assert _extract_paper_safety_snippets(text)["claims_no_related_sae"], text


def test_primary_report_needs_trial_id_and_arm_sizes() -> None:
    arms = _extract_ctgov_safety_totals(MENACYW, 2627)["arms"]
    assert _is_primary_report("NCT03537508: 1,727 and 867 participants.", "NCT03537508", arms)
    assert not _is_primary_report("Methods paper citing NCT03537508.", "NCT03537508", arms)
    assert not _is_primary_report("Another trial of 1727 and 867.", "NCT03537508", arms)
    assert not _is_primary_report("NCT03537508: 11727 and 867.5 units.", "NCT03537508", arms)


def test_reviews_are_not_trial_reports() -> None:
    def article(kind: str) -> ET.Element:
        return ET.fromstring(f'<pmc-articleset><article article-type="{kind}"/></pmc-articleset>')

    assert _is_review(article("systematic-review")) and _is_review(article("review-article"))
    assert not _is_review(article("research-article"))
