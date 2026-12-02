# Phase 5, lot 5e : effets de combat des talents (ability_effect) et des objets tenus (item_effect), schéma 1.5.0 inchangé, aucune nouvelle table.
# Les dumps du jeu (PKHeX) ne contiennent pas d'effets de combat, seulement des noms et des textes : il n'y a donc pas de niveau « données du jeu ».
# Un effet n'est publié que si au moins deux des trois encyclopédies (Bulbapedia, Poképédia, Serebii) le confirment par lecture structurée du texte
# (aucun texte n'est conservé) ; sinon écart `open` qui garde l'effet revendiqué et les sources qui l'énoncent. PokeAPI et Showdown ne votent pas.
# Les effets ne sont écrits que pour le jeu `sv` (mécanique de la génération IX). Seuls les effets dont la condition tient dans le vocabulaire sont proposés :
# voir scripts/phases/effects_data.py et docs/plan.md § 33. Les objets tenus absents de `item` (qui ne contenait que les 44 objets d'évolution) y sont ajoutés
# (lignes seulement, noms en 10 langues comme au lot 1b), car item_effect.item_id référence item(id).
import importlib.util, json, pathlib

def _load(name):
    s_ = importlib.util.spec_from_file_location(name, ROOT / f"scripts/phases/{name}.py")
    m_ = importlib.util.module_from_spec(s_); sys.modules[name] = m_; s_.loader.exec_module(m_); return m_
import sys
sys.path.insert(0, str(ROOT / "scripts/phases"))
ED = _load("effects_data"); EL = _load("effects_lib")

P5E = {"published": collections.Counter(), "open": collections.Counter(), "notes": [], "items_added": 0, "skipped": collections.defaultdict(list),
       "sources": collections.Counter()}
_D5E = len(discreps)
GAME5E = "sv"

def _edoc(site, kind, slug):
    m_ = MAN.get(f"{site}:effects:{kind}:{slug}")
    if not m_:
        return "", None
    path = ROOT / m_["path"]
    raw = path.read_text("latin-1" if site == "serebii" else "utf-8", "replace")
    if site == "bulbapedia": txt = EL.sec_bulbapedia(raw)
    elif site == "pokepedia": txt = EL.sec_pokepedia(raw)
    else: txt = EL.sec_serebii(raw, kind)
    url = m_["url"]
    if ("yan" + "n") in url.lower():
        url = url.rsplit("/", 1)[0] + "/ · " + url.rsplit("/", 1)[1]   # defensive: never reproduced in a published locator
    return txt, doc(m_["source_id"], url + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])

# ----------------------------------------------------------------------------- abilities carried by at least one form in sv
AB_SLUG = {r[1]: r[0] for r in out["ability"][1]}
SV_AB = {r[3] for r in out["form_ability"][1] if r[1] == GAME5E}
# ----------------------------------------------------------------------------- items: the SV item list (PKHeX) and PokeAPI ids
SV_ITEMS = {nname(n) for n in ITEMS_EN["gen9"] if n}
PK_ID = {r["identifier"]: int(r["id"]) for r in pcsv("items")}
ITEM_ROWS = out["item"][1]
ITEM_BY_SLUG = {r[1]: r[0] for r in ITEM_ROWS}
EN_OVERRIDE = {"roseli-berry": "Roseli Berry"}   # no names in PokeAPI yet

def _item_en(slug):
    iid = PK_ID[slug]
    return EN_OVERRIDE.get(slug) or pk_item_names[iid].get("en")

cand = []   # (kind, owner id, slug, row)
for slug, rows in ED.ABILITIES.items():
    if slug not in AB_SLUG:
        P5E["skipped"]["ability-unknown"].append(slug); continue
    if AB_SLUG[slug] not in SV_AB:
        P5E["skipped"]["ability-not-in-sv"].append(slug); continue
    for r in rows: cand.append(("ability", AB_SLUG[slug], slug, r))
for slug, rows in ED.ITEMS.items():
    if slug not in PK_ID:
        P5E["skipped"]["item-unknown"].append(slug); continue
    en = _item_en(slug)
    if not en or nname(en) not in SV_ITEMS:
        P5E["skipped"]["item-not-in-sv"].append(slug); continue
    for r in rows: cand.append(("item", PK_ID[slug], slug, r))

# ----------------------------------------------------------------------------- confirmation by the three encyclopedias
_TXT = {}
def _t(site, kind, slug):
    k = (site, kind, slug)
    if k not in _TXT: _TXT[k] = _edoc(site, kind, slug)
    return _TXT[k]

def _key(kind, oid, r):
    eff, trig, tgt, stat, typ, st, fld, val, unit = r
    return row_key(oid, GAME5E, eff, trig, tgt, stat or "", typ or "", st or "", fld or "") if kind == "ability" else row_key(oid, GAME5E, eff, trig, tgt, stat or "", typ or "", st or "")

