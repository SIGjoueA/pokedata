# Phase 6, lot 6d : liens vérifiés vers les pages des lieux d'Écarlate/Violet (avec DLC) et de Légendes Pokémon Z-A (s'ajoutent à ceux des lots 6a à 6c) (table location_link, schéma 1.7.0).
# Entrée : cache/maps/links_6d.json (scripts/fetch/fetch_location_links.py 6d) : titres, révisions, liens interlangues, statut HTTP
# et URL finale. Aucun texte de page, aucune image.
# Règle : un lien est publié si (1) la page répond 200 sans redirection et n'est pas une homonymie, et (2) une autre source
# confirme la correspondance avec le lieu (2 sources sur 3) :
#   Bulbapedia <-> Poképédia : lien interlangue (fr de Bulbapedia = titre Poképédia, ou en de Poképédia = titre Bulbapedia), sans contradiction ;
#   Bulbapedia <-> Serebii   : même nom de lieu (titre Bulbapedia sans le préfixe de région = titre Pokéarth), même région ;
#   Poképédia  <-> Serebii   : lien interlangue en de Poképédia (sans préfixe de région) = titre Pokéarth, même région.
# Une source non résolue ou non confirmée -> pas de ligne, écart `open` (table location_link, clé ["location", lieu, source]).
import json, re, collections, unicodedata

P6 = {"lot": "6d", "published": collections.Counter(), "by_game": {}, "open": collections.Counter(), "examples": collections.defaultdict(list)}
_LK = json.loads((CACHE / "maps" / "links_6d.json").read_text("utf-8"))
_REG = {"kanto": "Kanto", "johto": "Johto", "hoenn": "Hoenn", "sinnoh": "Sinnoh", "unova": "Unova", "kalos": "Kalos", "alola": "Alola", "galar": "Galar", "hisui": "Hisui", "paldea": "Paldea", "blueberry": "Blueberry"}
_LANG = {"bulbapedia": "en", "serebii": "en", "pokepedia": "fr"}
_SITES = ("bulbapedia", "serebii", "pokepedia")


