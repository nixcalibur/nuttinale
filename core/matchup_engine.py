"""Champion Relationship, Counter Mechanics, Lane & Jungle Priority, and Matchup Matrix Engine."""
from dataclasses import dataclass
import pandas as pd

# Extended tactical & mechanical profiles for common pro champions
# Scale 1-10 for comparative analytics:
# early_game: 0-15m power
# scaling: 25m+ ceiling
# lane_prio: waveclear, push tempo, first-to-move
# teamfight: 5v5 front-to-back & AOE power
# poke: long-range siege & poke
# side_lane: 1v1 sidelane duel & tower threat
# pick_threat: catch & single-target burst
# jg_clear_speed: 1-10 rating (10 = ~3:05, 5 = ~3:20)
# jg_clear_time: human-readable first-clear benchmark
# jg_early_prio: 1v1 river contest, invade tempo, scuttle control
# obj_burn: dragon/grubs/baron DPS speed
# damage_type: "AD", "AP", "Mixed", "Tank"
# tags: mechanic tags for counter & archetype rules

CHAMPION_EXTENDED_PROFILES: dict[str, dict] = {
    # ── Top Lane ──
    "Aatrox": {
        "early_game": 7, "scaling": 7, "lane_prio": 7, "teamfight": 9, "poke": 2, "side_lane": 7, "pick_threat": 5,
        "jg_clear_speed": 4, "jg_clear_time": "3:25+", "jg_early_prio": 5, "obj_burn": 6, "damage_type": "AD",
        "tags": ["dash_heavy", "drain_tank", "juggernaut", "aoe_cc"]
    },
    "Ambessa": {
        "early_game": 8, "scaling": 7, "lane_prio": 8, "teamfight": 7, "poke": 2, "side_lane": 9, "pick_threat": 8,
        "jg_clear_speed": 7, "jg_clear_time": "3:16", "jg_early_prio": 8, "obj_burn": 7, "damage_type": "AD",
        "tags": ["dash_heavy", "skirmisher", "duelist", "dive"]
    },
    "Camille": {
        "early_game": 5, "scaling": 9, "lane_prio": 5, "teamfight": 7, "poke": 1, "side_lane": 10, "pick_threat": 9,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 4, "obj_burn": 7, "damage_type": "AD",
        "tags": ["dash_heavy", "duelist", "true_damage", "single_lockdown", "diver"]
    },
    "Fiora": {
        "early_game": 6, "scaling": 9, "lane_prio": 6, "teamfight": 4, "poke": 1, "side_lane": 10, "pick_threat": 5,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 5, "obj_burn": 8, "damage_type": "AD",
        "tags": ["dash_heavy", "duelist", "true_damage", "tank_shred", "parry"]
    },
    "Gnar": {
        "early_game": 7, "scaling": 7, "lane_prio": 8, "teamfight": 8, "poke": 6, "side_lane": 7, "pick_threat": 6,
        "jg_clear_speed": 4, "jg_clear_time": "3:26", "jg_early_prio": 5, "obj_burn": 6, "damage_type": "AD",
        "tags": ["ranged_top", "wombo_combo", "aoe_cc", "tank"]
    },
    "Gwen": {
        "early_game": 5, "scaling": 10, "lane_prio": 6, "teamfight": 9, "poke": 2, "side_lane": 9, "pick_threat": 4,
        "jg_clear_speed": 6, "jg_clear_time": "3:20", "jg_early_prio": 4, "obj_burn": 9, "damage_type": "AP",
        "tags": ["tank_shred", "untargetable", "ap_carry", "duelist"]
    },
    "Jax": {
        "early_game": 6, "scaling": 9, "lane_prio": 6, "teamfight": 7, "poke": 1, "side_lane": 9, "pick_threat": 7,
        "jg_clear_speed": 6, "jg_clear_time": "3:20", "jg_early_prio": 6, "obj_burn": 8, "damage_type": "Mixed",
        "tags": ["duelist", "auto_attack_block", "dive", "split_push"]
    },
    "Jayce": {
        "early_game": 8, "scaling": 7, "lane_prio": 9, "teamfight": 6, "poke": 9, "side_lane": 7, "pick_threat": 6,
        "jg_clear_speed": 5, "jg_clear_time": "3:22", "jg_early_prio": 6, "obj_burn": 7, "damage_type": "AD",
        "tags": ["poke_artillery", "ranged_lane_bully", "dual_form"]
    },
    "Kennen": {
        "early_game": 7, "scaling": 7, "lane_prio": 8, "teamfight": 9, "poke": 5, "side_lane": 6, "pick_threat": 7,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 4, "obj_burn": 5, "damage_type": "AP",
        "tags": ["ranged_top", "wombo_combo", "aoe_cc", "dive"]
    },
    "K'Sante": {
        "early_game": 6, "scaling": 8, "lane_prio": 6, "teamfight": 8, "poke": 1, "side_lane": 8, "pick_threat": 8,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 5, "obj_burn": 6, "damage_type": "Tank",
        "tags": ["tank", "cc_immunity", "isolation", "duelist"]
    },
    "Ornn": {
        "early_game": 5, "scaling": 9, "lane_prio": 5, "teamfight": 10, "poke": 3, "side_lane": 4, "pick_threat": 6,
        "jg_clear_speed": 4, "jg_clear_time": "3:26", "jg_early_prio": 4, "obj_burn": 5, "damage_type": "Tank",
        "tags": ["tank", "wombo_combo", "projectile_ult", "item_upgrade", "brittle"]
    },
    "Renekton": {
        "early_game": 9, "scaling": 5, "lane_prio": 9, "teamfight": 6, "poke": 1, "side_lane": 6, "pick_threat": 8,
        "jg_clear_speed": 5, "jg_clear_time": "3:22", "jg_early_prio": 8, "obj_burn": 6, "damage_type": "AD",
        "tags": ["early_bully", "point_and_click_cc", "diver", "shield_break"]
    },
    "Rumble": {
        "early_game": 9, "scaling": 7, "lane_prio": 10, "teamfight": 9, "poke": 4, "side_lane": 5, "pick_threat": 4,
        "jg_clear_speed": 7, "jg_clear_time": "3:16", "jg_early_prio": 8, "obj_burn": 8, "damage_type": "AP",
        "tags": ["early_bully", "magic_shred", "wombo_combo", "aoe_zone"]
    },
    "Sion": {
        "early_game": 5, "scaling": 8, "lane_prio": 6, "teamfight": 8, "poke": 2, "side_lane": 7, "pick_threat": 5,
        "jg_clear_speed": 5, "jg_clear_time": "3:24", "jg_early_prio": 4, "obj_burn": 5, "damage_type": "Tank",
        "tags": ["tank", "infinite_scaling", "hullbreaker_split", "aoe_cc"]
    },
    "Twisted Fate": {
        "early_game": 6, "scaling": 6, "lane_prio": 8, "teamfight": 5, "poke": 6, "side_lane": 8, "pick_threat": 9,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 3, "obj_burn": 5, "damage_type": "AP",
        "tags": ["global", "point_and_click_cc", "macro_push"]
    },

    # ── Jungle ──
    "Elise": {
        "early_game": 9, "scaling": 4, "lane_prio": 8, "teamfight": 4, "poke": 3, "side_lane": 3, "pick_threat": 9,
        "jg_clear_speed": 7, "jg_clear_time": "3:18", "jg_early_prio": 9, "obj_burn": 7, "damage_type": "AP",
        "tags": ["early_ganker", "tower_diver", "single_target_cc", "assassin"]
    },
    "Jarvan IV": {
        "early_game": 8, "scaling": 6, "lane_prio": 7, "teamfight": 9, "poke": 2, "side_lane": 3, "pick_threat": 8,
        "jg_clear_speed": 7, "jg_clear_time": "3:17", "jg_early_prio": 8, "obj_burn": 7, "damage_type": "AD",
        "tags": ["early_ganker", "cataclysm", "knockup_enabler", "engage"]
    },
    "Lee Sin": {
        "early_game": 9, "scaling": 5, "lane_prio": 8, "teamfight": 6, "poke": 2, "side_lane": 5, "pick_threat": 8,
        "jg_clear_speed": 7, "jg_clear_time": "3:17", "jg_early_prio": 9, "obj_burn": 7, "damage_type": "AD",
        "tags": ["dash_heavy", "early_skirmisher", "insec_kick", "invader"]
    },
    "Maokai": {
        "early_game": 6, "scaling": 8, "lane_prio": 6, "teamfight": 9, "poke": 4, "side_lane": 2, "pick_threat": 8,
        "jg_clear_speed": 8, "jg_clear_time": "3:14", "jg_early_prio": 6, "obj_burn": 6, "damage_type": "Tank",
        "tags": ["tank", "vision_control", "point_and_click_cc", "wide_engage"]
    },
    "Nidalee": {
        "early_game": 9, "scaling": 4, "lane_prio": 9, "teamfight": 4, "poke": 9, "side_lane": 4, "pick_threat": 7,
        "jg_clear_speed": 9, "jg_clear_time": "3:08", "jg_early_prio": 10, "obj_burn": 8, "damage_type": "AP",
        "tags": ["fast_clear", "invader", "poke_artillery", "early_skirmisher"]
    },
    "Nocturne": {
        "early_game": 7, "scaling": 6, "lane_prio": 7, "teamfight": 7, "poke": 1, "side_lane": 7, "pick_threat": 9,
        "jg_clear_speed": 9, "jg_clear_time": "3:10", "jg_early_prio": 7, "obj_burn": 7, "damage_type": "AD",
        "tags": ["fast_clear", "darkness", "spell_shield", "dive"]
    },
    "Poppy": {
        "early_game": 7, "scaling": 7, "lane_prio": 6, "teamfight": 8, "poke": 1, "side_lane": 5, "pick_threat": 7,
        "jg_clear_speed": 7, "jg_clear_time": "3:18", "jg_early_prio": 7, "obj_burn": 6, "damage_type": "Tank",
        "tags": ["anti_dash", "tank", "peel", "wall_stun"]
    },
    "Sejuani": {
        "early_game": 6, "scaling": 8, "lane_prio": 6, "teamfight": 9, "poke": 1, "side_lane": 3, "pick_threat": 8,
        "jg_clear_speed": 7, "jg_clear_time": "3:17", "jg_early_prio": 6, "obj_burn": 6, "damage_type": "Tank",
        "tags": ["tank", "melee_synergy", "hard_engage", "slow_immune"]
    },
    "Skarner": {
        "early_game": 7, "scaling": 8, "lane_prio": 7, "teamfight": 9, "poke": 2, "side_lane": 4, "pick_threat": 9,
        "jg_clear_speed": 8, "jg_clear_time": "3:14", "jg_early_prio": 7, "obj_burn": 7, "damage_type": "Tank",
        "tags": ["tank", "terrain_gank", "suppression", "aoe_cc"]
    },
    "Viego": {
        "early_game": 6, "scaling": 8, "lane_prio": 6, "teamfight": 8, "poke": 1, "side_lane": 7, "pick_threat": 7,
        "jg_clear_speed": 8, "jg_clear_time": "3:14", "jg_early_prio": 7, "obj_burn": 8, "damage_type": "AD",
        "tags": ["reset_hypercarry", "skirmisher", "stealth", "obj_shred"]
    },
    "Vi": {
        "early_game": 7, "scaling": 6, "lane_prio": 7, "teamfight": 8, "poke": 1, "side_lane": 4, "pick_threat": 10,
        "jg_clear_speed": 8, "jg_clear_time": "3:15", "jg_early_prio": 7, "obj_burn": 8, "damage_type": "AD",
        "tags": ["point_and_click_cc", "armor_shred", "diver", "burst"]
    },
    "Wukong": {
        "early_game": 7, "scaling": 8, "lane_prio": 7, "teamfight": 9, "poke": 1, "side_lane": 6, "pick_threat": 7,
        "jg_clear_speed": 7, "jg_clear_time": "3:17", "jg_early_prio": 7, "obj_burn": 7, "damage_type": "AD",
        "tags": ["wombo_combo", "armor_shred", "knockup_enabler", "stealth"]
    },
    "Xin Zhao": {
        "early_game": 8, "scaling": 6, "lane_prio": 8, "teamfight": 7, "poke": 1, "side_lane": 5, "pick_threat": 7,
        "jg_clear_speed": 7, "jg_clear_time": "3:18", "jg_early_prio": 9, "obj_burn": 7, "damage_type": "AD",
        "tags": ["early_skirmisher", "ranged_invulnerability", "diver", "knockup"]
    },

    # ── Mid Lane ──
    "Ahri": {
        "early_game": 7, "scaling": 7, "lane_prio": 8, "teamfight": 7, "poke": 5, "side_lane": 7, "pick_threat": 9,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 5, "obj_burn": 5, "damage_type": "AP",
        "tags": ["dash_heavy", "charm_pick", "roamer", "mobile_mage"]
    },
    "Akali": {
        "early_game": 5, "scaling": 8, "lane_prio": 4, "teamfight": 7, "poke": 1, "side_lane": 8, "pick_threat": 9,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 4, "obj_burn": 5, "damage_type": "AP",
        "tags": ["dash_heavy", "stealth_shroud", "assassin", "dive"]
    },
    "Aurora": {
        "early_game": 7, "scaling": 8, "lane_prio": 8, "teamfight": 9, "poke": 4, "side_lane": 7, "pick_threat": 8,
        "jg_clear_speed": 5, "jg_clear_time": "3:24", "jg_early_prio": 6, "obj_burn": 6, "damage_type": "AP",
        "tags": ["arena_trap", "mobile_mage", "wombo_combo", "stealth"]
    },
    "Azir": {
        "early_game": 5, "scaling": 10, "lane_prio": 7, "teamfight": 10, "poke": 6, "side_lane": 8, "pick_threat": 7,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 4, "obj_burn": 9, "damage_type": "AP",
        "tags": ["hypercarry", "shurima_shuffle", "anti_dash_wall", "dps_mage"]
    },
    "Corki": {
        "early_game": 6, "scaling": 9, "lane_prio": 7, "teamfight": 8, "poke": 9, "side_lane": 6, "pick_threat": 5,
        "jg_clear_speed": 5, "jg_clear_time": "3:25", "jg_early_prio": 5, "obj_burn": 8, "damage_type": "AD",
        "tags": ["poke_artillery", "armor_shred", "package_engage", "dps_carry"]
    },
    "Hwei": {
        "early_game": 7, "scaling": 9, "lane_prio": 9, "teamfight": 9, "poke": 9, "side_lane": 5, "pick_threat": 7,
        "jg_clear_speed": 5, "jg_clear_time": "3:24", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AP",
        "tags": ["poke_artillery", "waveclear_king", "aoe_control", "versatile_mage"]
    },
    "LeBlanc": {
        "early_game": 8, "scaling": 6, "lane_prio": 7, "teamfight": 5, "poke": 6, "side_lane": 7, "pick_threat": 10,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 6, "obj_burn": 4, "damage_type": "AP",
        "tags": ["dash_heavy", "single_burst", "roamer", "assassin"]
    },
    "Orianna": {
        "early_game": 7, "scaling": 9, "lane_prio": 8, "teamfight": 10, "poke": 7, "side_lane": 5, "pick_threat": 6,
        "jg_clear_speed": 5, "jg_clear_time": "3:24", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AP",
        "tags": ["shockwave", "ball_delivery_synergy", "waveclear", "control_mage"]
    },
    "Sylas": {
        "early_game": 6, "scaling": 8, "lane_prio": 5, "teamfight": 8, "poke": 2, "side_lane": 8, "pick_threat": 8,
        "jg_clear_speed": 5, "jg_clear_time": "3:24", "jg_early_prio": 6, "obj_burn": 6, "damage_type": "AP",
        "tags": ["ult_hijack", "dash_heavy", "skirmisher", "burst_heal"]
    },
    "Syndra": {
        "early_game": 7, "scaling": 9, "lane_prio": 8, "teamfight": 8, "poke": 7, "side_lane": 5, "pick_threat": 9,
        "jg_clear_speed": 4, "jg_clear_time": "3:26", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AP",
        "tags": ["burst_mage", "long_range_stun", "splatter", "execute"]
    },
    "Taliyah": {
        "early_game": 7, "scaling": 8, "lane_prio": 9, "teamfight": 8, "poke": 6, "side_lane": 7, "pick_threat": 8,
        "jg_clear_speed": 8, "jg_clear_time": "3:14", "jg_early_prio": 7, "obj_burn": 8, "damage_type": "AP",
        "tags": ["anti_dash", "wall_roam", "waveclear_king", "dps_mage"]
    },
    "Tristana": {
        "early_game": 8, "scaling": 9, "lane_prio": 9, "teamfight": 8, "poke": 2, "side_lane": 9, "pick_threat": 6,
        "jg_clear_speed": 4, "jg_clear_time": "3:27", "jg_early_prio": 6, "obj_burn": 9, "damage_type": "AD",
        "tags": ["turret_melter", "reset_jump", "hypercarry", "push_lane"]
    },
    "Viktor": {
        "early_game": 6, "scaling": 9, "lane_prio": 8, "teamfight": 9, "poke": 7, "side_lane": 5, "pick_threat": 5,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 4, "obj_burn": 7, "damage_type": "AP",
        "tags": ["waveclear_king", "gravity_zone", "dps_mage", "scaling"]
    },
    "Yone": {
        "early_game": 6, "scaling": 9, "lane_prio": 6, "teamfight": 9, "poke": 1, "side_lane": 9, "pick_threat": 8,
        "jg_clear_speed": 5, "jg_clear_time": "3:22", "jg_early_prio": 6, "obj_burn": 8, "damage_type": "Mixed",
        "tags": ["dash_heavy", "wombo_combo", "true_damage", "duelist"]
    },
    "Zoe": {
        "early_game": 8, "scaling": 6, "lane_prio": 8, "teamfight": 5, "poke": 10, "side_lane": 4, "pick_threat": 10,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 6, "obj_burn": 5, "damage_type": "AP",
        "tags": ["poke_artillery", "sleep_bubble", "single_burst", "pick"]
    },

    # ── Bot Lane (ADC) ──
    "Aphelios": {
        "early_game": 5, "scaling": 10, "lane_prio": 6, "teamfight": 10, "poke": 5, "side_lane": 3, "pick_threat": 7,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 3, "obj_burn": 9, "damage_type": "AD",
        "tags": ["immobile_carry", "hypercarry", "infernum_wombo", "graviton_root"]
    },
    "Ashe": {
        "early_game": 8, "scaling": 6, "lane_prio": 9, "teamfight": 7, "poke": 7, "side_lane": 4, "pick_threat": 9,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 4, "obj_burn": 7, "damage_type": "AD",
        "tags": ["global_arrow", "vision_hawk", "constant_slow", "lane_bully"]
    },
    "Caitlyn": {
        "early_game": 9, "scaling": 8, "lane_prio": 10, "teamfight": 7, "poke": 9, "side_lane": 5, "pick_threat": 7,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AD",
        "tags": ["range_king", "trap_zone", "lane_bully", "tower_siege"]
    },
    "Ezreal": {
        "early_game": 7, "scaling": 7, "lane_prio": 6, "teamfight": 7, "poke": 9, "side_lane": 6, "pick_threat": 5,
        "jg_clear_speed": 4, "jg_clear_time": "3:26", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AD",
        "tags": ["mobile_carry", "poke_artillery", "safe_blind", "arcane_shift"]
    },
    "Jhin": {
        "early_game": 8, "scaling": 7, "lane_prio": 8, "teamfight": 7, "poke": 8, "side_lane": 3, "pick_threat": 9,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 4, "obj_burn": 5, "damage_type": "AD",
        "tags": ["curtain_call", "long_range_snare", "lane_bully", "execute"]
    },
    "Jinx": {
        "early_game": 5, "scaling": 10, "lane_prio": 7, "teamfight": 10, "poke": 6, "side_lane": 3, "pick_threat": 5,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 3, "obj_burn": 10, "damage_type": "AD",
        "tags": ["immobile_carry", "reset_passive", "hypercarry", "range_rockets"]
    },
    "Kai'Sa": {
        "early_game": 5, "scaling": 9, "lane_prio": 5, "teamfight": 9, "poke": 6, "side_lane": 7, "pick_threat": 8,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 4, "obj_burn": 9, "damage_type": "Mixed",
        "tags": ["dive_assassin", "plasma_shred", "self_peel", "mobile_carry"]
    },
    "Kalista": {
        "early_game": 10, "scaling": 5, "lane_prio": 10, "teamfight": 7, "poke": 1, "side_lane": 4, "pick_threat": 8,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 7, "obj_burn": 10, "damage_type": "AD",
        "tags": ["dash_heavy", "rend_smite", "fate_call", "lane_bully"]
    },
    "Lucian": {
        "early_game": 9, "scaling": 6, "lane_prio": 9, "teamfight": 7, "poke": 3, "side_lane": 6, "pick_threat": 7,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 7, "obj_burn": 8, "damage_type": "AD",
        "tags": ["dash_heavy", "burst_carry", "lane_bully", "culling"]
    },
    "Miss Fortune": {
        "early_game": 8, "scaling": 7, "lane_prio": 8, "teamfight": 9, "poke": 7, "side_lane": 3, "pick_threat": 6,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AD",
        "tags": ["bullet_time", "lane_bully", "projectile_ult", "wombo_combo"]
    },
    "Samira": {
        "early_game": 6, "scaling": 8, "lane_prio": 6, "teamfight": 9, "poke": 1, "side_lane": 5, "pick_threat": 7,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 5, "obj_burn": 7, "damage_type": "AD",
        "tags": ["dash_heavy", "blade_whirl", "projectile_block", "reset_hypercarry"]
    },
    "Varus": {
        "early_game": 9, "scaling": 7, "lane_prio": 9, "teamfight": 8, "poke": 9, "side_lane": 4, "pick_threat": 8,
        "jg_clear_speed": 4, "jg_clear_time": "3:27", "jg_early_prio": 5, "obj_burn": 8, "damage_type": "Mixed",
        "tags": ["immobile_carry", "chain_of_corruption", "poke_artillery", "blight_shred"]
    },
    "Xayah": {
        "early_game": 7, "scaling": 9, "lane_prio": 8, "teamfight": 9, "poke": 4, "side_lane": 5, "pick_threat": 6,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 5, "obj_burn": 8, "damage_type": "AD",
        "tags": ["feather_recall", "anti_dive", "untargetable", "hypercarry"]
    },
    "Ziggs": {
        "early_game": 7, "scaling": 8, "lane_prio": 10, "teamfight": 8, "poke": 10, "side_lane": 3, "pick_threat": 5,
        "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 4, "obj_burn": 8, "damage_type": "AP",
        "tags": ["poke_artillery", "satchel_execute", "waveclear_king", "tower_melter"]
    },

    # ── Support ──
    "Alistar": {
        "early_game": 7, "scaling": 7, "lane_prio": 5, "teamfight": 9, "poke": 1, "side_lane": 1, "pick_threat": 8,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 4, "obj_burn": 3, "damage_type": "Tank",
        "tags": ["hard_engage", "headbutt_pulverize", "tower_diver", "tank"]
    },
    "Bard": {
        "early_game": 6, "scaling": 8, "lane_prio": 6, "teamfight": 8, "poke": 5, "side_lane": 2, "pick_threat": 9,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 6, "obj_burn": 4, "damage_type": "AP",
        "tags": ["tempered_fate", "chime_roamer", "magical_journey", "pick"]
    },
    "Blitzcrank": {
        "early_game": 8, "scaling": 5, "lane_prio": 5, "teamfight": 6, "poke": 1, "side_lane": 1, "pick_threat": 10,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 7, "obj_burn": 3, "damage_type": "Tank",
        "tags": ["rocket_grab", "hook_threat", "shield_break", "pick"]
    },
    "Braum": {
        "early_game": 6, "scaling": 8, "lane_prio": 4, "teamfight": 9, "poke": 2, "side_lane": 1, "pick_threat": 6,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 4, "obj_burn": 3, "damage_type": "Tank",
        "tags": ["projectile_block", "unbreakable", "anti_dive", "tank", "peel"]
    },
    "Karma": {
        "early_game": 9, "scaling": 6, "lane_prio": 9, "teamfight": 7, "poke": 8, "side_lane": 2, "pick_threat": 6,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 6, "obj_burn": 5, "damage_type": "AP",
        "tags": ["lane_bully", "mantra_shield", "aoe_haste", "poke_artillery"]
    },
    "Leona": {
        "early_game": 8, "scaling": 6, "lane_prio": 5, "teamfight": 9, "poke": 1, "side_lane": 1, "pick_threat": 9,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 6, "obj_burn": 3, "damage_type": "Tank",
        "tags": ["hard_engage", "point_and_click_cc", "tank", "solar_flare"]
    },
    "Lulu": {
        "early_game": 7, "scaling": 9, "lane_prio": 7, "teamfight": 8, "poke": 5, "side_lane": 1, "pick_threat": 5,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 3, "obj_burn": 4, "damage_type": "AP",
        "tags": ["anti_assassin", "polymorph", "hypercarry_enabler", "wild_growth"]
    },
    "Nami": {
        "early_game": 8, "scaling": 6, "lane_prio": 8, "teamfight": 8, "poke": 6, "side_lane": 1, "pick_threat": 7,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 4, "obj_burn": 4, "damage_type": "AP",
        "tags": ["lane_bully", "lucian_enabler", "tidal_wave", "enchanter"]
    },
    "Nautilus": {
        "early_game": 8, "scaling": 6, "lane_prio": 6, "teamfight": 9, "poke": 1, "side_lane": 1, "pick_threat": 10,
        "jg_clear_speed": 4, "jg_clear_time": "3:26", "jg_early_prio": 6, "obj_burn": 4, "damage_type": "Tank",
        "tags": ["point_and_click_cc", "depth_charge", "hook_threat", "tank"]
    },
    "Rakan": {
        "early_game": 7, "scaling": 8, "lane_prio": 6, "teamfight": 10, "poke": 2, "side_lane": 1, "pick_threat": 9,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 5, "obj_burn": 4, "damage_type": "AP",
        "tags": ["dash_heavy", "wombo_combo", "charm_engage", "peel"]
    },
    "Rell": {
        "early_game": 7, "scaling": 8, "lane_prio": 6, "teamfight": 10, "poke": 1, "side_lane": 1, "pick_threat": 8,
        "jg_clear_speed": 5, "jg_clear_time": "3:24", "jg_early_prio": 5, "obj_burn": 5, "damage_type": "Tank",
        "tags": ["magnet_storm", "wombo_combo", "shield_break", "tank"]
    },
    "Renata Glasc": {
        "early_game": 7, "scaling": 8, "lane_prio": 7, "teamfight": 10, "poke": 4, "side_lane": 1, "pick_threat": 7,
        "jg_clear_speed": 2, "jg_clear_time": "3:35+", "jg_early_prio": 3, "obj_burn": 4, "damage_type": "AP",
        "tags": ["hostile_takeover", "anti_dive", "bailout_save", "disengage"]
    },
    "Tahm Kench": {
        "early_game": 7, "scaling": 8, "lane_prio": 6, "teamfight": 7, "poke": 3, "side_lane": 6, "pick_threat": 6,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 4, "obj_burn": 4, "damage_type": "Tank",
        "tags": ["devour_save", "tank", "anti_burst", "frontline"]
    },
    "Thresh": {
        "early_game": 8, "scaling": 7, "lane_prio": 6, "teamfight": 8, "poke": 2, "side_lane": 1, "pick_threat": 10,
        "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 6, "obj_burn": 4, "damage_type": "Support",
        "tags": ["death_sentence", "lantern_save", "flay_cancel", "versatile"]
    },
}

