"""Lot 8a (15/12/2026): pages that confirm the evolution of an event Pokémon (Own Tempo Rockruff of Ultra Sun / Ultra Moon -> Dusk Form Lycanroc).

  bulbapedia  « Lycanroc (Pokémon) » (wikitext + revid)
  pokepedia   « Lougaroc » (wikitext + revid)
  serebii     Ultra Sun / Ultra Moon Pokédex page of Lycanroc (HTML, facts only)
Polite: MediaWiki API, 1 request/second, identifiable User-Agent, local cache, recorded in cache/manifest.json.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, save_wiki


def main():
    m = load_manifest()
    for api, site, base, title in [("https://bulbapedia.bulbagarden.net/w/api.php", "bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/", "Lycanroc (Pokémon)"),
                                   ("https://www.pokepedia.fr/api.php", "pokepedia", "https://www.pokepedia.fr/", "Lougaroc")]:
        got = mw_batch(api, [title])
        final, rev, text = got[title]
        save_wiki(m, site, title, final, rev, text, base)
        print(site, final, rev, len(text))
    d = CACHE / "serebii"; d.mkdir(exist_ok=True)
    time.sleep(1)
    url = "https://www.serebii.net/pokedex-sm/745.shtml"
    raw = http_get(url).decode("latin-1").encode("utf-8")   # Serebii serves ISO-8859-1; the cache is UTF-8
    fn = d / "pokedex-sm_745.html"
    fn.write_bytes(raw)
    m["serebii:pokedex-sm-745"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)), "url": url, "sha256": sha256_bytes(raw)}
    print("serebii", len(raw))
    save_manifest(m)


if __name__ == "__main__":
    main()
