-- Raw ranked matches pulled from the Riot API.
CREATE TABLE IF NOT EXISTS matches (
    match_id        TEXT PRIMARY KEY,
    patch           TEXT NOT NULL,
    queue_id        INTEGER NOT NULL,
    game_duration_s INTEGER NOT NULL,
    played_at       TIMESTAMPTZ NOT NULL,
    region          TEXT NOT NULL
);

-- One row per participant per match, tagged with the rank tier of the match
-- (average tier of participants, or the tier of the tracked player -- decide
-- this when you write the ingestion job).
CREATE TABLE IF NOT EXISTS match_participants (
    match_id     TEXT REFERENCES matches(match_id),
    puuid        TEXT NOT NULL,
    champion_id  INTEGER NOT NULL,
    champion     TEXT NOT NULL,
    rank_tier    TEXT NOT NULL,     -- e.g. GOLD, PLATINUM, DIAMOND, MASTER+
    win          BOOLEAN NOT NULL,
    role         TEXT,              -- TOP / JUNGLE / MIDDLE / BOTTOM / UTILITY
    PRIMARY KEY (match_id, puuid)
);

-- Pre-computed, refreshed on a schedule -- this is what the API actually
-- serves. Don't aggregate match_participants live, it's too slow at scale.
CREATE TABLE IF NOT EXISTS champion_winrates (
    champion     TEXT NOT NULL,
    patch        TEXT NOT NULL,
    rank_tier    TEXT NOT NULL,
    games_played INTEGER NOT NULL,
    wins         INTEGER NOT NULL,
    winrate      NUMERIC(5,4) NOT NULL,
    pick_rate    NUMERIC(5,4),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (champion, patch, rank_tier)
);

-- From Oracle's Elixir -- pro play, not tied to a rank tier.
CREATE TABLE IF NOT EXISTS pro_champion_stats (
    champion     TEXT NOT NULL,
    patch        TEXT NOT NULL,
    league       TEXT NOT NULL,     -- LCK / LPL / LEC / LCS / ...
    games_played INTEGER NOT NULL,
    wins         INTEGER NOT NULL,
    bans         INTEGER NOT NULL DEFAULT 0,
    total_games  INTEGER NOT NULL,
    winrate      NUMERIC(5,4) NOT NULL,
    pick_rate    NUMERIC(5,4),
    ban_rate     NUMERIC(5,4),
    presence     NUMERIC(5,4),
    kda          NUMERIC(6,2),
    avg_dpm      NUMERIC(8,1),
    avg_gd15     NUMERIC(8,1),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (champion, patch, league)
);

CREATE INDEX IF NOT EXISTS idx_champion_winrates_champion ON champion_winrates(champion);
CREATE INDEX IF NOT EXISTS idx_pro_stats_champion ON pro_champion_stats(champion);
CREATE INDEX IF NOT EXISTS idx_pro_stats_patch ON pro_champion_stats(patch);
