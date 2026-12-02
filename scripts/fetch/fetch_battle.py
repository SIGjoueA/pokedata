"""Fetch the wiki pages of phase 5 (battle mechanics) into cache/battle/ and record them in cache/manifest.json.

  bulbapedia  mechanics pages (wikitext + revid): type chart, critical hits, damage, stat modifiers, weather, terrain, status conditions…
  pokepedia   the same topics (wikitext + revid)
  serebii     a few static pages (html): type chart, critical hits, weather, terrain, natures, damage
The pages are only read to cross-check numbers (rule: 2 of 3 wikis); no prose is stored in the database.
Polite: MediaWiki API, 1 request/second, identifiable User-Agent, local cache.
"""
import json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, Manifest

BULBA = ["Type", "Type/Type chart", "Critical hit", "Damage", "Weather", "Terrain", "Nature", "Status condition", "Same-type attack bonus", "Stat",
         "Stat modifier", "Terastal phenomenon", "Dynamax", "Mega Evolution", "Z-Move", "Priority", "Gravity (move)", "Trick Room (move)",
         "Magic Room (move)", "Wonder Room (move)", "Burn (status condition)", "Paralysis (status condition)", "Poison (status condition)",
         "Freeze (status condition)", "Sleep (status condition)", "Confusion (status condition)", "Infatuation", "Flinch", "Frostbite (status condition)",
         "Electric Terrain (move)", "Grassy Terrain (move)", "Misty Terrain (move)", "Psychic Terrain (move)", "Hail (move)", "Snowscape (move)",
         "Sandstorm (move)", "Rain Dance (move)", "Sunny Day (move)", "Generation I type chart", "Badly poisoned"]
POKEPEDIA = ["Table des types", "Coup critique", "Météo (mécanisme)", "Champ", "Nature", "Altération d'état", "Altération des statistiques",
             "Statistique", "Statistiques", "Brûlure", "Paralysie", "Empoisonnement", "Empoisonnement grave", "Gel", "Sommeil", "Confusion",
             "Attraction", "Peur", "STAB", "Priorité", "Gravité", "Distorsion", "Téracristal", "Dynamax", "Capacité Z", "Grêle", "Neige",
             "Tempête de sable", "Ensoleillement", "Pluie", "Champ Électrifié", "Champ Herbu", "Champ Brumeux", "Champ Psychique", "Zone Magique",
             "Zone Étrange", "Calcul des dégâts", "Calcul des statistiques", "Gravité/Génération 8", "Champ Électrifié/Génération 8", "Champ Herbu/Génération 8"]
SEREBII = ["type", "criticalhits", "weather", "natures", "terrain", "damage"]


def main():
    m = Manifest()
    d = CACHE / "battle"; d.mkdir(exist_ok=True)
    for site, api, base, titles in [("bulbapedia", "https://bulbapedia.bulbagarden.net/w/api.php", "https://bulbapedia.bulbagarden.net/wiki/", BULBA),
                                    ("pokepedia", "https://www.pokepedia.fr/api.php", "https://www.pokepedia.fr/", POKEPEDIA)]:
        got = mw_batch(api, titles)
        for t in titles:
            if t not in got:
                print("MISSING", site, t); continue
            final, rev, text = got[t]
            fn = d / f"{site}_{re.sub(r'[^A-Za-z0-9]+', '_', t)}.wiki"
            fn.write_text(text, "utf-8")
            m[f"{site}:battle:{t}"] = {"source_id": site, "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                       "url": base + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(text.encode())}
    for p in SEREBII:
        time.sleep(1)
        body = http_get(f"https://www.serebii.net/games/{p}.shtml")
        fn = d / f"serebii_{p}.html"; fn.write_bytes(body)
        m[f"serebii:battle:{p}"] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                    "url": f"https://www.serebii.net/games/{p}.shtml", "sha256": sha256_bytes(body)}
    m.save()
    print("battle pages", sum(1 for k in m if ":battle:" in k))


if __name__ == "__main__":
    main()
