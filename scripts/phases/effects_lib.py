"""Lot 5e : lecture des pages (Bulbapedia, Poképédia, Serebii) pour CONFIRMER un effet structuré, jamais pour le copier.
Aucun texte n'est conservé : chaque fonction renvoie un booléen."""
import re, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import battle_lib as bl

WIN = 260

# ----------------------------------------------------------------------------- sections
_STOP_B = r"^=+\s*(?:Outside of battle|Bag item|Description|Acquisition|Pok[eé]mon with|In other games|In the manga|In animation|Gallery|Trivia|Price|In the spin-off games|In other languages|In the TCG|Merchandise|External links|Held item bag)"
_STOP_P = r"^=+\s*(?:Sur le terrain|Dans la s[eé]rie|Descriptions|Pok[eé]mon dot[eé]s|Prix|Localisations|Repr[eé]sentations|Dans le|Dans les|Dans d'autres|Voir aussi|Sprites|Distribution|Anecdotes)"


def _frac(raw):
    raw = re.sub(r"\{\{[Ff]rac\|(\d+)\|(\d+)\}\}", r"\1/\2", raw)
    return re.sub(r"\{\{[Ff]rac\|(\d+)\}\}", r"1/\1", raw)


def sec_bulbapedia(raw):
    t = bl.clean_wiki(_frac(raw))
    lead = t.split("\n==", 1)[0][:2500] if "\n==" in t else ""
    m = re.search(r"^=+\s*Effect\s*=+\s*$", t, re.M)
    if not m: return lead
    rest = t[m.end():]
    s = re.search(_STOP_B, rest, re.M | re.I)
    return lead + "\n" + (rest[:s.start()] if s else rest[:6000])


def sec_pokepedia(raw):
    t = bl.clean_wiki(_frac(raw))
    lead = t.split("\n==", 1)[0][:2500] if "\n==" in t else ""
    m = re.search(r"^=+\s*(?:Effet du talent|Utilisation et effet|Effet)(?!\s+sur l)[^=\n]*=+\s*$", t, re.M)
    if not m: return lead
    rest = t[m.end():]
    s = re.search(r"^==[^=]|" + _STOP_P, rest, re.M | re.I)
    return lead + "\n" + (rest[:s.start()] if s else rest[:6000])


def sec_serebii(html_text, kind):
    t = re.sub(r"\s+", " ", bl.clean_html(html_text))
    if kind == "ability":
        i = t.find("Game's Text")
        if i < 0: return ""
        j = t.find("Blocks", i)
        return t[i:j if j > 0 else i + 1500]
    i = t.find("In-Depth Effect")
    if i < 0:
        i = t.find("Description & Effect")      # berries
        return t[i:i + 900] if i >= 0 else ""
    j = t.find("Flavour Text", i)
    return t[i:j if j > 0 else i + 1500]


# ----------------------------------------------------------------------------- vocabulary
STAT = {
    "en": {"atk": r"(?<!special )(?<!sp\. )(?<!sp\.)\battack\b", "def": r"(?<!special )(?<!sp\. )(?<!sp\.)\bdefen[cs]e\b", "spa": r"special attack|sp\.? ?atk|sp\. attack|s\.att",
           "spd": r"special defen[cs]e|sp\.? ?def|s\.def", "spe": r"\bspeed\b", "accuracy": r"accuracy", "evasion": r"evasi", "crit": r"critical|crit", "hp": r"\bhp\b|hit points"},
    "fr": {"atk": r"\battaque\b(?! sp)|\batq\b\.?(?! ?sp)", "def": r"\bd[eé]fense\b(?! sp)|\bd[eé]f\b\.?(?! ?sp)", "spa": r"attaque sp|atq\.? ?sp",
           "spd": r"d[eé]fense sp|d[eé]f\.? ?sp", "spe": r"vitesse", "accuracy": r"pr[eé]cision", "evasion": r"esquive", "crit": r"critique", "hp": r"\bpv\b|points de vie"},
}
TYPE_FR = {"steel": "acier", "fighting": "combat", "dragon": "dragon", "water": "eau", "electric": r"[eé]lectrik", "fairy": r"f[eé]e", "fire": "feu", "ice": "glace",
           "bug": "insecte", "normal": "normal", "grass": "plante", "poison": "poison", "psychic": "psy", "rock": "roche", "ground": "sol", "ghost": "spectre",
           "dark": r"t[eé]n[eè]bres", "flying": "vol"}
