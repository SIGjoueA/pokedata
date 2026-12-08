"""Phase 6, lot 6e-2: region-map data of the "easy" games → cache/maps/dis/ and cache/manifest.json.

  pret disassemblies (pinned commits), game data of rank 1:
    pokeyellow   data/maps/town_map_entries.asm                         (Yellow, Kanto)
    pokegold     data/maps/landmarks.asm                                (Gold/Silver, Johto + Kanto)
    pokecrystal  data/maps/landmarks.asm                                (Crystal, Johto + Kanto)
    pokeruby     src/data/region_map/region_map_sections.json + region_map_layout.h        (Ruby/Sapphire, Hoenn)
    pokeemerald  src/data/region_map/region_map_sections.json + region_map_layout.h        (Emerald, Hoenn)
    pokefirered  src/data/region_map/region_map_sections.json + region_map_layout_{kanto,sevii_123,sevii_45,sevii_67}.h (FireRed/LeafGreen)
  Serebii Pokéarth region pages (cross-check only: <area> rectangles, titles and links are read, nothing else, no image).
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_region_maps.py [serebii]  (the pinned commits are constants below).
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "maps" / "dis"
REV = {"pokeyellow": "b452f2ab07185075140061c5084ab866d5e4a794", "pokegold": "5141f8d2348550609e7a9d181fb4c82007254805",
       "pokecrystal": "96e5274b540c3b7f82be6622c18b6c419ea81f72", "pokeruby": "5784633ce4ef7ade1a7f2d2d0c288e3d5e6cdd7f",
       "pokeemerald": "6794a61d4d2d1efdc5a8002bd0fd05ac2a06f516", "pokefirered": "ce6406d8c2eaf46d543c8a2606de0c3cb1951982"}
RM = "src/data/region_map/"
FILES = [("pokeyellow", "data/maps/town_map_entries.asm", "y_entries.asm"),
         ("pokegold", "data/maps/landmarks.asm", "g_landmarks.asm"), ("pokecrystal", "data/maps/landmarks.asm", "c_landmarks.asm"),
         ("pokeruby", RM + "region_map_sections.json", "r_rm.json"), ("pokeruby", RM + "region_map_layout.h", "r_layout.h"),
         ("pokeemerald", RM + "region_map_sections.json", "e_rm.json"), ("pokeemerald", RM + "region_map_layout.h", "e_layout.h"),
         ("pokefirered", RM + "region_map_sections.json", "f_rm.json")] + \
        [("pokefirered", RM + f"region_map_layout_{n}.h", f"f_layout_{n}.h") for n in ("kanto", "sevii_123", "sevii_45", "sevii_67")]
SEREBII = {"johto": "https://www.serebii.net/pokearth/johto/", "hoenn": "https://www.serebii.net/pokearth/hoenn/",
           "kanto2": "https://www.serebii.net/pokearth/kanto/2nd/", "kanto3": "https://www.serebii.net/pokearth/kanto/3rd/"}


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
