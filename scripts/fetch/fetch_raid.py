"""Fetch the pages of phase 5, lot 5c-1 (Max / Tera raid tiers and Tera raid events, GO Max Battles) into cache/raid/.

  bulbapedia  Tera Raid Battle, Max Raid Battle, Dynamax (GO)   (wikitext + revid)
  pokepedia   Raid Téracristal, Raid Téracristal événementiel, Raid Dynamax, Cristal de raid événementiel N  (wikitext + revid)
  pogowiki    Max Battle (Fandom)
  serebii     Tera Raid Battles, Tera Raid Battle Events, Max Raid Battles (Sword/Shield), GO Max Battles  (html)
The pages only confirm numbers and dates (rule: 2 of 3 sources); no prose is stored in the database.
Polite: 1 request/second, identifiable User-Agent, local cache.
"""
import json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, Manifest

BULBA = ["Tera Raid Battle", "Max Raid Battle", "Dynamax (GO)", "Gigantamax (GO)"]
POKEPEDIA = ["Raid Téracristal", "Raid Téracristal événementiel", "Raid Dynamax"]
POKEPEDIA_EVENTS = list(range(1, 100))      # « Cristal de raid événementiel N » (pages that do not exist are skipped)
POGOWIKI = ["Max Battle"]
SEREBII = {"tera": "scarletviolet/teraraidbattles", "tera-events": "scarletviolet/teraraidbattleevents",
           "max": "swordshield/maxraidbattles", "go-max": "pokemongo/maxbattles"}


def save(m, key, site, title, rev, text, base, final):
    d = CACHE / "raid"; d.mkdir(exist_ok=True)
    fn = d / f"{site}_{re.sub(r'[^A-Za-z0-9]+', '_', title)}.wiki"
    fn.write_text(text, "utf-8")
    m[key] = {"source_id": site, "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
              "url": base + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(text.encode())}


def get_retry(url, tries=5):
    for i in range(tries):
        try:
            return http_get(url)
        except Exception as e:
            print("retry", url, e); time.sleep(5 * (i + 1))
    raise RuntimeError(url)


def main():
    m = Manifest()
    for site, api, base, titles in [("bulbapedia", "https://bulbapedia.bulbagarden.net/w/api.php", "https://bulbapedia.bulbagarden.net/wiki/", BULBA),
                                    ("pokepedia", "https://www.pokepedia.fr/api.php", "https://www.pokepedia.fr/",
                                     POKEPEDIA + [f"Cristal de raid événementiel {n}" for n in POKEPEDIA_EVENTS]),
                                    ("pogowiki", "https://pokemongo.fandom.com/api.php", "https://pokemongo.fandom.com/wiki/", POGOWIKI)]:
        got = mw_batch(api, titles)
        for t in titles:
            if t not in got:
                if not t.startswith("Cristal de raid"): print("MISSING", site, t)
                continue
            final, rev, text = got[t]
            save(m, f"{site}:raid:{t}", site, t, rev, text, base, final)
    for k, p in SEREBII.items():
        time.sleep(1)
        body = http_get(f"https://www.serebii.net/{p}.shtml")
        fn = CACHE / "raid" / f"serebii_{k}.html"; fn.write_bytes(body)
        m[f"serebii:raid:{k}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                  "url": f"https://www.serebii.net/{p}.shtml", "sha256": sha256_bytes(body)}
    # one Serebii page per Tera raid event (dates, level, Tera Type, stars, HP multiplier, shield, scripted actions)
    idx = (CACHE / "raid" / "serebii_tera-events.html").read_text("latin-1")
    ev = CACHE / "raid" / "serebii-events"; ev.mkdir(exist_ok=True)
    for link in re.findall(r'value="(/scarletviolet/teraraidbattles/event-[^"]+\.shtml)"', idx):
        slug = link.rsplit("/", 1)[1][:-6]
        key = f"serebii:raid:{slug}"
        fn = ev / f"{slug}.html"
        if key in m and fn.exists(): continue
        time.sleep(1)
        body = get_retry("https://www.serebii.net" + link)
        fn.write_bytes(body)
        m[key] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                  "url": "https://www.serebii.net" + link, "sha256": sha256_bytes(body)}
        if len(m) % 10 == 0: m.save()
    m.save()
    print("raid pages", sum(1 for k in m if ":raid:" in k))


if __name__ == "__main__":
    main()
