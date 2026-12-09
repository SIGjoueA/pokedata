"""Phase 6, lot 6e-5: Unova map of generation 5 → cache/maps/dis/ and cache/manifest.json.

  No readable game data: the Black/White and Black 2/White 2 decompilations (Project-Holon/aletheia, fuddlesworth/pokebw2) only document the
  town-map table (archive 85) and build from the user's own ROM; the table itself is not in their trees. Bulbapedia and Poképédia have no coordinates
  (wikitext checked on 2026-12-09: images only), so Serebii is the only source of positions.
  Serebii Pokéarth Unova page (<area> rectangles/polygons, titles and links are read, nothing else, no image).
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_region_maps_gen5.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "maps" / "dis"
SEREBII = {"unova": "https://www.serebii.net/pokearth/unova/"}


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    for k, url in SEREBII.items():
        body = http_get(url)
        fn = f"serebii-{k}.html"; (D / fn).write_bytes(body)
        m[f"dis:{fn}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str((D / fn).relative_to(ROOT)),
                          "url": url, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("dis:")]))


if __name__ == "__main__":
    main()