STATUS = {
    "en": {"burn": r"burn", "paralysis": r"paraly", "poison": r"poison", "toxic": r"bad(?:ly)? poison|toxic|poison", "sleep": r"sleep|asleep|drows",
           "freeze": r"freez|frozen|frostbite|ice", "confusion": r"confus", "infatuation": r"infatuat|attract", "flinch": r"flinch"},
    "fr": {"burn": r"br[uû]l", "paralysis": r"paraly", "poison": r"empoison|poison", "toxic": r"empoisonn|grave|poison", "sleep": r"sommeil|endor|dort",
           "freeze": r"gel\b|gel[eé]|geler", "confusion": r"confus", "infatuation": r"attract|amour|s[eé]duc", "flinch": r"peur|apeur|flinch|rechign|ne peut pas attaquer"},
}
FIELD = {
    "en": {"rain": r"\brain", "sun": r"\bsun|harsh sunlight", "sandstorm": r"sandstorm|sand storm", "snow": r"\bsnow|\bhail",
           "electric-terrain": r"electric terrain", "grassy-terrain": r"grassy terrain", "misty-terrain": r"misty terrain", "psychic-terrain": r"psychic terrain"},
    "fr": {"rain": r"pluie", "sun": r"soleil|ensoleill", "sandstorm": r"temp[eê]te de sable", "snow": r"neige|gr[eê]le",
           "electric-terrain": r"champ [eé]lectrifi[eé]|[eé]lectrik", "grassy-terrain": r"champ herbu", "misty-terrain": r"champ brumeux", "psychic-terrain": r"champ psychique"},
}
CTX = {
    "type_immunity": {"en": r"immun|absorb|nullif|no damage|not (?:take|affected)|unaffected|no effect|negat|takes? no|cannot be|avoid|void|ignor",
                      "fr": r"immunis|absorb|annul|aucun d[eé]g[aâ]t|pas de d[eé]g[aâ]t|ne subit|n'est pas affect|sans effet|aucun effet|insensible|n'affecte|ne prend|[eé]vite|esquive|invuln"},
    "type_resist": {"en": r"half|halv|50\s*%|resist|reduc|weaken|less damage|lower|decreas", "fr": r"moiti[eé]|divis|r[eé]sist|r[eé]duit|diminu|moins de d[eé]g[aâ]ts|affaibl"},
    "hp_heal": {"en": r"restor|heal|recover|regain|recup|absorb|gain|replenish", "fr": r"r[eé]cup|restaur|soign|regagn|absorb|gagne|rend|r[eé]g[eé]n"},
    "hp_damage": {"en": r"damage|lose|loses|hurt|taking|harm|inflict|hit points|\bhp\b", "fr": r"d[eé]g[aâ]t|perd|blesse|subit|inflige|\bpv\b"},
    "status_block": {"en": r"immun|cannot|can't|can not|prevent|protect|unaffected|never|not be|no longer|guard|ward|safe|resist", "fr": r"emp[eê]che|ne peut|immunis|prot[eè]ge|insensible|[eé]vite|jamais|impossible|[aà] l'abri|ne pas|prot[eé]g[eé]|r[eé]sist"},
    "inflict": {"en": r"contact|touch|attack|strik|hit|make|inflict|may|chance|cause|afflict|poison|burn|paraly", "fr": r"toucher|contact|inflige|peut|risque|chances|attaqu|provoqu|empoison|br[uû]l|paraly|endor|subit"},
    "hold": {"en": r"hold|holder|end of|each turn|every turn|after|at the end|turn", "fr": r"porteur|tenu|tenu par|fin (?:de chaque )?tour|[aà] la fin|chaque tour|tour"},
    "cure": {"en": r"cure|heal|recover|restor|shed|remov|clear|get rid|rid of|cleans", "fr": r"gu[eé]ri|soign|restaur|retire|enl[eè]ve|mue|se d[eé]barrass|dispara|supprim"},
    "type_change": {"en": r"becom|chang|convert|turn|transform|into", "fr": r"devient|chang|converti|transform|en type|type"},
    "set_field": {"en": r"summon|set|chang|creat|cause|bring|call|produc|enter|appears|activate|whip|kick|spew|spit|conjur|brings", "fr": r"appel|d[eé]clench|invoqu|provoqu|fait|active|arriv|entr[eé]e|cr[eé]e|change|g[eé]n[eè]re|soul[eè]ve|crache"},
    "power": {"en": r"power|moves|damage|boost|rais|increas|strengthen|stronger", "fr": r"puissance|capacit|d[eé]g[aâ]t|boost|augment|renforc|hausse|attaque"},
    "damage": {"en": r"damage|power", "fr": r"d[eé]g[aâ]t|puissance"},
    "raise": {"en": r"rais|boost|increas|heighten|stage|level|up\b|\+1|enhanc|improv|higher", "fr": r"augment|boost|hauss|niveau|cran|monte|am[eé]lior|\+1"},
    "survive": {"en": r"faint|knock|k\.?o|surviv|endur|hang|hold on|1 hp|one hp|\bleft\b|remain", "fr": r"k\.?o\b|surviv|encaisse|tient|reste|1 pv|un pv|met k|mis k|[aà] 1"},
    "ignore": {"en": r"ignor|bypass|regardless|disregard|not affected|unaffected|neglect|go through|pierce|penetrat", "fr": r"ignor|outrepass|passe outre|n'est pas affect|traverse|perce"},
    "form": {"en": r"form|transform|change|turn", "fr": r"forme|transform|chang"},
    "hp_low": {"en": r"hp|hit points|below|less|fewer|reaches|falls|drops|low|under|at or", "fr": r"pv|inf[eé]rieur|moins|tomb|baisse|atteint|descend|bas|sous"},
    "any_status": {"en": r"status|condition|ailment|afflict", "fr": r"statut|alt[eé]ration|probl[eè]me|affect"},
    "accuracy": {"en": r"accura|hit", "fr": r"pr[eé]cision|touche"},
    "stat_drop": {"en": r"stat|lower|reduc|drop", "fr": r"statistique|baiss|r[eé]duit|diminu"},
}


