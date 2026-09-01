"""One patch key for Oracle's Elixir (16.01 / 16.1) and wiki year notes (26.16)."""


def canonical_patch(patch: str) -> str:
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
    return f"{major}.{minor:02d}"


def patch_sort_key(patch: str) -> tuple[int, int]:
    major, minor = canonical_patch(patch).split(".")
    return int(major), int(minor)
