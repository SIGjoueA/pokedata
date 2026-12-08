"""Phase 6, lot 6e (pilot rb): reference town map and its cross-check → cache/maps/rb/ and cache/manifest.json.

  pokered   pret/pokered (disassembly of Red/Blue), pinned commit: data/maps/town_map_entries.asm (position of every
            outdoor map and indoor group on the town map) and engine/items/town_map.asm (how they are drawn)
  serebii   Pokéarth « Kanto » image map (/pokearth/kanto/1st/): only the <area> rectangles, titles and links are used
No image is fetched or kept.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "maps" / "rb"
FILES = ["data/maps/town_map_entries.asm", "engine/items/town_map.asm"]
SEREBII = "https://www.serebii.net/pokearth/kanto/1st/"


def main(rev=None):
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    rev = rev or json.loads(http_get("https://api.github.com/repos/pret/pokered/commits?per_page=1"))[0]["sha"]
    for f in FILES:
        body = http_get(f"https://raw.githubusercontent.com/pret/pokered/{rev}/{f}")
        fn = D / os.path.basename(f); fn.write_bytes(body)
        m[f"pokered:{os.path.basename(f)}"] = {"source_id": "pokered", "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                              "url": f"https://github.com/pret/pokered/blob/{rev}/{f}", "sha256": sha256_bytes(body)}
    body = http_get(SEREBII)
    fn = D / "serebii-kanto-1st.html"; fn.write_bytes(body)
    m["serebii:pokearth-kanto-1st"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                       "url": SEREBII, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("pokered", rev[:10], "serebii", len(body))


if __name__ == "__main__":
    main(*(sys.argv[1:2]))
