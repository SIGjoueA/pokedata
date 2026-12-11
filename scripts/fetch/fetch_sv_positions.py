"""Phase 7, lot 7b: Scarlet/Violet, The Teal Mask and The Indigo Disk raid den positions → cache/maps/sv7b/ and cache/manifest.json
(cache only, never committed).

  RaidCrawler (LegoFigure11, GPL-3.0), pinned commit below: RaidCrawler.Core/Resources/{Base,Kitakami,Blueberry}/den_locations_*.json = Tera raid den
  positions "<area>-<lottery group>-<den>": [x, y, z] (world units, y = altitude), extracted from the game by the community; Structures/Areas.cs = names of
  the raid areas (index = area − 1) for Paldea, Kitakami and Blueberry (Terarium); Structures/MapMagic.cs = display transforms.
  sv-live-map (Lincoln-LM, GPL-3.0), pinned commit below: resources/den_locations.json = Paldea dens "<area>-<den>": [x, y, z].
  Serebii Pokéarth Paldea, Kitakami and Terarium (HTTP 200 without redirect): Leaflet maps, marker arrays with world coordinates in the HTML
  (layer layRaid = Tera raid dens). Only these numbers are read; no image, no text is kept in the database (derived values only).
Polite: 1 request/second, identifiable User-Agent. Usage: fetch_sv_positions.py
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

RC_COMMIT = "6beb6601e95fcd220807eb2bb9b0698dc20d2226"
LM_COMMIT = "8f32fbe5f92a62a4b9a277cd9f48d0b2498ae045"
RC = f"https://raw.githubusercontent.com/LegoFigure11/RaidCrawler/{RC_COMMIT}/RaidCrawler.Core/"
LM = f"https://raw.githubusercontent.com/Lincoln-LM/sv-live-map/{LM_COMMIT}/"
D = CACHE / "maps" / "sv7b"
PAGES = {"raidcrawler-den_locations_base.json": ("raidcrawler", RC + "Resources/Base/den_locations_base.json"),
         "raidcrawler-den_locations_kitakami.json": ("raidcrawler", RC + "Resources/Kitakami/den_locations_kitakami.json"),
         "raidcrawler-den_locations_blueberry.json": ("raidcrawler", RC + "Resources/Blueberry/den_locations_blueberry.json"),
         "raidcrawler-Areas.cs": ("raidcrawler", RC + "Structures/Areas.cs"),
         "raidcrawler-MapMagic.cs": ("raidcrawler", RC + "Structures/MapMagic.cs"),
         "svlivemap-den_locations.json": ("svlivemap", LM + "resources/den_locations.json"),
         "serebii-paldea.html": ("serebii", "https://www.serebii.net/pokearth/paldea/"),
         "serebii-kitakami.html": ("serebii", "https://www.serebii.net/pokearth/kitakami/"),
         "serebii-terarium.html": ("serebii", "https://www.serebii.net/pokearth/terarium/")}
REV = {"raidcrawler": RC_COMMIT, "svlivemap": LM_COMMIT}


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    for fn, (src, url) in PAGES.items():
        time.sleep(1)
        body = http_get(url)
        (D / fn).write_bytes(body)
        m[f"sv7b:{fn}"] = {"source_id": src, "revision": REV.get(src, NOW[:10]), "retrieved_at": NOW,
                           "path": str((D / fn).relative_to(ROOT)), "url": url, "sha256": sha256_bytes(body), "status": 200}
    save_manifest(m)
    print("ok", len([k for k in m if k.startswith("sv7b:")]))


if __name__ == "__main__":
    main()
