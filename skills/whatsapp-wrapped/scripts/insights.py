#!/usr/bin/env python3
"""chat.json → insights.json: todo lo que pinta el Wrapped del grupo.

Cada bloque es una función pura sobre la lista de mensajes; si no hay datos
(o el bloque falla) devuelve None y la pantalla no se muestra.

Uso directo (normalmente lo llama run.py):
    python3 -I insights.py <chat.json> <insights.json> [--year 2026] [--tone picante|suave]
"""

import argparse
import json
import re
import sys
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import groupby
from pathlib import Path

WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre"]

IGNORE_WINDOW = timedelta(minutes=60)
REVIVE_GAP = timedelta(hours=8)
KILL_GAP = timedelta(hours=6)
RUN_GAP = timedelta(minutes=10)
REPLY_MAX = timedelta(hours=12)
MIN_MSGS = 40          # mínimo para entrar en los rankings de tasas; build() lo escala al tamaño del chat


def need(base):
    """Umbral proporcional: con el chat grande vale `base`; con uno pequeño, menos (nunca por debajo de 3)."""
    return max(3, round(base * MIN_MSGS / 40))

LAUGH = re.compile(r"\b(?:j+[aeiosk]*j+[ajsk]*|ja(?:ja)+j?|je(?:je)+|xd+|lol|lmao)\b|😂|🤣|💀|😹", re.I)
LAUGH_TOKEN = re.compile(r"\b[jJ][aAsSjJkKeE]{3,}\b")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]")
SKIN = re.compile("[\U0001F3FB-\U0001F3FF️‍]")
QUESTION_START = re.compile(r"^(¿|qu[eé]|qui[eé]n|cu[aá]ndo|cu[aá]nto|d[oó]nde|c[oó]mo|alguien|alg[uú]|"
                            r"quan|on |qui |per qu[eè]|que voleu|hay alguien|vais|ven[ií]s|veniu|ve[nm]s)\b", re.I)
WORD = re.compile(r"[a-záéíóúüñçàèòïl·]+", re.I)

ABBREV = {"q", "k", "ke", "xq", "pq", "pk", "tb", "tmb", "tmbn", "tmc", "ns", "nse", "nose", "dnd", "bn",
          "msj", "xfa", "x", "aki", "kiero", "toy", "tqm", "porfa", "pfv", "tns", "vdd", "xa", "ntp",
          "dw", "nd", "salu2", "aora", "ahi"}
MISSING_ACCENT = {
    "tambien", "despues", "sabado", "miercoles", "aqui", "alli", "asi", "facil", "dificil", "rapido",
    "ultimo", "ultima", "numero", "musica", "telefono", "podia", "habia", "queria", "tenia", "sabia",
    "decia", "seria", "iria", "tendria", "podria", "estaria", "haria", "adios", "quizas", "ademas",
    "jamas", "detras", "tambe", "perque", "aixo", "dema", "despres", "aviat", "nomes", "mes?", "mas",
    "dia?", "estas", "estan", "esta?", "examenes", "jovenes", "proxima", "proximo", "pelicula", "pagina",
    "camion", "cancion", "reunion", "ingles", "frances", "jardin", "despues", "despue", "tu?", "si?",
    "porque?", "porfavor", "vamonos", "callate", "dimelo", "dejame", "mirala", "dile?", "sueter",
    "cafe", "bebe?", "mama", "papa?", "ningun", "algun", "aun?", "tio?", "via", "dias", "comprame",
    "pasame", "llamame", "avisame", "dime?", "cuentame", "explicame", "quedate", "vete?", "imaginate",
    "fijate", "acuerdate", "facilisimo", "rapidisimo", "practicamente", "basicamente", "tecnicamente",
    "unico", "unica", "logico", "logica", "tipico", "tipica", "medico", "medica", "economico", "ultimamente",
}
# fuera: las que son correctas en catalán o tienen uso válido sin tilde en castellano
MISSING_ACCENT = {w for w in MISSING_ACCENT if not w.endswith("?")} - {
    "estas", "estan", "via", "algun", "ningun", "mama", "porfavor", "despue", "aviat",
    "podia", "tenia", "sabia", "seria"}
CLASSIC = re.compile(r"\b(aver|haber si|ay que|hechar|he echo|ha echo|a echo|hiba|iva|vaia|valla a|"
                     r"enserio|aveces|apesar|osea|tampcoo|porfavor|haci|acer|ise|hize|hecho de menos)\b", re.I)
ELONG = re.compile(r"([a-zñ])\1{2,}", re.I)

SWEAR = re.compile(r"\b(joder|jod[ae]|hostia|ostia|host[ie]|coño|mierda|merda|put[ao]s?|hostias|cabr[oó]n|"
                   r"cabrona|gilipollas|me cago|cagu[eé]|cojones|collons|polla|fotre|fot[ée]|capullo|"
                   r"imb[eé]cil|idiota|subnormal|mam[oó]n|pringad[oa]|cony|cul[oó]?|guarr[oa]s?|"
                   r"zorr[oa]|marica|tonto|tonta|retrasad[oa]|malparit|fill de puta)\b", re.I)
ANGRY = re.compile(
    r"\b(que te den|vete a la mierda|a la mierda|estoy hart[oa]|estic fart[a]?|me tienes hart[oa]|ya est[aá] bien|"
    r"ja n'hi ha prou|pesad[oa]s?|pesat|pesada|c[aá]llate|calla ya|calla't|d[eé]jame en paz|deixa'm en pau|qu[eé] co[ñn]o|"
    r"qu[eé] cojones|me molesta|m'emprenya|em molesta|qu[eé] rabia|quina r[aà]bia|odio|enfadad[oa]|enfadat|"
    r"mosquead[oa]|rebotad[oa]|no me hables|olv[ií]dalo|da igual|igual d[oó]na|pues nada|com vulguis|como quieras|"
    r"gracias por nada|vaya tela|en serio\?|de verdad\?|ets imb[eè]cil|eres tont[oa]|qu[eé] pesad|flipas|"
    r"no flipes|no te pases|tampoco es para|pasa de m[ií]|paso de ti|de q(?:u[eé])? vas|que et donin|"
    r"calla ja|v[eé]s a la merda)\b", re.I)
