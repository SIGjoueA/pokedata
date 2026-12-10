# Phase 6, lot 6f : reprise des liens des lieux des générations 1 à 5 (lots 6a et 6b) avec les règles plus strictes des lots 6c, 6d et 6e (table location_link, schéma inchangé).
# Entrée : cache/maps/links_6a.json et links_6b.json (collecte d'origine) et cache/maps/links_recheck.json (scripts/fetch/recheck_location_links.py :
# un GET de chaque lien publié et de chaque page candidate, SANS suivre les redirections ; index Pokéarth par génération de Kanto et titres des pages).
# Règles appliquées :
#   1. un lien est publié si la page répond 200 sans redirection (contrôle du jour) et n'est pas une homonymie, et si une autre source confirme (2 sur 3),
#      avec les règles du lot 6c (page de la zone de regroupement pour une sous-zone, nom complet ou sans préfixe de région pour Serebii) ;
#      un lien publié qui ne passe plus est retiré (écart `open`), un lien devenu publiable est ajouté et son écart `open` est clos ;
#   2. Serebii a des pages Pokéarth propres à chaque jeu pour Kanto seulement (/kanto/1st/ : rb, y ; /2nd/ : gs, c ; /3rd/ : frlg ; /4th/ : hgss) :
#      une ligne `page` avec `game_id` par jeu qui place le lieu, quand la page de ce nom existe ;
#   3. chaque ligne garde sa vérification (unanimous si trois sources, majority si deux) et ses citations ; tout changement va dans update_log_item.
import json, re, collections, unicodedata, hashlib

P6F = {"lot": "6f", "scope_games": None, "checked": collections.Counter(), "added": [], "removed": [], "corrected": [], "verification_upgraded": [], "resolved": [], "opened": [],
       "pergame_added": collections.Counter(), "pergame_missing": collections.defaultdict(list), "interactive_audit": {}, "not_rechecked": []}
_RC = json.loads((CACHE / "maps" / "links_recheck.json").read_text("utf-8"))
_RU = _RC["urls"]
_G15 = set(_RC["scope_games"]); P6F["scope_games"] = sorted(_G15)
_fREG = {"kanto": "Kanto", "johto": "Johto", "hoenn": "Hoenn", "sinnoh": "Sinnoh", "unova": "Unova", "kalos": "Kalos", "alola": "Alola"}
_fLANG = {"bulbapedia": "en", "serebii": "en", "pokepedia": "fr"}
_fSITES = ("bulbapedia", "serebii", "pokepedia")
EXTRA_UPDATE_ITEMS = []