# Explicit curated competitive counter pairs:
# {attacker: {target: (strength 1-3, label, reason)}}
KNOWN_COUNTERS: dict[str, dict[str, tuple[int, str, str]]] = {
    "Poppy": {
        "Ahri": (3, "Anti-Dash Deny", "Poppy's Steadfast Presence (W) cancels Ahri's Spirit Rush dashes, shutting down her mobility."),
        "Lee Sin": (3, "Resonating Strike Deny", "Grounds and knocks up Lee Sin whenever he casts Q2 or W dash."),
        "Ambessa": (3, "Dash Suppression", "Completely neutralizes Ambessa's relentless combat dashing with W grounding."),
        "Kalista": (3, "Hop Interruption", "Halts Kalista's passive martial poise hops, severely impairing her kiting."),
        "Rakan": (3, "Grand Entrance Block", "Cancels Rakan's W knockup mid-dash, disarming his primary engage."),
        "LeBlanc": (3, "Distortion Deny", "Stops LeBlanc's W dash dead in its tracks."),
        "Gnar": (2, "Hop Interruption", "Blocks Mini Gnar's E hop to prevent disengage."),
    },
    "Braum": {
        "Ornn": (3, "Ram Ram Block", "Unbreakable (E) completely destroys Ornn's Call of the Forge God brittle ram."),
        "Miss Fortune": (3, "Bullet Time Negation", "Shield completely absorbs and negates Miss Fortune's channelled Bullet Time cone."),
        "Ezreal": (2, "Skillshot Barrier", "Intercepts Ezreal Mystic Shots and True Shot Barrage effortlessly."),
        "Nami": (2, "Tidal Wave Intercept", "Shield dissipates Nami's Tidal Wave engage."),
        "Varus": (2, "Chain of Corruption Block", "Intercepts Varus R root tendrils to protect teammates."),
    },
    "Sylas": {
        "Malphite": (3, "Unstoppable Force Theft", "Steals Malphite's game-changing ultimate with higher AP ratio and lower cooldown."),
        "Ornn": (3, "Forge God Theft", "Hijacks Call of the Forge God to initiate on Ornn's own backline."),
        "Alistar": (3, "Unbreakable Will Theft", "Gains 75% damage reduction from Alistar's R, becoming an unkillable AP bruiser."),
        "Gnar": (2, "GNAR! Theft", "Steals GNAR! for massive wall-stun flank angles."),
        "Ashe": (2, "Enchanted Arrow Theft", "Steals global arrow to initiate cross-map picks."),
    },
    "Fiora": {
        "Ornn": (3, "Percent Max HP Shred", "Duelist vital true damage melts Ornn's armor stack, while Riposte parries his brittle knockup."),
        "Sion": (3, "Decimating Smash Parry", "Effortlessly parries Sion's Q windup into a guaranteed stun."),
        "K'Sante": (2, "True Damage Piercing", "Bypasses all-out defenses with max health true damage."),
        "Sejuani": (2, "Permafrost Parry", "Riposte stuns Sejuani upon any Glacial Prison or E proc."),
    },
    "Gwen": {
        "Ornn": (3, "Snip Snip Tank Shred", "Thousand Cuts percent max HP magic damage obliterates Ornn in extended trades."),
        "Sion": (3, "Immunity & Shred", "Hallowed Mist avoids Sion CC while snips shred his massive health bar."),
        "K'Sante": (2, "Sustained True Damage", "Sustained true damage and healing overwhelms K'Sante in 1v1."),
        "Braum": (2, "Mist Piercing", "Hallowed Mist isolates Gwen from outside crowd control and poke."),
    },
    "Vi": {
        "Zeri": (3, "Undodgeable Lockdown", "Cease and Desist (R) is point-and-click and impossible for mobile carries to dodge."),
        "Ahri": (2, "Point-and-Click Dive", "Locks down Ahri through multiple Spirit Rush casts."),
        "LeBlanc": (2, "True Lock", "Forces LeBlanc into stasis/knockup before clone deception triggers."),
    },
    "Nautilus": {
        "Ahri": (2, "Depth Charge Pursuit", "Depth Charge tracks Ahri relentlessly through all dashes."),
        "Ezreal": (2, "Point-and-Click Suppression", "Forces out Arcane Shift and pins Ezreal down."),
        "Lucian": (2, "Point-and-Click Lockdown", "Stops Lucian from executing dash-heavy combos in teamfights."),
    },
    "Renekton": {
        "Yone": (3, "Early Lane Dominance", "Ruthless Predator emp-W bursts Yone through Spirit Form, destroying his early game."),
        "Yasuo": (3, "Point-and-Click Stun", "Stuns Yasuo instantly without allowing Wind Wall interaction."),
        "Akali": (2, "Fury Burst", "Out-trades Akali heavily before level 6 with slice-and-dice burst."),
    },
    "Caitlyn": {
        "Kai'Sa": (3, "Range Mismatch", "Outranges Kai'Sa by 125 range (650 vs 525), zoning her from minion waves and early CS."),
        "Samira": (3, "Zone Harass", "Zones Samira with traps and range, shutting down her early melee engages."),
        "Vayne": (3, "Early Lane Bully", "Heavily punishes short range with constant headshot harass and plates."),
    },
    "Renata Glasc": {
        "Kalista": (3, "Berserk Shred", "Hostile Takeover forces Kalista's rapid attack speed to shred her own allies."),
        "Jinx": (2, "Passive Turn", "Turns hypercarry attack speed into devastating friendly fire."),
        "Leona": (2, "Bailout & Disengage", "Handshake and Bailout counter Leona's all-in completely."),
    },
    "Taliyah": {
        "Lee Sin": (3, "Unraveled Earth Trap", "Lee Sin Q2 into E boulder minefield guarantees instant self-inflicted burst and stun."),
        "Ahri": (2, "Dash Minefield", "Punishes Spirit Rush with severe minefield damage."),
        "Wukong": (2, "Cyclone & Dash Trap", "Counters Wukong's E engage with Unraveled Earth."),
    },
    "Morgana": {
        "Leona": (3, "Black Shield Nullification", "Black Shield negates Leona's entire CC chain on priority carries."),
        "Nautilus": (3, "Hook & Ult Absorption", "Absorbs Dredge Line and Depth Charge completely."),
        "Blitzcrank": (3, "Spell Shield Reaction", "Instantly denies rocket grab with reactive spell shield."),
    },
    "Lulu": {
        "Zed": (3, "Polymorph Shut Down", "Neutralizes Death Mark with instant point-and-click Polymorph and Wild Growth knockup."),
        "Akali": (2, "Anti-Burst Peeling", "Shields and Polymorph shut down Akali's execute window."),
        "Nocturne": (2, "Paranoia Deny", "Polymorphs Nocturne upon landing, preventing fear tether."),
    },
    "Galio": {
        "LeBlanc": (3, "Magic Absorption", "Shield of Durand magic damage barrier and taunt shut down LeBlanc's dive."),
        "Ahri": (2, "AP Nullification", "Passive magic damage shield soaks charm burst effortlessly."),
    },
    "Tahm Kench": {
        "Vi": (3, "Devour Protection", "Devour completely swallows Vi's ult target, wasting her engage."),
        "Nautilus": (2, "Carries Saved", "Swallows allies targeted by Depth Charge to nullify follow-up CC."),
    },
}

