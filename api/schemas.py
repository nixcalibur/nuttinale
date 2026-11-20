"""Pydantic v2 schemas for LoL Pro Intelligence REST API."""
from pydantic import BaseModel, Field


# ── Global Metadata & Filters ────────────────────────────────────────────────
class SeasonOption(BaseModel):
    id: int
    label: str


class ChampionRosterItem(BaseModel):
    name: str
    icon_url: str
    roles: list[str]


class FilterOptionsResponse(BaseModel):
    seasons: list[SeasonOption]
    leagues: list[str]
    patches: dict[str, list[str]]  # "16": ["All Patches", "16.22", ...], "15": [...]
    champions: list[ChampionRosterItem]


# ── Role Meta ────────────────────────────────────────────────────────────────
class RoleMetaItem(BaseModel):
    rank: int
    champion: str
    icon_url: str
    presence: float
    winrate: float
    games: int
    score: float
    wins: int = 0
    losses: int = 0


class RoleMetaColumn(BaseModel):
    role_key: str
    label: str
    champions: list[RoleMetaItem]


class RoleMetaResponse(BaseModel):
    season: int
    league: str
    patch: str
    roles: list[RoleMetaColumn]


class PatchNoteItem(BaseModel):
    patch: str
    category: str
    detail: str


class LaneCounterItem(BaseModel):
    opponent: str
    opponent_icon: str
    role: str
    opponent_winrate: float
    opponent_gd15: float
    games: int
    wins: int = 0
    losses: int = 0


class TeammateSynergyItem(BaseModel):
    teammate: str
    teammate_icon: str
    winrate: float
    wr_lift: float
    games: int


class RecentGameItem(BaseModel):
    date: str
    league: str
    patch: str
    playername: str
    teamname: str
    opponent_team: str
    result: int
    kills: int
    deaths: int
    assists: int


class PatchTrendItem(BaseModel):
    patch: str
    winrate: float
    presence: float
    games_played: int


class ChampionDetailResponse(BaseModel):
    champion: str
    icon_url: str
    primary_role: str
    season: int
    league: str
    patch: str
    kpi: dict[str, float | int]
    tactical_drivers: list[str]
    synergy_profile: list[str]
    patch_notes: list[PatchNoteItem]
    counters: list[LaneCounterItem]
    recent_games: list[RecentGameItem] = Field(default_factory=list)
    top_synergies: list[TeammateSynergyItem] = Field(default_factory=list)
    patch_trend: list[PatchTrendItem] = Field(default_factory=list)


# ── Live Draft Assistant ─────────────────────────────────────────────────────
class DraftEvaluateRequest(BaseModel):
    season: int = 16
    league: str = "All Major"
    patch: str = "All Patches"
    first_side: str = "Blue"
    blue: dict[str, str | None] = Field(default_factory=dict)
    red: dict[str, str | None] = Field(default_factory=dict)
    blue_role_order: list[str] | None = None
    red_role_order: list[str] | None = None
    fearless_locked: list[str] = Field(default_factory=list)


class DraftRecommendationItem(BaseModel):
    champion: str
    icon_url: str
    presence: float
    reason: str
    rank: int = 1
    tier: str = "minor"
    badge: str = "REC #1"
    why: list[str] = Field(default_factory=list)


class AssignedRoleItem(BaseModel):
    slot: str
    champion: str
    role: str
    icon_url: str


class DraftEvaluateResponse(BaseModel):
    current_turn: dict
    win_probability: dict
    recommendations: list[DraftRecommendationItem]
    blue_roles: list[AssignedRoleItem]
    red_roles: list[AssignedRoleItem]
    is_complete: bool
    verdict: dict | None = None
    relationships: dict | None = None


class DraftPresetSummary(BaseModel):
    game_id: str
    label: str
    league: str
    patch: str
    split: str = ""
    playoffs: bool = False
    stage: str = ""
    tournament_category: str = "REGIONAL"
    blue_team: str
    red_team: str


class DraftPresetItem(BaseModel):
    game_id: str
    label: str
    season: int
    league: str
    tournament_category: str = "REGIONAL"
    patch: str
    split: str = ""
    playoffs: bool = False
    stage: str = ""
    game_number: int = 1
    blue_team: str
    red_team: str
    first_side: str
    winner: str
    blue: dict[str, str | None]
    red: dict[str, str | None]
    blue_roles: list[str] = Field(default_factory=lambda: ["TOP", "JG", "MID", "ADC", "SUP"])
    red_roles: list[str] = Field(default_factory=lambda: ["TOP", "JG", "MID", "ADC", "SUP"])
    fearless_locked: list[str] = Field(default_factory=list)
    fearless_locked_sides: dict[str, str] = Field(default_factory=dict)


class DraftPresetsResponse(BaseModel):
    season: int
    total_count: int = 0
    leagues: list[str] = Field(default_factory=list)
    presets: list[DraftPresetSummary]


# ── Scouting & Leaderboard ───────────────────────────────────────────────────
class RatingAxisItem(BaseModel):
    axis: str
    label: str
    score: int


class ChampionScoutResponse(BaseModel):
    champion: str
    icon_url: str
    assigned_roles: list[str]
    season: int
    kpi: dict[str, float | int]
    ratings_10_axis: list[RatingAxisItem]
    top_counters: list[LaneCounterItem]
    top_synergies: list[TeammateSynergyItem]
    patch_notes: list[PatchNoteItem]
    patch_trend: list[PatchTrendItem]


class TeamListResponse(BaseModel):
    season: int
    league: str
    teams: list[str]


class TeamBanStatItem(BaseModel):
    champion: str
    icon_url: str
    count: int
    rate: float


class PlayerChampionPoolItem(BaseModel):
    champion: str
    icon_url: str
    games: int
    wins: int
    losses: int
    winrate: float
    kda: float


class PlayerScoutItem(BaseModel):
    playername: str
    position: str
    games: int
    wins: int
    losses: int
    winrate: float
    kda: float
    champion_pool: list[PlayerChampionPoolItem] = Field(default_factory=list)


class TeamScoutResponse(BaseModel):
    team: str
    season: int
    league: str
    leagues_played: list[str]
    total_games: int
    wins: int
    losses: int
    winrate: float
    blue_games: int
    blue_wins: int
    blue_winrate: float
    red_games: int
    red_wins: int
    red_winrate: float
    bans_against_team: list[TeamBanStatItem] = Field(default_factory=list)
    priority_picks: list[TeamBanStatItem] = Field(default_factory=list)
    players: list[PlayerScoutItem] = Field(default_factory=list)


class LeaderboardRow(BaseModel):
    champion: str
    icon_url: str
    role: str
    games_played: int
    wins: int
    bans: int
    presence: float
    winrate: float
    kda: float
    avg_gd15: float
    avg_dpm: float


class LeaderboardResponse(BaseModel):
    season: int
    patch: str
    role_filter: str
    total_count: int
    rows: list[LeaderboardRow]

