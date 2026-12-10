"""Phase 7, lot 7a: Legends Z-A positions → cache/maps/dis/ and cache/manifest.json (cache only, never committed).

  Shiny-Stash-Live-Map (Insektaure, GPL-2.0), pinned commit below: romfs/t1..t4_point_spawners.txt = spawner points of the four maps of the game
  (Lumiose City, Lysandre Labs, The Sewers, The Sewers B), one line "<zone name> - <hash> - <spawner object> @ V3f(x, y, z)" (world units, y = altitude),
  extracted from the game by the community (ShinyStashMap by santacrab2); the tool supports game versions 1.0.0 to 2.0.2.
  Serebii Pokéarth Lumiose City (https://www.serebii.net/pokearth/lumiosecity/, HTTP 200 without redirect): Leaflet map, marker arrays with world coordinates
  [x, y, z] in the HTML. Only these numbers are read; no image, no text is kept in the database (derived values only).
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_za_positions.py
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

SS_COMMIT = "548896d0cc3b5fd531bd970f0708ecda13338492"
SS = f"https://raw.githubusercontent.com/Insektaure/Shiny-Stash-Live-Map/{SS_COMMIT}/"
D = CACHE / "maps" / "dis"
PAGES = {**{f"shinystash-t{i}_point_spawners.txt": ("shinystash", SS + f"romfs/t{i}_point_spawners.txt") for i in (1, 2, 3, 4)},
         "shinystash-main.cpp": ("shinystash", SS + "source/main.cpp"),
         "serebii-lumiosecity.html": ("serebii", "https://www.serebii.net/pokearth/lumiosecity/")}


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    for fn, (src, url) in PAGES.items():
        time.sleep(1)
        body = http_get(url)
        (D / fn).write_bytes(body)
        m[f"dis:{fn}"] = {"source_id": src, "revision": SS_COMMIT if src == "shinystash" else NOW[:10], "retrieved_at": NOW,
                          "path": str((D / fn).relative_to(ROOT)), "url": url, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("dis:")]))


if __name__ == "__main__":
    main()