ANGRY_EMOJI = re.compile("[😡🤬😤🙄😒😠🖕💢]")
DRY_REPLY = re.compile(r"^(vale|ok|bien|genial|perfecto|perfecte|guay|val|d'acord|ya|ja|nada|res|bueno)\.$", re.I)
SIGH = re.compile(r"^(p+f+|u+f+|ugh+|buf+|aj+|bah+|meh)[.!]*$", re.I)


def anger_score(text):
    """Señales de enfado en un mensaje (heurística de coña, no un detector serio)."""
    if not text:
        return 0
    t = text.strip()
    sc = 2 * len(ANGRY.findall(t)) + 2 * len(ANGRY_EMOJI.findall(t))
    if DRY_REPLY.match(t):
        sc += 2                                   # el "Vale." con punto, pasivo-agresivo
    if SIGH.match(t):
        sc += 1
    letters = re.sub(r"[^a-záéíóú]", "", t.lower())
    laughish = bool(LAUGH.search(t)) or (letters and sum(c in "jahsekqx" for c in letters) / len(letters) > 0.7)
    if len(t) >= 8 and t.upper() == t and re.search("[A-ZÁÉÍÓÚ]{4}", t) and not laughish:
        sc += 1                                   # gritando sin reírse
    return sc


PLAN = re.compile(r"\b(quedamos|quedem|quedar|quedada|plan|cena|cenita|sopar|soparet|vamos a|anem a|"
                  r"hacemos|fem|cervezas?|birras?|finde|cap de setmana)\b", re.I)

STOP = set("""
a al algo als amb and ante aquí aqui com como con contra de del des desde dos e el ell ella els en
era es eso esta este esto estos fa ha hay he i jo la las le les lo los me mi més mes mis molt muy
na no nos o of on pa para pero per perque però por porque pues que qué se si sí sin so son su sus
també tambien también te ti tu tú tus un una uno unos y ya yo ok vale si no jaja jajaja haha
the to is it in el la ho hi ja ens et em us això aixo això doncs tot tots mas más va vas voy ir
pq q k xq tb tmb ns bueno pues bé bé be hoy ahora estoy estas está esta tengo tiene ser fer hacer
nos meu teu seu mio tuyo hace hacer fet cuando quan donde on ves bien vaig vamos van vais sé se
algú alguien tienes tens puc puedo puede pot hem han había hi ha tenim tenemos podemos podem
https http www com instagram enlace teléfono telefono email
this that what with have your you're from they them there their then than when where which will would
just about been were some like dont don't can't cant i'm it's thats that's going yeah okay also really
""".split())


# ─── utilidades ───────────────────────────────────────────────────────────

BOTS = {"Meta AI"}


def load(path):
    """Devuelve (mensajes de personas, stickers, mensajes de bots)."""
    d = json.loads(Path(path).read_text()) if not isinstance(path, dict) else path
    msgs, bots = [], []
    for m in d["messages"]:
        if m["type"] == "system":
            continue
        if m["author"] in BOTS:
            bots.append({**m, "dt": datetime.fromisoformat(m["ts"])})
            continue
        m = dict(m)
        m["dt"] = datetime.fromisoformat(m["ts"])
        t = m.get("text", "")
        if m["type"] == "text" and re.match(r"^(Videollamada|Llamada|Videotrucada|Trucada)( de voz| de veu)? perdud?a", t):
            m["type"] = "call"
        elif m["type"] == "text" and t.startswith("Recibiste un mensaje de visualización única"):
            m["type"] = "viewonce"
        msgs.append(m)
    msgs.sort(key=lambda m: m["dt"])
    return msgs, d.get("stickers", {}), bots


def is_text(m):
    return m["type"] == "text" and bool(m.get("text"))


def tokens(text):
    text = re.sub(r"\b([dlsmtn])['’]", r"\1_", text or "", flags=re.I)
    return [w.lower() for w in WORD.findall(text) if len(w) > 1 or w.lower() in ABBREV]


def is_question(m):
    if not is_text(m):
        return False
    t = m["text"].strip()
    return len(t) > 3 and ("?" in t or bool(QUESTION_START.match(t)))


def emojis(text):
    return [e for e in EMOJI.findall(SKIN.sub("", text or ""))]


def writing_errors(text):
    """Cuenta 'pecados' de escritura en un mensaje; devuelve (errores, palabras)."""
    toks = tokens(text)
    if not toks:
        return 0, 0
    clean_toks = [t for t in toks if not LAUGH_TOKEN.fullmatch(t)]
    err = sum(1 for t in clean_toks if t in ABBREV)
    err += sum(1 for t in clean_toks if t in MISSING_ACCENT)
    err += sum(1 for t in clean_toks if ELONG.search(t))
    err += len(CLASSIC.findall(text))
    return err, len(toks)


def trunc(text, n):
    """Corta por palabra completa y añade puntos suspensivos."""
    text = (text or "").strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def pct(a, b):
    return round(100 * a / b, 1) if b else 0


def fdate(d):
    return f"{d.day} de {MONTHS[d.month - 1]}"


def people(msgs):
    return [a for a, _ in Counter(m["author"] for m in msgs).most_common()]


# ─── bloques ──────────────────────────────────────────────────────────────

def block_totals(msgs, stickers):
    words = sum(len(tokens(m.get("text"))) for m in msgs if is_text(m))
    st = sum(1 for m in msgs if m["type"] == "sticker" or m.get("media") == "sticker")
    ph = sum(1 for m in msgs if m["type"] == "photo" or m.get("media") == "photo")
    au = sum(1 for m in msgs if m["type"] == "audio" or m.get("media") == "audio")
    vi = sum(1 for m in msgs if m["type"] == "video" or m.get("media") == "video")
    days = {m["dt"].date() for m in msgs}
    span = (msgs[-1]["dt"].date() - msgs[0]["dt"].date()).days + 1
    return {"messages": len(msgs), "words": words, "stickers": st, "photos": ph, "audios": au, "videos": vi,
            "polls": sum(1 for m in msgs if m["type"] == "poll"),
            "calls": sum(1 for m in msgs if m["type"] == "call"),
            "people": len(people(msgs)), "active_days": len(days), "span_days": span,
            "start": msgs[0]["dt"].date().isoformat(), "end": msgs[-1]["dt"].date().isoformat(),
            "per_day": round(len(msgs) / len(days), 1),
            "unique_stickers": len({m["sticker_id"] for m in msgs if m.get("sticker_id")})}


