"""Phase 7, lot 7d: Sword/Shield Max Raid den positions → cache/maps/sw7d/ and cache/manifest.json (cache only, never committed).

  RaidFinder (Admiral-Fish, GPL-3.0), pinned commit below: Core/Loader/DenLoader.cpp, table denInfo[276][5] = { hash, hash, location id, mapX, mapY } :
  positions of the 190 Wild Area and Isle of Armor dens on the tool's own map images (pixels).
  pkTeraRaid (Insektaure, GPL-2.0), pinned commit below: include/swsh/den_locations.h : the same 190 dens (identical values) and the 86 Crown Tundra
  dens, location names and image sizes. Coordinates are pixels of the tools' images, not game units; no image is kept.
Polite: 1 request/second. Usage: fetch_swsh_positions.py
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

RF_COMMIT = "355633f094c32608c9b5d6dc4d11588dc8dc1793"
PK_COMMIT = "4a17a90957ed9b2779d4912846efb9fe30ca1f35"
D = CACHE / "maps" / "sw7d"
PAGES = {"raidfinder-DenLoader.cpp": ("raidfinder", f"https://raw.githubusercontent.com/Admiral-Fish/RaidFinder/{RF_COMMIT}/Core/Loader/DenLoader.cpp"),
         "pkteraraid-den_locations.h": ("pkteraraid", f"https://raw.githubusercontent.com/Insektaure/pkTeraRaid/{PK_COMMIT}/include/swsh/den_locations.h")}
REV = {"raidfinder": RF_COMMIT, "pkteraraid": PK_COMMIT}


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    for fn, (src, url) in PAGES.items():
        time.sleep(1)
        body = http_get(url)
        (D / fn).write_bytes(body)
        m[f"sw7d:{fn}"] = {"source_id": src, "revision": REV[src], "retrieved_at": NOW, "path": str((D / fn).relative_to(ROOT)), "url": url,
                           "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("sw7d:")]))


if __name__ == "__main__":
    main()
