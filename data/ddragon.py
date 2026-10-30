"""Riot Data Dragon CDN client for resolving champion square portraits."""
import requests


class DataDragonClient:
    """Fetches champion square portrait icons from Riot's Data Dragon CDN."""

    def __init__(self):
        self._icon_map = None

    def get_icon_map(self) -> dict[str, str]:
        """Returns mapping from champion name -> square icon URL."""
        if self._icon_map is not None:
            return self._icon_map
        try:
            ver = requests.get("https://ddragon.leagueoflegends.com/api/versions.json", timeout=5).json()[0]
            data = requests.get(
                f"https://ddragon.leagueoflegends.com/cdn/{ver}/data/en_US/champion.json", timeout=5
            ).json()["data"]
            base = f"https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion"
            self._icon_map = {c["name"]: f"{base}/{cid}.png" for cid, c in data.items()}
            return self._icon_map
        except Exception:
            return {}

    def get_icon_url(self, champ: str) -> str:
        """Returns the square portrait URL for a champion."""
        m = self.get_icon_map()
        if champ in m:
            return m[champ]
        # Fallback: strip apostrophes/spaces/dots (e.g. "Kai'Sa" -> "Kaisa", "K'Sante" -> "KSante")
        cleaned = champ.replace("'", "").replace(".", "").replace(" ", "")
        return m.get(cleaned, "")
