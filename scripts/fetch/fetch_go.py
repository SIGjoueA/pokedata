"""Phase 4 (Pokémon GO) sources → cache/go/ and cache/manifest.json.

  gm          GAME_MASTER: alexelgt/game_masters (main, more recent) and PokeMiners/game_masters (cross-read), pinned commit
  bulbapedia  « List of Pokémon by base stats (GO) », « List of moves in Pokémon GO », and the {{Spindata/GO}} blocks of
              every species page (only these blocks are kept: the fingerprint covers the useful content)
  pogowiki    Pokémon GO Wiki (Fandom): « Possible attacks » section of every species page (moves, removed / event moves)
  go4c        lot 4c: Bulbapedia « Event Pokémon (GO) », Pokémon GO Wiki « List of Event Pokémon by release date » + « Event Pokémon »
  go4b        lot 4b pages (trades, friendship, IV floors, lucky, raids, Shadow): Bulbapedia and Pokémon GO Wiki (wikitext),
              Serebii (HTML reduced to text: the fingerprint covers the text)
Polite: MediaWiki API, 1 request/second, small batches, identifiable User-Agent.
"""
import csv, json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CACHE, ROOT, load_manifest, save_manifest, sha256_bytes
from fetch_sources import NOW, http_get

GO = CACHE / "go"
GM = {"alexelgt": ("alexelgt/game_masters", "GAME_MASTER.json", "timestamp.json"),
      "pokeminers": ("PokeMiners/game_masters", "latest/latest.json", "latest/timestamp.txt")}
BULBA_API, BULBA_WIKI = "https://bulbapedia.bulbagarden.net/w/api.php", "https://bulbapedia.bulbagarden.net/wiki/"
FANDOM_API, FANDOM_WIKI = "https://pokemongo.fandom.com/api.php", "https://pokemongo.fandom.com/wiki/"


def gm(m):
    for key, (repo, path, ts) in GM.items():
        sha = json.loads(http_get(f"https://api.github.com/repos/{repo}/commits?per_page=1&path={path}"))[0]["sha"]
        body = http_get(f"https://raw.githubusercontent.com/{repo}/{sha}/{path}")
        t = http_get(f"https://raw.githubusercontent.com/{repo}/{sha}/{ts}").decode().strip()
        stamp = int(json.loads(t)["uploadTime"]) if t.startswith("{") else int(t)
        fn = GO / f"gm-{key}.json"; fn.write_bytes(body)
        m[f"go-gm:{key}"] = {"source_id": "go-gm", "revision": sha, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                             "url": f"https://github.com/{repo}/blob/{sha}/{path}", "sha256": sha256_bytes(body), "timestamp_ms": stamp}
        print(key, sha[:8], stamp, len(body))


def gm_delta(m, tag="delta"):
    """Second GAME_MASTER photo (alexelgt mirror only), kept beside the lot 4a photo: cache/go/gm-alexelgt-<tag>.json, manifest key
    go-gm:alexelgt:<tag> (lot 4d: only the rows that change are re-dated)."""
    repo, path, ts = GM["alexelgt"]
    sha = json.loads(http_get(f"https://api.github.com/repos/{repo}/commits?per_page=1&path={path}"))[0]["sha"]
    body = http_get(f"https://raw.githubusercontent.com/{repo}/{sha}/{path}")
    t = http_get(f"https://raw.githubusercontent.com/{repo}/{sha}/{ts}").decode().strip()
    stamp = int(json.loads(t)["uploadTime"]) if t.startswith("{") else int(t)
    fn = GO / f"gm-alexelgt-{tag}.json"; fn.write_bytes(body)
    m[f"go-gm:alexelgt:{tag}"] = {"source_id": "go-gm", "revision": sha, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                  "url": f"https://github.com/{repo}/blob/{sha}/{path}", "sha256": sha256_bytes(body), "timestamp_ms": stamp}
    print("alexelgt", tag, sha[:8], stamp, len(body))


def mw(api, titles, size):
    out = {}
    for i in range(0, len(titles), size):
        chunk = titles[i:i + size]
        url = api + "?" + urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
                                                  "titles": "|".join(chunk), "redirects": "1", "format": "json", "formatversion": "2"})
        time.sleep(1)
        q = json.loads(http_get(url))["query"]
        alias = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in q.get(k, [])}
        pages = {p["title"]: p for p in q["pages"]}
        for t in chunk:
            f = t
            while f in alias: f = alias[f]
            p = pages.get(f)
            if p and "revisions" in p:
                rv = p["revisions"][0]
                out[t] = (p["title"], str(rv["revid"]), rv["slots"]["main"]["content"])
    return out