def block_monthly(msgs):
    c = Counter((m["dt"].year, m["dt"].month) for m in msgs)
    keys = sorted(c)
    rows = [{"key": f"{y}-{mo:02d}", "label": MONTHS[mo - 1][:3], "n": c[(y, mo)]} for y, mo in keys]
    peak = max(rows, key=lambda r: r["n"])
    full = rows[1:-1] or rows
    low = min(full, key=lambda r: r["n"])
    return {"months": rows, "peak": {**peak, "name": MONTHS[int(peak["key"][5:]) - 1]},
            "low": {**low, "name": MONTHS[int(low["key"][5:]) - 1]}}


def block_busiest(msgs):
    by = Counter(m["dt"].date() for m in msgs)
    d, n = by.most_common(1)[0]
    day = [m for m in msgs if m["dt"].date() == d]
    who = Counter(m["author"] for m in day).most_common()
    first = day[0]
    return {"date": d.isoformat(), "label": f"{WEEKDAYS[d.weekday()]} {fdate(d)}", "n": n,
            "who": [{"name": a, "n": k} for a, k in who],
            "from": first["dt"].strftime("%H:%M"), "to": day[-1]["dt"].strftime("%H:%M"),
            "opener": first["author"], "opener_text": (first.get("text") or "")[:120]}


def block_heatmap(msgs):
    grid = [[0] * 24 for _ in range(7)]
    for m in msgs:
        grid[m["dt"].weekday()][m["dt"].hour] += 1
    n = len(msgs)
    work = sum(1 for m in msgs if m["dt"].weekday() < 5 and 9 <= m["dt"].hour < 18)
    night = sum(1 for m in msgs if 0 <= m["dt"].hour < 6)
    hours = Counter(m["dt"].hour for m in msgs)
    wd = Counter(m["dt"].weekday() for m in msgs)
    return {"grid": grid, "peak_hour": hours.most_common(1)[0][0], "peak_weekday": WEEKDAYS[wd.most_common(1)[0][0]],
            "work_pct": pct(work, n), "night_pct": pct(night, n),
            "weekend_pct": pct(sum(1 for m in msgs if m["dt"].weekday() >= 5), n)}


def block_ranking(msgs):
    c = Counter(m["author"] for m in msgs)
    n = len(msgs)
    rows = [{"name": a, "n": k, "pct": pct(k, n)} for a, k in c.most_common()]
    ghost = rows[-1]
    return {"rows": rows, "ghost": ghost, "top_share": rows[0]["pct"],
            "top2_share": round(rows[0]["pct"] + rows[1]["pct"], 1) if len(rows) > 1 else rows[0]["pct"]}


def ignored_questions(msgs):
    """Para cada pregunta, ¿alguien distinto escribió en los 60 minutos siguientes?"""
    out = []
    for i, m in enumerate(msgs):
        if not is_question(m):
            continue
        answered = False
        for nxt in msgs[i + 1:]:
            if nxt["dt"] - m["dt"] > IGNORE_WINDOW:
                break
            if nxt["author"] != m["author"]:
                answered = True
                break
        # cuánto tardó alguien en decir algo
        wait = None
        for nxt in msgs[i + 1:]:
            if nxt["author"] != m["author"]:
                wait = (nxt["dt"] - m["dt"]).total_seconds() / 3600
                break
        out.append({"m": m, "answered": answered, "wait_h": wait})
    return out


def block_ignored(msgs):
    qs = ignored_questions(msgs)
    if not qs:
        return None
    by = defaultdict(lambda: [0, 0])
    for q in qs:
        by[q["m"]["author"]][0] += 1
        if not q["answered"]:
            by[q["m"]["author"]][1] += 1
    rows = [{"name": a, "questions": t, "ignored": i, "pct": pct(i, t)} for a, (t, i) in by.items() if t >= need(8)]
    rows.sort(key=lambda r: -r["pct"])
    if not rows:
        return None
    victim = rows[0]["name"]
    ign = [q for q in qs if not q["answered"] and q["m"]["author"] == victim and len(q["m"]["text"]) >= 12]
    worst = max(ign, key=lambda q: q["wait_h"] or 999) if ign else None
    longest_wait = max((q for q in qs if not q["answered"] and q["wait_h"]), key=lambda q: q["wait_h"], default=None)
    return {
        "rows": rows, "total": len(qs), "ignored": sum(1 for q in qs if not q["answered"]),
        "victim": rows[0], "best": min(rows, key=lambda r: r["pct"]),
        "quote": worst and {"text": worst["m"]["text"][:160], "date": fdate(worst["m"]["dt"]),
                            "wait_h": round(worst["wait_h"], 1) if worst["wait_h"] else None},
        "longest_wait": longest_wait and {"name": longest_wait["m"]["author"],
                                          "text": longest_wait["m"]["text"][:140],
                                          "hours": round(longest_wait["wait_h"], 1)},
    }


