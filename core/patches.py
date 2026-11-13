"""Canonical patch versions and season-year conversions for Oracle's Elixir and League Wiki."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class PatchVersion:
    """Represents a competitive LoL patch (e.g. 15.18 or 16.02)."""
    major: int
    minor: int

    @classmethod
    def from_raw(cls, patch: str | float | int) -> "PatchVersion":
        raw = str(patch).lstrip("Vv")
        major_s, _, minor_s = raw.partition(".")
        major = int(major_s)
        wiki = major >= 20
        if wiki:
            major -= 10
            minor = int(minor_s or 0)
        elif minor_s.startswith("0"):
            minor = int(minor_s)
        elif len(minor_s) == 1:
            minor = int(minor_s) * 10  # OE writes 16.10 as 16.1
        else:
            minor = int(minor_s or 0)
        return cls(major=major, minor=minor)

    def canonical(self) -> str:
        return f"{self.major}.{self.minor:02d}"

    def wiki(self) -> str:
        return f"{self.major + 10}.{self.minor:02d}"

    def sort_key(self) -> tuple[int, int]:
        return self.major, self.minor


def canonical_patch(patch: str | float | int) -> str:
    """Returns canonical 'MM.mm' patch string (e.g. '16.01' or '16.10')."""
    return PatchVersion.from_raw(patch).canonical()


def wiki_patch(patch: str | float | int) -> str:
    """Converts canonical 16.16 -> wiki season year major 26.16."""
    return PatchVersion.from_raw(patch).wiki()


def patch_sort_key(patch: str | float | int) -> tuple[int, int]:
    """Returns sortable tuple (major, minor) for patch ordering."""
    return PatchVersion.from_raw(patch).sort_key()


def patch_season(patch: str | float | int) -> int:
    """Returns the integer season number (e.g. 15 for '15.24', 16 for '16.17'). Defaults to 16 on error."""
    try:
        return PatchVersion.from_raw(patch).major
    except Exception:
        return 16


def season_label(season: int) -> str:
    """Returns human-readable season label, e.g. 'Season 16 (2026)'."""
    return f"Season {season} ({2010 + season})"


def available_seasons(patches) -> list[tuple[int, str]]:
    """Returns descending list of (season_int, season_label) from a collection of patches."""
    found = set()
    for p in patches:
        if is_all_patches(p):
            continue
        try:
            found.add(patch_season(p))
        except Exception:
            continue
    seasons = sorted(found, reverse=True)
    return [(s, season_label(s)) for s in seasons]


def is_all_patches(patch: str | None) -> bool:
    """Returns True if patch filter represents all patches (None, empty, 'all', or 'all patches')."""
    if not patch:
        return True
    cleaned = str(patch).strip().lower()
    return not cleaned or cleaned in ("all", "all patches")


def safe_canonical_patch(patch: str | float | int | None) -> str | None:
    """Returns canonical 'MM.mm' string or None if patch is empty/all/malformed (never raises ValueError)."""
    if is_all_patches(str(patch) if patch is not None else None):
        return None
    try:
        return canonical_patch(patch)
    except Exception:
        return None

