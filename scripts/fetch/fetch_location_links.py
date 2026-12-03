"""Phase 6 (maps, links only): resolve and check the page of each location on Bulbapedia, Serebii Pokéarth and Poképédia.

  python3 scripts/fetch/fetch_location_links.py 6a|6b|6c|6d -> cache/maps/links_<lot>.json
  python3 scripts/fetch/fetch_location_links.py 6a --recheck-serebii   (Pokéarth pages only, existing cache)

For each location of the lot (official English / French names already in the base, region_id):
  bulbapedia  MediaWiki API (titles, redirects, pageprops.disambiguation, langlinks fr) then one GET of the canonical URL
  pokepedia   MediaWiki API (titles, redirects, category « Homonymie », langlinks en) then one GET of the canonical URL
  serebii     Pokéarth region index (drop-down: name -> /pokearth/<region>/<slug>.shtml) then one GET of the page (<title> only)
Only titles, revision ids, interlanguage links, HTTP status and the final URL are kept: no page text, no image.
Polite: one request per second and per site, honest User-Agent, local cache (a location already checked is not fetched again
unless --refresh is given).
"""
import datetime, json, os, re, sys, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, read_csv, sha256_text

UA = "pokedata-linkcheck/1.0 (+https://github.com/SIGjoueA/pokedata ; non-commercial fan database ; stores links only, no page content)"
DELAY = 1.0
LOTS = {"6a": ["rb", "y", "gs", "c", "rs", "e", "frlg", "dp", "pt", "hgss"],
        "6b": ["bw", "b2w2", "xy", "oras", "sm", "usum", "lgpe"],
        "6c": ["sw", "swisle", "swcrown", "bdsp", "la"],
        "6d": ["sv", "svmask", "svdisk", "za", "zadlc"]}
REGION = {"kanto": "Kanto", "johto": "Johto", "hoenn": "Hoenn", "sinnoh": "Sinnoh", "unova": "Unova", "kalos": "Kalos", "alola": "Alola",
          "galar": "Galar", "hisui": "Hisui", "paldea": "Paldea"}
API = {"bulbapedia": "https://bulbapedia.bulbagarden.net/w/api.php", "pokepedia": "https://www.pokepedia.fr/api.php"}
BASE = {"bulbapedia": "https://bulbapedia.bulbagarden.net/wiki/", "pokepedia": "https://www.pokepedia.fr/", "serebii": "https://www.serebii.net"}
_last, _lock = {}, threading.Lock()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _throttle(host):
    with _lock:
        wait = _last.get(host, 0) + DELAY - time.time()
        _last[host] = max(time.time(), _last.get(host, 0) + DELAY)
    if wait > 0:
        time.sleep(wait)


