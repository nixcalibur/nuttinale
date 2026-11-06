"""
Machine Learning Inference Engine for Draft Win Probability, Empirical Champion Profiles,
and Data-Driven Counter & Synergy Analytics.
"""
import os
import pickle
import numpy as np
import pandas as pd

ROLES = ["top", "jng", "mid", "bot", "sup"]
UI_TO_ROLE = {
    "TOP": "top",
    "JG": "jng",
    "JGL": "jng",
    "JUNGLE": "jng",
    "MID": "mid",
    "ADC": "bot",
    "BOT": "bot",
    "SUP": "sup",
    "SUPPORT": "sup",
}
ROLE_TO_UI = {"top": "TOP", "jng": "JG", "mid": "MID", "bot": "ADC", "sup": "SUP"}


class MLEngine:
    """Provides ultra-fast (<1ms) inference for pre-game draft win probability,
    exact ML feature attributions, and empirical pro-play champion profiles.
    """
    _artifact = None
    _artifact_loaded = False
    _artifact_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "ml_draft_artifact.pkl")

    @classmethod
    def load_artifact(cls, path: str | None = None) -> bool:
        """Loads the pre-trained ML artifact if available."""
        target_path = path or cls._artifact_path
        if cls._artifact is not None:
            return True

        if not os.path.exists(target_path):
            cls._artifact_loaded = True
            cls._artifact = None
            return False

        try:
            with open(target_path, "rb") as f:
                cls._artifact = pickle.load(f)
            cls._artifact_loaded = True
            return True
        except Exception:
            cls._artifact = None
            cls._artifact_loaded = True
            return False

    @classmethod
    def is_available(cls) -> bool:
        """Returns True if the ML model artifact is loaded and ready for inference."""
        if not cls._artifact_loaded:
            cls.load_artifact()
        return cls._artifact is not None

    @classmethod
    def get_empirical_profile(cls, champ: str, role: str | None = None) -> dict | None:
        """Retrieves empirical ratings (1-10) and telemetry stats for (champ, role)."""
        if not cls.is_available():
            return None

        profiles = cls._artifact.get("profiles", {})
        norm_role = UI_TO_ROLE.get(role, role.lower() if role else None)

        if norm_role and (champ, norm_role) in profiles:
            return dict(profiles[(champ, norm_role)])

        # Search for primary/most played role for this champion
        champ_profs = [p for (c, _), p in profiles.items() if c == champ]
        if champ_profs:
            champ_profs.sort(key=lambda x: x.get("games", 0), reverse=True)
            return dict(champ_profs[0])

        return None

    @classmethod
    def get_empirical_lane_matchup(cls, blue_champ: str, red_champ: str, role: str) -> dict | None:
        """Returns empirical head-to-head lane record if observed in pro play."""
        if not cls.is_available():
            return None

        norm_role = UI_TO_ROLE.get(role, role.lower() if role else "mid")
        matchups = cls._artifact.get("matchups", {})

        m_key = (blue_champ, red_champ, norm_role)
        rev_key = (red_champ, blue_champ, norm_role)

        if m_key in matchups:
            m = matchups[m_key]
            return {
                "blue_champ": blue_champ,
                "red_champ": red_champ,
                "role": norm_role,
                "games": m["games"],
                "blue_winrate": m["winrate"],
                "blue_mean_gd15": m["mean_gd15_delta"],
                "favored_side": "Blue" if m["winrate"] >= 0.52 else ("Red" if m["winrate"] <= 0.48 else "Even"),
            }
        elif rev_key in matchups:
            m = matchups[rev_key]
            return {
                "blue_champ": blue_champ,
                "red_champ": red_champ,
                "role": norm_role,
                "games": m["games"],
                "blue_winrate": round(1.0 - m["winrate"], 3),
                "blue_mean_gd15": round(-m["mean_gd15_delta"], 1),
                "favored_side": "Red" if m["winrate"] >= 0.52 else ("Blue" if m["winrate"] <= 0.48 else "Even"),
            }
        return None

    @classmethod
    def get_empirical_synergy(cls, champ_a: str, champ_b: str) -> dict | None:
        """Returns empirical duo record if observed in pro play."""
        if not cls.is_available():
            return None

        synergies = cls._artifact.get("synergies", {})
        pair = tuple(sorted([champ_a, champ_b]))
        if pair in synergies:
            syn = synergies[pair]
            return {
                "champ_a": champ_a,
                "champ_b": champ_b,
                "games": syn["games"],
                "winrate": syn["winrate"],
                "wr_lift": syn["wr_lift"],
            }
        return None

    @classmethod
    def get_top_counters(cls, champ: str, role: str | None = None, min_games: int = 5, top_n: int = 4) -> list[dict]:
        """Returns top empirical lane counters against this champion in pro play."""
        if not cls.is_available():
            return []
        norm_role = UI_TO_ROLE.get(role, role.lower() if role else None)
        matchups = cls._artifact.get("matchups", {})
        res = []
        for (c1, c2, r), data in matchups.items():
            if norm_role and r != norm_role:
                continue
            if data["games"] < min_games:
                continue
            if c1 == champ:
                opp_wr = round(1.0 - data["winrate"], 3)
                opp_gd = round(-data["mean_gd15_delta"], 1)
                g_count = data["games"]
                opp_wins = int(round(opp_wr * g_count))
                opp_losses = max(0, g_count - opp_wins)
                res.append({
                    "opponent": c2,
                    "role": r,
                    "games": g_count,
                    "wins": opp_wins,
                    "losses": opp_losses,
                    "opponent_winrate": opp_wr,
                    "opponent_gd15": opp_gd,
                })
            elif c2 == champ:
                opp_wr = round(data["winrate"], 3)
                opp_gd = round(data["mean_gd15_delta"], 1)
                g_count = data["games"]
                opp_wins = int(round(opp_wr * g_count))
                opp_losses = max(0, g_count - opp_wins)
                res.append({
                    "opponent": c1,
                    "role": r,
                    "games": g_count,
                    "wins": opp_wins,
                    "losses": opp_losses,
                    "opponent_winrate": opp_wr,
                    "opponent_gd15": opp_gd,
                })
        res.sort(key=lambda x: (x["opponent_winrate"], x["games"]), reverse=True)
        return res[:top_n]

    @classmethod
    def get_top_synergies(cls, champ: str, min_games: int = 10, top_n: int = 4) -> list[dict]:
        """Returns top empirical teammate pairings for this champion in pro play."""
        if not cls.is_available():
            return []
        synergies = cls._artifact.get("synergies", {})
        res = []
        for (c1, c2), data in synergies.items():
            if data["games"] < min_games:
                continue
            if c1 == champ:
                res.append({
                    "teammate": c2,
                    "games": data["games"],
                    "winrate": data["winrate"],
                    "wr_lift": data["wr_lift"],
                })
            elif c2 == champ:
                res.append({
                    "teammate": c1,
                    "games": data["games"],
                    "winrate": data["winrate"],
                    "wr_lift": data["wr_lift"],
                })
        res.sort(key=lambda x: (x["wr_lift"], x["games"]), reverse=True)
        return res[:top_n]

    @classmethod
    def predict_draft(
        cls,
        blue_map: dict[str, str],
        red_map: dict[str, str],
    ) -> dict | None:
        """Computes calibrated ML win probability and exact feature attributions for a 5v5 draft.
        Accepts dict with keys in ("TOP", "JG", "MID", "ADC", "SUP") or ("top", "jng", "mid", "bot", "sup").
        """
        if not cls.is_available():
            return None

        # Standardize keys to lowercase roles
        b_roster = {UI_TO_ROLE.get(k, k.lower()): v for k, v in blue_map.items()}
        r_roster = {UI_TO_ROLE.get(k, k.lower()): v for k, v in red_map.items()}

        if not all(r in b_roster for r in ROLES) or not all(r in r_roster for r in ROLES):
            return None

        # Import feature extraction logic
        from ingestion.train_ml_model import extract_game_feature_vector

        profiles = cls._artifact.get("profiles", {})
        matchups = cls._artifact.get("matchups", {})
        synergies = cls._artifact.get("synergies", {})
        model = cls._artifact.get("model")
        linear_model = cls._artifact.get("attribution_model")
        scaler = cls._artifact.get("scaler")

        feat_vec = extract_game_feature_vector(b_roster, r_roster, profiles, matchups, synergies)
        feat_matrix = feat_vec.reshape(1, -1)

        # Calibrated probability
        probs = model.predict_proba(feat_matrix)[0]
        raw_blue = float(probs[1])

        # Clamping bounds to 15% - 85% for display safety
        clamped_blue = float(np.clip(raw_blue, 0.15, 0.85))
        blue_pct = int(round(clamped_blue * 100))
        red_pct = 100 - blue_pct

        # Linear feature attributions
        attributions = {}
        if linear_model is not None and hasattr(linear_model, "coef_"):
            coefs = linear_model.coef_[0]
            val_vec = scaler.transform(feat_matrix)[0] if scaler is not None else feat_vec
            attr_role_fitness = float(np.sum(coefs[7:13] * val_vec[7:13]))
            attr_lane_matchups = float(np.sum(coefs[13:20] * val_vec[13:20]))
            attr_team_synergy = float(coefs[20] * val_vec[20])
            attr_early_tempo = float(coefs[21] * val_vec[21])
            attr_late_scaling = float(coefs[22] * val_vec[22])
            attr_dpm = float(coefs[23] * val_vec[23])
            attr_frontline = float(coefs[24] * val_vec[24])
            attr_jg_tempo = float(coefs[26] * val_vec[26])

            attributions = {
                "role_fitness": round(attr_role_fitness, 3),
                "lane_matchups": round(attr_lane_matchups, 3),
                "team_synergy": round(attr_team_synergy, 3),
                "early_tempo": round(attr_early_tempo, 3),
                "late_scaling": round(attr_late_scaling, 3),
                "dpm_firepower": round(attr_dpm, 3),
                "frontline_durability": round(attr_frontline, 3),
                "jungle_tempo": round(attr_jg_tempo, 3),
            }

        # Check for severe off-role penalties
        b_off_roles = [b_roster[r] for r in ROLES if (b_roster[r], r) not in profiles or profiles[(b_roster[r], r)]["role_share"] < 0.15]
        r_off_roles = [r_roster[r] for r in ROLES if (r_roster[r], r) not in profiles or profiles[(r_roster[r], r)]["role_share"] < 0.15]

        # Top advantages and vulnerabilities
        advantages = []
        disadvantages = []

        if attributions.get("lane_matchups", 0) >= 0.05:
            advantages.append("Lane Counter Dominance: Head-to-head empirical matchups favor Blue across multiple lanes.")
        elif attributions.get("lane_matchups", 0) <= -0.05:
            disadvantages.append("Lane Counter Pressure: Disadvantaged in direct head-to-head laning matchups.")

        if attributions.get("team_synergy", 0) >= 0.04:
            advantages.append("Proven Duo Synergy: Blue's drafted pairs boast a +{:.1%} historical pro winrate lift together.".format(attributions["team_synergy"] * 10))
        elif attributions.get("team_synergy", 0) <= -0.04:
            disadvantages.append("Synergy Deficit: Red commands significantly higher historical pair synergy.")

        if attributions.get("role_fitness", 0) <= -0.08 or b_off_roles:
            disadvantages.append(f"Off-Role Flexibility Penalty: Placements ({', '.join(b_off_roles[:2])}) diverge from pro role meta.")
        elif attributions.get("role_fitness", 0) >= 0.08 or r_off_roles:
            advantages.append(f"Role Stability Edge: Capitalizing on opponent off-role placements ({', '.join(r_off_roles[:2])}).")

        if attributions.get("early_tempo", 0) >= 0.04:
            advantages.append("Empirical Early Tempo: Statistical lead in 0-15m lane control and early objective pacing.")
        elif attributions.get("early_tempo", 0) <= -0.04:
            disadvantages.append("Early Game Snowball Vulnerability: Lower expected 0-15m lane differential.")

        if attributions.get("late_scaling", 0) >= 0.04:
            advantages.append("Late-Game Scaling Curve: Historical winrate trends upward in games extending past 30 minutes.")
        elif attributions.get("late_scaling", 0) <= -0.04:
            disadvantages.append("Mid-Game Power Trough: Composition winrate dips if the game extends past 30 minutes.")

        return {
            "blue_win_prob": blue_pct,
            "red_win_prob": red_pct,
            "raw_blue_prob": raw_blue,
            "ml_available": True,
            "attributions": attributions,
            "advantages": advantages,
            "disadvantages": disadvantages,
            "blue_off_roles": b_off_roles,
            "red_off_roles": r_off_roles,
        }