def block_writing(msgs):
    per = defaultdict(lambda: {"err": 0, "words": 0, "abbr": Counter(), "worst": None, "worst_err": 0})
    for m in msgs:
        if not is_text(m):
            continue
        e, w = writing_errors(m["text"])
        p = per[m["author"]]
        p["err"] += e
        p["words"] += w
        for t in tokens(m["text"]):
            if t in ABBREV:
                p["abbr"][t] += 1
        score = e / max(w, 1)
        if w >= 5 and e >= 2 and (e, score) > (p["worst_err"], 0) and e > p["worst_err"]:
            p["worst"], p["worst_err"] = m["text"][:180], e
    rows = []
    for a, p in per.items():
        if p["words"] < need(150):
            continue
        rows.append({"name": a, "index": round(100 * p["err"] / p["words"], 1), "errors": p["err"],
                     "words": p["words"], "fav_abbr": p["abbr"].most_common(1)[0][0] if p["abbr"] else None,
                     "worst": p["worst"]})
    rows.sort(key=lambda r: -r["index"])
    if not rows:
        return None
    caps = Counter(m["author"] for m in msgs if is_text(m) and len(m["text"]) >= 6
                   and m["text"].upper() == m["text"] and re.search("[A-ZÁÉÍÓÚ]{4}", m["text"]))
    abbr_all = Counter(t for m in msgs if is_text(m) for t in tokens(m["text"]) if t in ABBREV)
    return {"rows": rows, "worst": rows[0], "best": rows[-1],
            "top_abbr": [{"w": w, "n": n} for w, n in abbr_all.most_common(8)],
            "caps": caps.most_common(1)[0] if caps else None}


def block_speed(msgs):
    times = defaultdict(list)
    for prev, m in zip(msgs, msgs[1:]):
        if m["author"] != prev["author"]:
            gap = m["dt"] - prev["dt"]
            if gap <= REPLY_MAX:
                times[m["author"]].append(gap.total_seconds() / 60)
    rows = [{"name": a, "median_min": round(statistics.median(v), 1), "n": len(v)}
            for a, v in times.items() if len(v) >= need(15)]
    rows.sort(key=lambda r: r["median_min"])
    if not rows:
        return None
    return {"rows": rows, "fastest": rows[0], "slowest": rows[-1]}


def block_revive(msgs):
    revive, kill = Counter(), Counter()
    longest = None
    for prev, m in zip(msgs, msgs[1:]):
        gap = m["dt"] - prev["dt"]
        if gap >= REVIVE_GAP:
            revive[m["author"]] += 1
        if gap >= KILL_GAP:
            kill[prev["author"]] += 1
        if longest is None or gap > longest[0]:
            longest = (gap, prev, m)
    gap, prev, m = longest
    return {"reviver": {"name": revive.most_common(1)[0][0], "n": revive.most_common(1)[0][1]},
            "killer": {"name": kill.most_common(1)[0][0], "n": kill.most_common(1)[0][1]},
            "revive_rank": [{"name": a, "n": n} for a, n in revive.most_common()],
            "kill_rank": [{"name": a, "n": n} for a, n in kill.most_common()],
            "silence": {"days": round(gap.total_seconds() / 86400, 1), "from": fdate(prev["dt"]), "to": fdate(m["dt"]),
                        "last": prev["author"], "last_text": (prev.get("text") or "[" + prev["type"] + "]")[:120],
                        "breaker": m["author"], "breaker_text": (m.get("text") or "[" + m["type"] + "]")[:120]}}


def runs(msgs):
    out = []
    cur = [msgs[0]]
    for prev, m in zip(msgs, msgs[1:]):
        if m["author"] == prev["author"] and m["dt"] - prev["dt"] <= RUN_GAP:
            cur.append(m)
        else:
            out.append(cur)
            cur = [m]
    out.append(cur)
    return out


def block_machinegun(msgs):
    rs = runs(msgs)
    best = max(rs, key=len)
    per = defaultdict(list)
    for r in rs:
        per[r[0]["author"]].append(len(r))
    rows = [{"name": a, "avg": round(statistics.mean(v), 2), "max": max(v)} for a, v in per.items() if sum(v) >= MIN_MSGS]
    rows.sort(key=lambda r: -r["avg"])
    return {"record": {"name": best[0]["author"], "n": len(best), "date": fdate(best[0]["dt"]),
                       "minutes": round((best[-1]["dt"] - best[0]["dt"]).total_seconds() / 60),
                       "sample": [(m.get("text") or "[" + m["type"] + "]")[:60] for m in best[:6]]},
            "rows": rows}


def block_length(msgs):
    texts = [m for m in msgs if is_text(m)]
    longest = max(texts, key=lambda m: len(m["text"]))
    per = defaultdict(list)
    for m in texts:
        per[m["author"]].append(len(tokens(m["text"])))
    rows = [{"name": a, "avg_words": round(statistics.mean(v), 1)} for a, v in per.items() if len(v) >= MIN_MSGS]
    rows.sort(key=lambda r: -r["avg_words"])
    one_word = Counter(m["text"].strip().lower().strip("!.?") for m in texts
                       if len(tokens(m["text"])) == 1 and not m["text"].strip().startswith("["))
    return {"longest": {"name": longest["author"], "chars": len(longest["text"]), "words": len(tokens(longest["text"])),
                        "text": longest["text"][:600], "date": fdate(longest["dt"])},
            "novelist": rows[0], "telegraph": rows[-1], "rows": rows,
            "one_word": [{"w": w, "n": n} for w, n in one_word.most_common(6)]}


def block_laughs(msgs):
    per = defaultdict(lambda: [0, 0])
    longest = ("", None)
    for m in msgs:
        if not is_text(m):
            continue
        per[m["author"]][1] += 1
        if LAUGH.search(m["text"]):
            per[m["author"]][0] += 1
        for tok in LAUGH_TOKEN.findall(m["text"]):
            if len(tok) > len(longest[0]):
                longest = (tok, m["author"])
    total = sum(v[0] for v in per.values())
    rows = [{"name": a, "laughs": l, "pct": pct(l, t)} for a, (l, t) in per.items() if t >= MIN_MSGS]
    rows.sort(key=lambda r: -r["pct"])
    return {"total": total, "rows": rows, "top": rows[0], "dry": rows[-1],
            "longest": {"text": longest[0], "len": len(longest[0]), "name": longest[1]}}


def block_emojis(msgs):
    allc = Counter()
    per = defaultdict(Counter)
    for m in msgs:
        for e in emojis(m.get("text")):
            allc[e] += 1
            per[m["author"]][e] += 1
    if not allc:
        return None
    tot = sum(allc.values())
    sig = {}
    for a, c in per.items():
        n = sum(c.values())
        cands = [(e, k) for e, k in c.items() if k >= 3]
        if cands:
            e = max(cands, key=lambda ek: (ek[1] / n) / (allc[ek[0]] / tot) * min(ek[1], 10))[0]
        else:
            e = c.most_common(1)[0][0]
        sig[a] = {"emoji": e, "n": c[e], "total": n}
    top_user = max(per, key=lambda a: sum(per[a].values()))
    return {"top": [{"e": e, "n": n} for e, n in allc.most_common(12)], "total": tot,
            "signature": sig, "top_user": {"name": top_user, "n": sum(per[top_user].values())}}


