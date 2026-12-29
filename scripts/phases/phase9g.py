# Phase 9, lot 9g : Fêtes d'hiver Pokémon GO (22–28 décembre 2026) — 11 sorties du 2026-12-22 dans go_release.
# Chromatiques de Charbi (837), Wagomine (838), Monthracite (839) ; normal et chromatique des quatre costumes d'hiver 2026.
# Le GAME_MASTER alexelgt du 2026-12-29 contient les formes, sans date de sortie ni indicateur chromatique :
# majorité Bulbapedia / Serebii / Poképédia, complétée par l'annonce officielle.
import json, re, hashlib, collections

TODAY_9G = "2026-12-29"
DATE_9G = "2026-12-22"
_L9G = ROOT / "cache/lot9g"

def _sha9g(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()

def _html9g(fname):
    return (_L9G / fname).read_bytes().decode("utf-8", errors="replace")

def _txt9g(t):
    t = re.sub(r"(?s)<script.*?<\/script>|<style.*?</style>", "", t)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).replace("\u00a0", " ").replace("\u202f", " ")

def _wiki9g(fname, title, source, base, expected):
    import urllib.parse
    j = json.loads((_L9G / fname).read_text("utf-8"))
    for p in j["query"]["pages"]:
        if p["title"] == title:
            rv = p["revisions"][0]
            rev = str(rv["revid"])
            assert rev == expected, (title, rev)
            t = rv["slots"]["main"]["content"]
            url = base + urllib.parse.quote(title.replace(" ", "_"), safe="()") + f" (oldid {rev})"
            return t, doc(source, url, rev, _sha9g(t))
    raise AssertionError(f"phase9g: page {title} absente de {fname}")

_GM_SHA9G = "b1da7dde5759ccef267886843a6299fd9bd2bba8"
_gm9g = {t["templateId"]: t["data"] for t in json.loads((_L9G / "gm.json").read_text("utf-8"))}
# form_id -> (species id, numéro anglais, nom français, gabarit GAME_MASTER, code Bulbapedia du costume)
_SHINY9G = {
    "837": ("837", "Rolycoly", "Charbi", "V0837_POKEMON_ROLYCOLY", None),
    "838": ("838", "Carkol", "Wagomine", "V0838_POKEMON_CARKOL", None),
    "839": ("839", "Coalossal", "Monthracite", "V0839_POKEMON_COALOSSAL", None),
}
_COS9G = {
    "114-winter202601": ("114", "Tangela", "Saquedeneu", "V0114_POKEMON_TANGELA_WINTER_2026_01", "0114Holiday2026"),
    "194-paldeawinter202601": ("194", "Wooper", "Axoloto de Paldea", "V0194_POKEMON_WOOPER_PALDEA_WINTER_2026_01", "0194PHoliday2026"),
    "465-winter202601": ("465", "Tangrowth", "Bouldeneu", "V0465_POKEMON_TANGROWTH_WINTER_2026_01", "0465Holiday2026"),
    "980-winter202601": ("980", "Clodsire", "Terraiste", "V0980_POKEMON_CLODSIRE_WINTER_2026_01", "0980Holiday2026"),
}
for _fid, (_n, _en, _fr, _t, _code) in {**_SHINY9G, **_COS9G}.items():
    _ps9g = _gm9g[_t]["pokemonSettings"]
    # Aucune donnée de sortie dans le GAME_MASTER : sinon revoir la priorité des sources.
    assert not any(re.search(r"shiny|release", k, re.I) for k in _ps9g), (_fid, "phase9g: données de sortie inattendues dans le GAME_MASTER")
_d_gm9g = doc("go-gm", f"https://github.com/alexelgt/game_masters/blob/{_GM_SHA9G}/GAME_MASTER.json", _GM_SHA9G,
              file_sha(_L9G / "gm.json"))

_off9g = _html9g("official.html")
_offtxt9g = _txt9g(_off9g)
assert "winter-holiday-2026" in _off9g and '"datePublished":"2026-12-02' in _off9g, "phase9g: annonce officielle inattendue"
assert "Du mardi 22 décembre à 10h au lundi 28 décembre 2026" in _offtxt9g
_offdebut9g = _offtxt9g.split("Débuts de Pokémon", 1)[1].split("Débuts d’un Pokémon chromatique", 1)[0]
assert "vous pourriez en rencontrer un chromatique" in _offdebut9g
for _n, _en, _fr, _t, _code in _COS9G.values():
    assert f"{_fr} portant une tenue des fêtes*" in _offdebut9g, _fr
assert "Charbi chromatique pour la première fois" in _offtxt9g
_d_off9g = doc("official", "https://pokemongolive.com/news/winter-holiday-2026", "2026-12-02", _sha9g(_off9g))

_B9G = "https://bulbapedia.bulbagarden.net/wiki/"
_PK9G = "https://www.pokepedia.fr/"
_bsh9g, _d_bsh9g = _wiki9g("bulba.json", "List of Shiny Pokémon in Pokémon GO", "bulbapedia", _B9G, "4693311")
assert re.search(r"\{\{lop/shiny/GO\|0837\|Rolycoly\|[^\n]*0838 s\|Carkol[^\n]*0839 s\|Coalossal[^\n]*\|December 22, 2026\|", _bsh9g)
_bev9g, _d_bev9g = _wiki9g("bulba_costumes.json", "Event Pokémon (GO)", "bulbapedia", _B9G, "4693321")

