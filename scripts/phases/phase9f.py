# Phase 9, lot 9f : Circuit Pokémon GO : Alola — sorties annoncées de Type:0 (772) et Silvallié (773, type Normal) dans go_release.
# Annonce officielle Pokémon GO du 2026-12-19 : débuts pendant le Circuit Pokémon GO : Alola, en avant-première à Kaohsiung et Los Angeles
# (19–21 février 2027). Convention des sorties annoncées (lot 8t, ex. 26-alola dynamax) : statut not-released avec la date annoncée.
# Sources concordantes : annonce officielle, Bulbapedia (disponibilité oldid 4691275, chromatiques oldid 4693311),
# Poképédia (chronologies oldid 3646191 et 3646295), Pokémon GO Wiki (Silvally, oldid 193217).
# Les 17 formes typées 773-<type> restent en attente : seule Poképédia les date (22 février 2027) ; aucune ligne.
import json, re, hashlib, collections

TODAY_9F = "2026-12-28"
_L9F = ROOT / "cache/lot9f"
DATE_9F = "2027-02-19"

def _wiki9f(fname, title):
    j = json.loads((_L9F / fname).read_text("utf-8"))
    for p in j["query"]["pages"]:
        if p["title"] == title:
            rv = p["revisions"][0]
            return rv["slots"]["main"]["content"], str(rv["revid"])
    raise AssertionError(f"phase9f: page {title} absente de {fname}")

