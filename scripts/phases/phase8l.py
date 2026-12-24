# Phase 8, lot 8l : talents propres a Pokemon Champions (PokeAPI 308-314).
# Exclusion du plan (section 51) levee par decision du proprietaire du projet. Schema 1.12.0 inchange.
# Execute par scripts/import_data.py dans son espace de noms, apres le lot 8k.
#   - ability : 7 lignes (slug et generation PokeAPI), verifiees par majorite Bulbapedia / Serebii / Pokepedia (+ PokeAPI).
#   - translation name : 10 langues, PokeAPI + Bulbapedia (toutes langues) + Pokepedia (toutes langues).
#   - translation flavor : textes officiels du jeu Champions : en (et ja quand il existe) depuis PokeAPI
#     ability_flavor_text (groupe champions), confirmes par Bulbapedia / Serebii ; fr depuis la rubrique
#     << Descriptions / Champions >> de Pokepedia (source unique, citee). Aucune traduction fabriquee.
#   - form_ability : attribution aux formes Mega dans le jeu 'champions' uniquement (Bulbapedia, Serebii, Pokepedia,
#     PokeAPI, Showdown). Rien en za / zadlc : les talents n'existent pas dans le gameplay de Legendes Z-A
#     (NO_ABILITY_GAMES) et les champs abilities de personal_za sont des valeurs de remplissage.
# Faits seulement : aucune prose de wiki n'est stockee.

P8L = collections.Counter()
_AB8L = [  # (id, slug, bulba title, pokepedia title, serebii slug, form_id, national dex)
    (308, "piercing-drill", "Piercing Drill (Ability)", "Transperceuse", "piercingdrill", "530-mega", 530),
    (309, "dragonize", "Dragonize (Ability)", "Peau Draconique", "dragonize", "160-mega", 160),
    (310, "mega-sol", "Mega Sol (Ability)", "Méga-Soleil", "megasol", "154-mega", 154),
    (311, "spicy-spray", "Spicy Spray (Ability)", "Habanéruption", "spicyspray", "952-mega", 952),
    (312, "eelevate", "Eelevate (Ability)", "Lévitaboost", "eelevate", "604-mega", 604),
    (313, "fire-mane", "Fire Mane (Ability)", "Crinière de Feu", "firemane", "668-mega", 668),
    (314, "aura-guard", "Aura Guard (Ability)", "Aura Protectrice", "auraguard", "448-mega-z", 448),
]

def _doc8l(key):
    m_ = MAN[key]
    p_ = ROOT / m_["path"]
    txt = p_.read_text("latin-1" if p_.suffix == ".html" else "utf-8", "replace")
    loc = m_["url"] + (f" (oldid {m_['revision']})" if m_["source_id"] != "pokeapi" else "")
    return txt, doc(m_["source_id"], loc, m_["revision"], m_["sha256"])

def _serebii_text8l(h):
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    s = html.unescape(re.sub(r"<[^>]+>", "|", h))
    return re.sub(r"[\s|]*\|[\s|]*", "|", s)

import html
_nq8l = lambda s: nfkc(re.sub(r"\s+", " ", s or "")).strip()
_fq8l = lambda s: _clean_flavor_8k(_nq8l(s)).replace("\u2019", "\u2019")

_pk_ab_names_8l = collections.defaultdict(dict)
for _r in pcsv("ability_names"):
    _l = PK_LANG.get(pk_lang[_r["local_language_id"]])
    if _l: _pk_ab_names_8l[int(_r["ability_id"])][_l] = _r["name"]
_pk_flav_8l = {}
for _r in pcsv("ability_flavor_text"):
    _a = int(_r["ability_id"])
    if 308 <= _a <= 314 and _vgs_8k.get(int(_r["version_group_id"])) == "champions":
        _l = _FLAV_LANG_8K.get(pk_lang.get(_r["language_id"]))
        if _l and _clean_flavor_8k(_r["flavor_text"]):
            _pk_flav_8l[(_a, _l)] = _clean_flavor_8k(_r["flavor_text"])
_pk_hold_8l = collections.defaultdict(set)
for _r in pcsv("pokemon_abilities"):
    if 308 <= int(_r["ability_id"]) <= 314:
        _pk_hold_8l[int(_r["ability_id"])].add(int(_r["pokemon_id"]))
_pid2form_8l = {int(r[3]): r[1] for r in ext if r[0] == "form" and r[2] == "pokeapi-pokemon"}