_pn9g, _d_pn9g = _wiki9g("pokepedia.json", "Chronologie d'ajout des Pokémon dans Pokémon GO", "pokepedia", _PK9G, "3646191")
_ps9g, _d_ps9g = _wiki9g("pokepedia.json", "Chronologie d'ajout des Pokémon chromatiques dans Pokémon GO", "pokepedia", _PK9G, "3646295")

def _posection9g(t, heading):
    marker = "=== " + heading + " ==="
    assert marker in t, marker
    return re.split(r"(?m)(?=^==)", t.split(marker, 1)[1])[0]

def _porow9g(section, ids):
    for row in section.split("|-"):
        cells = [re.sub(r"<br\s*/?>", "<br>", c.strip()) for c in row.strip().splitlines()]
        if len(cells) >= 4 and cells[0] == "| " + ids and re.fullmatch(r"\|\s*22 décembre\s*", cells[1]):
            return row
    raise AssertionError(f"phase9g: Poképédia ne date pas {ids} au 22 décembre 2026")

_pnrow9g = _porow9g(_posection9g(_pn9g, "Formes d'événements ajoutées en 2026"), "0114<br>0194<br>0465<br>0980")
_psrow9g = _porow9g(_posection9g(_ps9g, "Formes d'événements chromatiques ajoutées en 2026"), "0114<br>0194<br>0465<br>0980")
_pssh9g = _porow9g(_posection9g(_ps9g, "Pokémon et formes chromatiques ajoutés en 2026"), "0837-0839")
for _v in _COS9G.values():
    assert f"[[{_v[2]}]]" in _pnrow9g and f"[[{_v[2]}]]" in _psrow9g
for _v in _SHINY9G.values():
    assert f"[[{_v[2]}]]" in _pssh9g

_se9g = _html9g("serebii_event.html")
_setxt9g = _txt9g(_se9g)
assert "December 22nd - December 28th 2026" in _setxt9g
_senew9g = _se9g.split('<a name="newpokemon"></a>', 1)[1].split('<a name="shiny"></a>', 1)[0]
_sesh9g = _se9g.split('<a name="shiny"></a>', 1)[1].split("Event Specific Raid Battles", 1)[0]
_d_se9g = doc("serebii", "https://www.serebii.net/pokemongo/events/winterholiday2026.shtml", TODAY_9G, _sha9g(_se9g))
_ss9g = _html9g("serebii_shiny.html")
_d_ss9g = doc("serebii", "https://www.serebii.net/pokemongo/shiny.shtml", TODAY_9G, _sha9g(_ss9g))

def _ser_shiny9g(image):
    marker = f"/pokemongo/pokemon/shiny/{image}.png"
    if marker not in _ss9g:
        return False
    tail = _ss9g.split(marker, 1)[1]
    tail = re.split(r"#\d{4}", tail, maxsplit=1)[0]
    return "Available when encountered" in _txt9g(tail)

_forms9g = {r[0]: r for r in out["form"][1]}
_gp9g = {r[0] for r in out["go_pokemon"][1]}
_prior9g = {(r[0], r[1]) for r in out["go_release"][1]}
_csv9g = {(r["form_id"], r["variant"]) for r in read_csv("go_release")}
_dated9g = {"release_status": "released", "released_on": DATE_9G}
_P9G = {"rows": [], "skipped": [], "closed_discrepancies": [], "game_master": _GM_SHA9G,
        "game_master_release_data": False}
