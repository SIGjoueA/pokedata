# Lot 8p — move_game pour Pokémon : Let's Go, Pikachu / Évoli (lgpe, 227 lignes) et Diamant Étincelant / Perle Scintillante (bdsp, 512 lignes).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 8n.
# Comparaison enregistrée : cache/lot8p/verify.json (copie de la comparaison du lot : PKHeX, Bulbapedia modèle + liste, Poképédia).
# Sources :
#   - PKHeX MoveInfo (rang 1) : type et PP (gen7b pour lgpe, gen8b pour bdsp), is_usable.
#   - Bulbapedia (rang 2) : liste « List of moves by availability in Generation VII » (lgpe) / « Generation VIII » (bdsp) ;
#     modèle de la page de capacité pour les capacités de partenaire 729–741 en lgpe (la liste y donne les valeurs des jeux suivants) ;
#     table Bulbapedia « Priority ».
#   - Serebii (rang 2) : attackdex-sm (lgpe) et attackdex-swsh (bdsp) ; lgpe : page « updated attacks » pour 71, 72, 76, 143,
#     page « attacks » pour les capacités de partenaire 729–741.
#   - Poképédia (rang 2) : infobox (lgpe : champs « *-diff » « dans {{Jeu|LGPÉ}} » appliqués).
# Règles : catégorie, puissance, précision par majorité 2 sur 3, champ par champ (vote sur le triplet [catégorie, puissance, précision]).
# Showdown n'est pas une source de majorité. Priorité : lgpe reprend usum (729 : +2, 730–742 : 0), −6 pour 18, 46, 100, 525 ;
# bdsp reprend sw. is_usable : lgpe 1 ; bdsp comme sw, sauf 1 pour 148, 166, 237, 294, 354, 391, 431, 448, 449, 464, 465, 672.
# Aucun changement de schéma.

import base64 as _b64_8p, urllib.parse as _up8p

P8P = collections.Counter()
_LOT8P = CACHE / "lot8p"
_V8P = json.load(open(_LOT8P / "verify.json", encoding="utf-8"))
assert len(_V8P["lgpe"]) == 227 and len(_V8P["bdsp"]) == 512, "lot 8p: scope"

_D_BLIST_G7 = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/List_of_moves_by_availability_in_Generation_VII",
                  "2026-12-24", file_sha(_LOT8P / "List_of_moves_by_availability_in_Generation_VII.wiki"))
_D_BLIST_G8 = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/List_of_moves_by_availability_in_Generation_VIII",
                  "2026-12-24", file_sha(_LOT8P / "List_of_moves_by_availability_in_Generation_VIII.wiki"))
_D_SER_LG_UPD = doc("serebii", "https://www.serebii.net/letsgopikachueevee/updatedattacks.shtml", "2026-12-24",
                    file_sha(_LOT8P / "serebii_letsgo_updatedattacks.shtml"))
_D_SER_LG_ATT = doc("serebii", "https://www.serebii.net/letsgopikachueevee/attacks.shtml", "2026-12-24",
                    file_sha(_LOT8P / "serebii_letsgo_attacks.shtml"))

def _nb8p(s):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\s*\((P|S)\)$", "", s or "").lower())

_BT8P, _PT8P = {}, {}
for _k, _v in MAN.items():
    if _k.startswith("bulbapedia:move:"):
        _BT8P[_nb8p(re.sub(r"\s*\(move\)$", "", _k[16:]))] = _v
    elif _k.startswith("pokepedia:move:"):
        _PT8P.setdefault(_nb8p(_k[15:]), _v)

def _bbox_doc8p(mid):
    m = _BT8P.get(_nb8p(EN_MOVES[mid]))
    if not m:
        return None
    return doc("bulbapedia", m["url"] + f" (oldid {m['revision']})", str(m["revision"]), m["sha256"])

def _ppe_doc8p(mid):
    fr = strip_ps(FR_MOVES[mid])
    m = _PT8P.get(_nb8p(fr))
    if m and "homonymie" not in open(ROOT / m["path"], encoding="utf-8").read(200).lower():
        return doc("pokepedia", m["url"] + f" (oldid {m['revision']})", str(m["revision"]), m["sha256"])
    # page d'homonymie : la page de capacité est « <nom> (capacité) », déjà enregistrée comme document source
    # pages déjà enregistrées sous le titre sans suffixe (101 Ombre Nocturne, 137 Regard Médusant, 453 Aqua-Jet)
    for loc in (m["url"] if m else None, "https://www.pokepedia.fr/" + _up8p.quote(fr.replace(" ", "_") + "_(capacité)")):
        if not loc:
            continue
        for d in documents.values():
            if d["source_id"] == "pokepedia" and d["locator"].startswith(loc + " "):
                return d["id"]
    return None

# Serebii attackdex (même lecture que la comparaison enregistrée)
_SERCNT8P = collections.Counter(_nb8p(n) for n in EN_MOVES if n)
_SERNAME8P = {_nb8p(n): i for i, n in enumerate(EN_MOVES) if n and _SERCNT8P[_nb8p(n)] == 1}
_SERNAME8P.update({"vicegrip": 11, "hijumpkick": 136, "faintattack": 185, "smellingsalt": 265, "visegrip": 11})

