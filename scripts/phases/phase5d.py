# Phase 5, lot 5d : Ligues PvP de Pokémon GO (Super 1500, Hyper 2500, Master), boucliers et priorité des attaques chargées (CMP).
# Schéma 1.5.0 inchangé, pas de nouvelle table : constantes dans battle_constant (game_id='go', clés 'pvp.*', comme les clés pvp.* du lot 5a).
# Les plafonds de PC et les règles de ligue viennent du GAME_MASTER (données du jeu). Boucliers et CMP : 2 sources sur 3 d'accord.
# Poképédia n'a aucune page sur les combats de GO (recherches « Combat GO », « Ligue Combat GO » : vides) ; comme pour les autres mécaniques GO
# (lot 4b) les trois voix sont Bulbapedia, Serebii et le Pokémon GO Wiki. Énergie et tours des attaques PvP : déjà dans go_move_stats (lot 4a).
P5D = {"published": collections.Counter(), "open": collections.Counter(), "notes": []}
_D5D = len(discreps)
PVP_DIR = CACHE / "pvp"

def _pdoc(key):
    m_ = MAN.get(key)
    if not m_:
        P5D["notes"].append("page manquante : " + key); return "", None
    p_ = ROOT / m_["path"]
    enc = "latin-1" if p_.suffix in (".html", ".htm") else "utf-8"
    return p_.read_text(enc, "replace"), doc(m_["source_id"], m_["url"] + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])

B_TB, d_btb = _pdoc("bulbapedia:pvp:Trainer Battle (GO)")
B_BL, d_bbl = _pdoc("bulbapedia:pvp:GO Battle League")
F_TB, d_ftb = _pdoc("pogowiki:pvp:Trainer Battle")
F_BL, d_fbl = _pdoc("pogowiki:pvp:GO Battle League")
S_TB, d_stb = _pdoc("serebii:pvp:trainerbattles")
S_BL, d_sbl = _pdoc("serebii:pvp:gobattleleague")

CL = GMT["COMBAT_LEAGUE_SETTINGS"]["combatLeagueSettings"]["combatLeagueTemplateId"]
CS5 = GMT["COMBAT_SETTINGS"]["combatSettings"]
SS5 = GMT["COMBAT_STAT_STAGE_SETTINGS"]["combatStatStageSettings"]
assert CL == ["COMBAT_LEAGUE_DEFAULT_GREAT", "COMBAT_LEAGUE_DEFAULT_ULTRA", "COMBAT_LEAGUE_DEFAULT_MASTER"], CL
_bc = out["battle_constant"][1]
_have = {(r[0], r[1]) for r in _bc}

def _add(key, value, unit, note, obs, dnote=None):
    """Publish a go constant (GAME_MASTER = game data) and cite every wiki that states the same figure or contradicts it."""
    assert ("go", key) not in _have, key
    row = ["go", key, fmt(value), unit, note]
    _bc.append(row); _have.add(("go", key))
    rest = [(s_, d_, o_, a_) for s_, d_, o_, a_ in obs if d_]
    dissent = any(not a_ for *_, a_ in rest)
    p4_record("battle_constant", row_key("go", key), row, "game-data", [("go-gm", d_gm, {"key": key, "value": value}, True)] + rest,
              note=(dnote or "écart avec un wiki : le GAME_MASTER (données du jeu) l'emporte") if dissent else None,
              rule=("game-data" if dissent else None))
    P5D["published"]["battle_constant"] += 1

# ----------------------------------------------------------------------------- wiki figures (cross-check of the GAME_MASTER)
FW_CAP, FW_UNLOCK = {}, {}   # league -> {source: cap text / min CP}
def _capval(t): return t.strip().split(":")[-1].strip()
for lg, name in (("great", "Great League"), ("ultra", "Ultra League"), ("master", "Master League")):
    m = re.search(name + r" \|\| \[\[File[^\n]*\n\|([^\n]*)", F_BL)      # Pokémon GO Wiki : « unlock || constraint »
    if m:
        un, cap = [x.strip() for x in m.group(1).split("||")]
        FW_CAP.setdefault(lg, {})["pogowiki"] = _capval(cap)
        mu = re.search(r"3 Pok[eé]mon with ([\d,]+) CP", un)
        if mu: FW_UNLOCK.setdefault(lg, {})["pogowiki"] = int(mu.group(1).replace(",", ""))
    m = re.search(name + r"\n\|\s*([^\n]+)\n\|[^\n]*?([^|\n]*)\n", B_TB)           # Bulbapedia : cap, then unlock
    if m:
        FW_CAP.setdefault(lg, {})["bulbapedia"] = m.group(1).strip()
        mu = re.search(r"3 Pok[eé]mon with CP ([\d,]+)\+", m.group(0) + "\n")
        if mu: FW_UNLOCK.setdefault(lg, {})["bulbapedia"] = int(mu.group(1).replace(",", ""))