def blocks(text, name):
    """Balanced {{name ...}} templates."""
    res, i = [], 0
    while True:
        i = text.find("{{" + name, i)
        if i < 0: return res
        depth, j = 0, i
        while j < len(text):
            if text.startswith("{{", j): depth += 1; j += 2; continue
            if text.startswith("}}", j):
                depth -= 1; j += 2
                if depth == 0: break
                continue
            j += 1
        res.append(text[i:j]); i = j


def section(text, header):
    i = text.find(header)
    if i < 0: return ""
    m = re.search(r"\n==[^=]", text[i + len(header):])
    return text[i:i + len(header) + (m.start() if m else len(text))]


def save(m, key, site, title, final, rev, payload, base):
    fn = GO / site / (re.sub(r"[/:]", "_", title.replace(" ", "_")) + ".txt")
    fn.parent.mkdir(parents=True, exist_ok=True); fn.write_text(payload, "utf-8")
    m[key] = {"source_id": site, "revision": rev, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
              "url": base + urllib.parse.quote(final.replace(" ", "_")), "sha256": sha256_bytes(payload.encode()), "title": final}


def names():
    with open(ROOT / "db/data/translation.csv", encoding="utf-8") as f:
        return {int(r["entity_id"]): r["text"] for r in csv.DictReader(f)
                if r["entity_type"] == "species" and r["field"] == "name" and r["language_id"] == "en" and not r["game_id"]}


def wikis(m):
    for t, (final, rev, text) in mw(BULBA_API, ["List of Pokémon by base stats (GO)", "List of moves in Pokémon GO"], 2).items():
        save(m, f"bulbapedia-go:{t}", "bulbapedia", t, final, rev, text, BULBA_WIKI)
    nm = names()
    only = os.environ.get("GO_SPECIES")
    ids = sorted(nm) if not only else [int(x) for x in only.split(",")]
    bt = {f"{nm[i]} (Pokémon)": i for i in ids}
    got = mw(BULBA_API, list(bt), 10)
    miss = [t for t in bt if t not in got]
    for t in miss: got.update(mw(BULBA_API, [t], 1))
    for t, (final, rev, text) in got.items():
        save(m, f"bulbapedia-go:species:{bt[t]}", "bulbapedia", f"species-{bt[t]:04d}", final, rev, "\n".join(blocks(text, "Spindata/GO")), BULBA_WIKI)
    print("bulbapedia species", len(got), "missing", [t for t in bt if t not in got][:20])
    ft = {nm[i].replace("’", "'"): i for i in ids}
    got = mw(FANDOM_API, list(ft), 10)
    for t in [t for t in ft if t not in got]: got.update(mw(FANDOM_API, [t], 1))
    for t, (final, rev, text) in got.items():
        save(m, f"pogowiki:species:{ft[t]}", "pogowiki", f"species-{ft[t]:04d}", final, rev, section(text, "==Possible attacks=="), FANDOM_WIKI)
    print("pogowiki species", len(got), "missing", [t for t in ft if t not in got][:20])


GO4B_BULBA = ["Trade (GO)", "Individual values", "Raid Battle (GO)", "Shadow Raid", "Mega Raid", "Shadow Pokémon (GO)"]
GO4B_FANDOM = ["Trading", "Lucky Pokémon", "Combat Power", "Raid Battle", "Weather", "Shadow Pokémon", "Friends"]
GO4B_SEREBII = ["trades", "luckypokemon", "raidbattles", "research", "friends", "shadowpokemon"]

POKEPEDIA_API, POKEPEDIA_WIKI = "https://www.pokepedia.fr/api.php", "https://www.pokepedia.fr/"

GO4B2_BULBA = [
    "List of Pokémon by availability in Pokémon GO",
    "List of Shiny Pokémon in Pokémon GO",
    "List of Shadow Pokémon in Pokémon GO",
]
GO4B2_FANDOM = [
    "List of Shiny Pokémon",
    "List of Shiny Pokémon release dates",
    "List of Shadow Pokémon",
    "List of Shadow Pokémon by release date",
    "Region-exclusive Pokémon",
] + [f"List of Pokémon forms by release date/{y}" for y in range(2016, 2027)]
GO4B2_POKEPEDIA = [
    "Chronologie d'ajout des Pokémon dans Pokémon GO",
    "Chronologie d'ajout des Pokémon chromatiques dans Pokémon GO",
    "Liste des différents Pokémon disponibles dans Pokémon GO",
]
GO4B2_SEREBII = ["shiny", "shadowpokemon"]


