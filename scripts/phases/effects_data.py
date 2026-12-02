"""Lot 5e : effets de combat structurés des talents et objets tenus (point de départ rédigé à la main ; chaque ligne n'est publiée que si
deux encyclopédies sur trois la confirment). Une ligne = (effect, trigger, target, stat, type, status, field, value, unit, cond), cond = None ou (kind, field_effect, ref, value) :
la condition structurée de la migration 0007 / lot 5e2 (météo, terrain, catégorie, type de la capacité, efficacité, seuil de PV, espèce, type du porteur, contact).
Ce qui ne tient pas dans ce vocabulaire (drapeaux de capacités comme poing ou morsure, puissance ≤ 60, « joue après la cible », « pas de type Poison »,
deux conditions à la fois) n'a pas de ligne (voir docs/plan.md §§ 33 et 34)."""

P, SI, AT, HT, CT, TE, HP, ST, KO = ("passive", "on_switch_in", "on_attack", "on_hit_taken", "on_contact", "on_turn_end", "on_hp_threshold", "on_status", "on_knock_out")
S, O, A, AA, AO, F, ALL = "self", "opponent", "ally", "all_allies", "all_opponents", "field", "all"
USE = "on_use"
M, ST_, FR, PC, TU, FL = "multiplier", "stages", "fraction", "percent", "turns", "flag"


def e(effect, trig, tgt, stat=None, type=None, status=None, field=None, v=None, u=None, c=None):
    return (effect, trig, tgt, stat, type, status, field, v, u, c)

# conditions (kind, field_effect_id, ref, value)
def W(f): return ("weather", f, None, None)
def TR(f): return ("terrain", f, None, None)
def CAT(c): return ("move_category", None, c, None)
def MT(t): return ("move_type", None, t, None)
def HT_(t): return ("holder_type", None, t, None)
def EFF(x="super-effective"): return ("effectiveness", None, x, None)
def HPMAX(f): return ("hp_at_most", None, None, f)
def HPMIN(f): return ("hp_at_least", None, None, f)
def SP(*ids): return ("species", None, ",".join(str(i) for i in ids), None)
CONTACT = ("contact", None, None, None)
THIRD = 1 / 3

def stage(stat, n, trig, tgt=S, type=None, c=None): return e("stat_stage", trig, tgt, stat, type, None, None, n, ST_, c)
def mult(stat, m, trig=P, tgt=S, status=None, c=None): return e("stat_mult", trig, tgt, stat, None, status, None, m, M, c)
def imm(t): return e("type_immunity", P, S, None, t)
def absorb(t, frac=0.25): return [imm(t), e("hp_fraction_heal", HT, S, None, t, None, None, frac, FR)]
def boost(t, m=1.5, trig=AT, c=None): return e("power_mult", trig, S, None, t, None, None, m, M, c)
def noStatus(st): return e("status_immunity", P, S, None, None, st)
def contact(st, pct=30): return e("status_inflict", CT, O, None, None, st, None, pct, PC)
def weather(fid): return e("weather_set", SI, F, None, None, None, fid)
def terrain(fid): return e("terrain_set", SI, F, None, None, None, fid)
def pinch(t): return boost(t, 1.5, HP, HPMAX(THIRD))
def convert(t): return [e("type_change", AT, S, None, t, None, None, None, None, MT("normal")), boost(t, 1.2)]

