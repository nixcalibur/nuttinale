"""
Ingests champion balance changes (buffs/nerfs) from the League of Legends Wiki
patch notes into a normalized CSV/JSON.

The wiki's patch-note pages (V26.16, V26.15, ...) are structured wikitext with
one `;{{ci|Champion}}` entry per champion under the Champions section, each
followed by bullet lines describing changes. We parse those into:

    patch, champion, line_raw, line_clean, category
      category in {buff, nerf, bugfix, change}

Usage:
    python -m ingestion.patch_notes --patches 26.16 26.15 --out patch_changes.csv

Notes:
- No official Riot API exists for balance history; the wiki is community-run
  but highly structured and updated within hours of each patch.
- Classification is keyword-based ("increased" -> buff, "reduced" -> nerf).
  Ability-remake lines without keywords land in "change".
"""
import argparse
import re

import pandas as pd
import requests

from patches import canonical_patch

API = "https://wiki.leagueoflegends.com/en-us/api.php"


def fetch_patch_notes(patch: str) -> str:
    """patch like '26.16' (or 'V26.16'). Returns wikitext."""
    page = patch if patch.startswith("V") else f"V{patch}"
    r = requests.get(
        API,
        params={"action": "parse", "page": page, "format": "json", "prop": "wikitext"},
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    if "parse" not in data:
        raise ValueError(f"Wiki page '{page}' not found")
    return data["parse"]["wikitext"]["*"]


def clean_line(line: str) -> str:
    """Strip wiki markup templates so the text is human-readable."""
    s = line
    # common value templates: {{fd|1.1}} -> 1.1, {{ap|75 to 155}} -> 75 to 155
    s = re.sub(r"\{\{(?:fd|ap|as|pp|ai)\|([^}|]+)(?:\|[^}]*)?\}\}", r"\1", s)
    # champion/ability/unit icons: {{ci|Akshan}} -> Akshan, {{ai|X|Y}} -> Y? handled above
    s = re.sub(r"\{\{(?:ci|ui|sbc)\|([^}|]+)(?:\|[^}]*)?\}\}", r"\1", s)
    # leftover templates and links
    s = re.sub(r"\{\{[^}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    return re.sub(r"\s+", " ", s).strip()


# ponytail: keyword invert, parse numbers if cooldown/cost lines get messy
_INVERT_WHEN_UP = (
    "cooldown", "mana cost", "energy cost", "cast time",
    "charge time", "delay", "damage taken", "recharge",
)


def classify(line_clean: str) -> str:
    l = line_clean.lower()
    if "bug fix" in l:
        return "bugfix"
    up = any(k in l for k in ("increased", "new effect", "new:", "buffed"))
    down = any(k in l for k in ("reduced", "decreased", "removed", "no longer"))
    invert = any(k in l for k in _INVERT_WHEN_UP)
    if up and not down:
        return "nerf" if invert else "buff"
    if down and not up:
        return "buff" if invert else "nerf"
    return "change"


def parse_changes(txt: str) -> pd.DataFrame:
    """Extract champion change rows from the Champions section of patch notes."""
    m = re.search(r"==+\s*Champions\s*==+(.*?)(?===+\s*\w)", txt, re.S)
    if not m:
        return pd.DataFrame(columns=["patch", "champion", "line_raw", "line_clean", "category"])
    sec = m.group(1)
    rows = []
    cur = None
    for line in sec.splitlines():
        ch = re.match(r";\s*\{\{ci\|([^}|]+)", line.strip())
        if ch:
            cur = ch.group(1).strip()
        elif cur and line.strip().startswith(("*", "#")) and line.strip().lstrip("*# "):
            raw = line.strip().lstrip("*# ")
            clean = clean_line(raw)
            rows.append(
                dict(champion=cur, line_raw=raw, line_clean=clean, category=classify(clean))
            )
    return pd.DataFrame(rows)


def ingest_patch(patch: str) -> pd.DataFrame:
    txt = fetch_patch_notes(patch)
    df = parse_changes(txt)
    if df.empty:
        return df
    df.insert(0, "patch", canonical_patch(patch))
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--patches", nargs="+", required=True, help="e.g. 26.16 26.15")
    ap.add_argument("--out", default="patch_changes.csv")
    args = ap.parse_args()

    frames = [ingest_patch(p) for p in args.patches]
    df = pd.concat([f for f in frames if not f.empty], ignore_index=True)

    if df.empty:
        raise SystemExit("No champion changes parsed -- wiki layout may have changed.")

    df.to_csv(args.out, index=False)
    print(f"Wrote {len(df)} change lines across {df['patch'].nunique()} patches -> {args.out}")
    summary = (
        df.groupby(["patch", "champion", "category"]).size().unstack(fill_value=0)
        .reset_index()
    )
    print(summary.head(15).to_string(index=False))


if __name__ == "__main__":
    main()
