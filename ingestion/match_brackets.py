"""
Enriches pro_drafts.csv with tournament bracket & round metadata from Leaguepedia's Cargo API.

Outputs a cached lookup table `match_brackets.csv` (gameid, overview_page, tab, round, stage_label)
using two matching passes:
  1. Exact RiotPlatformGameId join (MatchScheduleGame -> MatchSchedule) for LOLTMNT*/ESPORTSTMNT* IDs.
  2. Series team-pair + date (±36h) join (MatchSchedule) for Tencent/LPL/Worlds IDs.

Usage:
    python -m ingestion.match_brackets
    python -m ingestion.match_brackets --leagues all
"""
import argparse
from datetime import timedelta
from pathlib import Path
import re
import time

import pandas as pd
import requests

API = "https://lol.fandom.com/api.php"
_HEADERS = {"User-Agent": "lol-pro-intel/0.1 (local dashboard; match-brackets ingest)"}
DEFAULT_LEAGUES = {"WLDs", "MSI", "FST", "EWC", "LCK", "LPL", "LEC", "LCS", "LTA", "LTA N", "LTA S"}

_TEAM_ALIASES = {
    "dk": "dplus kia",
    "dplus kia": "dplus kia",
    "gen": "gen g",
    "geng": "gen g",
    "gen g esports": "gen g",
    "blg": "bilibili",
    "bilibili": "bilibili",
    "tes": "top",
    "top": "top",
    "hle": "hanwha life",
    "hanwha life": "hanwha life",
    "ig": "invictus",
    "invictus": "invictus",
    "wbg": "weibo",
    "weibo": "weibo",
    "jdg": "jd",
    "jd": "jd",
    "al": "anyones legend",
    "anyone s legend": "anyones legend",
    "anyones legend": "anyones legend",
    "c9": "cloud9",
    "cloud9": "cloud9",
    "g2": "g2",
    "fnc": "fnatic",
    "fnatic": "fnatic",
    "kc": "karmine corp",
    "karmine corp": "karmine corp",
    "mkoi": "movistar koi",
    "movistar koi": "movistar koi",
    "tl": "team liquid",
    "team liquid": "team liquid",
    "fly": "flyquest",
    "flyquest": "flyquest",
    "cfo": "ctbc flying oyster",
    "ctbc flying oyster": "ctbc flying oyster",
    "psg": "psg talon",
    "psg talon": "psg talon",
    "kt": "kt rolster",
    "kt rolster": "kt rolster",
    "ns": "nongshim redforce",
    "nongshim redforce": "nongshim redforce",
    "dnf": "dn freecs",
    "dn soopers": "dn freecs",
    "dn freecs": "dn freecs",
    "kwangdong freecs": "dn freecs",
}