def _sha9f(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()

# --- sources et contrôle des dates annoncées ---
_off9f = (_L9F / "official_type-null-and-silvally.html").read_text("utf-8", errors="replace")
_offtxt9f = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", _off9f)).replace("\u00a0", " ").replace("\u202f", " ")
assert "type-null-and-silvally" in _off9f and "2026-12-19" in _off9f, "phase9f: annonce officielle inattendue"
assert re.search(r"Kaohsiung ou à Los Angeles , du 19 au 21 février 2027", _offtxt9f), "phase9f: avant-première 19 février 2027 absente de l'annonce"
assert "chromatique" in _offtxt9f
_d_off9f = doc("official", "https://pokemongolive.com/news/type-null-and-silvally", "2026-12-19", _sha9f(_off9f))

_bav9f = (_L9F / "bulba_availability.wikitext").read_text("utf-8")
assert re.search(r"\| Feb 19, 2027\s*\| \{\{MS\|0772\|Type: Null \(GO\)\}\}\{\{MS\|0773\|Silvally \(GO\)\}\}", _bav9f), "phase9f: Bulbapedia disponibilité ne date pas 772/773 au 19 février 2027"
_d_bav9f = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/List_of_Pok%C3%A9mon_by_availability_in_Pok%C3%A9mon_GO (oldid 4691275)", "4691275", _sha9f(_bav9f))

_bsh9f, _bshrev9f = _wiki9f("bulba_shiny.json", "List of Shiny Pokémon in Pokémon GO")
assert _bshrev9f == "4693311", _bshrev9f
assert re.search(r"\{\{lop/shiny/GO\|0772\|Type: Null\|.*?\|February 19, 2027\|", _bsh9f), "phase9f: Bulbapedia chromatiques ne date pas 772/773 au 19 février 2027"
_d_bsh9f = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/List_of_Shiny_Pok%C3%A9mon_in_Pok%C3%A9mon_GO (oldid 4693311)", "4693311", _sha9f(_bsh9f))

_pn9f, _pnrev9f = _wiki9f("pokepedia.json", "Chronologie d'ajout des Pokémon dans Pokémon GO")
_ps9f, _psrev9f = _wiki9f("pokepedia.json", "Chronologie d'ajout des Pokémon chromatiques dans Pokémon GO")
assert (_pnrev9f, _psrev9f) == ("3646191", "3646295"), (_pnrev9f, _psrev9f)
assert re.search(r"\| 0772-0773\s*\| 19 février\s*\|", _pn9f), "phase9f: Poképédia chronologie ne date pas 0772-0773 au 19 février"
assert re.search(r"0772-0773<br>.*?\s\| 19 février\s*\|", _ps9f), "phase9f: Poképédia chronologie chromatique ne date pas 0772-0773 au 19 février"
_typed9f = bool(re.search(r"\| 0773\s*\| 22 février\s*\|", _pn9f))
_d_pn9f = doc("pokepedia", "https://www.pokepedia.fr/Chronologie_d%27ajout_des_Pok%C3%A9mon_dans_Pok%C3%A9mon_GO (oldid 3646191)", "3646191", _sha9f(_pn9f))
_d_ps9f = doc("pokepedia", "https://www.pokepedia.fr/Chronologie_d%27ajout_des_Pok%C3%A9mon_chromatiques_dans_Pok%C3%A9mon_GO (oldid 3646295)", "3646295", _sha9f(_ps9f))

_fw9f, _fwrev9f = _wiki9f("fandom.json", "Silvally")
assert _fwrev9f == "193217", _fwrev9f
assert "{{Trivia/Release|February|19|2027|" in _fw9f and "{{Trivia/Shiny Release|the same day}}" in _fw9f, "phase9f: GO Wiki ne date pas Silvally au 19 février 2027"
_d_fw9f = doc("pogowiki", "https://pokemongo.fandom.com/wiki/Silvally (oldid 193217)", "193217", _sha9f(_fw9f))

# --- lignes ---
_gp9f = {r[0] for r in out["go_pokemon"][1]}
_prior9f = {(r[0], r[1]) for r in out["go_release"][1]}
_csv9f = {(r["form_id"], r["variant"]) for r in read_csv("go_release")}
_OBS9F = {
    "normal": [("official", _d_off9f), ("bulbapedia", _d_bav9f), ("pokepedia", _d_pn9f), ("pogowiki", _d_fw9f)],
    "shiny": [("official", _d_off9f), ("bulbapedia", _d_bsh9f), ("pokepedia", _d_ps9f), ("pogowiki", _d_fw9f)],
}
_P9F = {"rows": [], "typed_forms_pending": sorted(f for f in _gp9f if f.startswith("773-"))}
for _fid in ("772", "773"):
    for _var in ("normal", "shiny"):
        assert _fid in _gp9f and (_fid, _var) not in _prior9f, (_fid, _var)
        _rel = "not-released" if DATE_9F > TODAY_9F else "released"
        _row = [_fid, _var, DATE_9F, None, 0, None, _rel]
        _rk = row_key(_fid, _var)
        _obs = [(s, d, {"release_status": "released", "released_on": DATE_9F}, True) for s, d in _OBS9F[_var]]
        p4_record("go_release", _rk, _row, "unanimous", _obs,
                  note="date annoncée future (> 2026-12-28) : Circuit Pokémon GO : Alola, avant-première Kaohsiung / Los Angeles" if _rel == "not-released" else None)
        out["go_release"][1].append(_row)
        if (_fid, _var) not in _csv9f:
            EXTRA_UPDATE_ITEMS.append(["go_release", _rk, "*", "insert", None, canon([DATE_9F, _rel]), None])
        _P9F["rows"].append({"form_id": _fid, "variant": _var, "released_on": DATE_9F, "release_status": _rel,
                             "sources": [s for s, _ in _OBS9F[_var]]})
assert not any((f, v) in {(r[0], r[1]) for r in out["go_release"][1]} for f in _P9F["typed_forms_pending"] for v in ("normal", "shiny"))
_P9F["pokepedia_typed_forms_dated_22_feb"] = _typed9f
json.dump(_P9F, open(ROOT / "reports/phase9f-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase9f", json.dumps({"rows": len(_P9F["rows"]), "typed_pending": len(_P9F["typed_forms_pending"])}))