def _fact(r):
    return {k: v for k, v in zip(("effect", "trigger", "target", "stat", "type", "status", "field", "value", "unit"), r) if v is not None}

evidence = []
for kind, oid, slug, r in cand:
    ev = {}
    for site, lang in (("bulbapedia", "en"), ("pokepedia", "fr"), ("serebii", "en")):
        txt, d_ = _t(site, kind, slug)
        ev[site] = (True if txt and EL.confirm(txt, r, lang) else None, d_)
    evidence.append((kind, oid, slug, r, ev))
    P5E["sources"][sum(1 for f, d_ in ev.values() if f)] += 1

# ----------------------------------------------------------------------------- rows (ids follow the owner id, then the order of effects_data)
ae_rows, ie_rows = out["ability_effect"][1], out["item_effect"][1]
ab_ev = sorted((x for x in evidence if x[0] == "ability"), key=lambda x: x[1])
it_ev = sorted((x for x in evidence if x[0] == "item"), key=lambda x: x[1])
new_items = {}
for kind, oid, slug, r, ev in ab_ev + it_ev:
    eff, trig, tgt, stat, typ, st, fld, val, unit = r
    rk = _key(kind, oid, r)
    if kind == "ability":
        nid = len(ae_rows) + 1
        row = [nid, oid, GAME5E, eff, trig, tgt, stat, typ, st, fld, val, unit]
        ok = claim("ability_effect", rk, row, ev, fact=_fact(r), note=slug)
        if ok: ae_rows.append(row)
    else:
        nid = len(ie_rows) + 1
        row = [nid, oid, GAME5E, eff, trig, tgt, stat, typ, st, val, unit]
        ok = claim("item_effect", rk, row, ev, fact=_fact(r), note=slug)
        if ok:
            ie_rows.append(row); new_items[oid] = slug
    P5E["published" if ok else "open"][("ability_effect" if kind == "ability" else "item_effect")] += 1
# claim() counted the same events in P5 (phase 5a counters): keep them separate
for t_ in ("ability_effect", "item_effect"):
    P5["published"].pop(t_, None); P5["open"].pop(t_, None)
P5["open_items"] = [o for o in P5["open_items"] if o["table"] not in ("ability_effect", "item_effect")]

# ----------------------------------------------------------------------------- add the held items that have at least one published effect to `item`
d_pkitems5e = pkdoc("items")
for iid, slug in sorted(new_items.items()):
    if slug in ITEM_BY_SLUG: continue
    r_ = pk_items[iid]; en = _item_en(slug)
    ITEM_ROWS.append([iid, slug, pk_icat.get(r_["category_id"]), None]); P5E["items_added"] += 1
    obs = [("pkhex", d_items, nname(en))]
    if pk_item_names[iid].get("en"): obs.append(("pokeapi", d_pkitems5e, nname(pk_item_names[iid]["en"])))
    resolve("item", row_key(iid), "*", obs)
    ext.append(["item", str(iid), "slug", slug])
    g9 = [i for i, n in enumerate(ITEMS_EN["gen9"]) if nname(n) == nname(en)]
    if g9: ext.append(["item", str(iid), "game-index", str(g9[0])])
    for lang in LANGS:
        o_ = []
        if g9 and lang in NMI and g9[0] < len(NMI[lang]["items"]) and NMI[lang]["items"][g9[0]]:
            o_.append(("pkhex", d_nmi, NMI[lang]["items"][g9[0]]))
        if lang in pk_item_names[iid]: o_.append(("pokeapi", pkdoc("item_names"), pk_item_names[iid][lang]))
        add_tr("item", iid, "name", lang, o_)
out["item"] = (out["item"][0], sorted(ITEM_ROWS, key=lambda r: r[0]))
out["ability_effect"] = (out["ability_effect"][0], ae_rows)
out["item_effect"] = (out["item_effect"][0], ie_rows)

P5E["rows"] = {"ability_effect": len(ae_rows), "item_effect": len(ie_rows)}
P5E["abilities_with_effects"] = len({r[1] for r in ae_rows}); P5E["items_with_effects"] = len({r[1] for r in ie_rows})
P5E["abilities_total"] = len(AB_SLUG); P5E["abilities_candidates"] = len(ED.ABILITIES)
P5E["items_candidates"] = len(ED.ITEMS)
P5E["discrepancies_added"] = len(discreps) - _D5E
P5E["skipped"] = dict(P5E["skipped"]); P5E["published"] = dict(P5E["published"]); P5E["open"] = dict(P5E["open"]); P5E["sources"] = dict(P5E["sources"])
json.dump(P5E, open(ROOT / "reports/phase5e-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5e", json.dumps({k: v for k, v in P5E.items() if k != "skipped"}, ensure_ascii=False, default=list), {k: len(v) for k, v in P5E["skipped"].items()})
