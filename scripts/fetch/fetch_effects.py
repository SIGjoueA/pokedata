"""Fetch the pages of phase 5, lot 5e (effects of abilities and held items) into cache/effects/.

  bulbapedia  « <Ability> (Ability) » and « <Item> »       (wikitext + revid, MediaWiki API, 50 titles per request)
  pokepedia   « <Talent> (talent) » and « <Objet> »         (wikitext + revid)
  serebii     abilitydex/<slug>.shtml and itemdex/<slug>.shtml (html)
Only the abilities and items of scripts/phases/effects_data.py are fetched. The pages are read to confirm structured effects (rule: 2 of 3);
no wiki prose is stored in the database. Polite: 1 request/second, identifiable User-Agent, local cache.
"""
import csv, os, re, sqlite3, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "phases"))
from common import CACHE, ROOT, sha256_bytes
from fetch_sources import NOW, http_get
from fetch_more import mw_batch, Manifest
import effects_data as ED

PK = CACHE / "pokeapi/data/v2/csv"


def names():
    db = sqlite3.connect(ROOT / "build" / "pokedata.sqlite")
    ab = {}
    for sid, slug in db.execute("SELECT id, slug FROM ability"):
        ab[slug] = {l: t for l, t in db.execute("SELECT language_id, text FROM translation WHERE entity_type='ability' AND entity_id=? AND field='name' AND language_id IN ('en','fr')", (str(sid),))}
    ids = {r["identifier"]: r["id"] for r in csv.DictReader(open(PK / "items.csv", encoding="utf-8"))}
    nm = {}
    for r in csv.DictReader(open(PK / "item_names.csv", encoding="utf-8")):
        if r["local_language_id"] in ("5", "9"):
            nm.setdefault(r["item_id"], {})["fr" if r["local_language_id"] == "5" else "en"] = r["name"]
    nm.setdefault(ids["roseli-berry"], {}).update({"en": "Roseli Berry", "fr": "Baie Selro"})   # no names in PokeAPI yet
    it = {k: nm[ids[k]] for k in ED.ITEMS}
    return {k: ab[k] for k in ED.ABILITIES}, it


def main():
    m = Manifest()
    d = CACHE / "effects"; d.mkdir(exist_ok=True)
    ab, it = names()
    jobs = []   # (kind, slug, bulba title, pokepedia title, serebii page)
    for k, n in ab.items(): jobs.append(("ability", k, f"{n['en']} (Ability)", f"{n['fr']} (talent)", f"abilitydex/{re.sub(r'[^a-z0-9]', '', n['en'].lower())}"))
    for k, n in it.items(): jobs.append(("item", k, n["en"], n["fr"], f"itemdex/{re.sub(r'[^a-z0-9]', '', n['en'].lower())}"))
    jobs = [(a, b, c.replace("\u2019", "'"), d_.replace("\u2019", "'"), e) for a, b, c, d_, e in jobs]
    for site, api, base, idx in (("bulbapedia", "https://bulbapedia.bulbagarden.net/w/api.php", "https://bulbapedia.bulbagarden.net/wiki/", 2),
                                 ("pokepedia", "https://www.pokepedia.fr/api.php", "https://www.pokepedia.fr/", 3)):
        jobs_ = [j for j in jobs if not (f"{site}:effects:{j[0]}:{j[1]}" in m and (d / f"{site}_{j[0]}_{j[1]}.wiki").exists())]   # lot 5e2 : only the new pages
        titles = [j[idx] for j in jobs_]
        plain = {j[idx]: j[idx][:-len(" (talent)")] for j in jobs_ if idx == 3 and j[0] == "ability"}   # Pokepedia: « X (talent) » only when X is ambiguous
        got = mw_batch(api, titles + sorted(set(plain.values())))
        for t, pl in plain.items():
            if t not in got and pl in got: got[t] = got[pl]
        for j in jobs_:
            t = j[idx]
            if t not in got:
                print("MISSING", site, j[0], j[1], t); continue
            final, rev, text = got[t]
            fn = d / f"{site}_{j[0]}_{j[1]}.wiki"
            fn.write_text(text, "utf-8")
            m[f"{site}:effects:{j[0]}:{j[1]}"] = {"source_id": site, "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                                  "url": base + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(text.encode())}
    for j in jobs:
        fn = d / f"serebii_{j[0]}_{j[1]}.html"
        key = f"serebii:effects:{j[0]}:{j[1]}"
        if key in m and fn.exists(): continue
        time.sleep(1)
        try:
            body = http_get(f"https://www.serebii.net/{j[4]}.shtml")
        except Exception as ex:
            print("MISSING serebii", j[0], j[1], j[4], ex); continue
        fn.write_bytes(body)
        m[key] = {"source_id": "serebii", "revision": NOW[:10], "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                  "url": f"https://www.serebii.net/{j[4]}.shtml", "sha256": sha256_bytes(body)}
        m.save()
    m.save()
    print("effects pages", sum(1 for k in m if ":effects:" in k))


if __name__ == "__main__":
    main()
