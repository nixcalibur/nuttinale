/**
 * TypeScript definitions matching backend schemas for LoL Pro Intelligence.
 */

export interface SeasonOption {
  id: number;
  label: string;
}

export interface ChampionRosterItem {
  name: string;
  icon_url: string;
  roles: string[];
}

export interface FilterOptionsResponse {
  seasons: SeasonOption[];
  leagues: string[];
  patches: Record<string, string[]>;
  champions: ChampionRosterItem[];
}

export interface RoleMetaItem {
  rank: number;
  champion: string;
  icon_url: string;
  presence: number;
  winrate: number;
  games: number;
  score: number;
  wins: number;
  losses: number;
}

export interface RoleMetaColumn {
  role_key: string;
  label: string;
  champions: RoleMetaItem[];
}

export interface RoleMetaResponse {
  season: number;
  league: string;
  patch: string;
  roles: RoleMetaColumn[];
}

export interface PatchNoteItem {
  patch: string;
  category: string;
  detail: string;
}

export interface LaneCounterItem {
  opponent: string;
  opponent_icon: string;
  role: string;
  opponent_winrate: number;
  opponent_gd15: number;
  games: number;
  wins: number;
  losses: number;
}

export interface TeammateSynergyItem {
  teammate: string;
  teammate_icon: string;
  winrate: number;
  wr_lift: number;
  games: number;
}

export interface ChampionDetailKpi {
  total_games: number;
  winrate: number;
  wins: number;
  losses: number;
  gd15: number;
  dpm: number;
  presence: number;
  [key: string]: number;
}

export interface RecentGameItem {
  date: string;
  league: string;
  patch: string;
  playername: string;
  teamname: string;
  opponent_team: string;
  result: number;
  kills: number;
  deaths: number;
  assists: number;
}

export interface ChampionDetailResponse {
  champion: string;
  icon_url: string;
  primary_role: string;
  season: number;
  league: string;
  patch: string;
  kpi: ChampionDetailKpi;
  tactical_drivers: string[];
  synergy_profile: string[];
  patch_notes: PatchNoteItem[];
  counters: LaneCounterItem[];
  recent_games: RecentGameItem[];
  top_synergies?: TeammateSynergyItem[];
  patch_trend?: PatchTrendItem[];
}

export interface DraftSlotSelection {
  [slot: string]: string | null;
}

export interface DraftEvaluateRequest {
  season: number;
  league: string;
  patch: string;
  first_side: 'Blue' | 'Red';
  blue: DraftSlotSelection;
  red: DraftSlotSelection;
  blue_role_order?: string[] | null;
  red_role_order?: string[] | null;
  fearless_locked?: string[];
}

export interface DraftRecommendationItem {
  champion: string;
  icon_url: string;
  presence: number;
  reason: string;
  rank?: number;
  tier?: 'major-blue' | 'major-red' | 'minor';
  badge?: string;
  why?: string[];
}

export interface AssignedRoleItem {
  slot: string;
  champion: string;
  role: string;
  icon_url: string;
}

export interface DraftTurnInfo {
  step_index: number;
  total_steps: number;
  slot: string;
  team: 'Blue' | 'Red';
  type: 'BAN' | 'PICK';
  label: string;
  is_blue: boolean;
}

export interface DraftVerdict {
  blue_win_prob: number;
  red_win_prob: number;
  favored?: 'Blue' | 'Red' | 'Even';
  favored_side?: 'Blue' | 'Red' | 'Even';
  confidence: string;
  tactical_notes: string[];
  blue_playstyle?: Record<string, number>;
  red_playstyle?: Record<string, number>;
  lane_breakdown?: Record<string, { winner: string; blue_lead_prob: number; note: string }>;
  role_penalties?: {
    blue_penalty: number;
    red_penalty: number;
    blue_off_roles?: string[];
    red_off_roles?: string[];
  };
  verdict_summary?: string;
  blue?: { score?: number; advantages?: string[]; radar?: Record<string, number> };
  red?: { score?: number; advantages?: string[]; radar?: Record<string, number> };
}

export interface RelationshipNode {
  champion: string;
  role: string;
  slot: string;
  profile: Record<string, any>;
  tags: string[];
  icon_url: string;
}

export interface CounterEdge {
  source: string;
  target: string;
  source_side: 'Blue' | 'Red';
  target_side: 'Blue' | 'Red';
  source_role: string;
  target_role: string;
  label: string;
  reason: string;
  is_empirical?: boolean;
  winrate?: number;
  gd15?: number;
  games?: number;
  source_icon?: string;
  target_icon?: string;
}

export interface SynergyEdge {
  champ_a: string;
  champ_b: string;
  side: 'Blue' | 'Red';
  label: string;
  reason: string;
  champ_a_icon?: string;
  champ_b_icon?: string;
}

