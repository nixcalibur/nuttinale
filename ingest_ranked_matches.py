"""
Pulls ranked matches for a given rank tier and loads them into the DB.

For Challenger/GM/Master this hits the dedicated league endpoints. For
everything below Master (Diamond, Platinum, Gold, ...) it paginates the
regular league entries endpoint, which requires a --division too.

Usage:
    python -m ingestion.ingest_ranked_matches --tier CHALLENGER --max-players 50 --matches-per-player 15
    python -m ingestion.ingest_ranked_matches --tier GOLD --division II --max-players 100 --matches-per-player 10

This is the slow, rate-limited part of the pipeline -- on a dev key expect
roughly one match fetched per second once you account for both windows.
Start with small --max-players / --matches-per-player values to sanity
check the data before running it for hours.
"""
import argparse

from sqlalchemy import text

from db.session import get_engine
from ingestion.riot_client import RiotClient

APEX_TIERS = {"CHALLENGER", "GRANDMASTER", "MASTER"}

UPSERT_MATCH = text("""
    INSERT INTO matches (match_id, patch, queue_id, game_duration_s, played_at, region)
    VALUES (:match_id, :patch, :queue_id, :game_duration_s, to_timestamp(:played_at), :region)
    ON CONFLICT (match_id) DO NOTHING
""")

UPSERT_PARTICIPANT = text("""
    INSERT INTO match_participants (match_id, puuid, champion_id, champion, rank_tier, win, role)
    VALUES (:match_id, :puuid, :champion_id, :champion, :rank_tier, :win, :role)
    ON CONFLICT (match_id, puuid) DO NOTHING
""")


def get_puuids(client: RiotClient, tier: str, division: str, max_players: int):
    if tier == "CHALLENGER":
        entries = client.get_challenger_league()["entries"]
    elif tier == "GRANDMASTER":
        entries = client.get_grandmaster_league()["entries"]
    elif tier == "MASTER":
        entries = client.get_master_league()["entries"]
    else:
        if not division:
            raise ValueError(f"--division is required for sub-apex tier {tier}")
        entries = []
        page = 1
        while len(entries) < max_players:
            batch = client.get_league_entries(tier, division, page=page)
            if not batch:
                break
            entries.extend(batch)
            page += 1
    return [e["puuid"] for e in entries[:max_players]]


def match_exists(conn, match_id: str) -> bool:
    row = conn.execute(
        text("SELECT 1 FROM matches WHERE match_id = :m"), {"m": match_id}
    ).fetchone()
    return row is not None


def ingest(tier: str, division: str, max_players: int, matches_per_player: int, queue: int = 420):
    client = RiotClient()
    engine = get_engine()

    puuids = get_puuids(client, tier, division, max_players)
    print(f"Pulling matches for {len(puuids)} {tier} players")

    seen_this_run = set()
    total_matches = 0

    with engine.begin() as conn:
        for i, puuid in enumerate(puuids):
            match_ids = client.get_match_ids_by_puuid(
                puuid, count=matches_per_player, queue=queue
            )
            for match_id in match_ids:
                if match_id in seen_this_run or match_exists(conn, match_id):
                    continue
                seen_this_run.add(match_id)

                match = client.get_match(match_id)
                info = match["info"]
                patch = ".".join(info["gameVersion"].split(".")[:2])

                conn.execute(UPSERT_MATCH, {
                    "match_id": match_id,
                    "patch": patch,
                    "queue_id": info["queueId"],
                    "game_duration_s": info["gameDuration"],
                    "played_at": info["gameStartTimestamp"] // 1000,
                    "region": client.region,
                })

                for p in info["participants"]:
                    conn.execute(UPSERT_PARTICIPANT, {
                        "match_id": match_id,
                        "puuid": p["puuid"],
                        "champion_id": p["championId"],
                        "champion": p["championName"],
                        "rank_tier": tier,
                        "win": p["win"],
                        "role": p.get("teamPosition") or None,
                    })

                total_matches += 1

            print(f"  [{i + 1}/{len(puuids)}] players processed, {total_matches} new matches so far")

    print(f"Done. Ingested {total_matches} new matches for tier {tier}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tier", required=True, help="e.g. CHALLENGER, GRANDMASTER, GOLD, DIAMOND")
    parser.add_argument("--division", default=None, help="Required for tiers below Master, e.g. I, II, III, IV")
    parser.add_argument("--max-players", type=int, default=20)
    parser.add_argument("--matches-per-player", type=int, default=10)
    parser.add_argument("--queue", type=int, default=420, help="420 = ranked solo/duo")
    args = parser.parse_args()

    ingest(args.tier, args.division, args.max_players, args.matches_per_player, args.queue)