def http(url, data=None, tries=3):
    host = urllib.parse.urlsplit(url).netloc
    for i in range(tries):
        _throttle(host)
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **({"Content-Type": "application/x-www-form-urlencoded"} if data else {})})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.status, r.geturl(), r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i + 1 < tries:
                time.sleep(5 * (i + 1)); continue
            return e.code, url, b""
        except Exception as ex:
            if i + 1 < tries:
                time.sleep(5 * (i + 1)); continue
            return f"error:{type(ex).__name__}", url, b""


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("’", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def variants(name):
    """Official name and its plain forms: '(RS)', '(exterior)' suffixes and ' / ' alternatives removed."""
    out = []
    for v in [name, re.sub(r"\s*\([^()]*\)\s*$", "", name or ""), re.split(r"\s*/\s*", name or "")[0], re.sub(r"\s*\([^()]*\)\s*", " ", re.split(r"\s*/\s*", name or "")[0]).strip()]:
        v = (v or "").strip()
        if v and v not in out:
            out.append(v)
    for v in list(out):   # typographic apostrophe (Hau’oli, Kala’e) -> the straight one used by the wikis and Serebii
        if "’" in v and v.replace("’", "'") not in out:
            out.append(v.replace("’", "'"))
    for v in list(out):   # Gen 1-4 spelling in capitals ('SLOWPOKE Well', 'Puits RAMOLOSS') -> 'Slowpoke Well', 'Puits Ramoloss'
        c = re.sub(r"\b([A-ZÀ-Ý])([A-ZÀ-Ý]{3,})\b", lambda m: m.group(1) + m.group(2).lower(), v)
        if c not in out:
            out.append(c)
    return out


def wiki_url(site, title):
    return BASE[site] + urllib.parse.quote(title.replace(" ", "_"), safe="()_,.'!:-~*@$;&=+")


def mw_info(site, titles):
    """title asked -> {title, exists, disambig, revid, langlinks{}} (follows normalisation and redirects)."""
    res = {}
    titles = sorted(set(t for t in titles if t))
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        params = {"action": "query", "titles": "|".join(chunk), "prop": "pageprops|langlinks|info|categories", "lllimit": "max",
                  "cllimit": "max", "redirects": "1", "format": "json", "formatversion": "2"}
        if site == "pokepedia":
            params["clcategories"] = "Catégorie:Homonymie"
        pages, mapping, cont = {}, {}, {}
        while True:
            st, _, body = http(API[site], urllib.parse.urlencode({**params, **cont}).encode())
            if st != 200:
                print("API error", site, st, file=sys.stderr); break
            d = json.loads(body)
            q = d.get("query", {})
            for n in q.get("normalized", []): mapping[n["from"]] = n["to"]
            for r in q.get("redirects", []): mapping[r["from"]] = r["to"]
            for p in q.get("pages", []):
                cur = pages.setdefault(p["title"], {"title": p["title"], "exists": not p.get("missing") and not p.get("invalid"),
                                                     "disambig": False, "revid": p.get("lastrevid"), "langlinks": {}})
                if "disambiguation" in (p.get("pageprops") or {}): cur["disambig"] = True
                if any("Homonymie" in c.get("title", "") for c in p.get("categories", []) or []): cur["disambig"] = True
                cur.setdefault("categories", [])
                for c in p.get("categories", []) or []:
                    t_ = re.sub(r"^(Category|Catégorie):", "", c.get("title", ""))
                    if t_ not in cur["categories"]: cur["categories"].append(t_)
                for l in p.get("langlinks", []) or []:
                    cur["langlinks"].setdefault(l["lang"], l["title"])
            if "continue" in d:
                cont = {k: v for k, v in d["continue"].items()}
            else:
                break
        for t in chunk:
            final = t
            for _ in range(5):
                if final in mapping and mapping[final] != final: final = mapping[final]
                else: break
            res[t] = dict(pages.get(final) or {"title": final, "exists": False, "disambig": False, "revid": None, "langlinks": {}}, asked=t)
    return res


def pick(info, cands):
    tried = []
    for c in cands:
        i = info.get(c)
        tried.append({"asked": c, "title": (i or {}).get("title"), "exists": bool(i and i["exists"]), "disambig": bool(i and i["disambig"])})
        if i and i["exists"] and not i["disambig"]:
            return i, tried
    return None, tried


def check_page(site, title):
    url = wiki_url(site, title)
    st, final, body = http(url)
    same = urllib.parse.unquote(final).rstrip("/") == urllib.parse.unquote(url).rstrip("/")
    return {"url": url, "status": st, "final_url": final, "redirected": not same, "checked_at": now()}


def serebii_dirs(region, games):
    """Pokéarth directories to search for a location. Legends Z-A has its own 'region' (/pokearth/lumiosecity/), Paldea is split in three."""
    if region == "kalos" and games and set(games) <= {"za", "zadlc"}:
        return ["lumiosecity"]
    return {"paldea": ["paldea", "kitakami", "terarium"], "blueberry": ["terarium"]}.get(region, [region])


def serebii_index(region):
    st, final, body = http(f"{BASE['serebii']}/pokearth/{region}/")
    text = body.decode("latin-1", "replace")
    idx = {}
    for v, n in re.findall(r'<option[^>]*value="([^"]+)"[^>]*>([^<]+)', text, re.I):
        if re.fullmatch(rf"/pokearth/{region}/[^/]+\.shtml", v) and not v.endswith("index.shtml"):
            idx.setdefault(norm(n.strip()), (n.strip(), v))
    return idx


def serebii_check(s):
    """GET one Pokéarth page; keep the status, the final URL and the <title> ('Pokéarth - <Region> - <Location>') only."""
    if not s.get("path"):
        return
    url = BASE["serebii"] + urllib.parse.quote(s["path"], safe="/.'-_")
    st, final, body = http(url)
    m = re.search(r"<title>([^<]*)</title>", body.decode("utf-8", "replace"), re.I)
    raw = (m.group(1) if m else "").strip()
    tparts = [x.strip() for x in raw.split(" - ")]
    if len(tparts) >= 3 and "serebii" in tparts[-1].lower():      # generations 5+ : '<Location> - <Region> - Serebii.net Pokéarth'
        name, region = " - ".join(tparts[:-2]), tparts[-2]
    elif len(tparts) >= 3:                                        # generations 1-4 : 'Pokéarth - <Region> - <Location>'
        name, region = " - ".join(tparts[2:]), tparts[1]
    else:
        name, region = None, None
    s.update(url=url, status=st, final_url=final,
             redirected=urllib.parse.unquote(final).rstrip("/") != urllib.parse.unquote(url).rstrip("/"),
             title=name, title_region=region,
             checked_at=now(), revision=None, sha=sha256_text(f"{url}|{st}|{raw}"))


def main():
    lot = sys.argv[1] if len(sys.argv) > 1 else "6a"
    if "--categories" in sys.argv:   # add the Bulbapedia categories (area of a sub-location) to the pages of an existing cache; no GET of pages
        out_path = CACHE / "maps" / f"links_{lot}.json"
        data = json.loads(out_path.read_text("utf-8"))
        titles = [v["bulbapedia"]["page"]["title"] for v in data["locations"].values() if v["bulbapedia"].get("page")]
        info = mw_info("bulbapedia", titles)
        for v in data["locations"].values():
            pg = v["bulbapedia"].get("page")
            if pg: pg["categories"] = (info.get(pg["title"]) or {}).get("categories", [])
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
        print("categories added", sum(1 for v in data["locations"].values() if (v["bulbapedia"].get("page") or {}).get("categories")), file=sys.stderr)
        return
    if "--recheck-serebii" in sys.argv:   # re-read the Pokéarth pages of an existing cache (title parsing fixed), wikis untouched
        out_path = CACHE / "maps" / f"links_{lot}.json"
        data = json.loads(out_path.read_text("utf-8"))
        for v in data["locations"].values():
            serebii_check(v["serebii"])
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
        print("serebii rechecked", sum(1 for v in data["locations"].values() if v["serebii"].get("status") == 200), file=sys.stderr)
        return
    refresh = "--refresh" in sys.argv
    games = LOTS[lot]
    out_path = CACHE / "maps" / f"links_{lot}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(out_path.read_text("utf-8")) if out_path.exists() and not refresh else {}
    loc_ids = {r["location_id"] for r in read_csv("location_game") if r["game_id"] in games}
    for other in sorted((CACHE / "maps").glob("links_*.json")):   # a location is checked once, in the first lot where it appears
        if other.name != out_path.name:
            loc_ids -= set(json.loads(other.read_text("utf-8"))["locations"])
    loc_ids = sorted(loc_ids)
    region = {r["id"]: r["region_id"] for r in read_csv("location")}
    names = {}
    for r in read_csv("translation"):
        if r["entity_type"] == "location" and r["field"] == "name" and not r.get("game_id") and r["language_id"] in ("en", "fr"):
            names[(r["entity_id"], r["language_id"])] = r["text"]
    for l in loc_ids:   # a few locations have no official name in the base: Bulbapedia-style title from the identifier
        if not names.get((l, "en")):
            rg = region.get(l) or ""
            names[(l, "en")] = " ".join(w.capitalize() for w in re.sub(rf"^{rg}-", "", l.split("--")[0]).split("-"))
    todo = [l for l in loc_ids if l not in old.get("locations", {})]
    print(lot, len(loc_ids), "locations,", len(todo), "to check", file=sys.stderr)
    locs = {l: {"region": region.get(l), "en": names.get((l, "en")), "fr": names.get((l, "fr"))} for l in todo}

    def b_cands(l):
        R = REGION.get(locs[l]["region"], "")
        c = []
        m = re.fullmatch(r"(\w+) Sector \d+", locs[l]["en"] or "")
        if m:   # Legends Z-A sectors: the page that groups them is the district ('Bleu Sector 1' -> 'Bleu District')
            c += [f"{m.group(1)} District"]
        for v in variants(locs[l]["en"]):
            c += [f"{R} {v}", f"{v} ({R})", v]
        return c

    def p_cands(l):
        R = REGION.get(locs[l]["region"], "")
        c = []
        m = re.search(r"arrondissement de (.+)$", locs[l]["fr"] or "")
        if m and re.fullmatch(r"\w+ Sector \d+", locs[l]["en"] or ""):   # '3ᵉ arrondissement de Jaunemont' -> district page 'Jaunemont'
            c += [m.group(1)]
        for v in variants(locs[l]["fr"]):
            c += [f"{v} ({R})", v]
        return c

    # 1. wikis by official names
    infos = {"bulbapedia": mw_info("bulbapedia", [c for l in todo for c in b_cands(l)]),
             "pokepedia": mw_info("pokepedia", [c for l in todo for c in p_cands(l)])}
    res = {}
    for l in todo:
        b, bt = pick(infos["bulbapedia"], b_cands(l))
        p, pt = pick(infos["pokepedia"], p_cands(l))
        res[l] = {"bulbapedia": {"page": b, "tried": bt, "via": "name" if b else None}, "pokepedia": {"page": p, "tried": pt, "via": "name" if p else None}}
    # 2. one source found, the other not: follow the interlanguage link of the found page (confirmation still needs the way back)
    need_b = {l: res[l]["pokepedia"]["page"]["langlinks"].get("en") for l in todo if not res[l]["bulbapedia"]["page"] and res[l]["pokepedia"]["page"]}
    need_p = {l: res[l]["bulbapedia"]["page"]["langlinks"].get("fr") for l in todo if not res[l]["pokepedia"]["page"] and res[l]["bulbapedia"]["page"]}
    ib = mw_info("bulbapedia", [t for t in need_b.values() if t])
    ip = mw_info("pokepedia", [t for t in need_p.values() if t])
    for l, t in need_b.items():
        if t:
            b, bt = pick(ib, [t]); res[l]["bulbapedia"]["tried"] += bt
            if b: res[l]["bulbapedia"].update(page=b, via="langlink")
    for l, t in need_p.items():
        if t:
            p, pt = pick(ip, [t]); res[l]["pokepedia"]["tried"] += pt
            if p: res[l]["pokepedia"].update(page=p, via="langlink")
    # 3. Serebii Pokéarth index of each region
    lgames = {}
    for r in read_csv("location_game"):
        lgames.setdefault(r["location_id"], set()).add(r["game_id"])
    dirs = {l: serebii_dirs(locs[l]["region"], lgames.get(l)) for l in todo}
    sidx = {d: serebii_index(d) for d in sorted({d for v in dirs.values() for d in v})}
    for l in todo:
        rg = locs[l]["region"]; R = REGION.get(rg, "")
        keys = [norm(v) for v in variants(locs[l]["en"])]
        for site in ("bulbapedia", "pokepedia"):
            pg = res[l][site]["page"]
            t = pg and (pg["title"] if site == "bulbapedia" else pg["langlinks"].get("en"))
            if t:
                t = re.sub(rf"^{R}\s+|\s+\({R}\)$", "", t)
                keys.append(norm(t))
        hit = next(((k, sidx[d][k]) for d in dirs[l] for k in keys if k in sidx[d]), None)
        res[l]["serebii"] = {"index_name": hit[1][0] if hit else None, "path": hit[1][1] if hit else None, "tried": keys, "dirs": dirs[l]}

    # 4. GET every chosen page (one per site and location), sites in parallel, 1 request/s per site
    def run_site(site):
        for l in todo:
            if site == "serebii":
                serebii_check(res[l]["serebii"])
            else:
                pg = res[l][site]["page"]
                if not pg: continue
                res[l][site].update(check_page(site, pg["title"]))
                res[l][site]["sha"] = sha256_text(f"{pg['title']}|{pg['revid']}")
    ths = [threading.Thread(target=run_site, args=(s,)) for s in ("bulbapedia", "pokepedia", "serebii")]
    for t in ths: t.start()
    for t in ths: t.join()

    data = old or {"lot": lot, "games": games, "user_agent": UA, "locations": {}}
    for l in todo:
        data["locations"][l] = {**locs[l], **res[l]}
    data["retrieved_at"] = now()
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
    ok = {s: sum(1 for v in data["locations"].values() if v[s].get("status") == 200) for s in ("bulbapedia", "pokepedia", "serebii")}
    print("written", out_path, len(data["locations"]), "locations ; HTTP 200 :", ok, file=sys.stderr)


if __name__ == "__main__":
    main()
