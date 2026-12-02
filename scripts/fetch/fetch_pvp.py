"""Fetch the pages of phase 5, lot 5d (GO PvP: leagues, shields, charged move priority) into cache/pvp/.

  bulbapedia  GO Battle League, Trainer Battle (GO)            (wikitext + revid)
  pogowiki    GO Battle League, Trainer Battle                 (Fandom)
  serebii     pokemongo/gobattleleague, pokemongo/trainerbattles (html)
Pokepedia has no page on Pokemon GO battles (opensearch « Combat GO », « Ligue Combat GO »: empty), so the three sources of the vote are
Bulbapedia, Serebii and the Pokemon GO Wiki, as for the other GO mechanics (lot 4b). No wiki prose is stored in the database.
"""
import os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, Manifest

BULBA = ["GO Battle League", "Trainer Battle (GO)", "Charged Attack (GO)", "Protect Shield (GO)", "Battle Minigames (GO)"]
POGOWIKI = ["GO Battle League", "Trainer Battle", "Charged Attack", "Protect Shield", "Battle Minigames", "Attack"]
SEREBII = {"gobattleleague": "pokemongo/gobattleleague", "trainerbattles": "pokemongo/trainerbattles"}


def main():
    m = Manifest()
    d = CACHE / "pvp"; d.mkdir(exist_ok=True)
    for site, api, base, titles in [("bulbapedia", "https://bulbapedia.bulbagarden.net/w/api.php", "https://bulbapedia.bulbagarden.net/wiki/", BULBA),
                                    ("pogowiki", "https://pokemongo.fandom.com/api.php", "https://pokemongo.fandom.com/wiki/", POGOWIKI)]:
        got = mw_batch(api, titles)
        for t in titles:
            if t not in got:
                print("MISSING", site, t); continue
            final, rev, text = got[t]
            fn = d / f"{site}_{re.sub(r'[^A-Za-z0-9]+', '_', t)}.wiki"
            fn.write_text(text, "utf-8")
            m[f"{site}:pvp:{t}"] = {"source_id": site, "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                    "url": base + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(text.encode())}
    for k, p in SEREBII.items():
        time.sleep(1)
        body = http_get(f"https://www.serebii.net/{p}.shtml")
        fn = d / f"serebii_{k}.html"; fn.write_bytes(body)
        m[f"serebii:pvp:{k}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                 "url": f"https://www.serebii.net/{p}.shtml", "sha256": sha256_bytes(body)}
    m.save()
    print("pvp pages", sum(1 for k in m if ":pvp:" in k))


if __name__ == "__main__":
    main()
