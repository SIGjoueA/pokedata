# Lot 10e — chantier « objets jeu par jeu », lot #23 : les objets du sac de Pokémon GO (go).
# Seul go est traité dans ce lot.
# Modèle : lot 10d (Légendes Pokémon : Arceus) ; objets hors PokeAPI selon la règle générale (lots 8v, 9e, 9p).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 10d.
# Sources :
#   - GAME_MASTER de Pokémon GO (rang 1) : cache/go/gm-alexelgt-2026-12-22.json (miroir alexelgt, photo du 2026-12-22),
#     202 gabarits itemSettings ; l'itemId y est le nom de l'enum Item, pas son numéro.
#   - Ids numériques de l'enum Item : extraits des protos du jeu par WatWowMap/pogo-data-api (data/v1/items.json,
#     commit d871de3bbb73, 2026-12-18), recoupés par proto_enums.json (pogo-account-checker/Pogo-Data, commit 0f41bc76,
#     2026-03-09) : aucun désaccord sur les objets communs. game_index = id numérique GO.
#   - Noms : textes officiels du jeu extraits de l'APK (PokeMiners/pogo_assets, Texts/Latest APK/JSON, commit 9c07c714),
#     en, fr, de, it, ja, ko, es, es-419, zh-Hant. Pas de chinois simplifié dans ces fichiers : zh-Hans reste vide.
#     Incubateur à durée limitée absent des textes : Bulbapedia (en, ja), source unique.
# Règles :
#   - tickets d'événement exclus (décision) : accès payants et temporaires à un événement, pas des objets du sac au sens
#     des autres jeux ; la liste Bulbapedia des objets du sac ne les cite pas. Tous exclus, versions « To Gift » comprises.
#   - objets propres à GO absents de PokeAPI : id = 10000 + id numérique GO ; toute collision bloque l'import.
#   - objets existants reliés à go (même objet), sans modifier leurs lignes item ni leurs noms.
#   - extra = {"category": catégorie GO en minuscules sans le préfixe ITEM_CATEGORY_}.
# Les 2 399 objets, leurs noms et les 9 960 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P10E = collections.Counter()

_games10e = [dict(zip(out["game"][0], r)) for r in out["game"][1]]
_go10e = [g for g in _games10e if g["id"] == "go"]
assert len(_go10e) == 1, _go10e

_L10E = CACHE / "lot10e"
_dm10e = MAN["go-gm:alexelgt:2026-12-22"]
assert file_sha(ROOT / _dm10e["path"]) == _dm10e["sha256"]
_gm10e = {}
for _t in json.load(open(ROOT / _dm10e["path"], encoding="utf-8")):
    _s = _t.get("data", {}).get("itemSettings")
    if _s is not None:
        _gm10e[_s["itemId"]] = _s
assert len(_gm10e) == 202, len(_gm10e)
_d_gm10e = doc("go-gm", _dm10e["url"], _dm10e["revision"], _dm10e["sha256"])

_wow10e = json.loads((_L10E / "watwowmap_items.json").read_text("utf-8"))
_NUM10E = {x["proto"]: int(x["itemId"]) for x in _wow10e}
assert len(_NUM10E) == 202 and set(_NUM10E) == set(_gm10e) and len(set(_NUM10E.values())) == 202
_pe10e = {v: int(k) for k, v in json.loads((_L10E / "proto_enums.json").read_text("utf-8"))["items"].items()}
assert all(_pe10e[k] == v for k, v in _NUM10E.items() if k in _pe10e)
assert sum(1 for k in _NUM10E if k in _pe10e) == 140
assert (_NUM10E["ITEM_POKE_BALL"], _NUM10E["ITEM_GEN4_EVOLUTION_STONE"], _NUM10E["ITEM_MEMORY_SHARD_WATER"]) == (1, 1106, 2323)

def _sha10e(p):
    return sha256_bytes(p.read_bytes())

