# Spec: Trustworthy Why (brief)

Source intent: `docs/intent/why-brief.md` (confirmed 2026-09-07).

## Objective

Make the Pro Play Brief “Why {champ}?” panel good enough that the user can explain a contested champ to a friend in one breath from the bullets alone.

**User:** personal Streamlit tool (friends later; not public).

**In scope**

- Why bullets for a champ selected from the brief, for the current brief league + latest patch in that filter
- Signals: presence, pick/ban split, first-pick rate (from drafts), patch-note lines (wiki ingest already present)
- Optional: presence change vs previous patch when data exists
- Keep UI as click-a-champ → bullets (no new tabs)

**Out of scope**

- Matchups, synergy, player comfort, team tendencies
- Public deploy / auth
- DDragon stat diffs (option 2 — later)
- Reworking Pro Stats / Draft tabs beyond shared data loads

## Tech Stack

- Python 3.x, Streamlit, pandas, SQLAlchemy/Postgres (existing)
- Wiki patch notes via `ingestion/patch_notes.py` + `patch_champion_changes` / `patch_changes.csv`
- Drafts via `pro_drafts.csv`
- Tests: `unittest` under `tests/`

## Commands

```
Dev:     python -m streamlit run dashboard.py
Test:    python -m unittest discover -s tests -q
Ingest notes:
  python -m ingestion.patch_notes --from-pro-csv pro_champion_stats.csv
  python -m ingestion.load_patch_changes
```

## Project Structure

```
docs/intent/why-brief.md   → confirmed intent
docs/SPEC-why-trustworthy.md → this spec
explanation.py             → Why bullets (deepen here)
draft.py                   → first_pick_rates (reuse)
brief.py                   → cards only; not Why
dashboard.py               → load data + render Why
ingestion/patch_notes.py   → wiki fetch
tests/test_explain.py      → Why acceptance tests
tests/test_draft.py        → first-pick helpers
```

## Code Style

Match existing modules: small pure functions, no Streamlit inside `explanation.py` / `draft.py`.

```python
def explain_priority(champ, patch, league, stats_df, drafts_df, changes_df) -> list[str]:
    """Return short bullets with numbers. Empty if no stats for champ/patch."""
    ...
```

- Prefer ASCII in bullets (`/` over special dashes) for Windows consoles
- Cap patch-note bullets (e.g. 3); prefer buff/nerf/bugfix over header noise
- `canonical_patch` on all patch keys before compare

## Testing Strategy

- Framework: `unittest`, files in `tests/`
- Levels: unit only for `explain_priority` / first-pick; no Streamlit e2e required for this slice
- Coverage expectation: every new bullet type has a failing-then-passing test with tiny DataFrames
- Manual check: Streamlit — click a brief champ that has notes + first-pick signal

## Boundaries

- **Always:** run `python -m unittest discover -s tests -q` before calling the slice done; keep Why logic out of `dashboard.py`
- **Ask first:** new dependencies; Postgres schema changes beyond existing `patch_champion_changes`; changing brief card layout substantially
- **Never:** invent narrative without a number; claim matchups/comfort; commit `.env` / secrets

## Success Criteria

Testable:

1. Clicking a brief champ shows ≥1 presence bullet when stats exist for that patch/league filter
2. When pick_rate/ban_rate exist, a pick/ban bullet appears
3. When drafts show the champ as first pick (`firstPick` team `pick1`), a first-pick rate bullet appears (or “not first-picked enough” is omitted — only show if rate ≥ a small threshold, e.g. 5% of first picks or ≥1 game — see Open Questions)
4. When `changes_df` has buff/nerf/bugfix lines for that champ+patch, at least one note bullet appears
5. Unknown champ / no stats → empty list / “Not enough signal” in UI
6. `python -m unittest discover -s tests -q` passes
7. User can read the bullets and explain the champ in one breath without opening other tabs

## Open Questions

1. **First-pick threshold:** show only if first-pick share ≥ 5% among first picks that patch (league-filtered), or show raw count whenever ≥ 1?
2. **Rising delta:** include “presence +Xpp vs previous patch” in this slice, or defer?
3. **All Major:** first-pick and notes computed across major leagues combined (same filter as brief), correct?

---

## ASSUMPTIONS (correct before Plan)

1. This slice only deepens Why for the brief click path — not a dashboard redesign.
2. First-pick data comes from existing `pro_drafts.csv` via `first_pick_rates` (or a thin helper).
3. Patch notes path already exists; we ensure load + bullets, not a new source.
4. DDragon diffs are **not** in this spec.
5. Default first-pick rule if you don’t answer Q1: show bullet when rate ≥ 5% of first picks in the filtered drafts, else omit.
6. Rising delta defaults to **include** if prev patch exists (cheap; fits “one breath”).

→ Approve this spec (and answer Open Questions or accept defaults) before Plan/Tasks.