GO4C_BULBA = ["Event Pokémon (GO)"]
GO4C_FANDOM = ["List of Event Pokémon by release date", "Event Pokémon"]


def html_text(h):
    import html as H
    h = re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<!--.*?-->", "", h)
    h = re.sub(r"(?i)<(br|tr|p|div|h\d|li|table)[^>]*>", "\n", h)
    h = re.sub(r"(?i)</t[dh]>", " | ", h)
    t = H.unescape(re.sub(r"<[^>]+>", "", h))
    t = re.sub(r"[ \t\r]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def go4b2(m):
    """Lot 4b-2: release dates, shiny, Shadow/Purified, regionals."""
    for t, (final, rev, text) in mw(BULBA_API, GO4B2_BULBA, 3).items():
        save(m, f"bulbapedia-go:page:{t}", "bulbapedia", f"page-{t}", final, rev, text, BULBA_WIKI)
    for t, (final, rev, text) in mw(FANDOM_API, GO4B2_FANDOM, 5).items():
        save(m, f"pogowiki:page:{t}", "pogowiki", f"page-{t}", final, rev, text, FANDOM_WIKI)
    for t, (final, rev, text) in mw(POKEPEDIA_API, GO4B2_POKEPEDIA, 3).items():
        save(m, f"pokepedia-go:page:{t}", "pokepedia", f"page-{t}", final, rev, text, POKEPEDIA_WIKI)
    for pg in GO4B2_SEREBII:
        time.sleep(1)
        url = f"https://www.serebii.net/pokemongo/{pg}.shtml"
        txt = html_text(http_get(url).decode("latin-1"))
        fn = GO / "serebii" / f"{pg}.txt"; fn.parent.mkdir(parents=True, exist_ok=True); fn.write_text(txt, "utf-8")
        m[f"serebii-go:{pg}"] = {"source_id": "serebii", "revision": None, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                 "url": url, "sha256": sha256_bytes(txt.encode()), "title": pg}
    print("go4b2", len(GO4B2_BULBA), len(GO4B2_FANDOM), len(GO4B2_POKEPEDIA), len(GO4B2_SEREBII))


def go4c(m):
    """Lot 4c: event costumes (Bulbapedia event list, Pokémon GO Wiki event release dates; Poképédia chronology comes from go4b2)."""
    for t, (final, rev, text) in mw(BULBA_API, GO4C_BULBA, 3).items():
        save(m, f"bulbapedia-go:page:{t}", "bulbapedia", f"page-{t}", final, rev, text, BULBA_WIKI)
    for t, (final, rev, text) in mw(FANDOM_API, GO4C_FANDOM, 3).items():
        save(m, f"pogowiki:page:{t}", "pogowiki", f"page-{t}", final, rev, text, FANDOM_WIKI)
    print("go4c", len(GO4C_BULBA), len(GO4C_FANDOM))


def go4b(m):
    for t, (final, rev, text) in mw(BULBA_API, GO4B_BULBA, 6).items():
        save(m, f"bulbapedia-go:page:{t}", "bulbapedia", f"page-{t}", final, rev, text, BULBA_WIKI)
    for t, (final, rev, text) in mw(FANDOM_API, GO4B_FANDOM, 7).items():
        save(m, f"pogowiki:page:{t}", "pogowiki", f"page-{t}", final, rev, text, FANDOM_WIKI)
    for pg in GO4B_SEREBII:
        time.sleep(1)
        url = f"https://www.serebii.net/pokemongo/{pg}.shtml"
        txt = html_text(http_get(url).decode("latin-1"))
        fn = GO / "serebii" / f"{pg}.txt"; fn.parent.mkdir(parents=True, exist_ok=True); fn.write_text(txt, "utf-8")
        m[f"serebii-go:{pg}"] = {"source_id": "serebii", "revision": None, "retrieved_at": NOW, "path": str(fn.relative_to(ROOT)),
                                 "url": url, "sha256": sha256_bytes(txt.encode()), "title": pg}
    print("go4b", len(GO4B_BULBA), len(GO4B_FANDOM), len(GO4B_SEREBII))


if __name__ == "__main__":
    GO.mkdir(parents=True, exist_ok=True)
    m = load_manifest()
    steps = sys.argv[1:] or ["gm", "wikis"]
    if "gm" in steps: gm(m); save_manifest(m)
    if "gmdelta" in steps: gm_delta(m); save_manifest(m)
    if "wikis" in steps: wikis(m)
    if "go4b" in steps: go4b(m)
    if "go4b2" in steps: go4b2(m)
    if "go4c" in steps: go4c(m)
    save_manifest(m)