P5D["wiki_caps"] = FW_CAP; P5D["wiki_unlock"] = FW_UNLOCK
DOC_OF = {"pogowiki": d_fbl, "bulbapedia": d_btb}
SLUG2SP = {v: k for k, v in SP_SLUG.items()}

# ----------------------------------------------------------------------------- 1. leagues (GAME_MASTER COMBAT_LEAGUE_DEFAULT_*)
for lg, tid in (("great", "COMBAT_LEAGUE_DEFAULT_GREAT"), ("ultra", "COMBAT_LEAGUE_DEFAULT_ULTRA"), ("master", "COMBAT_LEAGUE_DEFAULT_MASTER")):
    L = GMT[tid]["combatLeague"]
    cond = [c["withPokemonCpLimit"] for c in L["pokemonCondition"] if c["type"] == "WITH_POKEMON_CP_LIMIT"]
    assert len(cond) == 1 and set(cond[0]) == {"maxCp"}, (tid, cond)
    cap = cond[0]["maxCp"]
    wobs = []
    for src, val in sorted(FW_CAP.get(lg, {}).items()):
        agrees = val.replace(",", "") == str(cap)
        wobs.append((src, DOC_OF[src], {"max_cp": val}, agrees))
    _add(f"pvp.league.{lg}.max_cp", cap, "CP", f"COMBAT_LEAGUE_DEFAULT_{lg.upper()} ({GM_DATE})" + (" ; les wikis disent « sans limite »" if lg == "master" else ""), wobs,
         dnote="Bulbapedia et le Pokémon GO Wiki disent « sans limite » ; le GAME_MASTER fixe 10000 (données du jeu)")
    _add(f"pvp.league.{lg}.team_size", L["pokemonCount"], "pokemon", f"COMBAT_LEAGUE_DEFAULT_{lg.upper()} ({GM_DATE})", [])
    unl = [c for c in L.get("unlockCondition", []) if c["type"] == "WITH_POKEMON_CP_LIMIT"]
    if unl:
        u = unl[0]
        wobs = [(src, DOC_OF[src], {"min_cp": v, "pokemon": 3}, v == u["withPokemonCpLimit"]["minCp"] and u["minPokemonCount"] == 3)
                for src, v in sorted(FW_UNLOCK.get(lg, {}).items())]
        _add(f"pvp.league.{lg}.unlock_min_cp", u["withPokemonCpLimit"]["minCp"], "CP", f"COMBAT_LEAGUE_DEFAULT_{lg.upper()} ({GM_DATE}) : {u['minPokemonCount']} Pokémon requis", wobs)
    banned = []
    for n in L.get("bannedPokemon", []):
        sid = SLUG2SP.get(n.lower().replace("_", "-"))
        assert sid, ("espèce interdite inconnue", n)
        banned.append(sid)
    _add(f"pvp.league.{lg}.banned_species", sorted(banned), "species_id", f"COMBAT_LEAGUE_DEFAULT_{lg.upper()} ({GM_DATE})",
         ([("pogowiki", d_ftb, {"banned": [132, 292]}, sorted(banned) == [132, 292])] if lg != "great" and d_ftb else []))
    _add(f"pvp.league.{lg}.allow_temp_evos", 1 if L.get("allowTempEvos") else 0, "boolean", f"COMBAT_LEAGUE_DEFAULT_{lg.upper()} ({GM_DATE}) : Méga-Évolutions autorisées", [])

# ----------------------------------------------------------------------------- 2. combat timings and stat stages (GAME_MASTER)
_add("pvp.round_seconds", CS5["roundDurationSeconds"], "seconds", f"COMBAT_SETTINGS ({GM_DATE})",
     ([("pogowiki", d_ftb, {"battle_minutes": 4}, False)] if d_ftb and "4-minute time limit" in F_TB else []),
     dnote="le Pokémon GO Wiki parle d'une limite de 4 minutes ; le GAME_MASTER donne 270 s pour la manche (données du jeu)")
_add("pvp.quick_swap_cooldown_seconds", CS5["quickSwapCooldownDurationSeconds"], "seconds", f"COMBAT_SETTINGS ({GM_DATE})",
     ([("pogowiki", d_ftb, {"switch_cooldown_s": 45}, CS5["quickSwapCooldownDurationSeconds"] == 45)] if d_ftb and "45-second cooldown" in F_TB else []))