export interface LaneMatchupItem {
  role: string;
  blue_champion: string;
  red_champion: string;
  blue_icon?: string;
  red_icon?: string;
  lane_prio_winner: 'Blue' | 'Red' | 'Even';
  lane_prio_desc: string;
  early_winner: 'Blue' | 'Red' | 'Even';
  early_desc: string;
  mid_late_desc: string;
  empirical_record?: string;
  clear_winner?: 'Blue' | 'Red' | 'Even';
  clear_desc?: string;
  blue_clear_time?: string;
  red_clear_time?: string;
  jg_prio_winner?: 'Blue' | 'Red' | 'Even';
  jg_prio_desc?: string;
}

export interface TacticalDimensionItem {
  key: string;
  name: string;
  desc: string;
  blue_score: number;
  red_score: number;
  winner: 'Blue' | 'Red' | 'Even';
  diff: number;
  verdict: string;
}

export interface DamageBreakdown {
  blue: { AD: number; AP: number; Tank: number };
  red: { AD: number; AP: number; Tank: number };
}

export interface DraftRelationships {
  blue_nodes: RelationshipNode[];
  red_nodes: RelationshipNode[];
  counter_edges: CounterEdge[];
  synergy_edges: SynergyEdge[];
  lane_matchups: LaneMatchupItem[];
  dimensions: TacticalDimensionItem[];
  damage_breakdown: DamageBreakdown;
  synergies?: Array<{ pair: string[]; score: number; label: string }>;
  counters?: Array<{ champion: string; target: string; advantage: string }>;
}

export interface DraftPresetSummary {
  game_id: string;
  label: string;
  league: string;
  patch: string;
  split?: string;
  playoffs?: boolean;
  stage?: string;
  tournament_category?: string;
  blue_team: string;
  red_team: string;
}

export interface DraftPresetItem {
  game_id: string;
  label: string;
  season: number;
  league: string;
  tournament_category?: string;
  patch: string;
  split?: string;
  playoffs?: boolean;
  stage?: string;
  game_number?: number;
  blue_team: string;
  red_team: string;
  first_side: 'Blue' | 'Red';
  winner: string;
  blue: DraftSlotSelection;
  red: DraftSlotSelection;
  blue_roles?: string[];
  red_roles?: string[];
  fearless_locked?: string[];
  fearless_locked_sides?: Record<string, 'Blue' | 'Red'>;
}

export interface DraftPresetsResponse {
  season: number;
  total_count: number;
  leagues?: string[];
  presets: DraftPresetSummary[];
}

export interface DraftEvaluateResponse {
  current_turn: DraftTurnInfo;
  win_probability: {
    blue_win_prob: number;
    red_win_prob: number;
  };
  recommendations: DraftRecommendationItem[];
  blue_roles: AssignedRoleItem[];
  red_roles: AssignedRoleItem[];
  is_complete: boolean;
  verdict?: DraftVerdict | null;
  relationships?: DraftRelationships | null;
}

export interface RatingAxisItem {
  axis: string;
  label: string;
  score: number;
}

export interface PatchTrendItem {
  patch: string;
  winrate: number;
  presence: number;
  games_played: number;
}

export interface ChampionScoutResponse {
  champion: string;
  icon_url: string;
  assigned_roles: string[];
  season: number;
  kpi: Record<string, number>;
  ratings_10_axis: RatingAxisItem[];
  top_counters: LaneCounterItem[];
  top_synergies: TeammateSynergyItem[];
  patch_notes: PatchNoteItem[];
  patch_trend: PatchTrendItem[];
}

export interface TeamListResponse {
  season: number;
  league: string;
  teams: string[];
}

export interface TeamBanStatItem {
  champion: string;
  icon_url: string;
  count: number;
  rate: number;
}

export interface PlayerChampionPoolItem {
  champion: string;
  icon_url: string;
  games: number;
  wins: number;
  losses: number;
  winrate: number;
  kda: number;
}

export interface PlayerScoutItem {
  playername: string;
  position: string;
  games: number;
  wins: number;
  losses: number;
  winrate: number;
  kda: number;
  champion_pool: PlayerChampionPoolItem[];
}

export interface TeamScoutResponse {
  team: string;
  season: number;
  league: string;
  leagues_played: string[];
  total_games: number;
  wins: number;
  losses: number;
  winrate: number;
  blue_games: number;
  blue_wins: number;
  blue_winrate: number;
  red_games: number;
  red_wins: number;
  red_winrate: number;
  bans_against_team: TeamBanStatItem[];
  priority_picks: TeamBanStatItem[];
  players: PlayerScoutItem[];
}

export interface LeaderboardRow {
  champion: string;
  icon_url: string;
  role: string;
  games_played: number;
  wins: number;
  bans: number;
  presence: number;
  winrate: number;
  kda: number;
  avg_gd15: number;
  avg_dpm: number;
}

export interface LeaderboardResponse {
  season: number;
  patch: string;
  role_filter: string;
  total_count: number;
  rows: LeaderboardRow[];
}