ABILITIES = {
    # --- stats multipliés
    "huge-power": [mult("atk", 2)], "pure-power": [mult("atk", 2)], "hustle": [mult("atk", 1.5), e("accuracy_mult", AT, S, None, None, None, None, 0.8, M, CAT("physical"))], "fur-coat": [mult("def", 2)],
    "gorilla-tactics": [mult("atk", 1.5)],
    "guts": [mult("atk", 1.5, ST)], "marvel-scale": [mult("def", 1.5, ST)], "quick-feet": [mult("spe", 1.5, ST)],
    "flare-boost": [e("power_mult", AT, S, None, None, "burn", None, 1.5, M, CAT("special"))],
    # --- talents de type
    "blaze": [pinch("fire")], "overgrow": [pinch("grass")], "torrent": [pinch("water")], "swarm": [pinch("bug")],
    "steelworker": [boost("steel")], "dragons-maw": [boost("dragon")], "transistor": [boost("electric", 1.3)], "rocky-payload": [boost("rock")],
    "water-bubble": [boost("water", 2), e("type_resist", HT, S, None, "fire", None, None, 0.5, M), noStatus("burn")],
    "normalize": [e("type_change", AT, S, None, "normal")],
    "pixilate": convert("fairy"), "refrigerate": convert("ice"), "aerilate": convert("flying"), "galvanize": convert("electric"),
    "liquid-voice": [e("type_change", AT, S, None, "water")],
    # --- immunités et absorptions de type
    "levitate": [imm("ground")], "water-absorb": absorb("water"), "volt-absorb": absorb("electric"), "dry-skin": absorb("water"),
    "earth-eater": absorb("ground"),
    "flash-fire": [imm("fire"), boost("fire", 1.5, HT)],
    "lightning-rod": [imm("electric"), stage("spa", 1, HT, S, "electric")],
    "storm-drain": [imm("water"), stage("spa", 1, HT, S, "water")],
    "sap-sipper": [imm("grass"), stage("atk", 1, HT, S, "grass")],
    "motor-drive": [imm("electric"), stage("spe", 1, HT, S, "electric")],
    "well-baked-body": [imm("fire"), stage("def", 2, HT, S, "fire")],
    "thick-fat": [e("type_resist", P, S, None, "fire", None, None, 0.5, M), e("type_resist", P, S, None, "ice", None, None, 0.5, M)],
    "heatproof": [e("type_resist", P, S, None, "fire", None, None, 0.5, M)],
    "purifying-salt": [e("type_resist", P, S, None, "ghost", None, None, 0.5, M)],
    # --- immunités de statut
    "insomnia": [noStatus("sleep")], "vital-spirit": [noStatus("sleep")], "limber": [noStatus("paralysis")],
    "immunity": [noStatus("poison"), noStatus("toxic")], "magma-armor": [noStatus("freeze")], "water-veil": [noStatus("burn")],
    "thermal-exchange": [noStatus("burn")], "own-tempo": [noStatus("confusion")], "oblivious": [noStatus("infatuation")],
    "inner-focus": [noStatus("flinch")],
    # --- statuts infligés
    "static": [contact("paralysis")], "poison-point": [contact("poison")], "flame-body": [contact("burn")], "cute-charm": [contact("infatuation")],
    "poison-touch": [e("status_inflict", AT, O, None, None, "poison", None, 30, PC)],
    "toxic-chain": [e("status_inflict", AT, O, None, None, "toxic", None, 30, PC)],
    "stench": [e("status_inflict", AT, O, None, None, "flinch", None, 10, PC)],
    "shed-skin": [e("status_cure", TE, S, None, None, None, None, 33, PC)],
    "poison-heal": [e("hp_fraction_heal", ST, S, None, None, "poison", None, 0.125, FR), e("hp_fraction_heal", ST, S, None, None, "toxic", None, 0.125, FR)],
    # --- dégâts de contact et K.O.
    "rough-skin": [e("hp_fraction_damage", CT, O, None, None, None, None, 0.125, FR)], "iron-barbs": [e("hp_fraction_damage", CT, O, None, None, None, None, 0.125, FR)],
    "aftermath": [e("hp_fraction_damage", KO, O, None, None, None, None, 0.25, FR, CONTACT)],
    "bad-dreams": [e("hp_fraction_damage", TE, AO, None, None, "sleep", None, 0.125, FR)],
    # --- crans de stats
    "intimidate": [stage("atk", -1, SI, AO)], "speed-boost": [stage("spe", 1, TE)], "intrepid-sword": [stage("atk", 1, SI)], "dauntless-shield": [stage("def", 1, SI)],
    "moxie": [stage("atk", 1, KO)], "chilling-neigh": [stage("atk", 1, KO)], "grim-neigh": [stage("spa", 1, KO)], "as-one-glastrier": [stage("atk", 1, KO)],
    "as-one-spectrier": [stage("spa", 1, KO)],
    "stamina": [stage("def", 1, HT)], "water-compaction": [stage("def", 2, HT, S, "water")], "justified": [stage("atk", 1, HT, S, "dark")],
    "steam-engine": [stage("spe", 6, HT, S, "fire"), stage("spe", 6, HT, S, "water")],
    "rattled": [stage("spe", 1, HT, S, "bug"), stage("spe", 1, HT, S, "ghost"), stage("spe", 1, HT, S, "dark")],
    "weak-armor": [stage("def", -1, HT, S, None, CAT("physical")), stage("spe", 2, HT, S, None, CAT("physical"))],
    "gooey": [stage("spe", -1, CT, O)], "tangling-hair": [stage("spe", -1, CT, O)],
    # --- météo, terrains
    "drizzle": [weather("rain")], "drought": [weather("sun")], "sand-stream": [weather("sandstorm")], "snow-warning": [weather("snow")],
    "orichalcum-pulse": [weather("sun")],
    "electric-surge": [terrain("electric-terrain")], "grassy-surge": [terrain("grassy-terrain")], "misty-surge": [terrain("misty-terrain")],
    "psychic-surge": [terrain("psychic-terrain")], "hadron-engine": [terrain("electric-terrain")], "seed-sower": [e("terrain_set", HT, F, None, None, None, "grassy-terrain")],
    "sand-spit": [e("weather_set", HT, F, None, None, None, "sandstorm")],
    # --- précision, critique, survie, ignorer
    "compound-eyes": [e("accuracy_mult", AT, S, None, None, None, None, 1.3, M)], "super-luck": [e("crit_stage", AT, S, "crit", None, None, None, 1, ST_)],
    "sturdy": [e("survive_ko", HT, S, None, None, None, None, 1, FL, HPMIN(1))],
    "mold-breaker": [e("ignore_effect", AT, S, None, None, None, None, 1, FL)],
    "teravolt": [e("ignore_effect", AT, S, None, None, None, None, 1, FL)], "turboblaze": [e("ignore_effect", AT, S, None, None, None, None, 1, FL)],
    "mycelium-might": [e("ignore_effect", AT, S, None, None, None, None, 1, FL)],
    # --- changements de forme
    "zen-mode": [e("form_change", HP, S, None, None, None, None, 1, FL, HPMAX(0.5))], "shields-down": [e("form_change", HP, S, None, None, None, None, 1, FL, HPMAX(0.5))],
    "disguise": [e("form_change", HT, S, None, None, None, None, 1, FL)], "ice-face": [e("form_change", HT, S, None, None, None, None, 1, FL)],
    "battle-bond": [e("form_change", KO, S, None, None, None, None, 1, FL)], "stance-change": [e("form_change", AT, S, None, None, None, None, 1, FL)],
    "hunger-switch": [e("form_change", TE, S, None, None, None, None, 1, FL)],
}

