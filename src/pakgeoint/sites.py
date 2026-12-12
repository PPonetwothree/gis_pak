"""Read the site list in config/sites.json.

Each site carries everything a study needs to find and cut imagery for it, so
the same scripts work for any site:

    id, name, category        what it is
    tiles                     Sentinel-2 MGRS tiles that together cover the box
    bbox                      [west, south, east, north] in degrees
    outline                   optional polygon (lon, lat) limiting the analysis,
                              e.g. the reservoir at full level, excluding the
                              river below the dam
    sources                   public reporting the site's location and facts come from
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "config" / "sites.json"


def load(category: str | None = None) -> list[dict]:
    sites = json.loads(CONFIG.read_text(encoding="utf-8"))["sites"]
    return [s for s in sites if category is None or s["category"] == category]


def get(site_id: str) -> dict:
    for s in load():
        if s["id"] == site_id:
            return s
    raise KeyError(f"No site '{site_id}' in {CONFIG}")