_sd_ab_8l = (CACHE / "showdown/data/pokedex.ts").read_text("utf-8")
def _sd_holder_8l(showdown_name):
    out_ = set()
    for _k, _b in re.findall(r"^\t(\w+): \{\n(.*?)^\t\},", _sd_ab_8l, re.M | re.S):
        _m = re.search(r"^\t\tab abilities?: \{[^}]*\}", _b, re.M) or re.search(r"^\t\tabilities: \{[^}]*\}", _b, re.M)
        if _m and f'"{showdown_name}"' in _m.group(0):
            _n = re.search(r"^\t\tnum: (\d+)", _b, re.M)
            out_.add((int(_n.group(1)) if _n else None, _k))
    return out_

_BUL_LANG_8L = {"de": "de", "it": "it", "ko": "ko", "es_eu": "es", "es_la": "es-419"}
_PPE_LANG_8L = {"ja": "ja", "en": "en", "de": "de", "it": "it", "ko": "ko", "es": "es", "es-la": "es-419",
                "zh-simplifié": "zh-Hans", "zh-traditionnel": "zh-Hant"}

_ab_rows_8l = list(out["ability"][1])
_fa_rows_8l = list(out["form_ability"][1])
_existing_ab_8l = {r[0] for r in _ab_rows_8l}
_form_ids_8l = {r[0] for r in out["form"][1]}
for _aid, _slug, _bt, _pt, _ss, _fid, _dex in _AB8L:
    assert _aid not in _existing_ab_8l, _aid
    assert pk_abil[str(_aid)]["identifier"] == _slug
    assert _fid in _form_ids_8l, _fid
    B, d_b = _doc8l("bulbapedia:ability:" + _bt)
    P, d_p = _doc8l("pokepedia:ability:" + _pt)
    S, d_s = _doc8l("serebii:abilitydex:" + _ss)
    ST = _serebii_text8l(S)

    # ---- names
    bn = {}
    _m = re.search(r"\|name=(?:<span[^>]*>)?([^<|]+)", B); bn["en"] = _m.group(1).strip()
    _m = re.search(r"\|jpname=(?:<span[^>]*>)?([^<|]+)", B); bn["ja"] = _m.group(1).strip()
    for _k, _l in _BUL_LANG_8L.items():
        _m = re.search(r"^\|" + _k + r"=([^\n]*?)(?: ''|$)", B, re.M)
        if _m: bn[_l] = _m.group(1).strip()
    _m = re.search(r"^\|zh_cmn=([^\n]*)$", B, re.M)
    if _m:
        _z = _m.group(1).split(" ''")[0]
        if " / " in _z: bn["zh-Hant"], bn["zh-Hans"] = [x.strip() for x in _z.split(" / ", 1)]
        else: bn["zh-Hant"] = bn["zh-Hans"] = _z.strip()
    _m = re.search(r"^\|fr=([^\n]*)$", B, re.M); bn["fr"] = _m.group(1).strip()
    pn = {"fr": _pt}
    _i = P.find("Autres langues"); _seg = P[_i:P.find("}}", _i)]
    for _line in _seg.splitlines():
        _m = re.match(r"\s*\|([^=]+)=(.*)$", _line)
        if _m and _m.group(1).strip() in _PPE_LANG_8L:
            pn[_PPE_LANG_8L[_m.group(1).strip()]] = _m.group(2).strip()
    _m = re.search(r"Details\|Pokémon\|Name\|Jp\. Name\|(.*?)\|", ST)
    sn_en = _m.group(1).strip() if _m else None

    # ---- ability row
    _gen = int(pk_abil[str(_aid)]["generation_id"])
    _ab_rows_8l.append([_aid, _slug, _gen])
    _obs = [("pokeapi", d_pkab, _pk_ab_names_8l[_aid].get("en")), ("bulbapedia", d_b, bn.get("en"))]
    if sn_en: _obs.append(("serebii", d_s, sn_en))
    if pn.get("en"): _obs.append(("pokepedia", d_p, pn["en"]))
    _v, _st = resolve("ability", row_key(_aid), "*", _obs, lambda v: canon(norm(v)))
    P8L["ability_" + str(_st)] += 1
    ext.append(["ability", str(_aid), "slug", _slug])

    for _lang in LANGS:
        _o = []
        if _lang in _pk_ab_names_8l[_aid]: _o.append(("pokeapi", d_pan, _pk_ab_names_8l[_aid][_lang]))
        if bn.get(_lang): _o.append(("bulbapedia", d_b, bn[_lang]))
        if pn.get(_lang): _o.append(("pokepedia", d_p, pn[_lang]))
        if _lang == "en" and sn_en: _o.append(("serebii", d_s, sn_en))
        _before = len(tr_rows)
        add_tr("ability", _aid, "name", _lang, _o)
        P8L["name_" + _lang] += len(tr_rows) - _before

    # ---- flavor (official Champions game text only)
    _m = re.search(r"\{\{AbilityInfobox/desc/Champions\|(.*?)\}\}\n", B, re.S)
    bf = _clean_flavor_8k(_m.group(1)) if _m else None
    # Aura Guard : l'infobox Bulbapedia est abregee ; le paragraphe << In battle >> reprend le texte du jeu.
    _m = re.search(r"===In battle===\n(.*?)\n", B)
    if _m:
        _bb = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", _m.group(1))
        _bb = re.sub(r"\{\{a\|([^}|]*)(?:\|[^}]*)?\}\}", r"\1", _bb)
        if bf is None or (_pk_flav_8l.get((_aid, "en")) and _clean_flavor_8k(_bb) == _pk_flav_8l.get((_aid, "en")) and bf != _pk_flav_8l.get((_aid, "en"))):
            bf = _clean_flavor_8k(_bb)
    _m = re.search(r"Game's Text:\|(.*?)\|", ST)
    sf = _clean_flavor_8k(_m.group(1)) if _m else None
    _m = re.search(r"=== Descriptions ===\s*\n;\{\{Jeu\|[Cc]hampions\}\}\s*\n:(.*)", P)
    pf = _clean_flavor_8k(_m.group(1)) if _m else None
    for _lang in LANGS:
        _o = []
        if (_aid, _lang) in _pk_flav_8l: _o.append(("pokeapi", _d_pkaft_8k, _pk_flav_8l[(_aid, _lang)]))
        if _lang == "en":
            if bf: _o.append(("bulbapedia", d_b, bf))
            if sf: _o.append(("serebii", d_s, sf))
        if _lang == "fr" and pf: _o.append(("pokepedia", d_p, pf))
        if not _o:
            P8L["flavor_absent_" + _lang] += 1
            continue
        _before = len(tr_rows)
        add_tr("ability", _aid, "flavor", _lang, _o)
        if len(tr_rows) > _before: P8L["flavor_" + _lang] += 1
        else: P8L["flavor_rejected_" + _lang] += 1

    # ---- holders in Champions
    _bh = set(re.findall(r"\{\{Ability/entry\|(\d{4})\|form=([^|]*)\|", B))
    _sh = set(re.findall(r"#(\d{4})\|([^|]+)\|", ST[ST.find("Pokémon that can have the"):] if "Pokémon that can have the" in ST else ""))
    _ph = set(re.findall(r"\{\{[Mm]iniature\|(\d{4})\|([^}|]+)", P))
    _fk = lambda lab: "mega-z" if re.search(r"\bz\b", lab.lower()) else "mega"
    _bh = {(a, _fk(b)) for a, b in _bh}; _sh = {(a, _fk(b)) for a, b in _sh}; _ph = {(a, _fk(b)) for a, b in _ph}
    P8L["holders_obs"] += 1
    _pkh = {_pid2form_8l.get(p) for p in _pk_hold_8l[_aid]}
    assert _pkh == {_fid}, (_aid, _pkh)
    _sdh = _sd_holder_8l(_pk_ab_names_8l[_aid]["en"])
    P8L["showdown_holders_" + ("ok" if len(_sdh) == 1 and next(iter(_sdh))[0] == _dex else "check")] += 1
    _obs = [("bulbapedia", d_b, sorted(_bh)), ("serebii", d_s, sorted(_sh)), ("pokepedia", d_p, sorted(_ph))]
    _v, _st = resolve("form_ability", row_key(_fid, "champions"), "*", _obs,
                      lambda v: canon(sorted((int(a), b) for a, b in v)))
    P8L["holders_" + str(_st)] += 1
    if _st in PUBLISHED:
        assert len(_v) == 1 and int(_v[0][0]) == _dex, (_aid, _v)
        _fa_rows_8l.append([_fid, "champions", "1", _aid])
        P8L["form_ability_added"] += 1

out["ability"] = (out["ability"][0], sorted(_ab_rows_8l, key=lambda r: r[0]))
out["form_ability"] = (out["form_ability"][0], _fa_rows_8l)
print("phase8l", json.dumps(dict(P8L), ensure_ascii=False))
