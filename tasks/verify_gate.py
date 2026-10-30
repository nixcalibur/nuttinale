"""Verify the wired usability gate end-to-end: real lines, real API, real cache."""
import sys

sys.path.insert(0, ".")
from core.usability import filter_usable  # noqa: E402

# from tasks/jev_realdata_results.csv: name junk the current filter kept,
# corrupted template line, real content, regex false positive
lines = [
    "Threaded Volley",
    "Tempered Fate",
    "Between Worlds",
    "League of Draven",
    "Stats",
    "Unseen Predator",
    "Base damage increased to 80 to 310 6 from 60 to 310 6.",
    "AP ratio reduced to 70% AP from 80% AP.",
    "Slow duration increased to 2.5 seconds from 1.5.",
    "Bug Fix: Now correctly consumes Blight stacks on targets it spreads to.",
    "Bonus attack speed increased to 360% from 300%.",
]

flags = filter_usable(lines)
for ln, ok in zip(lines, flags):
    print(f"{'KEEP ' if ok else 'DROP '} {ln[:75]}")

# hard-assert only the unambiguous cases; borderline lines (corrupted template,
# 'spreads to.' false positive) are printed for eyeballing, not asserted
name_junk, real_content = flags[:6], flags[7:9] + flags[10:]
assert not any(name_junk), f"name junk must drop: {name_junk}"
assert all(real_content), f"real content must keep: {real_content}"
print("\nunambiguous verdicts correct (6 junk dropped, 3 content kept)")