_d_bul10e = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/List_of_items_in_Pok%C3%A9mon_GO (oldid 4643046)", "4643046",
                _sha10e(_L10E / "bulbapedia_list_of_items_in_pokemon_go.wiki"))
# Serebii et Poképédia : croisement du périmètre seulement (voir doc), aucune valeur publiée n'en vient.

# ----------------------------------------------------------------------------- périmètre
# proto -> item existant relié (None = nouvel objet propre à GO)
_RETAINED10E = {
    "ITEM_POKE_BALL": 4, "ITEM_GREAT_BALL": 3, "ITEM_ULTRA_BALL": 2, "ITEM_MASTER_BALL": 1, "ITEM_WILD_BALL": None,
    "ITEM_POTION": 17, "ITEM_SUPER_POTION": 26, "ITEM_HYPER_POTION": 25, "ITEM_MAX_POTION": 24,
    "ITEM_REVIVE": 28, "ITEM_MAX_REVIVE": 29,
    "ITEM_LUCKY_EGG": 208, "ITEM_MAX_BOOST": None, "ITEM_LUCKY_FRIEND_APPLICATOR": None,
    "ITEM_SINGLE_STAT_INCREASE": 836, "ITEM_TRIPLE_STAT_INCREASE": 837,
    "ITEM_INCENSE_ORDINARY": None, "ITEM_INCENSE_BELUGA_BOX": None, "ITEM_INCENSE_DAILY_ADVENTURE": None,
    "ITEM_INCENSE_SPARKLY": None,
    "ITEM_TROY_DISK": None, "ITEM_TROY_DISK_GLACIAL": None, "ITEM_TROY_DISK_MOSSY": None, "ITEM_TROY_DISK_MAGNETIC": None,
    "ITEM_TROY_DISK_RAINY": None, "ITEM_TROY_DISK_SPARKLY": None,
    "ITEM_RAZZ_BERRY": 141, "ITEM_NANAB_BERRY": 143, "ITEM_PINAP_BERRY": 145, "ITEM_GOLDEN_RAZZ_BERRY": 1015,
    "ITEM_GOLDEN_PINAP_BERRY": 1018, "ITEM_POFFIN": None,
    "ITEM_STICKER_INVENTORY": None, "ITEM_POSTCARD_INVENTORY": None,
    "ITEM_INCUBATOR_BASIC_UNLIMITED": None, "ITEM_INCUBATOR_BASIC": None, "ITEM_INCUBATOR_SUPER": None,
    "ITEM_INCUBATOR_TIMED": None,
    "ITEM_SUN_STONE": 80, "ITEM_KINGS_ROCK": 198, "ITEM_METAL_COAT": 210, "ITEM_DRAGON_SCALE": 212, "ITEM_UP_GRADE": 229,
    "ITEM_GEN4_EVOLUTION_STONE": None, "ITEM_GEN5_EVOLUTION_STONE": None, "ITEM_OTHER_EVOLUTION_STONE_A": 1938,
    "ITEM_MOVE_REROLL_FAST_ATTACK": None, "ITEM_MOVE_REROLL_SPECIAL_ATTACK": None,
    "ITEM_MOVE_REROLL_ELITE_FAST_ATTACK": None, "ITEM_MOVE_REROLL_ELITE_SPECIAL_ATTACK": None,
    "ITEM_RARE_CANDY": 50, "ITEM_XL_RARE_CANDY": None,
    "ITEM_FREE_RAID_TICKET": None, "ITEM_PAID_RAID_TICKET": None, "ITEM_REMOTE_RAID_TICKET": None,
    "ITEM_STAR_PIECE": 91, "ITEM_FRIEND_GIFT_BOX": None, "ITEM_TEAM_CHANGE": None,
    "ITEM_LEADER_MAP_FRAGMENT": None, "ITEM_LEADER_MAP": None, "ITEM_GIOVANNI_MAP": None,
    "ITEM_SHADOW_GEM_FRAGMENT": None, "ITEM_SHADOW_GEM": None,
}
assert len(_RETAINED10E) == 63 and all(k in _gm10e for k in _RETAINED10E)