def _nm(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("’", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def _strip(t, R):
    return re.sub(rf"^{R}\s+|\s+\({R}\)$", "", t or "")


_SEREB = {"lumiosecity": "Lumiose City", "paldea": "Paldea", "kitakami": "Kitakami", "terarium": "Terarium in Blueberry Academy"}   # Pokéarth directory -> region named in the page title


def _sdir(path):
    m = re.match(r"/pokearth/([^/]+)/", path or "")
    return m.group(1) if m else None


def _doc(site, e):
    if site == "serebii":
        return doc("serebii", e["url"], (e.get("checked_at") or "")[:10], e["sha"])
    pg = e["page"]
    return doc(site, f"{e['url']} (oldid {pg['revid']})", str(pg["revid"]), e["sha"])


ll_hdr = ["id", "location_id", "source_id", "kind", "language_id", "url", "game_id", "title", "checked_at"]
ll_rows = []
grouped = set()   # locations whose Poképédia link is the page of the grouping area
_prior = [list(r) for r in out["location_link"][1]]   # rows of lots 6a to 6c (already numbered), kept as they are
_new_start = len(_prior)
_loc_ids = {r[0] for r in out["location"][1]}
for lid in sorted(_LK["locations"]):
    if lid not in _loc_ids:
        continue
    L = _LK["locations"][lid]
    R = _REG.get(L["region"], "")
    B, S, P = L["bulbapedia"], L["serebii"], L["pokepedia"]
    why = {}
    def ok(site, e):
        if site == "serebii":
            if not e.get("path"): why[site] = "absent de l'index Pokéarth de la région"; return False
        elif not e.get("page"):
            dis = any(t.get("disambig") for t in e.get("tried", []))
            why[site] = "seule une page d'homonymie correspond" if dis else "aucune page à ce nom"; return False
        if e.get("status") != 200: why[site] = f"HTTP {e.get('status')}"; return False
        if e.get("redirected"): why[site] = f"redirection vers {e.get('final_url')}"; return False
        return True
    okk = {s: ok(s, L[s]) for s in _SITES}
    bt = B["page"]["title"] if okk["bulbapedia"] else None
    b_fr = B["page"]["langlinks"].get("fr") if okk["bulbapedia"] else None
    pt = P["page"]["title"] if okk["pokepedia"] else None
    p_en = P["page"]["langlinks"].get("en") if okk["pokepedia"] else None
    st = S.get("title") if okk["serebii"] else None
    s_reg_ok = okk["serebii"] and (not S.get("title_region") or _nm(S["title_region"]) == _nm(_SEREB.get(_sdir(S.get("path")), R))) and _sdir(S.get("path")) in (S.get("dirs") or [L["region"]])
    agree = set()
    if bt and pt:
        m1 = b_fr is not None and _nm(b_fr) == _nm(pt)
        m2 = p_en is not None and _nm(p_en) == _nm(bt)
        contra = (b_fr is not None and not m1) or (p_en is not None and not m2)
        if (m1 or m2) and not contra: agree.add(frozenset(("bulbapedia", "pokepedia")))
        elif contra and p_en and p_en in (B["page"].get("categories") or []):
            # sub-location without its own Poképédia page: the French name redirects to the page of the area that groups it, and that area
            # (interlanguage link en) is the Bulbapedia category of the sub-location's page -> link to the grouping page
            ask = next((t_["asked"] for t_ in P.get("tried", []) if t_.get("exists") and not t_.get("disambig")), None)
            if ask and _nm(ask) != _nm(pt):
                agree.add(frozenset(("bulbapedia", "pokepedia"))); grouped.add(lid)
    if bt and st and s_reg_ok and _nm(st) in (_nm(_strip(bt, R)), _nm(bt)):  # unstripped too: "Galar Mine" is a real name
        agree.add(frozenset(("bulbapedia", "serebii")))
    if p_en and st and s_reg_ok and _nm(st) in (_nm(_strip(p_en, R)), _nm(p_en)):
        agree.add(frozenset(("pokepedia", "serebii")))
    conf = {s: sorted(next(iter(pr - {s})) for pr in agree if s in pr) for s in _SITES}
    pub = [s for s in _SITES if okk[s] and conf[s]]
    docs = {s: _doc(s, L[s]) for s in _SITES if okk[s]}
    title_of = {"bulbapedia": bt, "pokepedia": pt, "serebii": st}
    for s in _SITES:
        e = L[s]
        if s in pub:
            row = [None, lid, s, "page", _LANG[s], e["url"], None, title_of[s], e["checked_at"]]
            ll_rows.append(row)
            continue
        if okk[s]:
            why[s] = "page valide mais non confirmée par une autre source (" + ", ".join(
                f"{o} : {title_of[o] or '-'}" for o in _SITES if o != s) + ")"
        alts = [{"source": s, **({"document_id": docs[s]} if s in docs else {}), "value": {"tried": list(dict.fromkeys([t.get("asked") for t in e.get("tried", [])] if s != "serebii" else e.get("tried", [])))[:6],
                                                                 "url": e.get("url"), "status": e.get("status"), "title": title_of.get(s) or (e.get("page") or {}).get("title")}}]
        discreps.append(("location_link", row_key("location", lid, s), "url", canon(None), "open", canon(alts), why.get(s) or "non résolu"))
        P6["open"][s] += 1
        if len(P6["examples"][why.get(s, "?")[:40]]) < 3: P6["examples"][why.get(s, "?")[:40]].append([lid, s])
    P6.setdefault("_rows", []).append((lid, pub, conf, docs))

# stable ids: by (location, source); lot 6a rows keep theirs
ll_rows.sort(key=lambda r: (r[1], _SITES.index(r[2])))
_prev_ll = {(r["location_id"], r["source_id"], r["kind"], r["language_id"]): int(r["id"]) for r in read_csv("location_link") if not r["game_id"]}   # lot 7a fix: per-game rows (lot 6f) share this key
_next = max(list(_prev_ll.values()) + [int(r[0]) for r in _prior] + [0]) + 1
for r in ll_rows:
    k_ = (r[1], r[2], r[3], r[4])
    if k_ in _prev_ll: r[0] = _prev_ll[k_]
    else: r[0] = _next; _next += 1
_by = {(r[1], r[2]): r for r in ll_rows}
for lid, pub, conf, docs in P6.pop("_rows"):
    for s in pub:
        r = _by[(lid, s)]
        obs = [(s, docs[s], {"url": r[5], "title": r[7], "status": 200}, True)]
        for o in conf[s]:
            if o in docs:
                obs.append((o, docs[o], {"confirms": r[7], "via": ("grouping page: Poképédia area = Bulbapedia category" if lid in grouped else "langlink") if {s, o} == {"bulbapedia", "pokepedia"} else "same name and region"}, True))
        p4_record("location_link", row_key(r[0]), r, "unanimous" if len(pub) == 3 else "majority", obs)
        P6["published"][s] += 1
_new_rows = ll_rows
ll_rows = _prior + _new_rows
out["location_link"] = (ll_hdr, ll_rows)

_lg = collections.defaultdict(set)
for r in out["location_game"][1]: _lg[r[1]].add(r[0])
_has = collections.defaultdict(set)
for r in ll_rows: _has[r[1]].add(r[2])
for g in _LK["games"]:
    locs_ = _lg.get(g, set())
    P6["by_game"][g] = {"locations": len(locs_), "with_link": sum(1 for l in locs_ if _has.get(l)),
                       **{s: sum(1 for l in locs_ if s in _has.get(l, ())) for s in _SITES}}
P6["locations"] = len(_LK["locations"]); P6["grouped_pages"] = sorted(grouped)
P6["links"] = len(_new_rows); P6["links_total"] = len(ll_rows)
P6["locations_with_link"] = len(_has)
P6["published"] = dict(P6["published"]); P6["open"] = dict(P6["open"]); P6["examples"] = dict(P6["examples"])
json.dump(P6, open(ROOT / "reports/phase6d-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6d", json.dumps({k: v for k, v in P6.items() if k != "examples"}, ensure_ascii=False))
