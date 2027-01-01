"""Self-improvement analyzer for newly merged audits.

Inspects newly added `audits/*/audit.json` files on `main` and identifies manual
catches (`table-mismatch`, `overstatement`, `stat-error`, `design-trick`, etc.)
that do not yet have an automated detector rule, outputting a clean Markdown
proposal body for a `detector-improvement` GitHub Issue.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]

AUTOMATED_DETECTORS = {
    "statcheck",
    "ci_sanity",
    "prng",
    "duplicate_series",
    "consort_flow",
    "ctgov_ae_denominators",
    "design_tricks",
    "coi_traversal",
}


def _changed_audits() -> list[Path]:
    try:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", "HEAD~1", "HEAD"], cwd=REPO_ROOT, text=True
        ).splitlines()
        return [REPO_ROOT / f for f in out if f.startswith("audits/") and f.endswith("/audit.json") and (REPO_ROOT / f).exists()]
    except Exception:
        return []


def analyze(audit_paths: list[Path]) -> list[dict[str, Any]]:
    proposals: list[dict[str, Any]] = []
    for af in audit_paths:
        slug = af.parent.name
        payload = json.loads(af.read_text(encoding="utf-8"))
        manual_flags = []
        for f in payload.get("flags", []) or []:
            det = str(f.get("detector", "")).lower().strip()
            if not det or det not in AUTOMATED_DETECTORS:
                manual_flags.append(f)
        if not manual_flags:
            continue
        proposals.append(
            {
                "slug": slug,
                "target": payload.get("target", slug),
                "title": payload.get("title", slug),
                "outcome": payload.get("outcome", ""),
                "manual_flags": manual_flags[:5],
            }
        )
    return proposals


def format_issue_markdown(proposals: list[dict[str, Any]]) -> str:
    lines = [
        "## Automated Detector Upgrade Proposal",
        "",
        "The following newly merged audit(s) surfaced verified discrepancies that were caught **manually** rather than by an existing deterministic detector in `engine/detectors/`.",
        "",
    ]
    for p in proposals:
        lines.append(f"### `{p['slug']}` — {p['title']} (`{p['outcome']}`)")
        for f in p["manual_flags"]:
            lines.append(f"- **`{f.get('kind', 'finding')}`** ({f.get('severity', 'moderate')}): {f.get('claim', '')}")
        lines.append(f"- Source audit: [`audits/{p['slug']}/audit.json`](audits/{p['slug']}/audit.json)")
        lines.append("")
    lines.extend(
        [
            "### Suggested Next Step (for human or AI contributor)",
            "1. Turn one or more of the manual checks above into a reusable deterministic rule in `engine/detectors/` or `hunts/`.",
            "2. Add an offline regression test in `tests/` using the exact counts from the audit above.",
            "3. Verify with `uv run pytest -q && uv run scripts/verify_pr.py` and open a PR closing this issue.",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    paths = [Path(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else _changed_audits()
    props = analyze(paths)
    if not props:
        print("NO_NEW_DETECTOR_PROPOSALS")
        sys.exit(0)
    print(format_issue_markdown(props))
