"""Fetch the pages of phase 5, lot 5g (Pokemon Champions: regulation sets and roster) into cache/champions/.

  bulbapedia  Pokémon Champions (version history), Regulation Sets in Pokémon Champions, List of Pokémon in Pokémon Champions   (wikitext + revid)
  serebii     pokemonchampions/patch, rankedbattle, pokemon                                                                      (html)
No game extraction exists for Champions. Pokepedia has no structured regulation or roster list: the vote is Bulbapedia + Serebii.
"""
import os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, Manifest

BULBA = ["Pokémon Champions", "Regulation Sets in Pokémon Champions", "List of Pokémon in Pokémon Champions"]
SEREBII = ["patch", "rankedbattle", "pokemon"]


def main():
    m = Manifest()
    d = CACHE / "champions"; d.mkdir(exist_ok=True)
    got = mw_batch("https://bulbapedia.bulbagarden.net/w/api.php", BULBA)
    for t in BULBA:
        if t not in got:
            print("MISSING bulbapedia", t); continue
        final, rev, text = got[t]
        fn = d / f"bulbapedia_{re.sub(r'[^A-Za-z0-9]+', '_', t)}.wiki"
        fn.write_text(text, "utf-8")
        m[f"bulbapedia:champions:{t}"] = {"source_id": "bulbapedia", "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                          "url": "https://bulbapedia.bulbagarden.net/wiki/" + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(text.encode())}
    for k in SEREBII:
        time.sleep(1)
        body = http_get(f"https://www.serebii.net/pokemonchampions/{k}.shtml")
        fn = d / f"serebii_{k}.html"; fn.write_bytes(body)
        m[f"serebii:champions:{k}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                       "url": f"https://www.serebii.net/pokemonchampions/{k}.shtml", "sha256": sha256_bytes(body)}
    m.save()
    print("champions pages", sum(1 for k in m if ":champions:" in k))


if __name__ == "__main__":
    main()