_add("pvp.faint_swap_seconds", CS5["changePokemonDurationSeconds"], "seconds", f"COMBAT_SETTINGS ({GM_DATE}) : délai pour envoyer le Pokémon suivant",
     ([("pogowiki", d_ftb, {"seconds": 12}, CS5["changePokemonDurationSeconds"] == 12)] if d_ftb and "12 seconds to decide" in F_TB else []))
_add("pvp.stat_stage.min", SS5["minimumStatStage"], "stage", f"COMBAT_STAT_STAGE_SETTINGS ({GM_DATE})", [])
_add("pvp.stat_stage.max", SS5["maximumStatStage"], "stage", f"COMBAT_STAT_STAGE_SETTINGS ({GM_DATE})", [])
_add("pvp.stat_stage.attack_multipliers", [round(x, 7) for x in SS5["attackBuffMultiplier"]], "multiplier", f"COMBAT_STAT_STAGE_SETTINGS ({GM_DATE}) : de -4 à +4", [])
_add("pvp.stat_stage.defense_multipliers", [round(x, 7) for x in SS5["defenseBuffMultiplier"]], "multiplier", f"COMBAT_STAT_STAGE_SETTINGS ({GM_DATE}) : de -4 à +4", [])

# ----------------------------------------------------------------------------- 3. shields per battle: 2 sources of 3
sh_b = re.search(r"up to two Protect Shields per battle", B_TB) is not None
sh_f = re.search(r"Two Protect Shields may be deployed", F_TB) is not None
sh_s = re.search(r"only have a finite amount of Protect Shields", S_TB) is not None   # Serebii gives no number
ev = {"bulbapedia": (sh_b, d_btb), "pogowiki": (sh_f, d_ftb)}
rk_sh = row_key("go", "pvp.shields_per_battle")
row_sh = ["go", "pvp.shields_per_battle", "2", "shields", "Bulbapedia et Pokémon GO Wiki ; Serebii : nombre non précisé"]
if sum(1 for f, d_ in ev.values() if f) >= 2:
    obs = [(s_, d_, {"shields_per_battle": 2}, True) for s_, (f, d_) in ev.items() if f]
    if sh_s and d_stb:
        obs.append(("serebii", d_stb, {"shields_per_battle": None}, False))
    p4_record("battle_constant", rk_sh, row_sh, "majority", obs, note="Serebii parle d'un nombre fini de boucliers sans le donner", rule="majority")
    _bc.append(row_sh); P5D["published"]["battle_constant"] += 1
else:
    open_only("battle_constant", rk_sh, row_sh, [{"source": s_, "document_id": d_, "value": 2} for s_, (f, d_) in ev.items() if f and d_], "moins de 2 sources")

# ----------------------------------------------------------------------------- 4. charged attack priority (CMP): Bulbapedia only -> open
cmp_b = re.search(r"higher Attack \[\[stat\]\] will go first\. If there is a tie, then priority is given randomly", B_TB) is not None
cmp_f = bool(re.search(r"Charged (?:Attack|Move) Priority|higher Attack", F_TB + F_BL))
cmp_s = bool(re.search(r"Charged (?:Attack|Move) Priority|higher Attack", S_TB + S_BL))
row_cmp = ["go", "pvp.charged_priority", "attack_stat_then_random", "rule", "Priorité de l'attaque chargée : plus haute Attaque d'abord, égalité tirée au hasard"]
rk_cmp = row_key("go", "pvp.charged_priority")
ev_cmp = {"bulbapedia": (cmp_b, d_btb), "pogowiki": (cmp_f, d_ftb), "serebii": (cmp_s, d_stb)}
if sum(1 for f, d_ in ev_cmp.values() if f) >= 2:
    p4_record("battle_constant", rk_cmp, row_cmp, "majority", [(s_, d_, {"rule": "attack_stat_then_random"}, True) for s_, (f, d_) in ev_cmp.items() if f])
    _bc.append(row_cmp); P5D["published"]["battle_constant"] += 1
else:
    open_only("battle_constant", rk_cmp, row_cmp,
              [{"source": "bulbapedia", "document_id": d_btb, "value": "plus haute Attaque d'abord ; égalité : au hasard"}] if cmp_b else [],
              "Bulbapedia seule (Pokémon GO Wiki et Serebii ne disent rien de la priorité) ; le GAME_MASTER n'a pas de réglage : non publié")

out["battle_constant"] = (out["battle_constant"][0], _bc)
P5D["rows_added"] = {"battle_constant": P5D["published"]["battle_constant"]}
P5D["discrepancies_added"] = len(discreps) - _D5D
P5D["open"] = dict(P5D["open"]); P5D["published"] = dict(P5D["published"])
json.dump(P5D, open(ROOT / "reports/phase5d-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5d", json.dumps(P5D, ensure_ascii=False, default=list))
