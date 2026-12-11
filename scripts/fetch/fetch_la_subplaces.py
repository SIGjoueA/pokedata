"""Phase 7, lot 7e: wiki pages of the Legends: Arceus sub-places skipped in lot 7c → cache/maps/la7e/links.json (cache only, never committed).

  For each of the 43 places (name from the game text of PKHeX locations.json, English and French), one GET without following redirects on the page
  that would carry that name: Bulbapedia (English title), Poképédia (French title), Serebii Pokéarth Hisui (/pokearth/hisui/<name>.shtml).
  Kept: HTTP status, Location header, <title>, whether the page text contains the English name (Poképédia only), a date. No page text, no image.
One request per second and per site, honest User-Agent. Usage: fetch_la_subplaces.py [--refresh]
"""
import json, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_location_links import now, UA
from recheck_location_links import get
from common import CACHE, ROOT

OUT = CACHE / "maps" / "la7e" / "links.json"
TITLE = re.compile(rb"<title>(.*?)</title>", re.S | re.I)
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.replace("’", "'").lower())


def main():
    names = json.loads((CACHE / "pkhex-dump" / "locations.json").read_text("utf-8"))["la"]
    rep = json.loads((ROOT / "reports" / "phase7c-details.json").read_text("utf-8"))
    en_ix = {norm(v): k for k, v in names["en"].items()}
    res = json.loads(OUT.read_text("utf-8")) if OUT.exists() and "--refresh" not in sys.argv else {}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for s in rep["skipped"]:
        en = s["zone"]; mid = en_ix.get(norm(en)) or en_ix[norm("the " + en)]; fr = names["fr"][mid].strip(); game_en = names["en"][mid].strip()   # Bulbapedia titles follow the game name ("The Heartwood")
        cands = {"bulbapedia": ("en", "https://bulbapedia.bulbagarden.net/wiki/" + urllib.parse.quote(game_en.replace("’", "'").replace(" ", "_"), safe="_'")),
                 "pokepedia": ("fr", "https://www.pokepedia.fr/" + urllib.parse.quote(fr.replace("’", "'").replace(" ", "_"), safe="_'")),
                 "serebii": ("en", "https://www.serebii.net/pokearth/hisui/" + re.sub(r"[^a-z0-9']", "", en.replace("’", "'").lower()) + ".shtml")}
        for site, (lang, url) in cands.items():
            key = f"{en}|{site}"
            if key in res and res[key]["url"] == url and (site != "pokepedia" or "langlink_en" in res[key] or res[key].get("status") != 200 or norm((res[key].get("title") or "").split(" — ")[0]) != norm(fr)): continue
            r = get(url, want_body=True)
            body = r.get("body") or b""
            t = TITLE.search(body)
            title = re.sub(r"\s+", " ", t.group(1).decode("utf-8", "replace")).strip() if t else None
            res[key] = {"place": en, "met_id": mid, "site": site, "language": lang, "url": url, "status": r.get("status"), "location": r.get("location"), "title": title,
                        "mentions_en_name": norm(en) in norm(body.decode("utf-8", "replace")) if site == "pokepedia" and r.get("status") == 200 else None, "checked_at": now()}
            if site == "pokepedia" and r.get("status") == 200 and title and norm(title.split(" — ")[0]) == norm(fr):   # an own page: its English interlanguage link
                import time; time.sleep(1)
                with urllib.request.urlopen(urllib.request.Request("https://www.pokepedia.fr/api.php?" + urllib.parse.urlencode({"action": "query", "titles": fr, "prop": "langlinks", "lllang": "en", "format": "json"}), headers={"User-Agent": UA}), timeout=40) as q:
                    pg = next(iter(json.load(q)["query"]["pages"].values()))
                res[key]["langlink_en"] = (pg.get("langlinks") or [{}])[0].get("*")
            print(key, res[key]["status"], title)
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print("ok", len(res))


if __name__ == "__main__":
    main()