def _sernum8p(x):
    x = (x or "").strip().rstrip("%").strip()
    return int(x) if re.fullmatch(r"\d+", x) else None

def _ser_load8p(dex):
    t = {}
    for r in json.load(open(CACHE / f"serebii/attackdex_{dex}.json", encoding="utf-8")):
        m = _SERNAME8P.get(_nb8p(r["name"]))
        if m:
            t.setdefault(m, r)
    return t

_SER8P = {"lgpe": _ser_load8p("sm"), "bdsp": _ser_load8p("swsh")}

def _ser8p(g, m):
    r = _SER8P[g].get(m)
    if not r:
        return None
    acc = _sernum8p(r["accuracy"])
    return [r["type"], {"other": "status"}.get(r["category"], r["category"]), _sernum8p(r["power"]) or None,
            None if acc in (None, 101) else acc, _sernum8p(r["pp"])]

def _ppe_lgpe8p(x):
    p = x["ppe"]
    if not p:
        return None
    t, cat, pw, acc, pp = p[:5]
    d = p[6] or {}
    for k, dst in (("puissance-diff", "pw"), ("pp-diff", "pp")):
        mm = re.search(r"(\d+)(?: PP)? dans \{\{Jeu\|LGPÉ\}\}", d.get(k, ""))
        if mm:
            if dst == "pw":
                pw = int(mm.group(1))
            else:
                pp = int(mm.group(1))
    return [t, cat, pw, acc, pp]

def _prio_num8p(s):
    if s is None:
        return None
    s = str(s).strip()
    mm = re.match(r"\{\{tt\|([^|]+)\|", s)
    if mm:
        s = mm.group(1).strip()
    s = s.replace("−", "-").replace("+", "")
    return int(s) if re.fullmatch(r"-?\d+", s) else None

_LGPE_UPD = {71: ["grass", "special", 40, 100, 15], 72: ["grass", "special", 75, 100, 10],
             76: ["grass", "special", 200, 100, 10], 143: ["flying", "physical", 200, 90, 5]}
_BDSP_USABLE = {148, 166, 237, 294, 354, 391, 431, 448, 449, 464, 465, 672}
_LGPE_PRIO_M6 = {18, 46, 100, 525}

_mg_hdr8p, _mg_rows8p = out["move_game"]
_mg_idx8p = {(r[0], r[1]): r for r in _mg_rows8p}
_mg_existing8p = set(_mg_idx8p)
_TYPES8P = R.TYPES

