# LoL Pro Intelligence — Legacy Streamlit Monolith Archive

## Overview
This directory preserves the original Streamlit monolithic dashboard for reference, historical benchmarking, and regression verification.

The primary production application has been refactored into a high-performance **Decoupled Architecture**:
* **Backend**: Asynchronous **FastAPI** service in `api/` (pre-warmed in-memory dataset, sub-15ms ML predictions).
* **Frontend**: **Vite + React 19 + TypeScript Single Page Application (SPA)** in `frontend/` (0ms client interactions, zero emojis, OKLCH atmospheric theme).

---

## Directory Contents
* [`dashboard.py`](dashboard.py): Original Streamlit entrypoint and page router.
* [`views/`](views/): Streamlit view controllers:
  * `meta_view.py`: Role Meta 3-2 bento cards and Why-Meta drawer.
  * `draft_view.py`: 20-step pick & ban snake engine.
  * `tabs_view.py`: Scouting Console and Leaderboard tabs.
  * `components.py`: HTML generators and Custom Components v2 bindings.
* [`templates/`](templates/): Legacy HTML templates (`top_nav.html`, `footer.html`).
* [`styles/`](styles/): Legacy CSS styles (`tokens.css`, `base.css`, `main.css`).
* [`.streamlit/`](.streamlit/): Streamlit server configuration (`config.toml`).
* [`tests/`](tests/): Legacy Streamlit component and `AppTest` test suites (`test_ui_components.py`).

---

## Running the Archived Monolith
To run the archived Streamlit app directly:
```powershell
.\.venv\Scripts\streamlit.exe run archive/dashboard.py
```

To run the archived UI test suite:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s archive/tests -v
```

