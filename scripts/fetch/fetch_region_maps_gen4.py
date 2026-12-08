"""Phase 6, lot 6e-4: region-map data of generation 4 → cache/maps/dis/ and cache/manifest.json.

  pret disassembly (pinned commit), game data of rank 1:
    pokeplatinum  res/town_map/town_map_data.json   (Platinum, Sinnoh town map: blocks x, z with area and landmark)
  Searched and not usable (no coordinate table in the source tree, the positions live in binary graphics/NARC data):
    pokediamond  (no town-map module), pokeheartgold (src/application/pokegear/map has only scroll limits).
  Serebii Pokéarth pages (Sinnoh for Diamond/Pearl and cross-check of Platinum; Kanto 4th-generation URL for HeartGold/SoulSilver):
  <area> rectangles, titles and links are read, nothing else, no image.
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_region_maps_gen4.py [disasm|serebii]
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "maps" / "dis"
REV = {"pokeplatinum": "79f40c44924565dc1e88a498db9728f633dabe01"}
FILES = [("pokeplatinum", "res/town_map/town_map_data.json", "pt_town_map_data.json")]
SEREBII = {"sinnoh": "https://www.serebii.net/pokearth/sinnoh/", "kanto4": "https://www.serebii.net/pokearth/kanto/4th/"}


def main(what="all"):
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    if what in ("all", "disasm"):
        for repo, path, fn in FILES:
            body = http_get(f"https://raw.githubusercontent.com/pret/{repo}/{REV[repo]}/{path}")
            (D / fn).write_bytes(body)
            m[f"dis:{fn}"] = {"source_id": repo, "revision": REV[repo], "retrieved_at": NOW, "path": str((D / fn).relative_to(ROOT)),
                              "url": f"https://github.com/pret/{repo}/blob/{REV[repo]}/{path}", "sha256": sha256_bytes(body)}
    if what in ("all", "serebii"):
        for k, url in SEREBII.items():
            time.sleep(1)
            body = http_get(url)
            fn = f"serebii-{k}.html"; (D / fn).write_bytes(body)
            m[f"dis:{fn}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str((D / fn).relative_to(ROOT)),
                              "url": url, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("dis:")]))


if __name__ == "__main__":
    main(*(sys.argv[1:2]))
