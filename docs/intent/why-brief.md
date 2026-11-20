# Intent: Why / Pro Play Brief

Confirmed 2026-09-07 via interview (updated: API backend + React SPA frontend).

## Outcome

Open the app and quickly get “why is this champ contested / what should I watch in draft?”

## User

You (personal tool). Friends maybe later. Not public for now.

## Why now

Stats alone aren’t enough — short, honest Why bullets are the point.

## Success

You can explain a priority pick to a friend in one breath using only the bullets (presence, pick/ban, patch notes, first-pick, lane counters, teammate synergy).

## App Architecture & Scope

API + frontend is the app (FastAPI backend service and React SPA frontend). Lane counters and teammate synergy are in scope via `core/matchup_engine.py` and `core/ml_engine.py`.

## Out of scope (for now)

- Public deploy / launch
- Player comfort / team tendency engines
- Big redesigns beyond making Why trustworthy
