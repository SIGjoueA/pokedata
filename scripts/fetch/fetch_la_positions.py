"""Phase 7, lot 7c: Legends: Arceus spawner positions → cache/maps/la7c/ and cache/manifest.json (cache only, never committed).

  JS-Finder (Lincoln-LM, GPL-3.0), pinned commit below: Resources/pla_spawners/dumps/Spawner_ha_area0{1..5}.txt = spawner dumps of the five areas of
  Hisui, one line per spawner with its world position V3f(x, y = altitude, z) and a comment "// Containing Locations: in the <place>", extracted from
  the game by the community.
  Serebii Pokéarth Hisui area pages (HTTP 200 without redirect): Leaflet maps, marker arrays with world coordinates in the HTML (layer layPokeball =
  standard spawns). Only these numbers are read; no image, no text is kept in the database (derived values only).
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_la_positions.py
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

JS_COMMIT = "cc805e43aad370fb15993ed4ec385db4d86f1d27"
JS = f"https://raw.githubusercontent.com/Lincoln-LM/JS-Finder/{JS_COMMIT}/Resources/pla_spawners/dumps/"
AREAS = ["obsidianfieldlands", "crimsonmirelands", "cobaltcoastlands", "coronethighlands", "alabastericelands"]
D = CACHE / "maps" / "la7c"
PAGES = {**{f"jsfinder-Spawner_ha_area0{i}.txt": ("jsfinder", JS + f"Spawner_ha_area0{i}.txt") for i in range(1, 6)},
         **{f"serebii-{a}.html": ("serebii", f"https://www.serebii.net/pokearth/hisui/{a}.shtml") for a in AREAS}}


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    for fn, (src, url) in PAGES.items():
        time.sleep(1)
        body = http_get(url)
        (D / fn).write_bytes(body)
        m[f"la7c:{fn}"] = {"source_id": src, "revision": JS_COMMIT if src == "jsfinder" else NOW[:10], "retrieved_at": NOW,
                           "path": str((D / fn).relative_to(ROOT)), "url": url, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("la7c:")]))


if __name__ == "__main__":
    main()