def normalize_team_name(name: str) -> str:
    """Normalizes team names across Oracle's Elixir and Leaguepedia for matching."""
    s = str(name or "").lower().strip()
    s = s.replace("'", "").replace(".", " ").replace("-", " ")
    s = re.sub(r"\b(esports|e-sports|gaming|club|team)\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return _TEAM_ALIASES.get(s, s)


def format_stage_label(overview_page: str, tab: str, round_str: str = "") -> str:
    """Formats a concise, human-readable tournament stage label without dates."""
    ov = str(overview_page or "").strip()
    t = str(tab or "").strip()
    r = str(round_str or "").strip()

    sub_event = ""
    if ov:
        parts = [p.strip() for p in ov.split("/") if p.strip()]
        # Skip leading league/year segments (e.g., "LCK", "2025 Season", "2025 Season World Championship")
        if len(parts) >= 2:
            tail = parts[-1]
            tail_low = tail.lower()
            is_generic_main = tail_low in ("main event", "group stage", "regular season")
            is_intl = any(
                k in ov.lower()
                for k in ("world championship", "mid-season invitational", "first stand", "esports world cup")
            )
            if not (is_intl and is_generic_main):
                sub_event = tail

    segments: list[str] = []
    if sub_event and sub_event.lower() not in t.lower():
        segments.append(sub_event)
    if t:
        segments.append(t)
    if r and r.lower() not in t.lower() and r.lower() not in sub_event.lower():
        segments.append(r)

    return " · ".join(segments)


def _cargo_get(params: dict[str, str]) -> list[dict]:
    """Executes one Leaguepedia Cargo API query with basic retry/backoff."""
    for attempt in range(4):
        resp = requests.get(API, params=params, headers=_HEADERS, timeout=25)
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 3:
            time.sleep(2 * (attempt + 1))
            continue
        resp.raise_for_status()
        data = resp.json()
        if "error" in data:
            if attempt < 3:
                time.sleep(3 * (attempt + 1))
                continue
            raise RuntimeError(f"Leaguepedia API error: {data['error']}")
        return [item.get("title", {}) for item in data.get("cargoquery", [])]
    return []


def fetch_by_riot_game_ids(game_ids: list[str]) -> dict[str, dict[str, str]]:
    """Queries Leaguepedia MatchScheduleGame joined to MatchSchedule by RiotPlatformGameId."""
    riot_ids = [g for g in game_ids if str(g).startswith(("LOLTMNT", "ESPORTSTMNT"))]
    out: dict[str, dict[str, str]] = {}
    chunk_size = 60
    for start in range(0, len(riot_ids), chunk_size):
        chunk = riot_ids[start : start + chunk_size]
        quoted = ",".join(f'"{gid}"' for gid in chunk)
        rows = _cargo_get(
            {
                "action": "cargoquery",
                "format": "json",
                "tables": "MatchScheduleGame=MSG,MatchSchedule=MS",
                "join_on": "MSG.MatchId=MS.MatchId",
                "fields": "MSG.RiotPlatformGameId,MS.OverviewPage,MS.Tab,MS.Round",
                "where": f"MSG.RiotPlatformGameId IN ({quoted})",
                "limit": "500",
            }
        )
        for row in rows:
            gid = str(row.get("RiotPlatformGameId", "")).strip()
            if gid:
                ov = str(row.get("OverviewPage", "")).strip()
                tab = str(row.get("Tab", "")).strip()
                rnd = str(row.get("Round", "")).strip()
                out[gid] = {
                    "overview_page": ov,
                    "tab": tab,
                    "round": rnd,
                    "stage_label": format_stage_label(ov, tab, rnd),
                }
        time.sleep(0.35)
    return out


def fetch_schedule_rows(min_date: str = "2025-01-01", max_pages: int = 20) -> list[dict]:
    """Fetches MatchSchedule rows for major 2025-2026 tournaments for team+date fallback."""
    ov_filters = [
        'MS.OverviewPage LIKE "%World Championship%"',
        'MS.OverviewPage LIKE "%Mid-Season Invitational%"',
        'MS.OverviewPage LIKE "%First Stand%"',
        'MS.OverviewPage LIKE "%Esports World Cup%"',
        'MS.OverviewPage LIKE "LCK/%"',
        'MS.OverviewPage LIKE "LPL/%"',
        'MS.OverviewPage LIKE "LEC/%"',
        'MS.OverviewPage LIKE "LCS/%"',
        'MS.OverviewPage LIKE "LTA%"',
    ]
    where_clause = f'MS.DateTime_UTC >= "{min_date}" AND (' + " OR ".join(ov_filters) + ")"
    all_rows: list[dict] = []
    for page_idx in range(max_pages):
        offset = page_idx * 500
        rows = _cargo_get(
            {
                "action": "cargoquery",
                "format": "json",
                "tables": "MatchSchedule=MS",
                "fields": "MS.OverviewPage,MS.Tab,MS.Round,MS.Team1,MS.Team2,MS.DateTime_UTC",
                "where": where_clause,
                "order_by": "MS.DateTime_UTC DESC",
                "limit": "500",
                "offset": str(offset),
            }
        )
        all_rows.extend(rows)
        if len(rows) < 500:
            break
        time.sleep(0.35)
    return all_rows


def match_by_team_and_date(
    drafts_df: pd.DataFrame,
    schedule_rows: list[dict],
    already_matched: set[str],
    max_hours: float = 36.0,
) -> dict[str, dict[str, str]]:
    """Matches remaining draft games against Leaguepedia MatchSchedule by team pair and ±max_hours."""
    if drafts_df.empty or not schedule_rows:
        return {}

    sched_index: dict[frozenset[str], list[tuple[pd.Timestamp, dict]]] = {}
    for row in schedule_rows:
        t1 = normalize_team_name(row.get("Team1", ""))
        t2 = normalize_team_name(row.get("Team2", ""))
        dt_raw = row.get("DateTime UTC") or row.get("DateTime_UTC")
        if not t1 or not t2 or not dt_raw:
            continue
        dt = pd.to_datetime(dt_raw, errors="coerce")
        if pd.isna(dt):
            continue
        sched_index.setdefault(frozenset([t1, t2]), []).append((dt, row))

    out: dict[str, dict[str, str]] = {}
    tolerance = timedelta(hours=max_hours)

    grouped = drafts_df.groupby("gameid", sort=False)
    for gid, grp in grouped:
        gid_str = str(gid)
        if gid_str in already_matched or len(grp) < 2:
            continue
        teams = [normalize_team_name(t) for t in grp["teamname"].dropna().unique().tolist()]
        if len(teams) != 2:
            continue
        pair = frozenset(teams)
        candidates = sched_index.get(pair)
        if not candidates:
            continue

        oe_dt = pd.to_datetime(grp["date"].iloc[0], errors="coerce")
        if pd.isna(oe_dt):
            continue

        best_row = None
        best_diff = tolerance
        for lp_dt, lp_row in candidates:
            diff = abs(oe_dt - lp_dt)
            if diff <= best_diff:
                best_diff = diff
                best_row = lp_row

        if best_row is not None:
            ov = str(best_row.get("OverviewPage", "")).strip()
            tab = str(best_row.get("Tab", "")).strip()
            rnd = str(best_row.get("Round", "")).strip()
            out[gid_str] = {
                "overview_page": ov,
                "tab": tab,
                "round": rnd,
                "stage_label": format_stage_label(ov, tab, rnd),
            }
    return out


def enrich_brackets(
    drafts_path: str = "pro_drafts.csv",
    out_path: str = "match_brackets.csv",
    leagues: set[str] | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Builds or updates match_brackets.csv from pro_drafts.csv and Leaguepedia Cargo API."""
    drafts = pd.read_csv(drafts_path, usecols=["gameid", "league", "date", "teamname"], low_memory=False)
    if leagues is not None:
        drafts = drafts[drafts["league"].isin(leagues)].copy()

    existing: dict[str, dict[str, str]] = {}
    out_file = Path(out_path)
    if out_file.exists() and not refresh:
        prev = pd.read_csv(out_file, dtype=str).fillna("")
        for _, r in prev.iterrows():
            existing[str(r["gameid"])] = {
                "overview_page": r.get("overview_page", ""),
                "tab": r.get("tab", ""),
                "round": r.get("round", ""),
                "stage_label": r.get("stage_label", ""),
            }

    all_gids = [str(g) for g in drafts["gameid"].dropna().unique().tolist()]
    pending_gids = [g for g in all_gids if g not in existing]
    print(f"Found {len(all_gids)} target games ({len(existing)} cached, {len(pending_gids)} pending)")

    if pending_gids:
        sched_rows = fetch_schedule_rows()
        still_pending = drafts[~drafts["gameid"].astype(str).isin(existing.keys())]
        pass_sched = match_by_team_and_date(still_pending, sched_rows, set(existing.keys()))
        existing.update(pass_sched)
        print(f"Pass 1 (Team + Date): matched {len(pass_sched)} games (from {len(sched_rows)} schedule rows)")

        remaining_gids = [g for g in pending_gids if g not in existing]
        if remaining_gids:
            try:
                pass_ids = fetch_by_riot_game_ids(remaining_gids)
                existing.update(pass_ids)
                print(f"Pass 2 (RiotPlatformGameId): matched {len(pass_ids)} additional games")
            except Exception as exc:
                print(f"Pass 2 stopped early ({exc}); saving {len(existing)} matched games so far")

    rows = [
        {"gameid": gid, **meta}
        for gid, meta in existing.items()
        if meta.get("stage_label")
    ]
    result_df = pd.DataFrame(rows, columns=["gameid", "overview_page", "tab", "round", "stage_label"])
    result_df.to_csv(out_file, index=False)
    print(f"Wrote {len(result_df)} bracket entries to {out_file}")
    return result_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--drafts", default="pro_drafts.csv")
    parser.add_argument("--out", default="match_brackets.csv")
    parser.add_argument("--leagues", default="major", help="'major' or 'all'")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    target_leagues = None if args.leagues.lower() == "all" else DEFAULT_LEAGUES
    enrich_brackets(drafts_path=args.drafts, out_path=args.out, leagues=target_leagues, refresh=args.refresh)