ABILITIES.update({
    # --- météo et terrains (lot 5e2)
    "swift-swim": [mult("spe", 2, c=W("rain"))], "chlorophyll": [mult("spe", 2, c=W("sun"))], "sand-rush": [mult("spe", 2, c=W("sandstorm"))],
    "slush-rush": [mult("spe", 2, c=W("snow"))], "surge-surfer": [mult("spe", 2, c=TR("electric-terrain"))],
    "solar-power": [mult("spa", 1.5, c=W("sun")), e("hp_fraction_damage", TE, S, None, None, None, None, 0.125, FR, W("sun"))],
    "sand-force": [boost(t, 1.3, AT, W("sandstorm")) for t in ("rock", "ground", "steel")],
    "flower-gift": [mult("atk", 1.5, c=W("sun")), mult("spd", 1.5, c=W("sun"))],
    "rain-dish": [e("hp_fraction_heal", TE, S, None, None, None, None, 0.0625, FR, W("rain"))],
    "ice-body": [e("hp_fraction_heal", TE, S, None, None, None, None, 0.0625, FR, W("snow"))],
    "hydration": [e("status_cure", TE, S, None, None, None, None, 1, FL, W("rain"))],
    "sand-veil": [e("accuracy_mult", HT, S, None, None, None, None, 0.8, M, W("sandstorm"))],
    "snow-cloak": [e("accuracy_mult", HT, S, None, None, None, None, 0.8, M, W("snow"))],
    "orichalcum-pulse": [weather("sun"), mult("atk", 4 / 3, c=W("sun"))], "hadron-engine": [terrain("electric-terrain"), mult("spa", 4 / 3, c=TR("electric-terrain"))],
    "grass-pelt": [mult("def", 1.5, c=TR("grassy-terrain"))],
    "dry-skin": absorb("water") + [e("hp_fraction_heal", TE, S, None, None, None, None, 0.125, FR, W("rain")), e("hp_fraction_damage", TE, S, None, None, None, None, 0.125, FR, W("sun"))],
    # --- catégorie de capacité, efficacité, PV, contact
    "prankster": [e("priority_change", AT, S, None, None, None, None, 1, ST_, CAT("status"))],
    "ice-scales": [e("damage_mult", HT, S, None, None, None, None, 0.5, M, CAT("special"))],
    "fluffy": [e("damage_mult", HT, S, None, None, None, None, 0.5, M, CONTACT), e("type_weakness", P, S, None, "fire", None, None, 2, M)],
    "tinted-lens": [e("damage_mult", AT, S, None, None, None, None, 2, M, EFF("not-very-effective"))],
    "filter": [e("damage_mult", HT, S, None, None, None, None, 0.75, M, EFF())], "solid-rock": [e("damage_mult", HT, S, None, None, None, None, 0.75, M, EFF())],
    "prism-armor": [e("damage_mult", HT, S, None, None, None, None, 0.75, M, EFF())],
    "neuroforce": [e("damage_mult", AT, S, None, None, None, None, 1.25, M, EFF())],
    "multiscale": [e("damage_mult", HT, S, None, None, None, None, 0.5, M, HPMIN(1))], "shadow-shield": [e("damage_mult", HT, S, None, None, None, None, 0.5, M, HPMIN(1))],
    "defeatist": [mult("atk", 0.5, c=HPMAX(0.5)), mult("spa", 0.5, c=HPMAX(0.5))],
    "berserk": [stage("spa", 1, HP, S, None, HPMAX(0.5))],
    "toxic-boost": [e("power_mult", AT, S, None, None, st_, None, 1.5, M, CAT("physical")) for st_ in ("poison", "toxic")],
    "schooling": [e("form_change", HP, S, None, None, None, None, 1, FL, HPMIN(0.25))],
    "power-construct": [e("form_change", HP, S, None, None, None, None, 1, FL, HPMAX(0.5))],
})

