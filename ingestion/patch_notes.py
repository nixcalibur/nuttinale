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

from core.patches import canonical_patch, wiki_patch

API = "https://wiki.leagueoflegends.com/en-us/api.php"
_HEADERS = {"User-Agent": "lol-pro-intel/0.1 (local dashboard; patch-notes ingest)"}


def fetch_patch_notes(patch: str) -> str:
    """patch like '16.16' / '26.16' / 'V26.16'. Returns wikitext."""
    raw = str(patch).lstrip("Vv")
    page = f"V{wiki_patch(raw)}"
    r = requests.get(
        API,
        params={"action": "parse", "page": page, "format": "json", "prop": "wikitext", "redirects": 1},
        headers=_HEADERS,
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    if "parse" not in data:
        raise ValueError(f"Wiki page '{page}' not found")
    wikitext = data["parse"]["wikitext"]["*"]
    # Fallback manual redirect resolution if API redirects parameter didn't catch it
    m_redir = re.match(r"#REDIRECT\s*\[\[([^\]]+)\]\]", wikitext.strip(), re.I)
    if m_redir:
        target = m_redir.group(1).strip()
        r2 = requests.get(
            API,
            params={"action": "parse", "page": target, "format": "json", "prop": "wikitext"},
            headers=_HEADERS,
            timeout=20,
        )
        r2.raise_for_status()
        d2 = r2.json()
        if "parse" in d2:
            return d2["parse"]["wikitext"]["*"]
    return wikitext


def clean_line(line: str) -> str:
    """Strip wiki markup templates so the text is human-readable."""
    s = line
    # Expand innermost {{...}} first so nested as/ap/fd keep their numbers.
    inner = re.compile(r"\{\{([^{}]+)\}\}")

    def _expand(m: re.Match) -> str:
        parts = m.group(1).split("|")
        name = parts[0].strip().lower()
        args = [a for a in parts[1:] if a != ""]
        if name in ("ci", "ui", "sbc") and args:
            return args[0]
        if name in ("fd", "ap", "as", "pp", "ai") and args:
            vals = [a for a in args if not a.startswith("key=")]
            return vals[0] if vals else ""
        return " ".join(args) if args else ""

    while True:
        s, n = inner.subn(_expand, s)
        if n == 0:
            break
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


# Section-header bullets that parse_changes should never emit as change rows
_HEADER_BULLETS = {"stats", "general", "abilities", "bugs", "vfx", "sfx", "runes"}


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
            if raw.strip().lower() in _HEADER_BULLETS:
                continue  # section header, not a change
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


def list_wiki_patches_for_year(year: int) -> list[str]:
    """Wiki titles V25.01..V25.24 (skips V25.S*). Returns wiki majors like '25.01'."""
    yy = year % 100
    r = requests.get(
        API,
        params={
            "action": "query",
            "list": "allpages",
            "apprefix": f"V{yy}.",
            "aplimit": 50,
            "format": "json",
        },
        headers=_HEADERS,
        timeout=20,
    )
    r.raise_for_status()
    out = []
    for p in r.json()["query"]["allpages"]:
        title = p["title"]  # V25.01
        m = re.fullmatch(r"V(\d+)\.(\d+)", title)
        if m:
            out.append(f"{m.group(1)}.{m.group(2)}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--patches", nargs="+", help="e.g. 16.16 26.15 (OE or wiki majors)")
    ap.add_argument(
        "--from-pro-csv",
        help="Use distinct patches from a pro_champion_stats CSV (mapped to wiki pages)",
    )
    ap.add_argument(
        "--year",
        type=int,
        nargs="+",
        help="Ingest all numbered wiki patches for calendar years (e.g. --year 2025 2026)",
    )
    ap.add_argument("--out", default="patch_changes.csv")
    args = ap.parse_args()

    patches = list(args.patches or [])
    if args.year:
        years = args.year if isinstance(args.year, list) else [args.year]
        for y in years:
            patches = list(dict.fromkeys([*patches, *list_wiki_patches_for_year(y)]))
    if args.from_pro_csv:
        pro = pd.read_csv(args.from_pro_csv, usecols=["patch"])
        from_pro = sorted({canonical_patch(p) for p in pro["patch"]}, key=lambda p: tuple(map(int, p.split("."))))
        patches = list(dict.fromkeys([*patches, *from_pro]))
    if not patches:
        raise SystemExit("Pass --patches, --year, and/or --from-pro-csv")

    frames = []
    for p in patches:
        try:
            frames.append(ingest_patch(p))
        except Exception as e:
            print(f"skip {p}: {e}")
    df = pd.concat([f for f in frames if not f.empty], ignore_index=True) if frames else pd.DataFrame()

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