def _fnm(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("’", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def _fstrip(t, R):
    return re.sub(rf"^{R}\s+|\s+\({R}\)$", "", t or "")


def _fdoc(site, e):
    if site == "serebii":
        return doc("serebii", e["url"], (e.get("checked_at") or "")[:10], e["sha"])
    pg = e["page"]
    return doc(site, f"{e['url']} (oldid {pg['revid']})", str(pg["revid"]), e["sha"])


def _fhttp(e):
    """True if today's check (no redirect followed) gives 200."""
    r = _RU.get(e.get("url"))
    if r is None:
        P6F["not_rechecked"].append(e.get("url")); return e.get("status") == 200 and not e.get("redirected")
    return r["status"] == 200 and not r.get("location")


_fscope = {r[0] for r in out["location_game"][1] if r[1] in _G15}
_fgames = collections.defaultdict(set)
for r in out["location_game"][1]: _fgames[r[0]].add(r[1])
_fLK = {}
for _lot in ("6a", "6b"):
    for _lid, _L in json.loads((CACHE / "maps" / f"links_{_lot}.json").read_text("utf-8"))["locations"].items():
        _fLK.setdefault(_lid, {})[_lot] = _L
_frows = out["location_link"][1]
_hdr = out["location_link"][0]
_cur = {(r[1], r[2]): r for r in _frows if r[3] == "page" and r[6] is None}
_vstat = {v[1]: v[3] for v in verifs if v[0] == "location_link"}
_prev_ll = {(r["location_id"], r["source_id"], r["kind"], r["language_id"], r["url"], r["game_id"] or ""): int(r["id"]) for r in read_csv("location_link")}
_fnext = max([int(r[0]) for r in _frows] + list(_prev_ll.values()) + [0]) + 1
_old_open = {d[1]: i for i, d in enumerate(discreps) if d[0] == "location_link" and d[4] == "open"}
_log = []   # (row_key, column, action, old, new)


def _purge(rk):
    global citations, verifs
    citations = [c for c in citations if not (c[0] == "location_link" and c[1] == rk)]
    verifs = [v for v in verifs if not (v[0] == "location_link" and v[1] == rk)]


_fnext_id = lambda key: _prev_ll.get(key)
_eval = {}
for lid in sorted(_fLK):
    if lid not in _fscope: continue
    lots = _fLK[lid]
    # a location present in the two caches: the one that matches the published rows (6a otherwise)
    L = lots["6a"] if "6a" in lots else lots["6b"]
    if len(lots) == 2:
        cur_urls = {r[5] for (l_, s_), r in _cur.items() if l_ == lid}
        L = next((x for x in (lots["6a"], lots["6b"]) if {x[s]["url"] for s in _fSITES if x[s].get("url")} & cur_urls), lots["6a"])
    R = _fREG.get(L["region"], "")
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
        if not _fhttp(e):
            rr = _RU.get(e.get("url"), {}); why[site] = f"contrôle du 10/12/2026 : HTTP {rr.get('status')}" + (f" vers {rr['location']}" if rr.get("location") else ""); return False
        return True
    okk = {s: ok(s, L[s]) for s in _fSITES}
    bt = B["page"]["title"] if okk["bulbapedia"] else None
    b_fr = B["page"]["langlinks"].get("fr") if okk["bulbapedia"] else None
    pt = P["page"]["title"] if okk["pokepedia"] else None
    p_en = P["page"]["langlinks"].get("en") if okk["pokepedia"] else None
    st = S.get("title") if okk["serebii"] else None
    s_reg_ok = okk["serebii"] and (not S.get("title_region") or _fnm(S["title_region"]) == _fnm(R)) and (S.get("path") or "").startswith(f"/pokearth/{L['region']}/")
    agree, grouped = set(), False
    if bt and pt:
        m1 = b_fr is not None and _fnm(b_fr) == _fnm(pt)
        m2 = p_en is not None and _fnm(p_en) == _fnm(bt)
        contra = (b_fr is not None and not m1) or (p_en is not None and not m2)
        if (m1 or m2) and not contra: agree.add(frozenset(("bulbapedia", "pokepedia")))
        elif contra and p_en and p_en in (B["page"].get("categories") or []):
            ask = next((t_["asked"] for t_ in P.get("tried", []) if t_.get("exists") and not t_.get("disambig")), None)
            if ask and _fnm(ask) != _fnm(pt):
                agree.add(frozenset(("bulbapedia", "pokepedia"))); grouped = True
    if bt and st and s_reg_ok and _fnm(st) in (_fnm(_fstrip(bt, R)), _fnm(bt)):
        agree.add(frozenset(("bulbapedia", "serebii")))
    if p_en and st and s_reg_ok and _fnm(st) in (_fnm(_fstrip(p_en, R)), _fnm(p_en)):
        agree.add(frozenset(("pokepedia", "serebii")))
    conf = {s: sorted(next(iter(pr - {s})) for pr in agree if s in pr) for s in _fSITES}
    pub = [s for s in _fSITES if okk[s] and conf[s]]
    title_of = {"bulbapedia": bt, "pokepedia": pt, "serebii": st}
    docs = {s: _fdoc(s, L[s]) for s in _fSITES if okk[s]}
    _eval[lid] = dict(L=L, pub=pub, conf=conf, docs=docs, title_of=title_of, okk=okk, why=why, grouped=grouped)
    for s in _fSITES:
        if (lid, s) in _cur: P6F["checked"][s] += 1

# --- apply: compare the new evaluation with the published rows
_changed_locs = set()
_new_rows, _drop_ids = [], set()
for lid, E in _eval.items():
    pub, L = E["pub"], E["L"]
    old_pub = {s for s in _fSITES if (lid, s) in _cur}
    st_new = "unanimous" if len(pub) == 3 else "majority"
    for s in _fSITES:
        e = L[s]; old = _cur.get((lid, s))
        if old and s not in pub:      # published link that no longer qualifies: removed, open discrepancy
            _drop_ids.add(old[0]); _purge(row_key(old[0])); _changed_locs.add(lid)
            reason = E["why"].get(s) or "page valide mais non confirmée par une autre source (" + ", ".join(f"{o} : {E['title_of'][o] or '-'}" for o in _fSITES if o != s) + ")"
            alts = [{"source": s, **({"document_id": E["docs"][s]} if s in E["docs"] else {}), "value": {"url": old[5], "status": (_RU.get(old[5]) or {}).get("status"), "title": old[7]}}]
            discreps.append(("location_link", row_key("location", lid, s), "url", canon(None), "open", canon(alts), "lien retiré au lot 6f : " + reason))
            _log.append((row_key(old[0]), "*", "delete", old[5], None)); P6F["removed"].append([lid, s, old[5], reason])
        elif not old and s in pub:    # newly publishable link
            key = (lid, s, "page", _fLANG[s], e["url"], "")
            rid = _prev_ll.get(key)
            if rid is None: rid = _fnext; _fnext += 1
            row = [rid, lid, s, "page", _fLANG[s], e["url"], None, E["title_of"][s], (_RU.get(e["url"]) or {}).get("checked_at") or e["checked_at"]]
            _new_rows.append(row); _cur[(lid, s)] = row; _changed_locs.add(lid)
            _log.append((row_key(rid), "*", "insert", None, e["url"])); P6F["added"].append([lid, s, e["url"]])
            k_ = row_key("location", lid, s)
            if k_ in _old_open:
                d = discreps[_old_open[k_]]
                discreps[_old_open[k_]] = (d[0], d[1], d[2], d[3], "majority", d[5], "résolu au lot 6f : page publiée (" + ("; ".join(f"{o} confirme" for o in E["conf"][s])) + ")")
                P6F["resolved"].append([lid, s])
        elif old and s in pub:
            ch = []
            if old[5] != e["url"]: ch.append(("url", old[5], e["url"])); old[5] = e["url"]
            if old[7] != E["title_of"][s]: ch.append(("title", old[7], E["title_of"][s])); old[7] = E["title_of"][s]
            for col, o_, n_ in ch:
                _log.append((row_key(old[0]), col, "update", o_, n_)); P6F["corrected"].append([lid, s, col, o_, n_]); _changed_locs.add(lid)
            if _vstat.get(row_key(old[0])) != st_new or {x for x in old_pub} != set(pub):
                if _vstat.get(row_key(old[0])) != st_new:
                    _log.append((row_key(old[0]), "verification", "update", _vstat.get(row_key(old[0])), st_new)); P6F["verification_upgraded"].append([lid, s, _vstat.get(row_key(old[0])), st_new])
                _changed_locs.add(lid)
# location rows after removal and addition
_frows[:] = [r for r in _frows if r[0] not in _drop_ids] + _new_rows
# re-record the verification and the citations of every base row of a changed location (same observations as the 6c rules)
for lid in sorted(_changed_locs):
    E = _eval[lid]; pub = E["pub"]
    for s in pub:
        r = _cur[(lid, s)]
        _purge(row_key(r[0]))
        obs = [(s, E["docs"][s], {"url": r[5], "title": r[7], "status": 200}, True)]
        for o in E["conf"][s]:
            if o in E["docs"]:
                obs.append((o, E["docs"][o], {"confirms": r[7], "via": ("grouping page: Poképédia area = Bulbapedia category" if E["grouped"] else "langlink") if {s, o} == {"bulbapedia", "pokepedia"} else "same name and region"}, True))
        p4_record("location_link", row_key(r[0]), r, "unanimous" if len(pub) == 3 else "majority", obs)
P6F["locations_changed"] = len(_changed_locs)
for lid, E in _eval.items():
    for s in _fSITES:
        if (lid, s) in _cur and s in E["pub"]:
            P6F["checked"]["links_http_ok"] += 1
P6F["checked"] = dict(P6F["checked"])

# --- Serebii per-game pages of Kanto (generation 1 to 4 directories)
_GEN = {"rb": "1st", "y": "1st", "gs": "2nd", "c": "2nd", "frlg": "3rd", "hgss": "4th"}
_PG = {gen: collections.defaultdict(list) for gen in ("1st", "2nd", "3rd", "4th")}
_fpk = lambda t: _fnm(t).replace("vermillion", "vermilion")   # Pokéarth spells "Vermillion City" in the per-game directories
for gen, v in _RC["pergame"].items():
    for path, name in v["pages"].items(): _PG[gen][_fpk(name)].append((path, name))
_pg_new = []
for lid in sorted(_eval):
    base = _cur.get((lid, "serebii"))
    if not base or "/pokearth/kanto/" not in base[5] or re.search(r"/kanto/\dst|/kanto/\dnd|/kanto/\drd|/kanto/\dth", base[5]): continue
    E = _eval[lid]
    for g in sorted(_fgames[lid] & set(_GEN)):
        gen = _GEN[g]
        cand = _PG[gen].get(_fpk(base[7]), [])
        if len(cand) != 1:
            P6F["pergame_missing"][g].append(lid); P6F.setdefault("pergame_missing_titles", {}).setdefault(g, {})[lid] = [base[7], [n for n in _RC["pergame"][gen]["pages"].values() if _fnm(base[7]) in _fnm(n) or _fnm(n) in _fnm(base[7])][:3]]; continue
        path, name = cand[0]; url = "https://www.serebii.net" + path
        rc = _RU.get(url)
        if not rc or rc["status"] != 200 or rc.get("location"):
            P6F["pergame_missing"][g].append(lid); continue
        key = (lid, "serebii", "page", "en", url, g)
        rid = _prev_ll.get(key)
        if rid is None: rid = _fnext; _fnext += 1
        row = [rid, lid, "serebii", "page", "en", url, g, name, rc["checked_at"]]
        _pg_new.append(row)
        d_pg = doc("serebii", url, rc["checked_at"][:10], sha256_text(f"{url}|200|{rc.get('title') or name}"))
        d_ix = doc("serebii", _RC["pergame"][gen]["index_url"], _RC["pergame"][gen]["index_checked_at"][:10], sha256_text(f"{_RC['pergame'][gen]['index_url']}|200|{len(_RC['pergame'][gen]['pages'])}"))
        obs = [("serebii", d_pg, {"url": url, "title": name, "status": 200, "game": g}, True),
               ("serebii", d_ix, {"lists": name, "directory": f"/pokearth/kanto/{gen}/"}, True)]
        confs = [o for o in E["conf"]["serebii"] if o in E["docs"]]
        for o in confs:
            obs.append((o, E["docs"][o], {"confirms": name, "via": "same name as the Pokéarth page of the location, same region"}, True))
        p4_record("location_link", row_key(rid), row, "unanimous" if len(confs) == 2 else "majority", obs)
        _log.append((row_key(rid), "*", "insert", None, url)); P6F["pergame_added"][g] += 1
_frows.extend(_pg_new)

# --- audit of the interactive links (kind complete per source and game): a published Serebii page of a location of a game of the scope
_have = {(r[1], r[6]) for r in _frows if r[2] == "serebii" and r[3] == "interactive"}
_opens = {d[1] for d in discreps if d[0] == "location_link" and d[4] == "open"}
_aud = collections.defaultdict(lambda: {"locations": 0, "interactive": 0, "open": 0, "uncovered": []})
for (lid, s), r in sorted(_cur.items()):
    if s != "serebii" or lid not in _eval: continue
    for g in sorted(_fgames[lid] & _G15):
        a = _aud[g]; a["locations"] += 1
        if (lid, g) in _have: a["interactive"] += 1
        elif row_key("location", lid, f"serebii-interactive-{g}") in _opens: a["open"] += 1
        else:
            a["uncovered"].append(lid)
            _oth = sorted({x[6] for x in _frows if x[1] == lid and x[3] == "interactive"})
            _al = [{"source": "serebii", **({"document_id": _eval[lid]["docs"]["serebii"]} if "serebii" in _eval[lid]["docs"] else {}), "value": {"page": r[5], "interactive_for_other_games": _oth}}]
            discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open", canon(_al),
                             "pas de lien interactive propre à ce jeu : la carte Pokéarth n'a pas de zone vers la page publiée du lieu pour ce jeu ou le jeu ne place pas le lieu (contrôle du lot 6f)"))
            P6F["opened"].append([lid, g])
