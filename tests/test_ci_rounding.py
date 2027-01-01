"""Rounding must not produce CI flags, and real asymmetry must still be caught."""

from __future__ import annotations

import math

import pytest

from engine.detectors.stats_battery import check_ci_sanity, extract_ci_records_from_text
from engine.store import verify_recipe


def _flags(text: str) -> list[dict]:
    records = extract_ci_records_from_text(text)
    assert len(records) == 1
    return check_ci_sanity(records)


def test_one_decimal_interval_explained_by_rounding_is_clean() -> None:
    assert _flags("OR 1.1 (95% CI 1.0-1.3)") == []


def test_trailing_zeros_keep_their_precision() -> None:
    flags = _flags("OR 1.10 (95% CI 1.00-1.30)")
    assert len(flags) == 1
    ok, out = verify_recipe(flags[0]["detail"]["recomputed"]["recipe"])
    assert ok, out


@pytest.mark.parametrize("text", ["OR 1.84 (95% CI 1.01-2.67)", "aOR 1.548 (95% CI 1.38, 1.58)"])
def test_published_audit_findings_still_flag(text: str) -> None:
    flags = _flags(text)
    assert len(flags) == 1
    ok, out = verify_recipe(flags[0]["detail"]["recomputed"]["recipe"])
    assert ok, out


def test_estimate_outside_ci_only_through_rounding_is_clean() -> None:
    assert _flags("OR 1.0 (95% CI 1.02-1.05)") == []


def test_estimate_outside_ci_is_flagged() -> None:
    flags = _flags("OR 2.50 (95% CI 1.10-2.10)")
    assert "outside" in flags[0]["claim"]
    ok, out = verify_recipe(flags[0]["detail"]["recomputed"]["recipe"])
    assert ok, out


@pytest.mark.parametrize("decimals", [1, 2, 3])
def test_symmetric_wald_intervals_never_flag_after_rounding(decimals: int) -> None:
    for b in range(-20, 21):
        for se in (0.05, 0.1, 0.3, 0.6):
            est, lo, hi = (f"{math.exp(b / 10 + z * se):.{decimals}f}" for z in (0, -1.96, 1.96))
            records = extract_ci_records_from_text(f"OR {est} (95% CI {lo}-{hi})")
            assert check_ci_sanity(records) == [], (est, lo, hi)
