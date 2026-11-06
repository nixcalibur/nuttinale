# League of Legends Pro Play Intelligence (`v2.0`)

> **Turn professional League of Legends data into insights you can actually understand.**

## Overview

League of Legends Pro Play generates an enormous amount of information across matches, drafts, teams, champions, patches, roles, and regions.

Most existing tools fall into one of two categories:

* **Solo queue analytics** that do not reflect the strategic realities of professional play.
* **Raw statistical dashboards** that show *what* happened without explaining *why* it matters.

This project bridges that gap.

It is a **Pro Play intelligence platform and Live Draft Assistant for League of Legends** designed to help viewers, analysts, coaches, and players understand the competitive meta and draft dynamics without spending hours studying VODs, spreadsheets, and raw statistics.

Rather than simply presenting numbers, the platform transforms professional match data into:

**Data -> Pattern -> Explanation -> Decision**

---

## Key Capabilities & Latest Features (`v2.0`)

### 1. Live Tournament Draft Arena (20-Turn Competitive Snake Engine)
* **Authentic Pro Pick/Ban Sequence:** Simulates the complete 20-action tournament snake draft (`Ban Phase 1` -> `Pick Phase 1` -> `Ban Phase 2` -> `Pick Phase 2`) with selectable Blue or Red first pick.
* **Synchronous Rapid-Click Guard:** Built-in lock-in debounce and state reference guards prevent double-locking or duplicate champion bans.
* **Dynamic Next-Turn Recommendations:**
  * **Pool-Integrated Highlighting:** Recommended picks are highlighted directly inside the champion pool with tiered badges (`1ST PICK`, `R1 PICK`, `REC #1..#5`).
  * **Context-Aware Next-Turn Scoring:** Dynamically re-evaluates on each turn based on locked enemy picks (lane counters), locked ally picks (duo synergies), team composition frontline/engage needs, and damage type balance (AD vs. AP vs. True damage).
* **Step Undo & Flexible Draft Correction:**
  * **Snapshot History Stack:** Full 30-action snapshot history stack with an `UNDO` action button in the toolbar.
  * **Anytime Slot Removal:** Any picked or banned champion can be cleared individually at any stage (`×` button) to correct drafting errors without resetting the entire draft.
* **Automatic Role Alignment & Swapping:**
  * **Auto-Rearrange on Completion:** Once a team completes its 5 picks (and when all 10 picks are locked), champions automatically reorder into their optimal competitive roles (`TOP`, `JG`, `MID`, `ADC`, `SUP`) using bipartite matching (`DraftEngine.assign_team_roles`).
  * **Interactive Drag-and-Drop / Click-to-Swap:** Users can freely rearrange champions across roles to test flex assignments or off-role comps, instantly triggering ML probability recalculations.
  * **Auto Roles Reset:** An `AUTO ROLES` button is readily accessible whenever 5 picks are present to restore natural role positions with one click.
* **Pro Match Draft Preset Importer:**
  * **1-Click Tournament Replay:** Instantly load real pro drafts from Season 15 and Season 16 (19,800+ matches).
  * **Category Filter Pills:** Quickly filter matches by tournament tier (`WORLDS`, `MSI`, `FIRST STAND`, `EWC`, `LCK`, `LPL`, `LEC`, `LCS`, `REGIONAL`).
  * **Series Game Set Differentiation:** Explicitly identifies series games (`Game 1..5` and multi-set markers).
  * **Team Name Context:** Replaces generic Blue/Red labels with official team names (e.g. `T1` vs `GEN`, `BLG` vs `WBG`) and auto-arranges draft picks into standard role order.

### 2. Machine Learning Win Probability & 3-Tier Role Fitness Model
* **Calibrated Gradient Boosted Model (`core/ml_engine.py`):** Trained on 18,000+ pro matches with feature attribution across champion mastery presence, lane priority, scaling curves, and damage diversity.
* **Live Mid-Draft Favor Bar:** Updates win probability dynamically on every turn (turns 1-9) based on draft priority, counter advantages, and synergy pairs.
* **3-Tier Per-Slot Role Fitness Model:**
  * **Tier 1 — Optimal Meta Role:** Verified competitive role (`0%` penalty, full trait credit).
  * **Tier 2 — Viable Secondary Flex:** Acceptable off-meta flex with realistic laning penalties (`-3%` win rate, `-140` GD@15).
  * **Tier 3 — Severe Role Malfunction ("Troll Draft" Detection):** Detects unviable role assignments (e.g., non-junglers in `JG`, low-damage supports in `ADC`, pure wardens/enchanters in solo lanes, or 5-support comps). Directly collapses win probability down to `15%–25%` (or elevates opponent to `75%–85%`) in real time.