# Intra-team synergies (Combos & Pairings)
KNOWN_SYNERGIES: list[tuple[str, str, str, str]] = [
    ("Orianna", "Jarvan IV", "Shockwave Ball Delivery", "Jarvan IV flags and drags ball carrier into Cataclysm for an unavoidable 5-man Shockwave."),
    ("Orianna", "Nocturne", "Paranoia Delivery", "Nocturne flies into backline with Orianna's ball attached, delivering instant Shockwave in darkness."),
    ("Orianna", "Wukong", "Cyclone Delivery", "Wukong stealths in and casts Cyclone while Orianna fires Shockwave on knocked-up targets."),
    ("Kalista", "Renata Glasc", "Fate's Call & Bailout", "Kalista pulls Renata in for safety or initiates with Fate's Call into instant Hostile Takeover."),
    ("Kalista", "Alistar", "Fate's Call Pulverize", "Kalista launches Alistar directly onto the backline for guaranteed Pulverize CC."),
    ("Lucian", "Nami", "Electrocute Lucian-Nami", "Nami's Tidecaller's Blessing on Lucian triggers instant triple-shot procs and devastating lane bursts."),
    ("Lucian", "Braum", "Instant Concussive Blows", "Lucian's double-shot passive instantly applies 2 stacks of Braum's passive stun."),
    ("Sejuani", "Renekton", "Instant Melee Permafrost", "Renekton's W applies 3 instant melee attacks, triggering Sejuani's Permafrost stun instantly."),
    ("Sejuani", "Yone", "Melee Stun Setup", "Yone's rapid melee strikes stack Sejuani passive in less than a second."),
    ("Xayah", "Rakan", "Lover's Leap Synergy", "Shared recall, bonus shield range, and guaranteed chain-CC lockup."),
    ("Jinx", "Lulu", "Hypercarry Machine Gun", "Whimsy attack speed + Pix bonus damage + Wild Growth peel turns Jinx into an unstoppable turret."),
    ("Yasuo", "Gragas", "Bask & Last Breath", "Gragas Explosive Cask sets up effortless multi-target Last Breath."),
    ("Nocturne", "Taliyah", "Darkness Wall Intercept", "Nocturne restricts vision while Taliyah walls off the retreat route for guaranteed kills."),
]