P6F["interactive_audit"] = {g: {**{k: v for k, v in a.items() if k != "uncovered"}, "uncovered": len(a["uncovered"]), "uncovered_ids": a["uncovered"][:40]} for g, a in sorted(_aud.items())}

# --- update_log items (written by import_data.py after the per-table `verify` items)
_dn = lambda: None
_seen_items = {(r["table_name"], r["row_key"], r["column_name"], r["action"], r["new_value"] or None) for r in read_csv("update_log_item")}   # a rebuild does not log again
for rk_, col_, act_, o_, n_ in _log:
    if ("location_link", rk_, col_, act_, n_) not in _seen_items:
        EXTRA_UPDATE_ITEMS.append(["location_link", rk_, col_, act_, o_, n_, None])
_chk_n = sum(1 for u, e in _RU.items() if e.get("status") is not None)
_http_item = ["location_link", "*", "http", "verify", None,
              f"{_chk_n} URL contrôlées le 10/12/2026 sans suivre les redirections ({sum(1 for e in _RU.values() if e['status'] == 200 and not e.get('location'))} en HTTP 200)", None]
if ("location_link", "*", "http", "verify", _http_item[5]) not in _seen_items:
    EXTRA_UPDATE_ITEMS.append(_http_item)
P6F["urls_checked"] = _chk_n
P6F["pergame_added"] = dict(P6F["pergame_added"]); P6F["pergame_missing"] = {g: len(v) for g, v in P6F["pergame_missing"].items()}
P6F["not_rechecked"] = sorted(set(P6F["not_rechecked"]))
P6F["links_total"] = len(_frows)
P6F["by_game_pergame"] = dict(collections.Counter(r[6] for r in _frows if r[3] == "page" and r[6]))
json.dump(P6F, open(ROOT / "reports/phase6f-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6f", json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in P6F.items() if k not in ("interactive_audit",)}, ensure_ascii=False))
print("audit", json.dumps({g: {k: v for k, v in a.items() if k != "uncovered_ids"} for g, a in P6F["interactive_audit"].items()}))