# exclusions (voir doc) : proto -> motif
_EXCL10E = {}
for _k in _gm10e:
    if _k in _RETAINED10E:
        continue
    _cat = _gm10e[_k].get("category", "")
    if _cat == "ITEM_CATEGORY_GLOBAL_EVENT_TICKET":
        _EXCL10E[_k] = "ticket"
    elif _cat == "ITEM_CATEGORY_EVENT_PASS_POINT":
        _EXCL10E[_k] = "points de pass (masqués)"
    elif _k in ("ITEM_PREMIER_BALL", "ITEM_BEAST_BALL", "ITEM_WILD_BALL_PREMIER"):
        _EXCL10E[_k] = "ball non stockée dans le sac"
    elif _k in ("ITEM_BLUK_BERRY", "ITEM_WEPAR_BERRY", "ITEM_X_ATTACK", "ITEM_X_DEFENSE", "ITEM_X_MIRACLE"):
        _EXCL10E[_k] = "inutilisé"
    elif _k in ("ITEM_POKEMON_STORAGE_UPGRADE", "ITEM_ITEM_STORAGE_UPGRADE", "ITEM_POSTCARD_STORAGE_UPGRADE"):
        _EXCL10E[_k] = "amélioration de stockage"
    elif _k in ("ITEM_ENHANCED_CURRENCY", "ITEM_ENHANCED_CURRENCY_HOLDER", "ITEM_MP", "ITEM_BEANS") or _k.startswith("FUSION_RESOURCE_"):
        _EXCL10E[_k] = "monnaie ou ressource"
    elif _k.startswith("ITEM_MEMORY_SHARD_") or _k.startswith("ITEM_RESOURCE_CROWNED_") or _k.startswith("ITEM_OTHER_EVOLUTION_STONE_MAPLE_"):
        _EXCL10E[_k] = "ressource masquée dans le sac"
    else:
        _EXCL10E[_k] = "doute : non confirmé comme objet du sac"
assert len(_EXCL10E) + len(_RETAINED10E) == 202
assert collections.Counter(_EXCL10E.values())["ticket"] == 70, collections.Counter(_EXCL10E.values())
assert not any(k in _RETAINED10E for k in _gm10e if "EVENT_TICKET" in k or "TO_GIFT" in k)

# ----------------------------------------------------------------------------- item
# Noms : textes officiels du jeu (PokeMiners/pogo_assets, Texts/Latest APK/JSON, commit 9c07c7143d, 2025-08-24),
# clés <id numérique>_name ou item_<proto>_name. Donnée de jeu : prioritaire sur les wikis.
_TXT10E = {"en": "english", "fr": "french", "de": "german", "it": "italian", "ja": "japanese", "ko": "korean",
           "es-419": "latinamericanspanish", "es": "spanish", "zh-Hant": "chinesetraditional"}
_GT10E = {}
for _lang, _f in _TXT10E.items():
    _d = json.loads((_L10E / "texts" / f"i18n_{_f}.json").read_text("utf-8"))["data"]
    _GT10E[_lang] = {_d[i]: _d[i + 1] for i in range(0, len(_d) - 1, 2)}
_TXTREV10E = "9c07c7143d63c3f53924ad5e962570245c7d22ce"
_d_txt10e = {lang: doc("go-gm", f"https://github.com/PokeMiners/pogo_assets/blob/{_TXTREV10E}/Texts/Latest%20APK/JSON/i18n_{f}.json",
                       _TXTREV10E, _sha10e(_L10E / "texts" / f"i18n_{f}.json")) for lang, f in _TXT10E.items()}

def _official10e(proto):
    out_ = {}
    for lang in _TXT10E:
        v = _GT10E[lang].get(f"{_NUM10E[proto]}_name") or _GT10E[lang].get(proto.lower() + "_name")
        if v and v != "UNDEFINED":
            out_[lang] = v.replace("\u00a0", " ").replace("\u202f", " ").strip()
    return out_