class MatchupEngine:
    """Computes comprehensive champion-to-champion counters, lane priority, jungle comparisons,
    and 10-dimension tactical matchups between Blue and Red drafts.
    """

    @classmethod
    def get_extended_profile(
        cls,
        champ: str,
        champ_roles: dict[str, tuple[str, ...]],
        stats_row: pd.Series | None = None,
    ) -> dict:
        """Retrieves or synthesizes extended profile attributes (1-10 scale) for any champion."""
        if champ in CHAMPION_EXTENDED_PROFILES:
            return dict(CHAMPION_EXTENDED_PROFILES[champ])

        # Check empirical ML profile before falling back to generic default
        try:
            from core.ml_engine import MLEngine
            emp = MLEngine.get_empirical_profile(champ)
            if emp:
                tags = ["pro_meta"]
                if emp.get("frontline", 0) >= 6:
                    tags.append("tank" if emp.get("frontline", 0) >= 8 else "bruiser")
                if emp.get("poke", 0) >= 7:
                    tags.append("poke")
                if emp.get("side_lane", 0) >= 7:
                    tags.append("split_push")
                if emp.get("teamfight", 0) >= 8:
                    tags.append("teamfight")
                return {
                    "early_game": emp["early_game"],
                    "scaling": emp["scaling"],
                    "lane_prio": emp["lane_prio"],
                    "teamfight": emp["teamfight"],
                    "poke": emp["poke"],
                    "side_lane": emp["side_lane"],
                    "pick_threat": emp["pick_threat"],
                    "jg_clear_speed": emp["jg_clear_speed"],
                    "jg_clear_time": emp["jg_clear_time"],
                    "jg_early_prio": emp["jg_early_prio"],
                    "obj_burn": emp["obj_burn"],
                    "damage_type": emp["damage_type"],
                    "tags": tags,
                    "empirical_games": emp["games"],
                    "empirical_wr": emp["adj_winrate"],
                }
        except Exception:
            pass

        roles = champ_roles.get(champ, ())
        primary = roles[0] if roles else "mid"

        defaults = {
            "top": {
                "early_game": 7, "scaling": 7, "lane_prio": 7, "teamfight": 8, "poke": 2, "side_lane": 8, "pick_threat": 5,
                "jg_clear_speed": 4, "jg_clear_time": "3:25+", "jg_early_prio": 5, "obj_burn": 6, "damage_type": "AD",
                "tags": ["duelist", "bruiser"]
            },
            "jng": {
                "early_game": 7, "scaling": 6, "lane_prio": 7, "teamfight": 7, "poke": 1, "side_lane": 4, "pick_threat": 7,
                "jg_clear_speed": 7, "jg_clear_time": "3:17", "jg_early_prio": 7, "obj_burn": 7, "damage_type": "AD",
                "tags": ["early_skirmisher", "ganker"]
            },
            "mid": {
                "early_game": 6, "scaling": 8, "lane_prio": 8, "teamfight": 8, "poke": 6, "side_lane": 6, "pick_threat": 7,
                "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 5, "obj_burn": 6, "damage_type": "AP",
                "tags": ["waveclear", "mage"]
            },
            "bot": {
                "early_game": 6, "scaling": 9, "lane_prio": 7, "teamfight": 9, "poke": 5, "side_lane": 4, "pick_threat": 6,
                "jg_clear_speed": 4, "jg_clear_time": "3:28", "jg_early_prio": 4, "obj_burn": 8, "damage_type": "AD",
                "tags": ["marksman", "hypercarry"]
            },
            "sup": {
                "early_game": 7, "scaling": 7, "lane_prio": 6, "teamfight": 8, "poke": 3, "side_lane": 1, "pick_threat": 8,
                "jg_clear_speed": 3, "jg_clear_time": "3:30+", "jg_early_prio": 5, "obj_burn": 4, "damage_type": "Tank",
                "tags": ["support", "peel"]
            },
        }
        prof = dict(defaults.get(primary, defaults["mid"]))

        # Fine-tune with statistical signals if available
        if stats_row is not None:
            gd15 = float(stats_row.get("avg_gd15", 0.0))
            dpm = float(stats_row.get("avg_dpm", 500.0))
            if gd15 >= 150:
                prof["early_game"] = min(10, prof["early_game"] + 1)
                prof["lane_prio"] = min(10, prof["lane_prio"] + 1)
            elif gd15 <= -150:
                prof["early_game"] = max(2, prof["early_game"] - 1)
                prof["lane_prio"] = max(2, prof["lane_prio"] - 1)

            if dpm >= 700:
                prof["scaling"] = min(10, prof["scaling"] + 1)
                prof["teamfight"] = min(10, prof["teamfight"] + 1)

        return prof

    @classmethod
    def analyze_relationships(
        cls,
        blue_picks: list[str],
        red_picks: list[str],
        blue_roles: dict[str, str] | None = None,
        red_roles: dict[str, str] | None = None,
        stats_df: pd.DataFrame | None = None,
        drafts_df: pd.DataFrame | None = None,
        champ_roles: dict[str, tuple[str, ...]] | None = None,
    ) -> dict:
        """Evaluates complete champion relationship web, direct lane matchups, jungle dynamics,
        and 10-dimension tactical and scaling matrix.
        """
        champ_roles = champ_roles or {}
        role_keys = ["TOP", "JG", "MID", "ADC", "SUP"]

        def _stats_map(c: str) -> pd.Series | None:
            if stats_df is not None and not stats_df.empty and "champion" in stats_df.columns:
                sub = stats_df[stats_df["champion"] == c]
                if not sub.empty:
                    return sub.iloc[0]
            return None

        # Build ordered node lists
        blue_ordered = [blue_roles.get(r, "") if blue_roles else (blue_picks[i] if i < len(blue_picks) else "") for i, r in enumerate(role_keys)]
        red_ordered = [red_roles.get(r, "") if red_roles else (red_picks[i] if i < len(red_picks) else "") for i, r in enumerate(role_keys)]

        blue_nodes = []
        for r_name, champ in zip(role_keys, blue_ordered):
            if champ:
                prof = cls.get_extended_profile(champ, champ_roles, _stats_map(champ))
                blue_nodes.append({
                    "role": r_name,
                    "champion": champ,
                    "side": "Blue",
                    "damage_type": prof["damage_type"],
                    "profile": prof,
                })

        red_nodes = []
        for r_name, champ in zip(role_keys, red_ordered):
            if champ:
                prof = cls.get_extended_profile(champ, champ_roles, _stats_map(champ))
                red_nodes.append({
                    "role": r_name,
                    "champion": champ,
                    "side": "Red",
                    "damage_type": prof["damage_type"],
                    "profile": prof,
                })

        # ── 1. Counter Edges (Directed Links) ──
        counter_edges = []
        all_blue_champs = [n["champion"] for n in blue_nodes]
        all_red_champs = [n["champion"] for n in red_nodes]

        # Check explicit curated counters
        for b_node in blue_nodes:
            b_c = b_node["champion"]
            if b_c in KNOWN_COUNTERS:
                for r_c, (strength, label, reason) in KNOWN_COUNTERS[b_c].items():
                    if r_c in all_red_champs:
                        r_node = next(n for n in red_nodes if n["champion"] == r_c)
                        is_lane = b_node["role"] == r_node["role"]
                        counter_edges.append({
                            "source": b_c,
                            "target": r_c,
                            "favored_side": "Blue",
                            "source_role": b_node["role"],
                            "target_role": r_node["role"],
                            "is_lane": is_lane,
                            "strength": strength,
                            "label": label,
                            "reason": reason,
                        })

        for r_node in red_nodes:
            r_c = r_node["champion"]
            if r_c in KNOWN_COUNTERS:
                for b_c, (strength, label, reason) in KNOWN_COUNTERS[r_c].items():
                    if b_c in all_blue_champs:
                        b_node = next(n for n in blue_nodes if n["champion"] == b_c)
                        is_lane = r_node["role"] == b_node["role"]
                        counter_edges.append({
                            "source": r_c,
                            "target": b_c,
                            "favored_side": "Red",
                            "source_role": r_node["role"],
                            "target_role": b_node["role"],
                            "is_lane": is_lane,
                            "strength": strength,
                            "label": label,
                            "reason": reason,
                        })

        # Archetype rules (e.g. Anti-Dash vs Dash Heavy, Tank Shred vs Tank)
        for b_node in blue_nodes:
            for r_node in red_nodes:
                b_c, r_c = b_node["champion"], r_node["champion"]
                b_p, r_p = b_node["profile"], r_node["profile"]
                b_tags, r_tags = set(b_p.get("tags", [])), set(r_p.get("tags", []))

                # Already explicitly covered?
                existing = any(
                    (e["source"] == b_c and e["target"] == r_c) or (e["source"] == r_c and e["target"] == b_c)
                    for e in counter_edges
                )
                if existing:
                    continue

                # Anti-dash vs Dash Heavy
                if "anti_dash" in b_tags and "dash_heavy" in r_tags:
                    counter_edges.append({
                        "source": b_c, "target": r_c, "favored_side": "Blue",
                        "source_role": b_node["role"], "target_role": r_node["role"],
                        "is_lane": b_node["role"] == r_node["role"], "strength": 2,
                        "label": "Anti-Dash Grounding",
                        "reason": f"{b_c}'s anti-dash toolkit counters {r_c}'s reliance on mobility spells."
                    })
                elif "anti_dash" in r_tags and "dash_heavy" in b_tags:
                    counter_edges.append({
                        "source": r_c, "target": b_c, "favored_side": "Red",
                        "source_role": r_node["role"], "target_role": b_node["role"],
                        "is_lane": b_node["role"] == r_node["role"], "strength": 2,
                        "label": "Anti-Dash Grounding",
                        "reason": f"{r_c}'s anti-dash toolkit counters {b_c}'s reliance on mobility spells."
                    })

                # Tank Shred vs Tank
                elif "tank_shred" in b_tags and "tank" in r_tags:
                    counter_edges.append({
                        "source": b_c, "target": r_c, "favored_side": "Blue",
                        "source_role": b_node["role"], "target_role": r_node["role"],
                        "is_lane": b_node["role"] == r_node["role"], "strength": 2,
                        "label": "Tank Shred",
                        "reason": f"{b_c} deals percent max HP / true damage that bypasses {r_c}'s armor and magic resist."
                    })
                elif "tank_shred" in r_tags and "tank" in b_tags:
                    counter_edges.append({
                        "source": r_c, "target": b_c, "favored_side": "Red",
                        "source_role": r_node["role"], "target_role": b_node["role"],
                        "is_lane": b_node["role"] == r_node["role"], "strength": 2,
                        "label": "Tank Shred",
                        "reason": f"{r_c} deals percent max HP / true damage that bypasses {b_c}'s armor and magic resist."
                    })

                # Lane Range Mismatch (if same lane and range delta high)
                elif b_node["role"] == r_node["role"] and b_p.get("poke", 0) >= 8 and r_p.get("poke", 0) <= 2:
                    counter_edges.append({
                        "source": b_c, "target": r_c, "favored_side": "Blue",
                        "source_role": b_node["role"], "target_role": r_node["role"],
                        "is_lane": True, "strength": 1,
                        "label": "Range & Siege Advantage",
                        "reason": f"{b_c} heavily outranges {r_c} in lane, allowing free harassment and minion wave control."
                    })
                elif b_node["role"] == r_node["role"] and r_p.get("poke", 0) >= 8 and b_p.get("poke", 0) <= 2:
                    counter_edges.append({
                        "source": r_c, "target": b_c, "favored_side": "Red",
                        "source_role": r_node["role"], "target_role": b_node["role"],
                        "is_lane": True, "strength": 1,
                        "label": "Range & Siege Advantage",
                        "reason": f"{r_c} heavily outranges {b_c} in lane, allowing free harassment and minion wave control."
                    })

        # Empirical pro counters from ML dataset
        try:
            from core.ml_engine import MLEngine
            for b_node in blue_nodes:
                for r_node in red_nodes:
                    b_c, r_c = b_node["champion"], r_node["champion"]
                    existing = any(
                        (e["source"] == b_c and e["target"] == r_c) or (e["source"] == r_c and e["target"] == b_c)
                        for e in counter_edges
                    )
                    if existing:
                        continue
                    m_emp = MLEngine.get_empirical_lane_matchup(b_c, r_c, b_node["role"])
                    if m_emp and m_emp["games"] >= 5:
                        if m_emp["blue_winrate"] >= 0.60 or m_emp["blue_mean_gd15"] >= 250:
                            counter_edges.append({
                                "source": b_c, "target": r_c, "favored_side": "Blue",
                                "source_role": b_node["role"], "target_role": r_node["role"],
                                "is_lane": b_node["role"] == r_node["role"], "strength": 2,
                                "label": "Empirical Pro Edge",
                                "reason": f"Holds a {m_emp['blue_winrate']:.0%} pro winrate and {m_emp['blue_mean_gd15']:+.0f} GD@15 across {m_emp['games']} pro matches.",
                            })
                        elif m_emp["blue_winrate"] <= 0.40 or m_emp["blue_mean_gd15"] <= -250:
                            counter_edges.append({
                                "source": r_c, "target": b_c, "favored_side": "Red",
                                "source_role": r_node["role"], "target_role": b_node["role"],
                                "is_lane": b_node["role"] == r_node["role"], "strength": 2,
                                "label": "Empirical Pro Edge",
                                "reason": f"Holds a {1.0 - m_emp['blue_winrate']:.0%} pro winrate and {-m_emp['blue_mean_gd15']:+.0f} GD@15 across {m_emp['games']} pro matches.",
                            })
        except Exception:
            pass

        # ── 2. Team Synergy Edges ──
        synergy_edges = []
        for c1, c2, label, reason in KNOWN_SYNERGIES:
            if c1 in all_blue_champs and c2 in all_blue_champs:
                synergy_edges.append({
                    "champ_a": c1, "champ_b": c2, "side": "Blue",
                    "label": label, "reason": reason,
                })
            if c1 in all_red_champs and c2 in all_red_champs:
                synergy_edges.append({
                    "champ_a": c1, "champ_b": c2, "side": "Red",
                    "label": label, "reason": reason,
                })

        # Empirical pro synergies from ML dataset
        try:
            from core.ml_engine import MLEngine
            for nodes, side in [(blue_nodes, "Blue"), (red_nodes, "Red")]:
                for i in range(len(nodes)):
                    for j in range(i + 1, len(nodes)):
                        c1, c2 = nodes[i]["champion"], nodes[j]["champion"]
                        existing = any(
                            (s["champ_a"] == c1 and s["champ_b"] == c2) or (s["champ_a"] == c2 and s["champ_b"] == c1)
                            for s in synergy_edges
                        )
                        if existing:
                            continue
                        syn = MLEngine.get_empirical_synergy(c1, c2)
                        if syn and syn["games"] >= 8 and syn["wr_lift"] >= 0.05:
                            synergy_edges.append({
                                "champ_a": c1, "champ_b": c2, "side": side,
                                "label": "Empirical Duo Synergy",
                                "reason": f"Pair records a {syn['winrate']:.0%} pro winrate (+{syn['wr_lift']*100:.1f}% lift) across {syn['games']} games.",
                            })
        except Exception:
            pass

        # ── 3. Role-by-Role Matchups (TOP, JG, MID, ADC, SUP) ──
        lane_matchups = []
        for r_name in role_keys:
            b_n = next((n for n in blue_nodes if n["role"] == r_name), None)
            r_n = next((n for n in red_nodes if n["role"] == r_name), None)
            if not b_n or not r_n:
                continue

            b_c, r_c = b_n["champion"], r_n["champion"]
            b_p, r_p = b_n["profile"], r_n["profile"]

            # Lane Prio
            prio_diff = b_p.get("lane_prio", 5) - r_p.get("lane_prio", 5)
            if prio_diff > 0:
                prio_winner = "Blue"
                prio_desc = f"{b_c} holds early push tempo and first-move advantage over {r_c}."
            elif prio_diff < 0:
                prio_winner = "Red"
                prio_desc = f"{r_c} holds early push tempo and first-move advantage over {b_c}."
            else:
                prio_winner = "Even"
                prio_desc = f"Even waveclear matchup between {b_c} and {r_c}; tempo determined by jungle intervention."

            # Early 1v1 / 2v2 Laning Edge
            early_diff = b_p.get("early_game", 5) - r_p.get("early_game", 5)
            if early_diff > 0:
                early_winner = "Blue"
                early_desc = f"{b_c} possesses stronger trade patterns in the 0–15m laning phase."
            elif early_diff < 0:
                early_winner = "Red"
                early_desc = f"{r_c} possesses stronger trade patterns in the 0–15m laning phase."
            else:
                early_winner = "Even"
                early_desc = "Even early trade potency."

            # Sidelane vs Teamfight
            side_diff = b_p.get("side_lane", 5) - r_p.get("side_lane", 5)
            tf_diff = b_p.get("teamfight", 5) - r_p.get("teamfight", 5)
            if side_diff > 1:
                mid_late_desc = f"{b_c} outperforms in 1v1 sidelane split-pushing."
            elif side_diff < -1:
                mid_late_desc = f"{r_c} outperforms in 1v1 sidelane split-pushing."
            elif tf_diff > 1:
                mid_late_desc = f"{b_c} provides greater 5v5 teamfight impact."
            elif tf_diff < -1:
                mid_late_desc = f"{r_c} provides greater 5v5 teamfight impact."
            else:
                mid_late_desc = "Balanced transition into mid and late game."

            matchup_item = {
                "role": r_name,
                "blue_champion": b_c,
                "red_champion": r_c,
                "lane_prio_winner": prio_winner,
                "lane_prio_desc": prio_desc,
                "early_winner": early_winner,
                "early_desc": early_desc,
                "mid_late_desc": mid_late_desc,
            }

            try:
                from core.ml_engine import MLEngine
                m_emp = MLEngine.get_empirical_lane_matchup(b_c, r_c, r_name)
                if m_emp and m_emp["games"] >= 3:
                    matchup_item["empirical_record"] = f"{m_emp['games']} Pro Matches ({m_emp['blue_winrate']:.0%} Blue WR, {m_emp['blue_mean_gd15']:+.0f} GD@15)"
            except Exception:
                pass

            # Special metrics for Jungle
            if r_name == "JG":
                b_clear_spd = b_p.get("jg_clear_speed", 7)
                r_clear_spd = r_p.get("jg_clear_speed", 7)
                b_clear_str = b_p.get("jg_clear_time", "3:18")
                r_clear_str = r_p.get("jg_clear_time", "3:18")

                if b_clear_spd > r_clear_spd:
                    clear_winner = "Blue"
                    clear_desc = f"{b_c} clears camps faster ({b_clear_str} vs {r_clear_str}), reaching river first."
                elif r_clear_spd > b_clear_spd:
                    clear_winner = "Red"
                    clear_desc = f"{r_c} clears camps faster ({r_clear_str} vs {b_clear_str}), reaching river first."
                else:
                    clear_winner = "Even"
                    clear_desc = f"Synchronized clear speeds (~{b_clear_str}); paths will clash simultaneously."

                b_jg_prio = b_p.get("jg_early_prio", 7)
                r_jg_prio = r_p.get("jg_early_prio", 7)
                if b_jg_prio > r_jg_prio:
                    jg_prio_winner = "Blue"
                    jg_prio_desc = f"{b_c} wins 1v1 duel in river / scuttle contests."
                elif r_jg_prio > b_jg_prio:
                    jg_prio_winner = "Red"
                    jg_prio_desc = f"{r_c} wins 1v1 duel in river / scuttle contests."
                else:
                    jg_prio_winner = "Even"
                    jg_prio_desc = "Equal 1v1 duel strength in river; requires lane priority to contest."

                matchup_item["clear_winner"] = clear_winner
                matchup_item["clear_desc"] = clear_desc
                matchup_item["blue_clear_time"] = b_clear_str
                matchup_item["red_clear_time"] = r_clear_str
                matchup_item["jg_prio_winner"] = jg_prio_winner
                matchup_item["jg_prio_desc"] = jg_prio_desc

            lane_matchups.append(matchup_item)

        # ── 4. Ten Tactical & Scaling Dimension Comparisons ──
        dim_defs = [
            ("early_game", "Early Game Tempo (0–15m)", "Early laning dominance, 2v2/3v3 river skirmish control, and first dragon/Grubs setup."),
            ("scaling", "Late-Game Scaling (25m+)", "Ceiling in full item builds, late-game teamfight hypercarries, and death-timer leverage."),
            ("lane_prio", "Early Lane Priority", "Collective waveclear, range advantage, and first-to-move roam tempo across lanes."),
            ("jg_clear_speed", "Jungle Clearing Tempo", "Full-clear speed benchmark, camp sequence timing, and first-to-river readiness."),
            ("jg_early_prio", "Jungle Early Priority", "1v1 river dueling, Scuttle Crab contest strength, and counter-invade threat."),
            ("teamfight", "5v5 Teamfight Power", "Coordinated front-to-back engage, layered AOE crowd control, and backline protection."),
            ("poke", "Poke & Siege Range", "Long-range health attrition before neutral objectives and siege wave pushback."),
            ("side_lane", "1-3-1 Side Laning", "Split-push dueling, sidelane turret pressure, and map-stretching leverage."),
            ("pick_threat", "Pick & Catch Potential", "Point-and-click or long-range isolation CC to delete out-of-position targets."),
            ("obj_burn", "Objective Burn & DPS", "Sustained damage output against neutral bosses (Grubs, Dragons, Baron Nashor)."),
        ]

        dimensions = []
        for key, name, desc in dim_defs:
            if key in ("jg_clear_speed", "jg_early_prio"):
                # Jungle only
                b_val = next((n["profile"].get(key, 7) for n in blue_nodes if n["role"] == "JG"), 7)
                r_val = next((n["profile"].get(key, 7) for n in red_nodes if n["role"] == "JG"), 7)
            else:
                b_val = sum(n["profile"].get(key, 5) for n in blue_nodes)
                r_val = sum(n["profile"].get(key, 5) for n in red_nodes)

            diff = b_val - r_val
            if diff > 0:
                winner = "Blue"
                b_contribs = sorted(blue_nodes, key=lambda n: n["profile"].get(key, 0), reverse=True)
                top_str = ", ".join(n["champion"] for n in b_contribs[:2])
                verdict = f"Blue leads ({b_val} vs {r_val}) led by {top_str}."
            elif diff < 0:
                winner = "Red"
                r_contribs = sorted(red_nodes, key=lambda n: n["profile"].get(key, 0), reverse=True)
                top_str = ", ".join(n["champion"] for n in r_contribs[:2])
                verdict = f"Red leads ({r_val} vs {b_val}) led by {top_str}."
            else:
                winner = "Even"
                verdict = f"Evenly matched ({b_val} vs {r_val})."

            dimensions.append({
                "key": key,
                "name": name,
                "desc": desc,
                "blue_score": b_val,
                "red_score": r_val,
                "winner": winner,
                "diff": abs(diff),
                "verdict": verdict,
            })

        # Damage Profile Check (AD / AP Split)
        b_damage = [n["damage_type"] for n in blue_nodes]
        r_damage = [n["damage_type"] for n in red_nodes]

        def _split_label(dmg_list: list[str]) -> str:
            ad_cnt = sum(1 for d in dmg_list if d in ("AD",))
            ap_cnt = sum(1 for d in dmg_list if d in ("AP",))
            if ad_cnt >= 4:
                return "Heavy AD (Vulnerable to Armor Stack)"
            elif ap_cnt >= 4:
                return "Heavy AP (Vulnerable to Magic Resist Stack)"
            return "Balanced Hybrid (AD & AP Threat)"

        damage_breakdown = {
            "blue_split": _split_label(b_damage),
            "red_split": _split_label(r_damage),
        }

        return {
            "blue_nodes": blue_nodes,
            "red_nodes": red_nodes,
            "counter_edges": counter_edges,
            "synergy_edges": synergy_edges,
            "lane_matchups": lane_matchups,
            "dimensions": dimensions,
            "damage_breakdown": damage_breakdown,
        }