def block_stickers(msgs, stickers):
    att = [m for m in msgs if m["type"] == "sticker" and m.get("sticker_id")]
    if not att:
        return None
    c = Counter(m["sticker_id"] for m in att)
    per = Counter(m["author"] for m in msgs if m["type"] == "sticker" or m.get("media") == "sticker")
    who = defaultdict(Counter)
    for m in att:
        who[m["sticker_id"]][m["author"]] += 1
    top = [{"id": s, "n": n, "fan": who[s].most_common(1)[0][0]} for s, n in c.most_common(5)]
    fav = {}
    for a in per:
        mine = Counter(m["sticker_id"] for m in att if m["author"] == a)
        if mine:
            s, n = mine.most_common(1)[0]
            fav[a] = {"id": s, "n": n}
    burst = max(runs([m for m in msgs]), key=lambda r: sum(1 for x in r if x["type"] == "sticker" or x.get("media") == "sticker"))
    burst_n = sum(1 for x in burst if x["type"] == "sticker" or x.get("media") == "sticker")
    return {"top": top, "unique": len(c), "total": sum(per.values()),
            "rank": [{"name": a, "n": n} for a, n in per.most_common()],
            "fav": fav, "burst": {"name": burst[0]["author"], "n": burst_n, "date": fdate(burst[0]["dt"])}}


def block_audios(msgs):
    au = [m for m in msgs if m["type"] == "audio" or m.get("media") == "audio"]
    if not au:
        return None
    per = Counter(m["author"] for m in au)
    secs = [m for m in au if m.get("seconds")]
    longest = max(secs, key=lambda m: m["seconds"]) if secs else None
    calls = Counter(m["author"] for m in msgs if m["type"] == "call")
    return {"total": len(au), "rank": [{"name": a, "n": n} for a, n in per.most_common()],
            "seconds_known": round(sum(m["seconds"] for m in secs)),
            "longest": longest and {"name": longest["author"], "seconds": longest["seconds"], "date": fdate(longest["dt"])},
            "calls": [{"name": a, "n": n} for a, n in calls.most_common()]}


def block_swears(msgs):
    per = defaultdict(lambda: [0, 0])
    words = Counter()
    for m in msgs:
        if not is_text(m):
            continue
        hits = SWEAR.findall(m["text"])
        per[m["author"]][1] += 1
        per[m["author"]][0] += len(hits)
        for h in hits:
            words[h.lower()] += 1
    total = sum(v[0] for v in per.values())
    if not total:
        return None
    rows = [{"name": a, "n": s, "per100": pct(s, t)} for a, (s, t) in per.items() if t >= MIN_MSGS]
    rows.sort(key=lambda r: -r["per100"])
    return {"total": total, "rows": rows, "top": rows[0], "saint": rows[-1], "count_words": len(words)}


def block_plans(msgs):
    polls = [m for m in msgs if m["type"] == "poll"]
    plan_msgs = [m for m in msgs if is_text(m) and PLAN.search(m["text"])]
    proposers = Counter(m["author"] for m in plan_msgs if "?" in m["text"])
    pollers = Counter(m["author"] for m in polls)
    quedamos = sum(len(re.findall(r"\bqued(?:amos|em|ar|ada)\b", m["text"], re.I)) for m in plan_msgs)
    wc = Counter(t for m in msgs if is_text(m) for t in tokens(m["text"])
                 if len(t) > 3 and t not in STOP and not LAUGH_TOKEN.fullmatch(t))
    best_poll = max(polls, key=lambda p: sum(o["votes"] for o in p.get("options", [])), default=None)
    return {"polls": len(polls), "pollers": [{"name": a, "n": n} for a, n in pollers.most_common()],
            "proposers": [{"name": a, "n": n} for a, n in proposers.most_common(5)],
            "quedamos": quedamos, "plan_msgs": len(plan_msgs),
            "poll_list": [{"q": p.get("question", "")[:80], "by": p["author"],
                           "votes": sum(o["votes"] for o in p.get("options", []))} for p in polls],
            "best_poll": best_poll and {"q": best_poll.get("question"), "by": best_poll["author"],
                                        "options": best_poll.get("options", [])},
            "words": [{"w": w, "n": n} for w, n in wc.most_common(30)]}


def pair_counts(msgs):
    pairs = Counter()
    for prev, m in zip(msgs, msgs[1:]):
        if m["author"] != prev["author"] and m["dt"] - prev["dt"] <= RUN_GAP:
            pairs[tuple(sorted((m["author"], prev["author"])))] += 1
    return pairs


def block_duo(msgs):
    pairs = pair_counts(msgs)
    if not pairs:
        return None
    (a, b), n = pairs.most_common(1)[0]
    rare = min(((p, k) for p, k in pairs.items()), key=lambda x: x[1])
    return {"a": a, "b": b, "n": n, "top": [{"a": p[0], "b": p[1], "n": k} for p, k in pairs.most_common(5)],
            "rare": {"a": rare[0][0], "b": rare[0][1], "n": rare[1]}}


def block_suspects(msgs):
    deleted = Counter(m["author"] for m in msgs if m["type"] == "deleted")
    edited = Counter(m["author"] for m in msgs if m.get("edited"))
    mentions = Counter(x for m in msgs for x in m.get("mentions", []))
    mentioner = Counter(m["author"] for m in msgs if m.get("mentions"))
    score = Counter()
    for a, n in deleted.items():
        score[a] += 3 * n
    for a, n in edited.items():
        score[a] += n
    viewonce = Counter(m["author"] for m in msgs if m["type"] == "viewonce")
    for a, n in viewonce.items():
        score[a] += 2 * n
    if not score:
        return None
    return {"viewonce": [{"name": a, "n": n} for a, n in viewonce.most_common()],
            "deleted": [{"name": a, "n": n} for a, n in deleted.most_common()],
            "edited": [{"name": a, "n": n} for a, n in edited.most_common()],
            "top": score.most_common(1)[0][0],
            "mentions": [{"name": a, "n": n} for a, n in mentions.most_common()],
            "mentioner": mentioner.most_common(1)[0] if mentioner else None}