* **Mutually Exclusive Comparative Draft Verdict:** Head-to-head draft evaluation with zero duplicate bullet points. Strategic identities (*5v5 Teamfight*, *Poke & Siege*, *1-3-1 Side Push*, *Pick & Catch*) are awarded strictly to the team with the superior tactical score.

### 3. Interactive Visual Counter Web & Tactical Canvas (`MatchupBoard.tsx`)
Mounted directly beneath the Draft Arena for completed 5v5 compositions:
* **Interactive Counter & Synergy Web:**
  * SVG Bézier arcs connecting Blue and Red champions.
  * **Red Arcs:** Head-to-head empirical lane counters and matchup advantages.
  * **Gold Arcs:** Intra-team duo synergies with winrate lift.
  * **Hover Isolation:** Hovering any champion node isolates and highlights their direct matchup network while dimming unrelated edges.
* **Lane & Jungle Priority Breakdown:**
  * Direct 1v1 matchup analysis across all 5 role pairings (`TOP`, `JG`, `MID`, `ADC`, `SUP`).
  * Early waveclear priority, 1v1 trade potency (0-15m), mid/late scaling transition, and jungle benchmark clear tempo (e.g., `3:08` vs `3:20`).
* **10-Dimension Tactical Tug-of-War Matrix:**
  * Comparative bars across 10 strategic axes: Early Game Tempo, Late-Game Scaling, Early Lane Priority, Jungle Clear Speed, Jungle Early Priority, 5v5 Teamfight Power, Poke & Siege, 1-3-1 Side Laning, Pick & Catch Potential, and Damage Profile Balance (AD / AP / Tank distribution).

### 4. 3-2 Role META Directory, Scouting Console & Leaderboard
* **3-2 Bento Grid Layout (`MetaSection.tsx`):**
  * Displays top competitive champions across all 5 roles: `TOP`, `JG`, `MID` on the top row; `ADC`, `SUP` on the bottom row.
  * Shows presence, Bayesian-adjusted win rate, KDA, and empirical priority score.
* **Empirical Match Records:** Replaced raw gold differences with actual winrate calculation records on lane counter cards (e.g., `58% WR - 14W / 10L`).
* **Champion Scouting Console (`ScoutingConsole.tsx`):** Deep-dive radar profiles, 10-axis capability breakdown, empirical top counters, and teammate synergies.
* **Competitive Meta Leaderboard (`LeaderboardView.tsx`):** Filterable roster overview sorted by presence, win rate, pick count, and ban frequency across patches and leagues.
* **Patch Usability Gate (`core/usability.py`):** Filters out garbled wiki scrapes and non-gameplay noise via deterministic heuristic rules backed by optional LLM refinement.

---

## System Architecture

The project is structured under a decoupled Clean Architecture separating the asynchronous FastAPI service layer, the Vite + React 19 SPA frontend, domain analytical engines, data repositories, and ingestion pipelines:

```text
lol/
├── api/                         # FastAPI asynchronous REST backend
│   ├── main.py                  # API router, CORS middleware, lifespan startup & static SPA serving
│   ├── schemas.py               # Pydantic v2 schemas for all requests and responses
│   └── state.py                 # AppState singleton caching match data, roles, and ML artifacts
├── frontend/                    # Modern Vite + React 19 + TypeScript Single Page Application
│   ├── src/
│   │   ├── components/          # TopNav, MetaSection, DraftArena, MatchupBoard, ScoutingConsole, LeaderboardView
│   │   ├── api/                 # Typed API client with Axios
│   │   ├── styles/              # Dark atmospheric design system (zero emojis, clean typography)
│   │   └── types/               # TypeScript interfaces mirroring backend schemas
│   ├── package.json
│   └── vite.config.ts           # Development proxy (/api -> :8000)
├── core/                        # Domain & analytical engines (zero UI dependencies)
│   ├── draft_engine.py          # 20-turn snake engine, role solver, slot fitness & verdict analyzer
│   ├── matchup_engine.py        # Counter/synergy graph, lane prio & 10-axis tactical matrix
│   ├── ml_engine.py             # Calibrated Gradient Boosted win probability model
│   ├── explainer.py             # Data-driven "Why?" generator for meta & draft priority
│   ├── stats.py                 # Multi-league aggregation, Bayesian winrates & role meta builder
│   ├── patches.py               # Canonical patch normalization (Oracle's Elixir <-> League Wiki)
│   └── usability.py             # Heuristic + LLM usability gate for scraped patch notes
├── data/                        # Data access layer
│   ├── repository.py            # In-memory cached CSV/PostgreSQL repository
│   ├── ddragon.py               # Riot Data Dragon CDN client for champion portraits
│   └── ml_draft_artifact.pkl    # Pre-trained ML draft model artifact
├── ingestion/                   # Ingestion pipelines
│   ├── oracle_elixir.py         # Match & 20-turn draft sequence reconstruction
│   ├── load_pro_stats.py        # Pro champion stats & draft exporter
│   ├── patch_notes.py           # League Wiki scraper & buff/nerf classifier
│   ├── load_patch_changes.py    # Patch change ingestion pipeline
│   └── train_ml_model.py        # ML training script for draft win probability model
├── archive/                     # Preserved legacy Streamlit monolith
│   ├── dashboard.py             # Legacy entry point
│   ├── views/                   # Legacy view controllers
│   ├── templates/               # Legacy HTML templates
│   ├── styles/                  # Legacy CSS styles
│   └── tests/                   # Legacy test suite
├── tests/                       # Active unit & API test suite (FastAPI + Domain tests)
│   ├── test_api.py              # API endpoint integration tests
│   ├── test_draft.py            # Draft engine, recommendation & win probability tests
│   ├── test_ml_engine.py        # Machine learning inference tests
│   ├── test_stats.py            # Aggregations, Bayesian winrates, role meta tests
│   └── test_usability.py        # Patch note usability gate tests
└── run_app.ps1                  # Single-command launcher (Unified Server or Dual Dev)
```

---

## Quickstart & Verification

### 1. Environment Setup
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
```

### 2. Run the Application
```powershell
# Unified production server at http://localhost:8000 (FastAPI serves compiled SPA + REST API)
.\run_app.ps1

# Or run in Dual Development Mode (Vite HMR on :5173 + FastAPI on :8000)
.\run_app.ps1 -Dev
```

### 3. Run Unit Tests & Verification Gate
```powershell
# Run active test suite (102 tests: FastAPI endpoints + ML engine + draft engine)
.\.venv\Scripts\python -m unittest discover -s tests -v

# Run legacy Streamlit monolith test suite (preserved in archive/)
.\.venv\Scripts\python -m unittest discover -s archive/tests -v
```

---

# Product Vision & Philosophy

## Problem

Following the professional League of Legends meta is difficult.

A viewer might know that a champion has a high presence rate, or that a team has recently been winning, but those numbers do not explain:

* Why is this champion being prioritized?
* What makes this composition successful?
* Why did a draft succeed or fail?
* What changed after the latest patch?
* Why is a champion suddenly being picked more often?
* What should a team pick given the current draft state?

The goal is to provide the **context behind the statistics**, rather than forcing users to discover it themselves.

---

## Core Principles

### 1. Explain, Do Not Just Display
The platform avoids treating statistics as the final answer. Instead of stopping at `K'Sante — 68% Presence`, the platform answers **Why is K'Sante being picked?** by synthesizing blind-pick resilience, matchup coverage, teamfight frontline value, patch history, and regional presence deltas.

### 2. Meta != Stats (Separating Priority from Performance)
A champion with a 65% win rate over 3 games is not the same as a champion with 85% presence across 100 games. The platform separates:
* **Performance:** Bayesian-adjusted win rate (`adj_winrate`), `GD@15`, `DPM`, `KDA`.
* **Priority:** Pick rate, Ban rate, Presence, First-pick (`B1`) share, Blind-pick rate.
* **Context:** Role flexibility, patch version, league/region, draft turn position, and lane matchup counters.
* **Trend:** Patch-over-patch presence shifts and direct kit buffs/nerfs.

### 3. Universal Design Consistency
Strict adherence to zero emojis across all UI chrome, formal typography, and SVG assets, ensuring an authentic, high-density esports intelligence interface.
