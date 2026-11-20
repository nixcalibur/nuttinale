"""FastAPI application entrypoint for LoL Pro Intelligence."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.state import app_state
from api.schemas import (
    FilterOptionsResponse,
    RoleMetaResponse,
    ChampionDetailResponse,
    DraftEvaluateRequest,
    DraftEvaluateResponse,
    ChampionScoutResponse,
    LeaderboardResponse,
    DraftPresetItem,
    DraftPresetsResponse,
    TeamListResponse,
    TeamScoutResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eagerly initialize in-memory repositories and ML artifact at boot."""
    app_state.initialize()
    yield


app = FastAPI(
    title="LoL Pro Intelligence API",
    description="High-performance telemetry, ML draft win probability, and analytical queries for professional League of Legends.",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for local Vite development server
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health")
async def health():
    return {
        "status": "ok",
        "seasons_loaded": len(app_state.seasons),
        "pro_stats_rows": len(app_state.pro_all),
        "drafts_rows": len(app_state.drafts),
        "changes_rows": len(app_state.changes),
        "champions_count": len(app_state.all_champions),
    }


@app.get("/api/v1/filters", response_model=FilterOptionsResponse)
def get_filters():
    return app_state.get_filter_options()


@app.get("/api/v1/meta", response_model=RoleMetaResponse)
def get_meta(
    season: int = Query(16, description="Season number (e.g. 15 or 16)"),
    league: str = Query("All Major", description="League filter"),
    patch: str = Query("All Patches", description="Patch filter"),
):
    return app_state.get_role_meta(season=season, league=league, patch=patch)


@app.get("/api/v1/meta/{champion}", response_model=ChampionDetailResponse)
def get_meta_champion_detail(
    champion: str,
    season: int = Query(16, description="Season number"),
    league: str = Query("All Major", description="League filter"),
    patch: str = Query("All Patches", description="Patch filter"),
    role: str | None = Query(None, description="Primary role override"),
):
    return app_state.get_champion_detail(
        champion=champion,
        season=season,
        league=league,
        patch=patch,
        role=role,
    )


@app.post("/api/v1/draft/evaluate", response_model=DraftEvaluateResponse)
def evaluate_draft(req: DraftEvaluateRequest):
    return app_state.evaluate_draft(req)


@app.get("/api/v1/draft/presets", response_model=DraftPresetsResponse)
def get_draft_presets(
    season: int = Query(16, description="Season number (e.g. 15 or 16)"),
    category: str = Query("ALL", description="Tournament category filter"),
    q: str = Query("", description="Search query for team, patch, or match"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Batch size"),
):
    return app_state.get_draft_presets(
        season=season, category=category, q=q, offset=offset, limit=limit
    )


@app.get("/api/v1/draft/presets/{game_id}", response_model=DraftPresetItem)
def get_draft_preset_detail(game_id: str):
    preset = app_state.get_draft_preset_detail(game_id)
    if preset is None:
        raise HTTPException(status_code=404, detail=f"Draft preset '{game_id}' not found")
    return preset


@app.get("/api/v1/scout/teams/list", response_model=TeamListResponse)
def get_scout_teams(
    season: int = Query(16, description="Season number"),
    league: str = Query("ALL", description="League filter (ALL, LCK, LPL, LEC, LCS, WLDs, MSI, FST, EWC)"),
):
    return app_state.get_scout_teams(season=season, league=league)


@app.get("/api/v1/scout/team/{team_name}", response_model=TeamScoutResponse)
def get_scout_team_detail(
    team_name: str,
    season: int = Query(16, description="Season number"),
    league: str = Query("ALL", description="League filter (ALL, LCK, LPL, LEC, LCS, WLDs, MSI, FST, EWC)"),
):
    return app_state.get_team_scout(team=team_name, season=season, league=league)


@app.get("/api/v1/scout/{champion}", response_model=ChampionScoutResponse)
def get_scout_champion(
    champion: str,
    season: int = Query(16, description="Season number"),
):
    return app_state.get_scout_detail(champion=champion, season=season)


@app.get("/api/v1/leaderboard", response_model=LeaderboardResponse)
def get_leaderboard(
    season: int = Query(16, description="Season number"),
    patch: str = Query("All Patches", description="Patch filter"),
    role: str = Query("ALL", description="Role filter"),
    search: str = Query("", description="Champion search text"),
    limit: int = Query(60, ge=1, le=200, description="Max rows to return"),
):
    return app_state.get_leaderboard(
        season=season,
        patch=patch,
        role=role,
        search=search,
        limit=limit,
    )


# Optional: Mount compiled frontend static build if present
_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="static")

