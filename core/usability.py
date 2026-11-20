"""
Per-line usability gate for wiki patch-note lines.

Two layers:
  1. Offline heuristic: header words, too-short lines, known-garble patterns.
  2. Optional TypeSafe Noul judgment: batched per call and disk-cached.
"""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent  # project root
API = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-latest"
CACHE_PATH = ROOT / ".jev_usability_cache.json"
_CHUNK = 50

_SKIP_DETAIL = {"stats", "general", "abilities"}
_MIN_LEN = 12
_GARBLED_NOTE = re.compile(
    r"\bto from\b|increased to from|reduced to from|changed to from|\bto \.(?:\s|$)|\bfrom \.(?:\s|$)",
    re.I,
)
NOUL_Q = (
    "Is this a complete, self-contained balance-change statement a reader "
    "can understand on its own (specific effect, meaningful direction)?"
)
NOUL_CRITERIA = {
    "true": (
        "Names a concrete effect and how it changed; understandable given "
        "the champion it belongs to (pronouns like 'it' referring to that "
        "champion's ability are fine)"
    ),
    "false": (
        "Truncated or garbled (dangling 'to from', empty values), an ability "
        "name alone, a section header, or so vague it communicates nothing"
    ),
}


class UsabilityGate:
    """Filters balance change note lines via deterministic heuristics and optional Noul verification."""

    @staticmethod
    def heuristic_usable(detail: str) -> bool:
        d = str(detail).strip()
        if len(d) <= _MIN_LEN:
            return False
        if d.lower() in _SKIP_DETAIL:
            return False
        if _GARBLED_NOTE.search(d):
            return False
        return True

    @classmethod
    def judge_lines(cls, lines: list[str]) -> dict[str, float]:
        """Noul P(usable) per line, batched in chunks; persists to CACHE_PATH."""
        api_key = cls._load_key()
        if not api_key:
            return {}
        cache = cls._cache_read()
        pending = [ln for ln in lines if cls._line_key(ln) not in cache]
        for start in range(0, len(pending), _CHUNK):
            chunk = pending[start : start + _CHUNK]
            state = {"lines": {i: t for i, t in enumerate(chunk)}}
            questions = {
                f"u{i}": {
                    "type": "noul",
                    "instructions": {"note": f"`lines.{i}`", "question": NOUL_Q},
                    "criteria": NOUL_CRITERIA,
                }
                for i in range(len(chunk))
            }
            data = None
            for attempt in range(3):
                try:
                    r = requests.post(
                        API,
                        headers={"Authorization": f"Bearer {api_key}"},
                        json={"state": state, "model": MODEL, "questions": questions},
                        timeout=120,
                    )
                except Exception as e:
                    print(f"usability gate: {e}, falling back to heuristic", file=sys.stderr)
                    return {}
                if r.status_code in (429, 500, 503, 529) and attempt < 2:
                    time.sleep(3 * (attempt + 1))
                    continue
                break
            if r.status_code != 200:
                print(f"usability gate: API {r.status_code}, falling back to heuristic", file=sys.stderr)
                return {}
            data = r.json()
            for i in range(len(chunk)):
                cache[cls._line_key(chunk[i])] = round(data["answers"][f"u{i}"]["noul"], 3)
            cls._cache_write(cache)
        return {ln: cache.get(cls._line_key(ln)) for ln in lines if cls._line_key(ln) in cache}

    @classmethod
    def filter_usable(cls, details: list) -> list[bool]:
        """Heuristic first; Noul only refines heuristic-passing lines. Never raises."""
        details = [str(d) for d in details]
        base = [cls.heuristic_usable(d) for d in details]
        pass_idx = [i for i, ok in enumerate(base) if ok]
        if not pass_idx:
            return base
        try:
            nouls = cls.judge_lines([details[i] for i in pass_idx])
            if not nouls:
                return base
            out = list(base)
            for i in pass_idx:
                p = nouls.get(details[i])
                if p is not None:
                    out[i] = p >= 0.5
            return out
        except Exception as e:
            print(f"usability gate: {e}, falling back to heuristic", file=sys.stderr)
            return base

    @staticmethod
    def _load_key() -> str | None:
        env_file = ROOT / ".env"
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if line.startswith("TYPESAFE_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"')
        return os.environ.get("TYPESAFE_API_KEY") or None

    @staticmethod
    def _cache_read() -> dict:
        if CACHE_PATH.exists():
            return json.loads(CACHE_PATH.read_text())
        return {}

    @staticmethod
    def _cache_write(cache: dict) -> None:
        CACHE_PATH.write_text(json.dumps(cache, indent=1, sort_keys=True))

    @staticmethod
    def _line_key(line: str) -> str:
        ver = hashlib.sha256(
            (NOUL_Q + json.dumps(NOUL_CRITERIA, sort_keys=True)).encode()
        ).hexdigest()[:8]
        return f"{ver}:{hashlib.sha256(line.strip().encode()).hexdigest()[:16]}"


# Module-level convenience functions
heuristic_usable = UsabilityGate.heuristic_usable
judge_lines = UsabilityGate.judge_lines
filter_usable = UsabilityGate.filter_usable


def note_usable(detail: str) -> bool:
    """Convenience helper for checking a single line."""
    return filter_usable([detail])[0]

