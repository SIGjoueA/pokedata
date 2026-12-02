"""Fetch wiki pages of lot 5b (move flags, effects, Z / Max / G-Max) into cache/moves/ and record them in cache/manifest.json.

  bulbapedia  every 'Name (move)' page + mechanic list pages (sound, punch, contact…) + Z-Move, Max Move, G-Max Move
  pokepedia   every official French name + mechanic pages + Gigamax / Capacité Z
The pages are only read to confirm structured facts (rule: 2 of 3); no prose is stored in the database.
Polite: MediaWiki API, identifiable User-Agent, local cache. Existing manifest entries with the same revision are kept.
"""
import csv, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, sha256_bytes
from fetch_sources import NOW
from fetch_more import mw_batch, Manifest

OUT = CACHE / "moves"
OUT.mkdir(exist_ok=True)

BULBA_LISTS = [
    "Sound-based move", "Punching move", "Biting move", "Pulse move", "Ball and bomb move",
    "Dance move", "Wind move", "Slicing move", "Contact", "Powder and spore move",
    "Iron Fist (Ability)", "Strong Jaw (Ability)", "Mega Launcher (Ability)", "Bulletproof (Ability)",
    "Overcoat (Ability)", "Soundproof (Ability)", "Punk Rock (Ability)",
    "Z-Move", "Z-Crystal", "Max Move", "G-Max Move", "Gigantamax", "Move variations", "List of moves",
    "Recoil", "Flinch", "Sharpness (Ability)", "Wind Rider (Ability)",
]
POKEPEDIA_LISTS = [
    "Capacité sonore", "Capacité à contact", "Poing de Fer", "Liste des capacités", "Capacité Z",
    "Gigamax", "Dynamax", "Cristal Z", "Roche Royale", "Anti-Bruit", "Envelocape",
    "Incisif", "Méga Blaster", "Pare-Balles", "Prognathe", "Danseuse (talent)", "Aéroporté",
]

GMAX_EN = [
    "G-Max Wildfire", "G-Max Befuddle", "G-Max Volt Crash", "G-Max Gold Rush", "G-Max Chi Strike",
    "G-Max Terror", "G-Max Resonance", "G-Max Cuddle", "G-Max Replenish", "G-Max Malodor",
    "G-Max Stonesurge", "G-Max Wind Rage", "G-Max Stun Shock", "G-Max Finale", "G-Max Depletion",
    "G-Max Gravitas", "G-Max Volcalith", "G-Max Sandblast", "G-Max Snooze", "G-Max Tartness",
    "G-Max Sweetness", "G-Max Smite", "G-Max Steelsurge", "G-Max Meltdown", "G-Max Foam Burst",
    "G-Max Centiferno", "G-Max Vine Lash", "G-Max Cannonade", "G-Max Drum Solo", "G-Max Fireball",
    "G-Max Hydrosnipe", "G-Max One Blow", "G-Max Rapid Flow",
]
GMAX_FR = [
    "Fournaise G-Max", "Illusion G-Max", "Foudre G-Max", "Pactole G-Max", "Frappe G-Max",
    "Hantise G-Max", "Résonance G-Max", "Câlin G-Max", "Récolte G-Max", "Pestilence G-Max",
    "Récif G-Max", "Rafale G-Max", "Choc G-Max", "Cure G-Max", "Usure G-Max",
    "Ondes G-Max", "Téphra G-Max", "Enlisement G-Max", "Torpeur G-Max", "Corrosion G-Max",
    "Nectar G-Max", "Sentence G-Max", "Percée G-Max", "Fonte G-Max", "Bulles G-Max",
    "Combustion G-Max", "Fouet G-Max", "Canonnade G-Max", "Percussion G-Max", "Pyroball G-Max",
    "Gâchette G-Max", "Coup Final G-Max", "Multicoup G-Max",
]


def names_from_db():
    en, fr = {}, {}
    path = ROOT / "db/data/translation.csv"
    if not path.exists():
        return en, fr
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["entity_type"] == "move" and r["field"] == "name":
            if r["language_id"] == "en":
                en[r["entity_id"]] = r["text"]
            elif r["language_id"] == "fr":
                fr[r["entity_id"]] = r["text"]
    return en, fr


def save(m, site, title, final, rev, text, base):
    fn = OUT / f"{site}_{re.sub(r'[^A-Za-z0-9]+', '_', title)}.wiki"
    fn.write_text(text, "utf-8")
    m[f"{site}:move:{title}"] = {"source_id": site, "revision": str(rev), "retrieved_at": NOW,
                                 "path": str(fn.relative_to(ROOT)),
                                 "url": base + urllib.parse.quote(final.replace(" ", "_")),
                                 "sha256": sha256_bytes(text.encode())}


def main():
    m = Manifest()
    en, fr = names_from_db()
    bulba_titles = list(dict.fromkeys(BULBA_LISTS + [f"{n} (move)" for n in en.values()] + [f"{n} (move)" for n in GMAX_EN] + GMAX_EN))
    poke_titles = list(dict.fromkeys(POKEPEDIA_LISTS + list(fr.values()) + GMAX_FR))
    print("titles bulbapedia", len(bulba_titles), "pokepedia", len(poke_titles))
    for site, api, base, titles in [
        ("bulbapedia", "https://bulbapedia.bulbagarden.net/w/api.php", "https://bulbapedia.bulbagarden.net/wiki/", bulba_titles),
        ("pokepedia", "https://www.pokepedia.fr/api.php", "https://www.pokepedia.fr/", poke_titles),
    ]:
        got = mw_batch(api, titles)
        miss = 0
        for t in titles:
            if t not in got:
                miss += 1
                continue
            final, rev, text = got[t]
            save(m, site, t, final, rev, text, base)
        print(site, "got", len(got), "missing", miss)
    m.save()
    print("move pages in manifest", sum(1 for k in m if ":move:" in k))


if __name__ == "__main__":
    main()
