"""
Trains the Machine Learning Draft Win Probability Model and extracts empirical
telemetry profiles and lane matchup counter / synergy matrices from Oracle's Elixir match data.

Usage:
    python -m ingestion.train_ml_model
"""
import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import KFold
from sklearn.metrics import roc_auc_score, brier_score_loss, accuracy_score

from core.patches import canonical_patch

ROLES = ["top", "jng", "mid", "bot", "sup"]
ROLE_MAP_UI = {"top": "TOP", "jng": "JG", "mid": "MID", "bot": "ADC", "sup": "SUP"}


def load_raw_matches(paths: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Loads and standardizes player rows and match draft pairings from raw CSVs."""
    use_cols = [
        "gameid", "league", "patch", "side", "position", "champion", "result",
        "gamelength", "golddiffat15", "xpdiffat15", "csdiffat15", "dpm", "damageshare",
        "damagemitigatedperminute", "damagetotowers", "monsterkills", "firstblood"
    ]
    dfs = []
    for p in paths:
        if os.path.exists(p):
            print(f"Reading {p}...")
            df_part = pd.read_csv(p, usecols=use_cols, low_memory=False)
            dfs.append(df_part)

    if not dfs:
        raise FileNotFoundError(f"None of the match CSVs were found: {paths}")

    df = pd.concat(dfs, ignore_index=True)
    df = df[df["position"].isin(ROLES) & df["champion"].notna()].copy()
    df["patch"] = df["patch"].map(canonical_patch)
    df["result"] = pd.to_numeric(df["result"], errors="coerce").fillna(0).astype(int)
    for num_col in ["golddiffat15", "xpdiffat15", "csdiffat15", "dpm", "damageshare",
                    "damagemitigatedperminute", "damagetotowers", "monsterkills", "firstblood"]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(0.0)

    # Filter to complete 10-player games (5 blue, 5 red, exactly 1 per role)
    counts = df.groupby(["gameid", "side", "position"]).size().unstack(fill_value=0)
    valid_sides = (counts[ROLES] == 1).all(axis=1)
    valid_side_counts = valid_sides.groupby("gameid").sum()
    valid_gameids = set(valid_side_counts[valid_side_counts == 2].index)

    df_clean = df[df["gameid"].isin(valid_gameids)].copy()
    print(f"Loaded {len(valid_gameids)} complete 10-player games ({len(df_clean)} player rows).")
    return df_clean, df_clean[["gameid", "side", "result"]].drop_duplicates()


def compute_empirical_profiles(df: pd.DataFrame) -> dict[str, dict]:
    """Computes empirical ratings (1-10) and telemetry stats per (champion, role)."""
    grouped = df.groupby(["champion", "position"])
    
    champ_counts = df.groupby("champion").size()
    
    profiles = {}
    for (champ, pos), g in grouped:
        n = len(g)
        if n == 0:
            continue
        tot_champ_games = champ_counts.get(champ, n)
        role_share = n / max(tot_champ_games, 1)
        wins = g["result"].sum()
        raw_wr = wins / n
        # Bayesian adjusted winrate (prior: 0.50, weight: 10)
        adj_wr = (wins + 5.0) / (n + 10.0)
        avg_gd15 = float(g["golddiffat15"].mean())
        avg_xpd15 = float(g["xpdiffat15"].mean())
        avg_csd15 = float(g["csdiffat15"].mean())
        avg_dpm = float(g["dpm"].mean())
        avg_share = float(g["damageshare"].mean())
        avg_mitigated = float(g["damagemitigatedperminute"].mean())
        avg_towers = float(g["damagetotowers"].mean())
        avg_monster = float(g["monsterkills"].mean())
        fb_rate = float(g["firstblood"].mean())

        # Scaling slope: winrate in games >= 32m (1920s) minus games < 28m (1680s)
        long_games = g[g["gamelength"] >= 1920]
        short_games = g[g["gamelength"] < 1680]
        long_wr = long_games["result"].mean() if len(long_games) >= 3 else adj_wr
        short_wr = short_games["result"].mean() if len(short_games) >= 3 else adj_wr
        scaling_slope = float(long_wr - short_wr)

        # Map to 1-10 scales
        early_score = int(np.clip(round(6.0 + (avg_gd15 / 120.0) + (fb_rate - 0.20) * 5.0), 1, 10))
        scaling_score = int(np.clip(round(6.0 + (scaling_slope * 15.0) + ((avg_dpm - 500) / 150.0)), 1, 10))
        lane_prio = int(np.clip(round(6.0 + (avg_csd15 / 5.0) + (avg_gd15 / 150.0)), 1, 10))
        teamfight = int(np.clip(round(5.0 + (avg_dpm / 120.0) + (avg_share * 10.0)), 1, 10))
        side_lane = int(np.clip(round(4.0 + (avg_towers / 400.0)), 1, 10))
        poke = int(np.clip(round(4.0 + ((avg_dpm - avg_mitigated * 0.4) / 100.0)), 1, 10))
        pick_threat = int(np.clip(round(5.0 + (fb_rate * 12.0) + (avg_gd15 / 200.0)), 1, 10))
        frontline = int(np.clip(round((avg_mitigated - 300) / 120.0), 0, 10))

        # Jungle-specific metrics
        jg_speed = int(np.clip(round(avg_monster / 18.0), 1, 10)) if pos == "jng" else 4
        # Format clear time benchmark string
        time_lookup = {10: "3:05", 9: "3:09", 8: "3:13", 7: "3:17", 6: "3:20", 5: "3:24", 4: "3:28", 3: "3:32+"}
        jg_time = time_lookup.get(jg_speed, "3:22") if pos == "jng" else "3:30+"
        jg_prio = int(np.clip(round(5.0 + (avg_gd15 / 100.0) + (fb_rate * 8.0)), 1, 10)) if pos == "jng" else 5
        obj_burn = int(np.clip(round(5.0 + (avg_monster / 25.0) + (avg_dpm / 150.0)), 1, 10))

        # Inferred damage type
        dmg_type = "Tank" if frontline >= 7 and avg_dpm < 450 else ("AD" if pos in ("bot", "top") and frontline < 6 else "AP")

        profiles[(champ, pos)] = {
            "champion": champ,
            "role": pos,
            "games": n,
            "role_share": round(role_share, 3),
            "winrate": round(raw_wr, 3),
            "adj_winrate": round(adj_wr, 3),
            "avg_gd15": round(avg_gd15, 1),
            "avg_xpd15": round(avg_xpd15, 1),
            "avg_csd15": round(avg_csd15, 1),
            "avg_dpm": round(avg_dpm, 1),
            "avg_damageshare": round(avg_share, 3),
            "avg_mitigated": round(avg_mitigated, 1),
            "avg_towers": round(avg_towers, 1),
            "avg_monster": round(avg_monster, 1),
            "fb_rate": round(fb_rate, 3),
            "scaling_slope": round(scaling_slope, 3),
            # 1-10 Ratings
            "early_game": early_score,
            "scaling": scaling_score,
            "lane_prio": lane_prio,
            "teamfight": teamfight,
            "side_lane": side_lane,
            "poke": poke,
            "pick_threat": pick_threat,
            "frontline": frontline,
            "jg_clear_speed": jg_speed,
            "jg_clear_time": jg_time,
            "jg_early_prio": jg_prio,
            "obj_burn": obj_burn,
            "damage_type": dmg_type,
        }

    print(f"Computed empirical profiles for {len(profiles)} (champion, role) pairs.")
    return profiles


def compute_empirical_counters_and_synergies(df: pd.DataFrame) -> tuple[dict, dict]:
    """Computes empirical head-to-head lane matchups and intra-team duo synergies."""
    # Matchup pairings: Blue player vs Red player for each role
    blue_df = df[df["side"] == "Blue"].set_index(["gameid", "position"])
    red_df = df[df["side"] == "Red"].set_index(["gameid", "position"])

    common_idx = blue_df.index.intersection(red_df.index)
    b_sub = blue_df.loc[common_idx].reset_index()
    r_sub = red_df.loc[common_idx].reset_index()

    pairs = pd.DataFrame({
        "gameid": b_sub["gameid"],
        "position": b_sub["position"],
        "blue_champ": b_sub["champion"],
        "red_champ": r_sub["champion"],
        "blue_win": b_sub["result"],
        "blue_gd15": b_sub["golddiffat15"],
    })

    # Group by (c_a, c_b, position)
    matchups = {}
    for (bc, rc, pos), g in pairs.groupby(["blue_champ", "red_champ", "position"]):
        n = len(g)
        if n >= 3:
            b_wins = g["blue_win"].sum()
            b_wr = b_wins / n
            mean_gd15 = g["blue_gd15"].mean()
            matchups[(bc, rc, pos)] = {
                "games": int(n),
                "winrate": round(float(b_wr), 3),
                "mean_gd15_delta": round(float(mean_gd15), 1),
            }

    # Intra-team synergies (all 10 pairs per team)
    synergy_counts = {}
    for (gid, side), g in df.groupby(["gameid", "side"]):
        champs = sorted(g["champion"].tolist())
        win = g["result"].iloc[0]
        for i in range(len(champs)):
            for j in range(i + 1, len(champs)):
                pair = (champs[i], champs[j])
                if pair not in synergy_counts:
                    synergy_counts[pair] = [0, 0]  # [games, wins]
                synergy_counts[pair][0] += 1
                synergy_counts[pair][1] += win

    synergies = {}
    for pair, (g_count, w_count) in synergy_counts.items():
        if g_count >= 5:
            wr = w_count / g_count
            synergies[pair] = {
                "games": g_count,
                "winrate": round(float(wr), 3),
                "wr_lift": round(float(wr - 0.50), 3),
            }

    print(f"Extracted {len(matchups)} head-to-head lane matchups and {len(synergies)} duo synergies.")
    return matchups, synergies


def extract_game_feature_vector(
    blue_roster: dict[str, str],
    red_roster: dict[str, str],
    profiles: dict[tuple[str, str], dict],
    matchups: dict[tuple[str, str, str], dict],
    synergies: dict[tuple[str, str], dict],
) -> np.ndarray:
    """Builds the 28-feature pre-game draft vector for Blue vs Red.
    Features:
    [0]: side (1.0 for Blue)
    [1..6]: slot winrate deltas (top, jng, mid, bot, sup, mean)
    [7..12]: role-share fitness deltas (top, jng, mid, bot, sup, off_role_diff)
    [13..18]: lane matchup GD15 expectations (top, jng, mid, bot, sup, total)
    [19]: lane matchup winrate residual delta
    [20]: teammate synergy lift delta
    [21..27]: tactical score deltas (early tempo, scaling, dpm, frontline, towers, jg tempo, damage diversity)
    """
    def _prof(champ: str, pos: str) -> dict:
        key = (champ, pos)
        if key in profiles:
            return profiles[key]
        # Fallback to any role profile for this champion
        for (c, _), p in profiles.items():
            if c == champ:
                fallback = dict(p)
                fallback["adj_winrate"] = max(0.20, fallback["adj_winrate"] - 0.08)
                fallback["role_share"] = 0.05
                return fallback
        # Generic role prior
        return {
            "adj_winrate": 0.50, "role_share": 0.02, "avg_gd15": 0.0,
            "early_game": 5, "scaling": 5, "avg_dpm": 500.0,
            "avg_mitigated": 500.0, "avg_towers": 500.0, "jg_clear_speed": 4,
            "damage_type": "AD"
        }

    b_profs = [ _prof(blue_roster[pos], pos) for pos in ROLES ]
    r_profs = [ _prof(red_roster[pos], pos) for pos in ROLES ]

    # 1. Slot WR deltas
    wr_deltas = [ b["adj_winrate"] - r["adj_winrate"] for b, r in zip(b_profs, r_profs) ]
    mean_wr_delta = float(np.mean(wr_deltas))

    # 2. Role share fitness deltas
    share_deltas = [ b["role_share"] - r["role_share"] for b, r in zip(b_profs, r_profs) ]
    b_off = sum(1 for b in b_profs if b["role_share"] < 0.15)
    r_off = sum(1 for r in r_profs if r["role_share"] < 0.15)
    off_role_diff = float(r_off - b_off)  # Positive if Red has more off-role picks

    # 3. Head-to-head lane GD15 expectations & WR residual
    lane_gd_deltas = []
    lane_wr_residuals = []
    for pos in ROLES:
        bc = blue_roster[pos]
        rc = red_roster[pos]
        m_key = (bc, rc, pos)
        rev_key = (rc, bc, pos)
        if m_key in matchups:
            lane_gd_deltas.append(matchups[m_key]["mean_gd15_delta"])
            lane_wr_residuals.append(matchups[m_key]["winrate"] - 0.50)
        elif rev_key in matchups:
            lane_gd_deltas.append(-matchups[rev_key]["mean_gd15_delta"])
            lane_wr_residuals.append(-(matchups[rev_key]["winrate"] - 0.50))
        else:
            # Difference in overall avg GD15
            lane_gd_deltas.append(b_profs[ROLES.index(pos)]["avg_gd15"] - r_profs[ROLES.index(pos)]["avg_gd15"])
            lane_wr_residuals.append(0.0)

    total_gd_exp = float(np.sum(lane_gd_deltas))
    lane_wr_residual_diff = float(np.sum(lane_wr_residuals))

    # 4. Teammate synergy lift
    def _team_synergy(roster: dict[str, str]) -> float:
        champs = sorted(roster.values())
        lift = 0.0
        for i in range(len(champs)):
            for j in range(i + 1, len(champs)):
                pair = (champs[i], champs[j])
                if pair in synergies:
                    lift += synergies[pair]["wr_lift"]
        return lift

    team_synergy_diff = _team_synergy(blue_roster) - _team_synergy(red_roster)

    # 5. Tactical deltas
    b_early = float(np.mean([p["early_game"] for p in b_profs]))
    r_early = float(np.mean([p["early_game"] for p in r_profs]))
    b_scaling = float(np.mean([p["scaling"] for p in b_profs]))
    r_scaling = float(np.mean([p["scaling"] for p in r_profs]))
    b_dpm = float(np.mean([p["avg_dpm"] for p in b_profs]))
    r_dpm = float(np.mean([p["avg_dpm"] for p in r_profs]))
    b_mitigated = float(np.mean([p["avg_mitigated"] for p in b_profs]))
    r_mitigated = float(np.mean([p["avg_mitigated"] for p in r_profs]))
    b_towers = float(np.mean([p["avg_towers"] for p in b_profs]))
    r_towers = float(np.mean([p["avg_towers"] for p in r_profs]))
    b_jg_tempo = float(b_profs[1]["jg_clear_speed"])
    r_jg_tempo = float(r_profs[1]["jg_clear_speed"])

    # Damage diversity (penalize all-AD or all-AP)
    b_ad = sum(1 for p in b_profs if p["damage_type"] == "AD")
    r_ad = sum(1 for p in r_profs if p["damage_type"] == "AD")
    b_div_penalty = 1.0 if (b_ad == 5 or b_ad == 0) else 0.0
    r_div_penalty = 1.0 if (r_ad == 5 or r_ad == 0) else 0.0

    features = [
        1.0,  # Side (Blue)
        wr_deltas[0], wr_deltas[1], wr_deltas[2], wr_deltas[3], wr_deltas[4], mean_wr_delta,
        share_deltas[0], share_deltas[1], share_deltas[2], share_deltas[3], share_deltas[4], off_role_diff,
        lane_gd_deltas[0], lane_gd_deltas[1], lane_gd_deltas[2], lane_gd_deltas[3], lane_gd_deltas[4], total_gd_exp,
        lane_wr_residual_diff,
        team_synergy_diff,
        b_early - r_early,
        b_scaling - r_scaling,
        (b_dpm - r_dpm) / 100.0,
        (b_mitigated - r_mitigated) / 100.0,
        (b_towers - r_towers) / 200.0,
        b_jg_tempo - r_jg_tempo,
        r_div_penalty - b_div_penalty,
    ]
    return np.array(features, dtype=np.float32)


FEATURE_NAMES = [
    "side_blue",
    "wr_delta_top", "wr_delta_jng", "wr_delta_mid", "wr_delta_bot", "wr_delta_sup", "team_mean_wr_delta",
    "role_share_diff_top", "role_share_diff_jng", "role_share_diff_mid", "role_share_diff_bot", "role_share_diff_sup", "off_role_count_diff",
    "lane_gd15_top", "lane_gd15_jng", "lane_gd15_mid", "lane_gd15_bot", "lane_gd15_sup", "total_lane_gd15_exp",
    "lane_wr_residual_diff",
    "team_synergy_lift_diff",
    "early_tempo_diff",
    "late_scaling_diff",
    "dpm_diff",
    "frontline_mitigation_diff",
    "tower_push_diff",
    "jg_tempo_diff",
    "damage_diversity_diff",
]


def build_training_dataset(df: pd.DataFrame, profiles: dict, matchups: dict, synergies: dict) -> tuple[np.ndarray, np.ndarray]:
    """Builds the feature matrix X and target y for all complete games."""
    print("Building pre-game draft feature matrix...")
    
    # Pivot matches so each gameid has Blue and Red rosters and result
    grouped = df.groupby(["gameid", "side"])
    
    match_records = {}
    for (gid, side), g in grouped:
        if gid not in match_records:
            match_records[gid] = {}
        roster = {row["position"]: row["champion"] for _, row in g.iterrows()}
        match_records[gid][side] = roster
        if side == "Blue":
            match_records[gid]["result"] = int(g["result"].iloc[0])

    X_list = []
    y_list = []

    for gid, data in match_records.items():
        if "Blue" in data and "Red" in data and "result" in data:
            b_roster = data["Blue"]
            r_roster = data["Red"]
            if all(pos in b_roster for pos in ROLES) and all(pos in r_roster for pos in ROLES):
                feat = extract_game_feature_vector(b_roster, r_roster, profiles, matchups, synergies)
                X_list.append(feat)
                y_list.append(data["result"])

    X = np.vstack(X_list)
    y = np.array(y_list, dtype=np.int32)
    print(f"Constructed feature matrix: X={X.shape}, y={y.shape} (Blue winrate: {np.mean(y):.3%}).")
    return X, y


def train_and_evaluate(X: np.ndarray, y: np.ndarray) -> tuple[CalibratedClassifierCV, LogisticRegression]:
    """Trains an ensemble of HistGradientBoosting and calibrated LogisticRegression."""
    print("Evaluating models with 5-fold cross-validation...")
    kf = KFold(n_splits=5, shuffle=True, random_state=42)

    auc_scores = []
    brier_scores = []
    acc_scores = []

    for fold, (train_idx, val_idx) in enumerate(kf.split(X, y), 1):
        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        base_gbm = HistGradientBoostingClassifier(
            max_iter=120, max_leaf_nodes=24, min_samples_leaf=40,
            learning_rate=0.06, random_state=42
        )
        base_gbm.fit(X_train, y_train)
        probs = base_gbm.predict_proba(X_val)[:, 1]

        auc = roc_auc_score(y_val, probs)
        brier = brier_score_loss(y_val, probs)
        acc = accuracy_score(y_val, (probs >= 0.50).astype(int))
        auc_scores.append(auc)
        brier_scores.append(brier)
        acc_scores.append(acc)
        print(f"Fold {fold}: AUC = {auc:.4f}, Brier = {brier:.4f}, Accuracy = {acc:.4f}")

    print(f"Mean CV AUC: {np.mean(auc_scores):.4f} +/- {np.std(auc_scores):.4f}")
    print(f"Mean CV Brier Score: {np.mean(brier_scores):.4f}")
    print(f"Mean CV Accuracy: {np.mean(acc_scores):.4f}")

    # Train final calibrated models on full dataset
    print("Fitting final Calibrated HistGradientBoosting + Linear Attribution model on full dataset...")
    gbm = HistGradientBoostingClassifier(
        max_iter=150, max_leaf_nodes=28, min_samples_leaf=35,
        learning_rate=0.05, random_state=42
    )
    calibrated_gbm = CalibratedClassifierCV(estimator=gbm, method="isotonic", cv=3)
    calibrated_gbm.fit(X, y)

    # Standardized linear model for exact feature attributions
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    linear_head = LogisticRegression(C=0.1, max_iter=1000, solver="lbfgs")
    linear_head.fit(X_scaled, y)

    return calibrated_gbm, linear_head, scaler


def main():
    csv_paths = [
        "2025_LoL_esports_match_data_from_OraclesElixir.csv",
        "2026_LoL_esports_match_data_from_OraclesElixir.csv",
    ]
    df, match_results = load_raw_matches(csv_paths)
    profiles = compute_empirical_profiles(df)
    matchups, synergies = compute_empirical_counters_and_synergies(df)

    X, y = build_training_dataset(df, profiles, matchups, synergies)
    gbm_model, linear_model, scaler = train_and_evaluate(X, y)

    # Package artifact
    artifact = {
        "version": "1.0",
        "model": gbm_model,
        "attribution_model": linear_model,
        "scaler": scaler,
        "feature_names": FEATURE_NAMES,
        "profiles": profiles,
        "matchups": matchups,
        "synergies": synergies,
        "metrics": {
            "total_games": len(X),
            "blue_winrate": float(np.mean(y)),
        }
    }

    out_dir = "data"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "ml_draft_artifact.pkl")
    print(f"Serializing artifact to {out_path}...")
    with open(out_path, "wb") as f:
        pickle.dump(artifact, f, protocol=pickle.HIGHEST_PROTOCOL)

    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"Success! Artifact saved ({size_mb:.2f} MB).")


if __name__ == "__main__":
    main()
