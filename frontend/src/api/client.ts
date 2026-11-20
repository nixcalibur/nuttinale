import type {
  FilterOptionsResponse,
  RoleMetaResponse,
  ChampionDetailResponse,
  DraftEvaluateRequest,
  DraftEvaluateResponse,
  DraftPresetItem,
  DraftPresetsResponse,
  ChampionScoutResponse,
  TeamListResponse,
  TeamScoutResponse,
  LeaderboardResponse,
} from '../types';

const API_BASE = '/api/v1';

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(`API error ${res.status}: ${errorText}`);
  }
  return res.json() as Promise<T>;
}

export async function fetchFilters(): Promise<FilterOptionsResponse> {
  const res = await fetch(`${API_BASE}/filters`);
  return handleResponse<FilterOptionsResponse>(res);
}

export async function fetchMeta(
  season: number,
  league: string,
  patch: string
): Promise<RoleMetaResponse> {
  const params = new URLSearchParams({
    season: season.toString(),
    league,
    patch,
  });
  const res = await fetch(`${API_BASE}/meta?${params.toString()}`);
  return handleResponse<RoleMetaResponse>(res);
}

export async function fetchChampionDetail(
  champion: string,
  season: number,
  league: string,
  patch: string
): Promise<ChampionDetailResponse> {
  const params = new URLSearchParams({
    season: season.toString(),
    league,
    patch,
  });
  const res = await fetch(
    `${API_BASE}/meta/${encodeURIComponent(champion)}?${params.toString()}`
  );
  return handleResponse<ChampionDetailResponse>(res);
}

export async function evaluateDraft(
  payload: DraftEvaluateRequest
): Promise<DraftEvaluateResponse> {
  const res = await fetch(`${API_BASE}/draft/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleResponse<DraftEvaluateResponse>(res);
}

export async function fetchScout(
  champion: string,
  season: number
): Promise<ChampionScoutResponse> {
  const params = new URLSearchParams({ season: season.toString() });
  const res = await fetch(
    `${API_BASE}/scout/${encodeURIComponent(champion)}?${params.toString()}`
  );
  return handleResponse<ChampionScoutResponse>(res);
}

export async function fetchScoutTeams(
  season: number,
  league = 'ALL'
): Promise<TeamListResponse> {
  const params = new URLSearchParams({
    season: season.toString(),
    league,
  });
  const res = await fetch(`${API_BASE}/scout/teams/list?${params.toString()}`);
  return handleResponse<TeamListResponse>(res);
}

export async function fetchTeamScout(
  team: string,
  season: number,
  league = 'ALL'
): Promise<TeamScoutResponse> {
  const params = new URLSearchParams({
    season: season.toString(),
    league,
  });
  const res = await fetch(
    `${API_BASE}/scout/team/${encodeURIComponent(team)}?${params.toString()}`
  );
  return handleResponse<TeamScoutResponse>(res);
}

export async function fetchLeaderboard(
  season: number,
  patch: string,
  role = 'All'
): Promise<LeaderboardResponse> {
  const params = new URLSearchParams({
    season: season.toString(),
    patch,
    role,
  });
  const res = await fetch(`${API_BASE}/leaderboard?${params.toString()}`);
  return handleResponse<LeaderboardResponse>(res);
}

export async function fetchDraftPresets(
  season: number,
  category = 'ALL',
  q = '',
  offset = 0,
  limit = 100
): Promise<DraftPresetsResponse> {
  const params = new URLSearchParams({
    season: season.toString(),
    category,
    offset: offset.toString(),
    limit: limit.toString(),
  });
  if (q.trim()) {
    params.set('q', q.trim());
  }
  const res = await fetch(`${API_BASE}/draft/presets?${params.toString()}`);
  return handleResponse<DraftPresetsResponse>(res);
}

export async function fetchDraftPresetDetail(
  gameId: string
): Promise<DraftPresetItem> {
  const res = await fetch(`${API_BASE}/draft/presets/${encodeURIComponent(gameId)}`);
  return handleResponse<DraftPresetItem>(res);
}