def block_awards(msgs):
    awards = []
    by_day = defaultdict(list)
    for m in msgs:
        by_day[m["dt"].date()].append(m)
    first = Counter(v[0]["author"] for v in by_day.values() if v[0]["dt"].hour >= 6)
    if first:
        a, n = first.most_common(1)[0]
        awards.append({"title": "Buenos días, grupo", "who": a, "detail": f"abrió el chat {n} días"})
    late = Counter(m["author"] for m in msgs if m["dt"].hour < 5)
    if late:
        a, n = late.most_common(1)[0]
        awards.append({"title": "Fan de la madrugada", "who": a, "detail": f"{n} mensajes entre las 0 y las 5"})
    work = Counter(m["author"] for m in msgs if m["dt"].weekday() < 5 and 9 <= m["dt"].hour < 14)
    if work:
        a, n = work.most_common(1)[0]
        awards.append({"title": "Teletrabajo, dicen", "who": a, "detail": f"{n} mensajes entre semana de 9 a 14"})
    vale = Counter(m["author"] for m in msgs if is_text(m) and m["text"].strip().lower().strip("!. ") in
                   ("vale", "ok", "okey", "oki", "va", "si", "sí", "dale", "perfe", "perfecte", "guay"))
    if vale:
        a, n = vale.most_common(1)[0]
        awards.append({"title": "Monosílabo de oro", "who": a, "detail": f"{n} veces respondiendo solo 'vale', 'ok' o 'sí'"})
    q = Counter(m["author"] for m in msgs if is_question(m))
    if q:
        a, n = q.most_common(1)[0]
        awards.append({"title": "El interrogatorio", "who": a, "detail": f"{n} preguntas al grupo"})
    caps = Counter(m["author"] for m in msgs if is_text(m) and len(m["text"]) >= 6
                   and m["text"].upper() == m["text"] and re.search("[A-ZÁÉÍÓÚ]{4}", m["text"]))
    if caps:
        a, n = caps.most_common(1)[0]
        awards.append({"title": "BLOQ MAYÚS ROTO", "who": a, "detail": f"{n} mensajes GRITANDO"})
    photos = Counter(m["author"] for m in msgs if m["type"] == "photo" or m.get("media") in ("photo", "video"))
    if photos:
        a, n = photos.most_common(1)[0]
        awards.append({"title": "Paparazzi", "who": a, "detail": f"{n} fotos y vídeos"})
    vo = Counter(m["author"] for m in msgs if m["type"] == "viewonce")
    if vo:
        a, n = vo.most_common(1)[0]
        awards.append({"title": "Agente 007", "who": a, "detail": f"{n} fotos de 'ver una vez'. ¿Qué mandas?"})
    sunday = Counter(m["author"] for m in msgs if m["dt"].weekday() == 6)
    if sunday:
        a, n = sunday.most_common(1)[0]
        awards.append({"title": "Domingo de resaca", "who": a, "detail": f"{n} mensajes en domingo"})
    return awards


def block_angry(msgs):
    per = defaultdict(lambda: [0, 0, 0])          # puntos, mensajes con señal, mensajes
    provoked = Counter()                          # quién escribió justo antes de un mensaje picado de otra persona
    best = None
    by_day = Counter()
    for prev, m in zip([None] + msgs[:-1], msgs):
        if not is_text(m):
            continue
        sc = anger_score(m["text"])
        p = per[m["author"]]
        p[2] += 1
        if sc:
            p[0] += sc
            p[1] += 1
            by_day[m["dt"].date()] += sc
            if prev and prev["author"] != m["author"] and m["dt"] - prev["dt"] <= RUN_GAP:
                provoked[prev["author"]] += 1
            quotable = not SWEAR.search(m["text"]) and len(m["text"]) >= 6
            if quotable and (best is None or (sc, len(m["text"])) > best[0]):
                best = ((sc, len(m["text"])), m)
    rows = [{"name": a, "index": round(100 * pts / n, 1), "angry_msgs": k} for a, (pts, k, n) in per.items() if n >= MIN_MSGS]
    rows.sort(key=lambda r: -r["index"])
    if not rows or not any(r["angry_msgs"] for r in rows):
        return None
    dry = Counter(m["author"] for m in msgs if is_text(m) and DRY_REPLY.match(m["text"].strip()))
    day, pts = by_day.most_common(1)[0]
    day_people = Counter(m["author"] for m in msgs if m["dt"].date() == day and is_text(m) and anger_score(m["text"]))
    return {
        "rows": rows, "top": rows[0], "zen": rows[-1],
        "quote": best and {"name": best[1]["author"], "text": best[1]["text"][:200], "date": fdate(best[1]["dt"])},
        "provoker": provoked.most_common(1)[0] if provoked else None,
        "dry_period": dry.most_common(1)[0] if dry else None,
        "day": {"date": fdate(day), "who": [a for a, _ in day_people.most_common(3)]},
    }


def block_history(all_msgs, bots, year):
    years = Counter(m["dt"].year for m in all_msgs)
    if len(years) < 2:
        return None
    first = all_msgs[0]
    top = Counter(m["author"] for m in all_msgs).most_common(3)
    meta = []
    for i, m in enumerate(all_msgs):
        if "@Meta AI" in (m.get("text") or ""):
            t = m["text"].replace("@Meta AI", "").strip()
            if len(t) >= 6:
                meta.append({"name": m["author"], "text": t[:120], "date": f"{fdate(m['dt'])} de {m['dt'].year}"})
    answers = [b for b in bots if b.get("text")]
    quotable = [m for m in all_msgs if is_text(m) and not SWEAR.search(m["text"]) and anger_score(m["text"])]
    angriest = max(quotable, key=lambda m: (anger_score(m["text"]), -m["dt"].timestamp()), default=None)
    return {
        "since": f"{fdate(first['dt'])} de {first['dt'].year}", "total": len(all_msgs),
        "years": [{"year": y, "n": n} for y, n in sorted(years.items())],
        "this_year": years.get(year, 0), "top": [{"name": a, "n": n} for a, n in top],
        "meta": meta[:2],
        "angriest_ever": angriest and {"name": angriest["author"], "text": angriest["text"][:160],
                                       "date": f"{fdate(angriest['dt'])} de {angriest['dt'].year}"}, "meta_answer": trunc(answers[1]["text"] if len(answers) > 1 else answers[0]["text"], 170) if answers else None,
    }