_targets9g = [(_f, "shiny") for _f in _SHINY9G] + [(_f, _v) for _f in _COS9G for _v in ("normal", "shiny")]
for _fid, _var in _targets9g:
    assert _fid in _forms9g and _fid in _gp9g and (_fid, _var) not in _prior9g, (_fid, _var)
    _obs = []
    if _fid in _SHINY9G:
        _n = _fid
        _obs.append(("bulbapedia", _d_bsh9g, dict(_dated9g), True))
        _obs.append(("pokepedia", _d_ps9g, dict(_dated9g), True))
        assert f"/pokemongo/pokemon/shiny/{_n}.png" in _sesh9g, _fid
        _obs.append(("serebii", _d_se9g, dict(_dated9g), True))
        # L'annonce officielle ne nomme que Charbi.
        if _fid == "837":
            _obs.insert(0, ("official", _d_off9g, dict(_dated9g), True))
    else:
        _n, _en, _fr, _t, _code = _COS9G[_fid]
        assert _forms9g[_fid][3] == "go-costume", _fid
        _blocks9g = [b for b in _bev9g.split("|-") if _code in b and b.lstrip().startswith('style=')]
        # Le second membre de chaque paire figure sur la même ligne que le premier.
        assert len(_blocks9g) == 1, (_fid, len(_blocks9g))
        _bl9g = _blocks9g[0]
        assert "Winter Holiday: December 22 - 28, 2026" in _bl9g, _fid
        if _var == "shiny":
            assert "{{Shinystar/GO|Shiny possible}}" in _bl9g, _fid
        assert f"/pokemongo/pokemon/{_n}-holiday2026.png" in _senew9g, _fid
        _obs.append(("official", _d_off9g, dict(_dated9g), True))
        _obs.append(("bulbapedia", _d_bev9g, dict(_dated9g), True))
        _obs.append(("pokepedia", _d_pn9g if _var == "normal" else _d_ps9g, dict(_dated9g), True))
        _obs.append(("serebii", _d_se9g, dict(_dated9g), True))
        if _var == "shiny":
            assert _ser_shiny9g(f"{_n}-holiday2026"), _fid
            _obs.append(("serebii", _d_ss9g, {"release_status": "released"}, True))
    _primary9g = {s for s, _, _, ok in _obs if ok and s in ("bulbapedia", "serebii", "pokepedia")}
    assert len(_primary9g) >= 2, (_fid, _var, _primary9g)
    _row = [_fid, _var, DATE_9G, None, 0, None, "released"]
    _rk = row_key(_fid, _var)
    p4_record("go_release", _rk, _row, "unanimous", _obs)
    out["go_release"][1].append(_row)
    if (_fid, _var) not in _csv9g:
        EXTRA_UPDATE_ITEMS.append(["go_release", _rk, "*", "insert", None, canon([DATE_9G, "released"]), None])
    _P9G["rows"].append({"form_id": _fid, "variant": _var, "released_on": DATE_9G, "release_status": "released",
                         "sources": list(dict.fromkeys(s for s, _, _, _ in _obs))})

# Compléter go_costume et clore les quatre écarts ouverts au lot 4d, en conservant leurs identifiants.
_csvcos9g = {r["form_id"]: r for r in read_csv("go_costume")}
_csvdis9g = {(r["table_name"], r["row_key"], r["column_name"]): r for r in read_csv("discrepancy")}
assert list(out["go_costume"][0]) == ["form_id", "event_key", "first_seen", "shiny"]
for _fid, (_n, _en, _fr, _t, _code) in _COS9G.items():
    _rk = row_key(_fid)
    _ix = [i for i, r in enumerate(out["go_costume"][1]) if r[0] == _fid]
    assert len(_ix) == 1, _fid
    _old = list(out["go_costume"][1][_ix[0]])
    assert _old[2:] == [None, None], _old
    _new = [_old[0], _old[1], DATE_9G, 1]
    _vi = [i for i, v in enumerate(verifs) if tuple(v[:3]) == ("go_costume", _rk, "*")]
    assert len(_vi) == 1, _fid
    _obs = [("go-gm", d_gmd, {"template": _t, "event_key": _old[1]}, True),
            ("bulbapedia", _d_bev9g, {"observations": [{"normal": DATE_9G}, {"shiny": DATE_9G}]}, True),
            ("pokepedia", _d_pn9g, {"normal": DATE_9G}, True),
            ("pokepedia", _d_ps9g, {"shiny": DATE_9G}, True),
            ("serebii", _d_se9g, {"normal": DATE_9G}, True),
            ("serebii", _d_ss9g, {"shiny": True}, True)]
    del verifs[_vi[0]]
    citations[:] = [c for c in citations if tuple(c[:3]) != ("go_costume", _rk, "*")]
    p4_record("go_costume", _rk, _new, "majority", _obs)
    out["go_costume"][1][_ix[0]] = _new
    if _csvcos9g[_fid]["first_seen"] == "":
        EXTRA_UPDATE_ITEMS.append(["go_costume", _rk, "first_seen", "update", None, canon(DATE_9G), None])
    if _csvcos9g[_fid]["shiny"] == "":
        EXTRA_UPDATE_ITEMS.append(["go_costume", _rk, "shiny", "update", None, canon(1), None])
    _di = [i for i, d in enumerate(discreps) if tuple(d[:3]) == ("go_costume", _rk, "first_seen") and d[4] == "open"]
    assert len(_di) == 1, _fid
    _d = discreps[_di[0]]
    # Conserver chosen_value et alternatives conserve l'identifiant publié de l'écart (comme au lot 6f).
    discreps[_di[0]] = (_d[0], _d[1], _d[2], _d[3], "majority", _d[5],
                        "résolu au lot 9g : sortie normale et chromatique le 2026-12-22 (Bulbapedia, Serebii, Poképédia)")
    _did = int(_csvdis9g[("go_costume", _rk, "first_seen")]["id"])
    _P9G["closed_discrepancies"].append(_did)
    if not _csvdis9g[("go_costume", _rk, "first_seen")]["closed_update_id"]:
        EXTRA_UPDATE_ITEMS.append(["discrepancy", row_key(_did), "closed_update_id", "resolve", None, "84", None])
assert sorted(_P9G["closed_discrepancies"]) == [7873, 7874, 7875, 7876]
json.dump(_P9G, open(ROOT / "reports/phase9g-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase9g", json.dumps({"rows": len(_P9G["rows"]), "closed": _P9G["closed_discrepancies"]}))