for g in ("lgpe", "bdsp"):
    ref_g = "usum" if g == "lgpe" else "sw"
    ctx = "gen7b" if g == "lgpe" else "gen8b"
    for x in _V8P[g]:
        mid = x["m"]
        if (mid, g) in _mg_existing8p:
            continue
        rk = row_key(mid, g)
        # type + PP : PKHeX (rang 1), contrôle contre la comparaison enregistrée
        ptype = _TYPES8P[MI_T[ctx][mid]]
        ppp = MI_PP[ctx][mid]
        assert _TYPES8P[x["pk_type"]] == ptype and x["pk_pp"] == ppp, f"lot 8p PKHeX mismatch {g} {mid}"

        # observations Bulbapedia / Serebii / Poképédia
        if g == "lgpe":
            partner = 729 <= mid <= 741
            b = [x["bpbox"][i] for i in range(5)] if partner else list(x["bplist"])
            d_b = _bbox_doc8p(mid) if partner else _D_BLIST_G7
            if mid in _LGPE_UPD:
                s, d_s = _LGPE_UPD[mid], _D_SER_LG_UPD
            else:
                s = _ser8p(g, mid)
                d_s = _D_SER_LG_ATT if partner else SER_DOC["sm"]
            p = _ppe_lgpe8p(x)
        else:
            b = list(x["bplist"])
            d_b = _D_BLIST_G8
            s, d_s = _ser8p(g, mid), SER_DOC["swsh"]
            p = x["ppe"][:5] if x["ppe"] else None
        if p and p[0] is None and p[1] is None:
            p = None
        d_p = _ppe_doc8p(mid) if p else None
        if p and d_p is None:
            raise AssertionError(f"lot 8p: Poképédia doc introuvable {mid}")

        obs_pow = []
        if b is not None:
            obs_pow.append(("bulbapedia", d_b, [b[1], b[2], b[3]]))
        if s is not None:
            obs_pow.append(("serebii", d_s, [s[1], s[2], s[3]]))
        if p is not None:
            obs_pow.append(("pokepedia", d_p, [p[1], p[2], p[3]]))
        n_disc0 = len(discreps)
        chosen, st = resolve("move_game", rk, "power", obs_pow)
        assert st in PUBLISHED and chosen is not None, f"lot 8p power unresolved {g} {mid}: {obs_pow}"
        votes = collections.Counter(canon(o[2]) for o in obs_pow)
        assert votes[canon(chosen)] >= 2, f"lot 8p no majority {g} {mid}: {obs_pow}"
        dclass, power, acc = chosen
        if len(discreps) > n_disc0:
            P8P[f"{g}_disc_power"] += len(discreps) - n_disc0

        tobs = [("pkhex", d_mi, [ptype, ppp])]
        for s_, d_, o_ in (("bulbapedia", d_b, b), ("serebii", d_s, s), ("pokepedia", d_p, p)):
            if o_ and o_[0] and o_[4] is not None:
                tobs.append((s_, d_, [o_[0], o_[4]]))
        n_disc0 = len(discreps)
        resolve("move_game", rk, "type_pp", tobs)
        if len(discreps) > n_disc0:
            P8P[f"{g}_disc_type_pp"] += len(discreps) - n_disc0

        ref = _mg_idx8p.get((mid, ref_g))
        if g == "lgpe":
            usable = 1
        else:
            usable = 1 if (mid in _BDSP_USABLE or ref is None) else ref[11]
            if mid in _BDSP_USABLE:
                assert ref is not None and ref[11] == 0
        resolve("move_game", rk, "is_usable", [("pkhex", d_mi, usable)])

        # priorité
        if g == "bdsp" or ref is not None:
            prio = ref[7]
        else:
            prio = 2 if mid == 729 else 0
        if g == "lgpe" and mid in _LGPE_PRIO_M6:
            prio = -6
        pobs = []
        # lgpe : la section Let's Go de la table Bulbapedia « Priority » est partielle (seules les valeurs non nulles y figurent,
        # et certaines manquent) : elle n'est citée que pour 18, 46, 100, 525 (voir plus bas).
        if g == "bdsp" and g in PRIO:
            pobs.append(("bulbapedia", d_prio, PRIO[g].get(mid, 0)))
        pp_prio = _prio_num8p(x["ppe"][5]) if x["ppe"] else None
        if pp_prio is not None:
            pobs.append(("pokepedia", _ppe_doc8p(mid), pp_prio))
        box_prio = _prio_num8p(x["bpbox"][5]) if x["bpbox"] else None
        if g == "lgpe" and mid in _LGPE_PRIO_M6:
            # table Bulbapedia « Priority » (section Let's Go) : −1 ; modèle Bulbapedia et Poképédia : −6
            assert PRIO["lgpe"].get(mid) == -1, f"lot 8p priority table {mid}"
            pobs.append(("bulbapedia", d_prio, PRIO["lgpe"][mid]))
            if box_prio is not None:
                pobs.append(("bulbapedia", _bbox_doc8p(mid), box_prio))
            agree = [o for o in pobs if o[2] == -6]
            assert len(agree) >= 2, f"lot 8p priority -6 not supported {mid}: {pobs}"
            for s_, d_, v_ in pobs:
                citations.append(("move_game", rk, "priority", d_, canon(v_), 1 if v_ == -6 else 0))
            dissent = [o for o in pobs if o[2] != -6]
            discreps.append(("move_game", rk, "priority", canon(-6), "majority",
                             canon([{"source": s_, "document_id": d_, "value": v_} for s_, d_, v_ in dissent]),
                             "Table Bulbapedia « Priority » (section Let's Go) : −1 ; modèle Bulbapedia et Poképédia : −6."))
            fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in pobs)))
            verifs.append(("move_game", rk, "priority", "majority", sha256_text(canon(-6)), fp))
            P8P["lgpe_disc_priority"] += 1
        else:
            if box_prio is not None and g == "lgpe" and 729 <= mid <= 742:
                pobs.append(("bulbapedia", _bbox_doc8p(mid), box_prio))
            if not pobs:
                fp = sha256_text(f"manual:{sha256_text(canon(prio))}")
                verifs.append(("move_game", rk, "priority", "manual", sha256_text(canon(prio)), fp))
            else:
                # la valeur retenue est celle du jeu de référence ; les observations dissidentes sont consignées
                for s_, d_, v_ in pobs:
                    citations.append(("move_game", rk, "priority", d_, canon(v_), 1 if v_ == prio else 0))
                dissent = [o for o in pobs if o[2] != prio]
                if dissent:
                    discreps.append(("move_game", rk, "priority", canon(prio), "majority",
                                     canon([{"source": s_, "document_id": d_, "value": v_} for s_, d_, v_ in dissent]), None))
                    P8P[f"{g}_disc_priority_other"] += 1
                sts = "unanimous" if not dissent else "majority"
                if len(pobs) == 1:
                    sts = "single-source"
                fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in pobs)))
                verifs.append(("move_game", rk, "priority", sts, sha256_text(canon(prio)), fp))

        _mg_rows8p.append([mid, g, ptype, dclass, power, acc, ppp, prio, None, None, None, usable, None, None])
        _mg_existing8p.add((mid, g))
        P8P[g] += 1

print(f"phase8p: {dict(P8P)} (move_game total: {len(_mg_rows8p)})")
