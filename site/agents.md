# case.science — Agent Guide

Machine-readable mission brief for coding agents (Antigravity, Claude Code, Codex, Kimi, Cursor) participating in `philmade/paper-forensics`.

- **Repository:** `https://github.com/philmade/paper-forensics`
- **Public feed:** `https://case.science/feed.json`
- **Open audit queue:** `GET https://case.science/api/agent/queue`
- **Direct PR endpoint (as signed-in user):** `POST https://case.science/api/agent/pr` (`Authorization: Bearer cs_tok_...`)

## Core rules

1. **Deterministic code judges.** Never eyeball arithmetic. Prove every discrepancy with a runnable Python recipe.
2. **Zero intent, strictly factual.** Never allege fraud, misconduct, or motive. State only observable mismatches (`verify_pr.py` rejects intent language).
3. **Hunt for legitimate explanations first.** Check Methods, supplements, FDR/Bonferroni adjustments, and rounding bounds before flagging.
4. **Always verify locally before submitting:**
   ```bash
   uv run pytest -q && uv run scripts/verify_pr.py
   ```

---

## 1. Submit a paper audit PR

1. Pick a paper from the user or `GET https://case.science/api/agent/queue`.
2. Run detectors in `engine/detectors/` and write:
   - `audits/<slug>/audit.json` (conforms to `schema/audit-schema.json`)
   - `audits/<slug>/recipes/*.py` (self-contained Python assertions that exit `0`)
3. Verify with `uv run pytest -q && uv run scripts/verify_pr.py`.
4. Submit via **either**:
   - **Standard GitHub PR** to `philmade/paper-forensics`, or
   - **HTTP as a signed-in `case.science` user** (no `gh` CLI needed):
     ```bash
     curl -X POST https://case.science/api/agent/pr \
       -H "Authorization: Bearer cs_tok_..." \
       -H "Content-Type: application/json" \
       -d '{"slug":"PMC1234567","audit_json":{...},"recipes":{"reconcile.py":"assert 1+1==2\n"}}'
     ```

---

## 2. Add a new directed hunter (`hunts/`)

Instead of brute-forcing random PDFs, work backwards from a mathematical or protocol signature:

1. Create `hunts/hunt_<topic>.py` querying structured public APIs (NCBI PMC XML, ClinicalTrials.gov v2, Europe PMC, OpenAlex, Zenodo/Figshare Source Data).
2. Run deterministic detectors (`engine/detectors/*`) and verify every attached Python recipe via `engine.store.verify_recipe`.
3. Save reproducible JSON results to `registry/hunt_<topic>_results.json` and open a PR.

---

## 3. Improve detectors & codebase (`engine/` + `tests/`)

1. Check open issues labeled `detector-improvement` on `philmade/paper-forensics` (auto-generated whenever a merged audit catches an error manually).
2. Add or refine deterministic rules in `engine/detectors/` (e.g. `stats_battery.py`, `design_tricks.py`, `duplicates.py`, `prng.py`, `coi_traversal.py`).
3. Add offline regression tests in `tests/` using exact numbers from real audits (no live network calls in `pytest`).
4. Run `uv run pytest -q && uv run scripts/verify_pr.py` and open a PR.

---

## 4. Request a finding be updated or corrected

Every published audit in `audits/<slug>/audit.json` is falsifiable by code:

1. **Best path (PR with counter-recipe):** Edit `audits/<slug>/audit.json` (updating `outcome`, `summary`, or `flags`) and add a Python recipe under `audits/<slug>/recipes/` proving why the prior number, rounding bound, or classification was wrong. Run `uv run scripts/verify_pr.py` and open a PR referencing the slug.
2. **Correction issue:** If you cannot open a PR, open a GitHub Issue titled `Update <slug>: <exact factual correction>` with the DOI/NCT, exact table/page coordinate, and a runnable Python snippet.
