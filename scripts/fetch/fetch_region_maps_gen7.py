"""Phase 6, lot 6e-7: Alola (Sun/Moon, Ultra Sun/Ultra Moon) → cache/maps/dis/ and cache/manifest.json.

  Searched (2026-12-09): no decompilation or extracted table with town-map positions for Sun/Moon or Ultra Sun/Ultra Moon.
  Serebii Pokéarth /alola/ (HTTP 200, no redirect): one picture and a drop-down list, NO <area> imagemap, no per-island page (/alola/sm/, /usum/, /7th/,
  /melemele... all 404): nothing to read as position, nothing interactive to link.
  Project Pokémon documentation "SM - Map Dex" (community page of fly-to points extracted from the game): map id and world coordinates (X, Y, Z) of the
  fly-to points of Sun/Moon. Only these numbers are read (no image, no text). There is no Ultra Sun/Ultra Moon equivalent page.
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_region_maps_gen7.py
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "maps" / "dis"
PAGES = {"serebii-alola.html": ("serebii", "https://www.serebii.net/pokearth/alola/"),
         "projectpokemon-sm-map-dex.html": ("projectpokemon", "https://projectpokemon.org/home/docs/gen-7/sm-map-dex-r6/")}


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    for fn, (src, url) in PAGES.items():
        time.sleep(1)
        body = http_get(url)
        (D / fn).write_bytes(body)
        m[f"dis:{fn}"] = {"source_id": src, "revision": NOW[:10], "retrieved_at": NOW, "path": str((D / fn).relative_to(ROOT)),
                          "url": url, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("dis:")]))


if __name__ == "__main__":
    main()
