def explain_priority(champ, patch, league, stats_df, drafts_df, changes_df) -> list[str]:
    df = stats_df[(stats_df["champion"] == champ) & (stats_df["patch"] == patch)]
    if league:
        df = df[df["league"] == league]
    if df.empty:
        return []

    # if multiple leagues (All Major), average or sum — start with mean presence
    presence = df["presence"].mean()
    bullets = [f"{presence:.0%} presence on patch {patch}"]
    # later: pick/ban, first-pick, regions, changes
    return bullets