TYPES_ITEM = {  # boost de type ×1.2 (Gen IV+) : objet → type
    "charcoal": "fire", "mystic-water": "water", "magnet": "electric", "miracle-seed": "grass", "never-melt-ice": "ice", "black-belt": "fighting",
    "poison-barb": "poison", "soft-sand": "ground", "sharp-beak": "flying", "twisted-spoon": "psychic", "silver-powder": "bug", "hard-stone": "rock",
    "spell-tag": "ghost", "dragon-fang": "dragon", "black-glasses": "dark", "metal-coat": "steel", "silk-scarf": "normal", "fairy-feather": "fairy",
    "flame-plate": "fire", "splash-plate": "water", "zap-plate": "electric", "meadow-plate": "grass", "icicle-plate": "ice", "fist-plate": "fighting",
    "toxic-plate": "poison", "earth-plate": "ground", "sky-plate": "flying", "mind-plate": "psychic", "insect-plate": "bug", "stone-plate": "rock",
    "spooky-plate": "ghost", "draco-plate": "dragon", "dread-plate": "dark", "iron-plate": "steel", "pixie-plate": "fairy",
    "sea-incense": "water", "odd-incense": "psychic", "rock-incense": "rock", "rose-incense": "grass", "wave-incense": "water",
}
RESIST_BERRY = {"occa-berry": "fire", "passho-berry": "water", "wacan-berry": "electric", "rindo-berry": "grass", "yache-berry": "ice", "chople-berry": "fighting",
                "kebia-berry": "poison", "shuca-berry": "ground", "coba-berry": "flying", "payapa-berry": "psychic", "tanga-berry": "bug", "charti-berry": "rock",
                "kasib-berry": "ghost", "haban-berry": "dragon", "colbur-berry": "dark", "babiri-berry": "steel", "roseli-berry": "fairy", "chilan-berry": "normal"}
CURE_BERRY = {"cheri-berry": "paralysis", "chesto-berry": "sleep", "pecha-berry": "poison", "rawst-berry": "burn", "aspear-berry": "freeze", "persim-berry": "confusion"}
PINCH_BERRY = {"liechi-berry": "atk", "ganlon-berry": "def", "salac-berry": "spe", "petaya-berry": "spa", "apicot-berry": "spd"}
HEAL_THIRD = ("figy-berry", "wiki-berry", "mago-berry", "aguav-berry", "iapapa-berry")
POWER_ITEMS = ("macho-brace", "power-weight", "power-bracer", "power-belt", "power-lens", "power-band", "power-anklet")