# slug et catégorie des nouveaux objets ; noms de secours (wikis) seulement si le texte officiel manque
_NEW10E = {
    "ITEM_WILD_BALL": ("go-safari-ball", "special-balls"),
    "ITEM_MAX_BOOST": ("max-mushroom", "stat-boosts"),
    "ITEM_LUCKY_FRIEND_APPLICATOR": ("lucky-trinket", "other"),
    "ITEM_INCENSE_ORDINARY": ("incense--go", "other"),
    "ITEM_INCENSE_BELUGA_BOX": ("mystery-box", "other"),
    "ITEM_INCENSE_DAILY_ADVENTURE": ("daily-adventure-incense", "other"),
    "ITEM_INCENSE_SPARKLY": ("coin-bag", "other"),
    "ITEM_TROY_DISK": ("lure-module", "other"),
    "ITEM_TROY_DISK_GLACIAL": ("glacial-lure-module", "other"),
    "ITEM_TROY_DISK_MOSSY": ("mossy-lure-module", "other"),
    "ITEM_TROY_DISK_MAGNETIC": ("magnetic-lure-module", "other"),
    "ITEM_TROY_DISK_RAINY": ("rainy-lure-module", "other"),
    "ITEM_TROY_DISK_SPARKLY": ("golden-lure-module", "other"),
    "ITEM_POFFIN": ("poffin", "other"),
    "ITEM_STICKER_INVENTORY": ("stickers--go", "other"),
    "ITEM_POSTCARD_INVENTORY": ("postcard-book", "other"),
    "ITEM_INCUBATOR_BASIC_UNLIMITED": ("infinite-egg-incubator", "other"),
    "ITEM_INCUBATOR_BASIC": ("egg-incubator", "other"),
    "ITEM_INCUBATOR_SUPER": ("super-incubator", "other"),
    "ITEM_INCUBATOR_TIMED": ("timed-incubator", "other"),
    "ITEM_GEN4_EVOLUTION_STONE": ("sinnoh-stone", "evolution"),
    "ITEM_GEN5_EVOLUTION_STONE": ("unova-stone", "evolution"),
    "ITEM_MOVE_REROLL_FAST_ATTACK": ("fast-tm", "all-machines"),
    "ITEM_MOVE_REROLL_SPECIAL_ATTACK": ("charged-tm", "all-machines"),
    "ITEM_MOVE_REROLL_ELITE_FAST_ATTACK": ("elite-fast-tm", "all-machines"),
    "ITEM_MOVE_REROLL_ELITE_SPECIAL_ATTACK": ("elite-charged-tm", "all-machines"),
    "ITEM_XL_RARE_CANDY": ("rare-candy-xl", "vitamins"),
    "ITEM_FREE_RAID_TICKET": ("raid-pass", "other"),
    "ITEM_PAID_RAID_TICKET": ("premium-battle-pass", "other"),
    "ITEM_REMOTE_RAID_TICKET": ("remote-raid-pass", "other"),
    "ITEM_FRIEND_GIFT_BOX": ("gift--go", "other"),
    "ITEM_TEAM_CHANGE": ("team-medallion", "other"),
    "ITEM_LEADER_MAP_FRAGMENT": ("mysterious-component", "other"),
    "ITEM_LEADER_MAP": ("rocket-radar", "other"),
    "ITEM_GIOVANNI_MAP": ("super-rocket-radar", "other"),
    "ITEM_SHADOW_GEM_FRAGMENT": ("shadow-shard", "other"),
    "ITEM_SHADOW_GEM": ("purified-gem", "other"),
}
assert set(_NEW10E) == {k for k, v in _RETAINED10E.items() if v is None}
# Incubateur à durée limitée : absent des textes officiels ; noms Bulbapedia (en, ja) et Wikidex (es), source unique chacun.
_FALLBACK10E = {"ITEM_INCUBATOR_TIMED": {"en": ("bulbapedia", _d_bul10e, "Timed Incubator"),
                                        "ja": ("bulbapedia", _d_bul10e, "ジゲンふかそうち")}}