def _num(x):
    return f"{x:g}".replace(".", r"[.,]")


def mult_pat(m):
    a = []
    if m >= 1:
        pct = round((m - 1) * 100)
        a += [rf"(?<![\d.,]){_num(m)}\s*(?:x|times|fois)", rf"x\s*{_num(m)}(?![\d])", rf"(?<![\d.,]){pct}\s*(?:%|percent|pour cent)"]
        if m == 2: a += [r"doubl", r"twice", r"two times", r"deux fois", r"2\s*x"]
        if m == 1.5: a += [r"one and a half", r"half again", r"moiti[eé] en plus", r"1[.,]5"]
    else:
        pct = round((1 - m) * 100)
        a += [rf"(?<![\d.,]){_num(m)}\s*(?:x|times|fois)", rf"x\s*{_num(m)}(?![\d])", rf"(?<![\d.,]){pct}\s*(?:%|percent|pour cent)"]
        if m == 0.5: a += [r"half", r"halv", r"moiti[eé]", r"divis[eé]e? par (?:deux|2)", r"1/2", "½", r"0[.,]5"]
        if m == 0.75: a += [r"three.quarters", r"3/4", "¾"]
    return "|".join(a)


FRAC = {0.125: r"1/8|⅛|eighth|12[.,]5\s*%|huiti[eè]me", 0.0625: r"1/16|⅟16|sixteenth|6[.,]25|seizi[eè]me", 0.25: r"1/4|¼|quarter|25\s*%|quart",
        0.1: r"10\s*%|1/10|tenth|dixi[eè]me", 0.5: r"1/2|½|half|50\s*%|moiti[eé]"}


def frac_pat(f):
    if abs(f - 1 / 6) < 1e-3: return r"1/6|⅙|sixth|16[.,]?\d*\s*%|sixi[eè]me"
    if abs(f - 1 / 3) < 1e-3: return r"1/3|⅓|third|33|tiers"
    return FRAC[round(f, 4)]


def pct_pat(v):
    p = rf"(?<![\d.,]){v:g}\s*(?:%|percent|pour cent)"
    if v == 33: p += r"|one.third|1/3|⅓|tiers|(?<![\d.,])30\s*%"
    return p