ITEMS = {
    "choice-band": [mult("atk", 1.5)], "choice-specs": [mult("spa", 1.5)], "choice-scarf": [mult("spe", 1.5)], "assault-vest": [mult("spd", 1.5)],
    "life-orb": [e("damage_mult", AT, S, None, None, None, None, 1.3, M), e("hp_fraction_damage", AT, S, None, None, None, None, 0.1, FR)],
    "leftovers": [e("hp_fraction_heal", TE, S, None, None, None, None, 0.0625, FR)],
    "focus-sash": [e("survive_ko", HT, S, None, None, None, None, 1, FL, HPMIN(1))], "focus-band": [e("survive_ko", HT, S, None, None, None, None, 10, PC)],
    "rocky-helmet": [e("hp_fraction_damage", CT, O, None, None, None, None, 1 / 6, FR)],
    "kings-rock": [e("status_inflict", AT, O, None, None, "flinch", None, 10, PC)], "razor-fang": [e("status_inflict", AT, O, None, None, "flinch", None, 10, PC)],
    "razor-claw": [e("crit_stage", AT, S, "crit", None, None, None, 1, ST_)], "scope-lens": [e("crit_stage", AT, S, "crit", None, None, None, 1, ST_)],
    "wide-lens": [e("accuracy_mult", AT, S, None, None, None, None, 1.1, M)], "bright-powder": [e("accuracy_mult", HT, S, None, None, None, None, 0.9, M)],
    "flame-orb": [e("status_inflict", TE, S, None, None, "burn", None, 1, FL)], "toxic-orb": [e("status_inflict", TE, S, None, None, "toxic", None, 1, FL)],
    "air-balloon": [imm("ground")], "iron-ball": [mult("spe", 0.5)],
    "absorb-bulb": [stage("spa", 1, HT, S, "water")], "cell-battery": [stage("atk", 1, HT, S, "electric")],
    "luminous-moss": [stage("spd", 1, HT, S, "water")], "snowball": [stage("atk", 1, HT, S, "ice")],
    "sitrus-berry": [e("berry_threshold", HP, S, "hp", None, None, None, 0.5, FR), e("hp_fraction_heal", USE, S, None, None, None, None, 0.25, FR)],
    "lum-berry": [e("status_cure", ST, S, None, None, None, None, 1, FL)],
}
for k in POWER_ITEMS: ITEMS[k] = [mult("spe", 0.5)]
for k, t in TYPES_ITEM.items(): ITEMS[k] = [e("power_mult", AT, S, None, t, None, None, 1.2, M)]
for k, t in RESIST_BERRY.items(): ITEMS[k] = [e("type_resist", HT, S, None, t, None, None, 0.5, M)]
for k, st in CURE_BERRY.items(): ITEMS[k] = [e("status_cure", ST, S, None, None, st, None, 1, FL)]
for k, s in PINCH_BERRY.items(): ITEMS[k] = [e("berry_threshold", HP, S, s, None, None, None, 0.25, FR), e("stat_stage", USE, S, s, None, None, None, 1, ST_)]
for k in HEAL_THIRD: ITEMS[k] = [e("berry_threshold", HP, S, "hp", None, None, None, 0.25, FR), e("hp_fraction_heal", USE, S, None, None, None, None, 1 / 3, FR)]

# --- lot 5e2 : objets conditionnés
for k, f in (("damp-rock", "rain"), ("heat-rock", "sun"), ("smooth-rock", "sandstorm"), ("icy-rock", "snow")):
    ITEMS[k] = [e("weather_extend", P, F, None, None, None, None, 3, TU, W(f))]
for t in ("fire", "water", "electric", "grass", "ice", "fighting", "poison", "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark", "steel", "normal", "fairy"):
    ITEMS[f"{t}-gem"] = [e("power_mult", AT, S, None, t, None, None, 1.3, M)]
ITEMS.update({
    "expert-belt": [e("damage_mult", AT, S, None, None, None, None, 1.2, M, EFF())],
    "muscle-band": [e("power_mult", AT, S, None, None, None, None, 1.1, M, CAT("physical"))],
    "wise-glasses": [e("power_mult", AT, S, None, None, None, None, 1.1, M, CAT("special"))],
    "weakness-policy": [stage("atk", 2, HT, S, None, EFF()), stage("spa", 2, HT, S, None, EFF())],
    "black-sludge": [e("hp_fraction_heal", TE, S, None, None, None, None, 0.0625, FR, HT_("poison"))],
    "light-ball": [mult("atk", 2, c=SP(25)), mult("spa", 2, c=SP(25))],
    "thick-club": [mult("atk", 2, c=SP(104, 105))],
    "deep-sea-tooth": [mult("spa", 2, c=SP(366))], "deep-sea-scale": [mult("spd", 2, c=SP(366))],
    "metal-powder": [mult("def", 2, c=SP(132))], "quick-powder": [mult("spe", 2, c=SP(132))],
    "lucky-punch": [e("crit_stage", AT, S, "crit", None, None, None, 2, ST_, SP(113))],
    "stick": [e("crit_stage", AT, S, "crit", None, None, None, 2, ST_, SP(83, 865))],
    "soul-dew": [boost(t, 1.2, AT, SP(380, 381)) for t in ("dragon", "psychic")],
    "adamant-orb": [boost(t, 1.2, AT, SP(483)) for t in ("dragon", "steel")],
    "lustrous-orb": [boost(t, 1.2, AT, SP(484)) for t in ("dragon", "water")],
    "griseous-orb": [boost(t, 1.2, AT, SP(487)) for t in ("ghost", "dragon")],
})