_bul_txt10e = (_L10E / "bulbapedia_list_of_items_in_pokemon_go.wiki").read_text("utf-8")
assert "Timed Incubator" in _bul_txt10e and "ジゲンふかそうち" in _bul_txt10e

_items10e = list(out["item"][1])
_have10e = {r[0] for r in _items10e}
_slugs10e = {r[1] for r in _items10e}
_before_items10e = {r[0]: tuple(r) for r in _items10e}
assert len(_have10e) == 2399, len(_have10e)
for _v in _RETAINED10E.values():
    assert _v is None or _v in _have10e, _v

_map10e = {}   # proto -> item id
_names10e = {}
for _k in sorted(_RETAINED10E, key=lambda k: _NUM10E[k]):
    _n = _NUM10E[_k]
    if _RETAINED10E[_k] is not None:
        _map10e[_k] = _RETAINED10E[_k]
        P10E["items_existing"] += 1
        continue
    _iid = 10000 + _n
    assert _iid not in _have10e, f"lot 10e: id collision {_k} -> {_iid}"
    _slug, _cat = _NEW10E[_k]
    assert _slug not in _slugs10e, f"lot 10e: slug clash {_iid} {_slug}"
    _slugs10e.add(_slug)
    _items10e.append([_iid, _slug, _cat, _k])
    _have10e.add(_iid)
    _map10e[_k] = _iid
    P10E["items_added_non_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", [("go-gm", _d_gm10e, _k)])
    ext.append(["item", str(_iid), "game-index", str(_n)])
    ext.append(["item", str(_iid), "slug", _slug])
    _off = _official10e(_k)
    _names10e[_iid] = {}
    for _lang in LANGS:
        if _lang in _off:
            _o = [("go-gm", _d_txt10e[_lang], _off[_lang])]
        elif _lang in _FALLBACK10E.get(_k, {}):
            _o = [_FALLBACK10E[_k][_lang]]
        else:
            P10E[f"name_missing_{_lang}"] += 1
            continue
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 10e: missing name {_iid} {_lang} {_o}"
        _names10e[_iid][_lang] = _o[0][2]
        P10E["item_names_added"] += 1
        P10E["name_src_" + _o[0][0]] += 1
out["item"] = (out["item"][0], sorted(_items10e, key=lambda r: r[0]))
assert all(tuple(r) == _before_items10e[r[0]] for r in out["item"][1] if r[0] in _before_items10e)
assert P10E["items_added_non_pokeapi"] == 37 and P10E["items_existing"] == 26, dict(P10E)

# ----------------------------------------------------------------------------- item_game (go)
_ig10e = list(out["item_game"][1])
_ig_before10e = [tuple(r) for r in _ig10e]
_seen10e = {(r[0], r[1]) for r in _ig10e}
assert len(_ig10e) == 9960, len(_ig10e)
assert not any(r[1] == "go" for r in _ig10e)
for _k in sorted(_map10e, key=lambda k: _NUM10E[k]):
    _iid = _map10e[_k]
    assert (_iid, "go") not in _seen10e, (_k, _iid)
    _rk = row_key(_iid, "go")
    resolve("item_game", _rk, "*", [("go-gm", _d_gm10e, _k)])
    _cat = _gm10e[_k]["category"].replace("ITEM_CATEGORY_", "").lower()
    _extra = {"category": _cat}
    _ig10e.append([_iid, "go", _NUM10E[_k], None, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen10e.add((_iid, "go"))
    P10E["item_game_go_added"] += 1
assert [tuple(r) for r in _ig10e[:9960]] == _ig_before10e
assert P10E["item_game_go_added"] == 63, dict(P10E)
_ig10e.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig10e)

print("phase10e", json.dumps(dict(sorted(P10E.items())), ensure_ascii=False))