DIR = {"en": {1: r"rais|rise|boost|increas|\bup\b|\+|gain|enhanc", -1: r"lower|fall|reduc|drop|decreas|cut|minus|harsh|sink"},
       "fr": {1: r"augment|monte|hauss|boost|gagne|\+|am[eé]lior", -1: r"baiss|r[eé]duit|r[eé]duction|diminu|chute|retire"}}
CNT = {"en": {2: r"two stages?|2 stages?|sharply|by two|two levels?|2 levels?|\+2|by 2|two steps|twice", 3: r"three|3 stage|drastic|\+3",
              6: r"maximum|max\b|six stages|6 stages|\+6|by six|by 6|drastic|highest|sharply"},
       "fr": {2: r"deux (?:niveaux|crans)|2 (?:niveaux|crans)|beaucoup|fortement|de deux|de 2|\+2", 3: r"trois|3 niveaux|\+3", 6: r"maximum|six niveaux|6 niveaux|\+6|max|drastique"}}


def _find(text, groups, win=WIN):
    """True when every group matches within `win` characters of an occurrence of the first one."""
    if not text or not groups: return False
    first = re.compile(groups[0], re.I | re.S)
    rest = [re.compile(g, re.I | re.S) for g in groups[1:]]
    for m in first.finditer(text):
        seg = text[max(0, m.start() - win): m.end() + win]
        if all(r.search(seg) for r in rest): return True
    return False


def groups_for(row, lang):
    """row: (effect, trigger, target, stat, type, status, field, value, unit) -> list of regex groups for `lang` ('en' or 'fr')."""
    eff, trig, tgt, stat, typ, status, field, val, unit = row
    S = STAT[lang].get(stat) if stat else None
    T = (typ if lang == "en" else TYPE_FR[typ]) if typ else None
    if T: T = rf"\b(?:{T})\b" if lang == "fr" else rf"\b{T}\b"
    ST = STATUS[lang].get(status) if status else None
    FD = FIELD[lang].get(field) if field else None
    c = lambda k: CTX[k][lang]
    if eff == "stat_mult": return [S, mult_pat(val)]
    if eff == "stat_stage":
        g = [S, DIR[lang][1 if val > 0 else -1]]
        if abs(val) > 1: g.append(CNT[lang].get(abs(val), r"stage|niveau"))
        return g
    if eff == "power_mult": return [T, mult_pat(val), c("power")]
    if eff == "damage_mult": return [mult_pat(val), c("damage")]
    if eff == "accuracy_mult": return [S or c("accuracy"), mult_pat(val)] if S else [c("accuracy"), mult_pat(val)]
    if eff == "crit_stage": return [STAT[lang]["crit"], c("raise")]
    if eff == "type_immunity": return [T, c("type_immunity")]
    if eff in ("type_resist", "type_weakness"): return [T, c("type_resist") if val < 1 else mult_pat(val)]
    if eff == "type_change": return [T, c("type_change")]
    if eff == "status_immunity": return [ST, c("status_block")]
    if eff == "status_inflict":
        if unit == "percent": return [ST, pct_pat(val), c("inflict")]
        return [ST, c("hold")]
    if eff == "status_cure":
        if unit == "percent": return [pct_pat(val), c("cure")]
        return [ST or c("any_status"), c("cure")]
    if eff in ("weather_set", "terrain_set"): return [FD, c("set_field")]
    if eff == "hp_fraction_heal":
        return [frac_pat(val), c("hp_heal")] + ([ST] if ST else []) + ([T] if T else [])
    if eff == "hp_fraction_damage": return [frac_pat(val), c("hp_damage")] + ([ST] if ST else [])
    if eff == "survive_ko":
        return [pct_pat(val), c("survive")] if unit == "percent" else [c("survive"), r"full|1 hp|one hp|\bhp\b|\bpv\b|surviv|reste|10\s*%|plein|max"]
    if eff == "ignore_effect": return [c("ignore")]
    if eff == "form_change": return [c("form")]
    if eff == "berry_threshold": return [frac_pat(val), c("hp_low")]
    return None


def confirm(text, row, lang):
    g = groups_for(row, lang)
    if g is None or any(x is None for x in g): return False
    return _find(text, g)