PERSONAS = {
    "bocazas": ("Bocazas oficial", "Si el grupo tiene pulso, es gracias a ti."),
    "ghost": ("Fantasma", "Lees todo. No dices nada. Te vemos."),
    "gun": ("Ametralladora", "Un mensaje, otro, otro, otro… ¿y si lo juntas en uno?"),
    "sticker": ("Máquina de stickers", "Para qué escribir si tienes un sticker para todo."),
    "laugh": ("Risa fácil", "Jajajaja. Eso. Eso eres."),
    "dry": ("Modo seco", "Tus 'vale' tienen más frío que un enero en Soria."),
    "owl": ("Búho", "El grupo duerme. Tú no."),
    "asker": ("Pregunta y nadie contesta", "Tu ¿? resuena en el vacío."),
    "writer": ("Enemistad con la RAE", "La ortografía es una sugerencia, ¿no?"),
    "planner": ("Agenda humana", "Sin ti, aquí no se queda nunca."),
    "killer": ("Mata conversaciones", "Después de tu mensaje… silencio. Siempre."),
    "reviver": ("Desfibrilador", "El grupo muere y tú lo resucitas. Héroe."),
    "fast": ("Gatillo rápido", "Contestas antes de que acaben de escribir."),
    "angry": ("Mecha corta", "Un 'Vale.' tuyo da más miedo que un audio de 5 minutos."),
}


def assign_personas(traits: dict, eligible: list) -> dict:
    """z-score de cada rasgo entre las personas elegibles; reparto voraz de rasgos distintos."""
    z = {a: {} for a in eligible}
    for t in next(iter(traits.values())).keys():
        vals = [traits[a][t] for a in eligible]
        mu = statistics.mean(vals)
        sd = statistics.pstdev(vals) or 1
        for a in eligible:
            z[a][t] = (traits[a][t] - mu) / sd
    cands = sorted(((z[a][t], a, t) for a in eligible for t in z[a]), reverse=True)
    out, used = {}, set()
    for score, a, t in cands:
        if a in out or t in used:
            continue
        out[a] = t
        used.add(t)
    return out


def block_you(msgs, ins):
    names = people(msgs)
    total = len(msgs)
    rank = {a: i + 1 for i, a in enumerate(names)}
    pairs = pair_counts(msgs)
    rs = runs(msgs)
    out = {}
    ign = {r["name"]: r for r in (ins["ignored"] or {}).get("rows", [])}
    wr = {r["name"]: r for r in (ins["writing"] or {}).get("rows", [])}
    wr_rank = {r["name"]: i + 1 for i, r in enumerate((ins["writing"] or {}).get("rows", []))}
    laugh = {r["name"]: r for r in (ins["laughs"] or {}).get("rows", [])}
    speed = {r["name"]: r for r in (ins["speed"] or {}).get("rows", [])}
    angry = {r["name"]: r for r in (ins.get("angry") or {}).get("rows", [])}
    angry_rank = {r["name"]: i + 1 for i, r in enumerate((ins.get("angry") or {}).get("rows", []))}
    st = ins["stickers"] or {}
    sig = (ins["emojis"] or {}).get("signature", {})
    allw = Counter(t for m in msgs if is_text(m) for t in tokens(m["text"]) if len(t) > 3 and t not in STOP)
    allw_n = sum(allw.values()) or 1
    all_traits = {}
    for a in names:
        mine = [m for m in msgs if m["author"] == a]
        hours = Counter(m["dt"].hour for m in mine)
        wd = Counter(m["dt"].weekday() for m in mine)
        my_runs = [len(r) for r in rs if r[0]["author"] == a]
        buddy = max(((p, n) for p, n in pairs.items() if a in p), key=lambda x: x[1], default=None)
        ww = Counter(t for m in mine if is_text(m) for t in tokens(m["text"])
                     if len(t) > 3 and t not in STOP and not LAUGH_TOKEN.fullmatch(t))
        wn = sum(ww.values()) or 1
        mywords = sorted((w for w, n in ww.items() if n >= 3),
                         key=lambda w: -(ww[w] / wn) / (allw[w] / allw_n) * min(ww[w], 8))[:5]
        stick = sum(1 for m in mine if m["type"] == "sticker" or m.get("media") == "sticker")
        night = sum(1 for m in mine if m["dt"].hour < 6)
        plans = sum(1 for m in mine if (is_text(m) and PLAN.search(m["text"]) and "?" in m["text"]) or m["type"] == "poll")
        lp = laugh.get(a, {}).get("pct", 0)
        kills = sum(1 for prev, m in zip(msgs, msgs[1:]) if prev["author"] == a and m["dt"] - prev["dt"] >= KILL_GAP)
        revs = sum(1 for prev, m in zip(msgs, msgs[1:]) if m["author"] == a and m["dt"] - prev["dt"] >= REVIVE_GAP)
        all_traits[a] = {
            "bocazas": len(mine) / total, "gun": statistics.mean(my_runs) if my_runs else 1,
            "sticker": stick / len(mine), "laugh": lp, "dry": -lp, "owl": night / len(mine),
            "asker": ign.get(a, {}).get("pct", 0), "writer": wr.get(a, {}).get("index", 0),
            "planner": plans / len(mine), "killer": kills / len(mine), "reviver": revs / len(mine),
            "fast": -(speed.get(a, {}).get("median_min") or 5),
            "angry": angry.get(a, {}).get("index", 0),
        }
        key = None
        out[a] = {
            "name": a, "n": len(mine), "rank": rank[a], "of": len(names), "pct": pct(len(mine), total),
            "peak_hour": hours.most_common(1)[0][0], "peak_weekday": WEEKDAYS[wd.most_common(1)[0][0]],
            "hours": [hours.get(h, 0) for h in range(24)],
            "words": mywords, "emoji": sig.get(a), "sticker": (st.get("fav") or {}).get(a),
            "stickers": stick, "laugh_pct": laugh.get(a, {}).get("pct"),
            "reply_min": speed.get(a, {}).get("median_min"),
            "ignored_pct": ign.get(a, {}).get("pct"), "questions": ign.get(a, {}).get("questions"),
            "rae_index": wr.get(a, {}).get("index"), "rae_rank": wr_rank.get(a), "rae_of": len(wr_rank),
            "rae_worst": wr.get(a, {}).get("worst"), "fav_abbr": wr.get(a, {}).get("fav_abbr"),
            "buddy": buddy and {"name": [x for x in buddy[0] if x != a][0], "n": buddy[1]},
            "max_run": max(my_runs) if my_runs else 1,
            "angry_index": angry.get(a, {}).get("index"), "angry_rank": angry_rank.get(a), "angry_of": len(angry_rank),
            "first": {"date": fdate(mine[0]["dt"]), "text": (mine[0].get("text") or "[" + mine[0]["type"] + "]")[:120]},
        }
    eligible = [a for a in names if out[a]["n"] >= MIN_MSGS]
    chosen = assign_personas(all_traits, eligible)
    for a in names:
        key = chosen.get(a, "ghost")
        out[a]["persona"] = {"key": key, "label": PERSONAS[key][0], "line": PERSONAS[key][1]}
    return {"people": out, "order": names}


