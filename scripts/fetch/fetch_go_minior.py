"""Phase 7, lot 7f: release evidence for the Minior core forms in Pokémon GO → cache/go/minior7f/ and cache/manifest.json (cache only, never committed).

  go7f:bulbapedia  Bulbapedia « Minior (GO) » (wikitext, revision pinned)
  go7f:pogowiki    Pokémon GO Wiki (Fandom) « Minior » (wikitext, revision pinned)
  go7f:serebii-{orionids,leonids,geminids}  Serebii Pokémon GO event pages « Minior Showers » (HTML)
One request per second, honest User-Agent.
"""
import json, os, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

D = CACHE / "go" / "minior7f"


def main():
    D.mkdir(parents=True, exist_ok=True); m = load_manifest()
    for key, api, page, base in [("bulbapedia", "https://bulbapedia.bulbagarden.net/w/api.php", "Minior (GO)", "https://bulbapedia.bulbagarden.net/wiki/"),
                                 ("pogowiki", "https://pokemongo.fandom.com/api.php", "Minior", "https://pokemongo.fandom.com/wiki/")]:
        time.sleep(1)
        q = json.loads(http_get(api + "?" + urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
                                                                       "titles": page, "redirects": "1", "format": "json", "formatversion": "2"})))["query"]["pages"][0]
        rv = q["revisions"][0]; body = rv["slots"]["main"]["content"].encode("utf-8")
        fn = D / f"{key}.wikitext"; fn.write_bytes(body)
        m[f"go7f:{key}"] = {"source_id": key, "revision": str(rv["revid"]), "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                            "url": base + urllib.parse.quote(q["title"].replace(" ", "_"), safe="_()'%") + f" (oldid {rv['revid']})", "sha256": sha256_bytes(body)}
    for ev in ("orionids", "leonids", "geminids"):
        time.sleep(1)
        url = f"https://www.serebii.net/pokemongo/events/miniorshowers-{ev}.shtml"; body = http_get(url)
        fn = D / f"serebii-{ev}.html"; fn.write_bytes(body)
        m[f"go7f:serebii-{ev}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)), "url": url, "sha256": sha256_bytes(body)}
    save_manifest(m); print("ok", [k for k in m if k.startswith("go7f:")])


if __name__ == "__main__":
    main()
