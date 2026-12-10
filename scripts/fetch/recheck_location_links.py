"""Phase 6, lot 6f (maps, links only): re-check the location links of generations 1-5 and collect the Serebii per-game location pages.

  python3 scripts/fetch/recheck_location_links.py  -> cache/maps/links_recheck.json

  1. every link now published for a location of rb, y, gs, c, rs, e, frlg, dp, pt, hgss, bw, b2w2 (location_link.csv): one GET, redirects NOT followed
     (a 3xx is recorded with its Location, it is not a valid link);
  2. the pages found in the lot 6a / 6b caches for those locations that are not published today (candidates for the rules of lots 6c and 6d);
  3. the Serebii per-generation Pokéarth indexes of Kanto (/kanto/1st/, 2nd, 3rd, 4th) and each location page they list: HTTP status and <title> only.
Only the status, the Location header, the <title> of Pokéarth pages and a date are kept: no page text, no image. One request per second and per
site, honest User-Agent; a URL already in the cache is not fetched again (--refresh to redo everything).
"""
import json, os, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_location_links import UA, now, _throttle
from common import CACHE, read_csv

G15 = {"rb", "y", "gs", "c", "rs", "e", "frlg", "dp", "pt", "hgss", "bw", "b2w2"}
OUT = CACHE / "maps" / "links_recheck.json"
SB = "https://www.serebii.net"
GEN_INDEX = {g: f"{SB}/pokearth/kanto/{g}/" for g in ("1st", "2nd", "3rd", "4th")}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


_OP = urllib.request.build_opener(_NoRedirect)


def get(url, want_body=False, tries=3):
    host = urllib.parse.urlsplit(url).netloc
    for i in range(tries):
        _throttle(host)
        try:
            with _OP.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                body = r.read() if want_body or "serebii" in host else b""
                return {"status": r.status, "body": body}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i + 1 < tries:
                time.sleep(5 * (i + 1)); continue
            return {"status": e.code, "location": e.headers.get("Location"), "body": b""}
        except Exception as ex:
            if i + 1 < tries:
                time.sleep(5 * (i + 1)); continue
            return {"status": f"error:{type(ex).__name__}", "body": b""}


def title_of(body):
    m = re.search(rb"<title>(.*?)</title>", body or b"", re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1).decode("cp1252", "replace")).strip() if m else None


def main(refresh=False):
    cache = {} if refresh or not OUT.exists() else json.loads(OUT.read_text("utf-8"))
    urls = cache.setdefault("urls", {})
    lg = {}
    for r in read_csv("location_game"): lg.setdefault(r["location_id"], set()).add(r["game_id"])
    scope = {l for l, gs in lg.items() if gs & G15}
    links = [r for r in read_csv("location_link") if r["location_id"] in scope]
    pub = {r["url"] for r in links}
    todo = {r["url"] for r in links}
    for lot in ("6a", "6b"):
        lk = json.loads((CACHE / "maps" / f"links_{lot}.json").read_text("utf-8"))
        for lid, L in lk["locations"].items():
            if lid not in scope: continue
            for s in ("bulbapedia", "pokepedia", "serebii"):
                e = L[s]
                if e.get("url") and e.get("status") == 200 and not e.get("redirected") and e["url"] not in pub: todo.add(e["url"])
    pergame = cache.setdefault("pergame", {})
    for gen, iurl in GEN_INDEX.items():
        if gen not in pergame:
            r = get(iurl, True)
            assert r["status"] == 200, (iurl, r["status"])
            import html
            pg = {urllib.parse.unquote(h): html.unescape(t).strip() for h, t in re.findall(rf'<option value="(/pokearth/kanto/{gen}/[^"/]+\.shtml)">([^<]*)</option>', r["body"].decode("cp1252", "replace"))}
            pergame[gen] = {"index_url": iurl, "index_checked_at": now(), "pages": pg}
        todo |= {SB + p for p in pergame[gen]["pages"]}
    n = 0
    lock = threading.Lock()
    by_host = {}
    for u in sorted(todo - set(urls) if not refresh else todo): by_host.setdefault(urllib.parse.urlsplit(u).netloc, []).append(u)

    def run(host_urls):
        nonlocal n
        for u in host_urls:
            r = get(u)
            e = {"status": r["status"], "checked_at": now(), **({"location": r["location"]} if r.get("location") else {})}
            if "serebii" in u and r["status"] == 200: e["title"] = title_of(r["body"])
            with lock:
                urls[u] = e; n += 1
                if n % 60 == 0: OUT.write_text(json.dumps(cache, ensure_ascii=False, indent=0, sort_keys=True), "utf-8"); print(n, flush=True)
    ts = [threading.Thread(target=run, args=(v,)) for v in by_host.values()]
    [t.start() for t in ts]; [t.join() for t in ts]
    cache["retrieved_at"] = now(); cache["scope_games"] = sorted(G15); cache["user_agent"] = UA
    OUT.write_text(json.dumps(cache, ensure_ascii=False, indent=0, sort_keys=True), "utf-8")
    print("done", len(urls), "urls", {g: len(v["pages"]) for g, v in pergame.items()})


if __name__ == "__main__":
    main("--refresh" in sys.argv)