LEXICON_BLOCKS = {"writing", "swears", "angry"}     # dependen del léxico ES/CA
SPICY_BLOCKS = {"writing", "swears", "angry"}       # fuera en tono suave


def safe(name, fn, *args):
    try:
        return fn(*args)
    except Exception as e:                           # un bloque roto no tumba el Wrapped
        print(f"aviso: bloque '{name}' omitido ({type(e).__name__}: {e})", file=sys.stderr)
        return None


def build(msgs, stickers, tone="picante", lexicon=True):
    global MIN_MSGS
    n_people = len(people(msgs)) or 1
    MIN_MSGS = max(5, min(40, len(msgs) // (n_people * 6)))
    skip = (SPICY_BLOCKS if tone == "suave" else set()) | (set() if lexicon else LEXICON_BLOCKS)
    blocks = [("totals", block_totals, (msgs, stickers)), ("monthly", block_monthly, (msgs,)),
              ("busiest", block_busiest, (msgs,)), ("heatmap", block_heatmap, (msgs,)),
              ("ranking", block_ranking, (msgs,)), ("ignored", block_ignored, (msgs,)),
              ("writing", block_writing, (msgs,)), ("speed", block_speed, (msgs,)),
              ("revive", block_revive, (msgs,)), ("machinegun", block_machinegun, (msgs,)),
              ("length", block_length, (msgs,)), ("laughs", block_laughs, (msgs,)),
              ("emojis", block_emojis, (msgs,)), ("stickers", block_stickers, (msgs, stickers)),
              ("audios", block_audios, (msgs,)), ("swears", block_swears, (msgs,)),
              ("plans", block_plans, (msgs,)), ("duo", block_duo, (msgs,)),
              ("suspects", block_suspects, (msgs,)), ("angry", block_angry, (msgs,)),
              ("awards", block_awards, (msgs,))]
    ins = {}
    for name, fn, args in blocks:
        ins[name] = None if name in skip else safe(name, fn, *args)
    ins["you"] = safe("you", block_you, msgs, ins)
    ins["hidden"] = sorted(k for k, v in ins.items() if v is None)
    return ins


def default_year(all_msgs):
    """El año del último mensaje; si el chat acaba en la primera quincena de enero y el año anterior
    tiene chicha, el anterior (es cuando se suele pedir el Wrapped del año que acaba de terminar)."""
    last = all_msgs[-1]["dt"]
    prev = sum(1 for m in all_msgs if m["dt"].year == last.year - 1)
    return last.year - 1 if last.month == 1 and last.day <= 15 and prev >= 30 else last.year


def make(chat, year=None, tone="picante", lexicon=None):
    """chat: dict de parse.parse() o ruta a chat.json. Devuelve el dict de insights."""
    meta = chat.get("meta", {}) if isinstance(chat, dict) else json.loads(Path(chat).read_text()).get("meta", {})
    all_msgs, stickers, bots = load(chat)
    if not all_msgs:
        raise SystemExit("El chat no tiene mensajes de personas.")
    year = year or default_year(all_msgs)
    msgs = [m for m in all_msgs if m["dt"].year == year]
    if len(msgs) < 30:
        raise SystemExit(f"En {year} solo hay {len(msgs)} mensajes: demasiado poco para un Wrapped. "
                         f"Años en el chat: {dict(Counter(m['dt'].year for m in all_msgs))}")
    if lexicon is None:
        share = (meta.get("lang") or {}).get("share", {})
        lexicon = (share.get("es", 1) + share.get("ca", 0)) >= 0.5
    ins = build(msgs, stickers, tone, lexicon)
    ins["year"] = year
    ins["group"] = meta.get("group")
    ins["tone"] = tone
    ins["history"] = safe("history", block_history, all_msgs, bots, year)
    return ins


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chat")
    ap.add_argument("out")
    ap.add_argument("--year", type=int)
    ap.add_argument("--tone", choices=["picante", "suave"], default="picante")
    args = ap.parse_args()
    ins = make(args.chat, args.year, args.tone)
    Path(args.out).write_text(json.dumps(ins, ensure_ascii=False, indent=1, default=str))
    t = ins["totals"]
    print(f"{t['messages']} mensajes · {t['people']} personas · {t['stickers']} stickers · {t['active_days']} días")


if __name__ == "__main__":
    main()
