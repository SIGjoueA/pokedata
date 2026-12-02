"""Fetch the pages of phase 5, lot 5c-2 (Sword/Shield Max Raid dens) into cache/raid/.

  serebii    swordshield/maxraidbattles/den<N>.shtml   N = 1..197 (den table N = PKHeX NestIndex N-1) + maxraidbattledens.shtml (index)
  bulbapedia « Pokémon Den » and « <Area>/Dens » pages (wikitext + revid, MediaWiki API)
Read only to confirm the rates and the locations of the den tables (rule: 2 of 3); no wiki prose is stored. Polite: 1 request/second.
"""
import os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, load_manifest, save_manifest

AREAS = ["Rolling Fields", "Dappled Grove", "Watchtower Ruins", "Watchtower Lair", "East Lake Axewell", "West Lake Axewell", "Axew's Eye", "South Lake Miloch",
         "Giant's Seat", "North Lake Miloch", "Motostoke Riverbank", "Bridge Field", "Stony Wilderness", "Dusty Bowl", "Giant's Mirror", "Hammerlocke Hills",
         "Giant's Cap", "Lake of Outrage", "Fields of Honor", "Soothing Wetlands", "Forest of Focus", "Challenge Beach", "Brawlers' Cave", "Challenge Road",
         "Courageous Cavern", "Loop Lagoon", "Training Lowlands", "Potbottom Desert", "Workout Sea", "Stepping-Stone Sea", "Insular Sea", "Honeycalm Sea",
         "Honeycalm Island", "Master Dojo", "Tower Summit", "Slippery Slope", "Frostpoint Field", "Giant's Bed", "Old Cemetery", "Snowslide Slope", "Path to the Peak",
         "Three-Point Pass", "Ballimere Lake", "Lakeside Cave", "Dyna Tree Hill", "Roaring-Sea Caves", "Freezington", "Crown Shrine"]


def main():
    m = load_manifest()
    d = CACHE / "raid"; d.mkdir(exist_ok=True)
    got = mw_batch("https://bulbapedia.bulbagarden.net/w/api.php", ["Pokémon Den"] + [f"{a}/Dens".replace("'", "'") for a in AREAS])
    for t, (final, rev, text) in got.items():
        fn = d / ("bulbapedia_den_" + re.sub(r"[^A-Za-z0-9]+", "_", t) + ".wiki")
        fn.write_text(text, "utf-8")
        m[f"bulbapedia:dens:{t}"] = {"source_id": "bulbapedia", "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                     "url": "https://bulbapedia.bulbagarden.net/wiki/" + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(text.encode())}
    print("bulbapedia", len(got), "missing:", [a for a in ["Pokémon Den"] + [f"{a}/Dens" for a in AREAS] if a not in got])
    save_manifest(m)
    for n in ["idx"] + list(range(1, 198)):
        key = f"serebii:dens:{n}"
        fn = d / f"serebii_den_{n}.html"
        if key in m and fn.exists(): continue
        time.sleep(1)
        url = "https://www.serebii.net/swordshield/" + ("maxraidbattledens.shtml" if n == "idx" else f"maxraidbattles/den{n}.shtml")
        try: body = http_get(url)
        except Exception as ex: print("MISSING", url, ex); continue
        fn.write_bytes(body)
        m[key] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)), "url": url, "sha256": sha256_bytes(body)}
        if n == "idx" or n % 20 == 0: save_manifest(m)
    save_manifest(m)
    print("dens pages", sum(1 for k in m if ":dens:" in k))


if __name__ == "__main__":
    main()
