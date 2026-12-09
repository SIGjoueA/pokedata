"""Phase 6, lot 6e-6: Kalos map of generation 6 (X/Y); the Hoenn page for ORAS is already cached (serebii-hoenn.html) → cache/maps/dis/ and cache/manifest.json.

  No readable game data (checked 2026-12-09): no pret-style decomposition with a town-map table exists for X/Y; lovinitvernon/oras-decomp is a
  byte-matching decompilation that contains no game tables (it builds from the user's own dump). Bulbapedia and Poképédia have no coordinates.
  Serebii Pokéarth Kalos page (<area> rectangles/polygons, titles and links are read, nothing else, no image; the size of kalos.png, 320 x 210, was
  read once from the PNG header). Serebii has no ORAS-specific Hoenn page (/hoenn/6th/ and /hoenn/oras/ answer 404).
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_region_maps_gen6.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "maps" / "dis"
SEREBII = {"kalos": "https://www.serebii.net/pokearth/kalos/"}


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
