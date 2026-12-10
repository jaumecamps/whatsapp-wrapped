"""Tests del parser, las heurísticas y el flujo completo, sobre chats inventados y sin red."""

import json
import random
import subprocess
import sys
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "whatsapp-wrapped" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import insights as I  # noqa: E402
import parse as P  # noqa: E402


def write_chat(tmp_path, text, name="_chat.txt"):
    folder = tmp_path / "export"
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")
    return folder


def parse_text(tmp_path, text, aliases=None, name="_chat.txt"):
    return P.parse(write_chat(tmp_path, text, name), tmp_path / "out", aliases or {})


# ─── parser ───────────────────────────────────────────────────────────────

IOS_ES = (
    "[6/2/26, 16:40:00] Pandilla: ‎Los mensajes y las llamadas están cifrados de extremo a extremo.\n"
    "[6/2/26, 16:41:04] Ana: ¿Quedamos esta semana?\n"
    "‎[6/2/26, 16:45:54] Bob: ‎sticker omitido\n"
    "[6/2/26, 16:46:00] Bob: que guapo imagen omitida\n"
    "[6/2/26, 16:47:00] Bob: linea uno\nlinea dos\n"
    "[6/2/26, 16:48:10] Ana: ‎ENCUESTA:\ncena\n‎OPCIÓN: sábado (3 votos)\n‎OPCIÓN: domingo (1 voto)\n"
    "[6/2/26, 16:49:00] Ana: ‎Se eliminó este mensaje.\n"
    "[6/2/26, 16:50:00] Ana: yo acabo 21:30 ‎<Se editó este mensaje.>\n"
    "[6/2/26, 16:51:00] Bob: @⁨Ana⁩ mira https://example.com/x?y=1\n"
    "[6/2/26, 16:52:00] +999 900 11 22 78: llamadme al 999001122 o a ana@example.com\n"
    "[6/2/26, 16:53:00] Ana: ‎Videollamada perdida\n"
)


def test_parse_ios_spanish(tmp_path):
    d = parse_text(tmp_path, IOS_ES, {"Bob": "Roberto"})
    m = d["messages"]
    assert [x["type"] for x in m] == ["system", "text", "omitted", "omitted", "text", "poll", "deleted", "text",
                                      "text", "text", "call"]
    assert d["meta"]["format"] == "ios" and d["meta"]["group"] == "Pandilla"
    assert m[2]["media"] == "sticker" and m[3]["text"] == "que guapo" and m[3]["media"] == "photo"
    assert m[4]["text"] == "linea uno\nlinea dos"
    assert m[5]["options"] == [{"text": "sábado", "votes": 3}, {"text": "domingo", "votes": 1}]
    assert m[7]["edited"] and m[7]["text"] == "yo acabo 21:30"
    assert m[8]["mentions"] == ["Ana"] and m[8]["author"] == "Roberto"


def test_privacy_masks_phones_links_and_emails(tmp_path):
    d = parse_text(tmp_path, IOS_ES)
    m = d["messages"]
    assert "example.com" not in m[8]["text"] and "[enlace]" in m[8]["text"]
    assert m[9]["author"] == "Contacto …78"
    assert "999001122" not in m[9]["text"] and "[teléfono]" in m[9]["text"] and "[email]" in m[9]["text"]
    assert d["meta"]["phone_authors"] == ["Contacto …78"]
    dump = json.dumps(d, ensure_ascii=False)
    assert "9990011" not in dump and "@example" not in dump


def test_alias_by_masked_contact(tmp_path):
    d = parse_text(tmp_path, IOS_ES, {"Contacto …78": "Carla"})
    assert d["messages"][9]["author"] == "Carla"


IOS_CA = (
    "[17/9/23 19:58:06] Colla: ‎Els missatges i les trucades estan xifrats d'extrem a extrem.\n"
    "[17/9/23 20:56:34] Ana: ‎adhesiu omès\n"
    "[17/9/23 23:53:51] Bob: ‎Imatge omesa\n"
    "[14/11/23 15:06:39] Ana: No puedo ‎<Aquest missatge s'ha editat>\n"
    "[15/11/23 10:00:00] Bob: Aquest missatge s'ha suprimit.\n"
    "[4/8/24 22:16:18] Ana: ‎ENQUESTA:\nplatja\n‎OPCIÓ: sí (3 vots)\n‎OPCIÓ: no (1 vot)\n"
)


def test_parse_ios_catalan(tmp_path):
    m = parse_text(tmp_path, IOS_CA)["messages"]
    assert [x["type"] for x in m] == ["system", "omitted", "omitted", "text", "deleted", "poll"]
    assert m[1]["media"] == "sticker" and m[2]["media"] == "photo"
    assert m[3]["edited"] and m[3]["text"] == "No puedo"
    assert m[5]["options"] == [{"text": "sí", "votes": 3}, {"text": "no", "votes": 1}]


ANDROID_ES = (
    "13/2/26, 9:05 - Los mensajes y las llamadas están cifrados de extremo a extremo. Nadie fuera de este chat puede leerlos.\n"
    "13/2/26, 9:06 - Ana creó el grupo \"Pandilla\"\n"
    "13/2/26, 9:07 - Ana: hola: qué tal\n"
    "13/2/26, 9:08 - Bob: <Multimedia omitido>\n"
    "13/2/26, 9:09 - Bob: STK-20260213-WA0001.webp (archivo adjunto)\n"
    "13/2/26, 9:10 - Ana: Se eliminó este mensaje\n"
    "13/2/26, 9:11 - Bob añadió a Carla\n"
)


def test_parse_android_spanish(tmp_path):
    d = parse_text(tmp_path, ANDROID_ES, name="Chat de WhatsApp con Pandilla.txt")
    m = d["messages"]
    assert d["meta"]["format"] == "android" and d["meta"]["group"] == "Pandilla"
    assert [x["type"] for x in m] == ["system", "system", "text", "omitted", "sticker", "deleted", "system"]
    assert m[2]["text"] == "hola: qué tal" and m[2]["author"] == "Ana"


ANDROID_EN_US = (
    "12/31/25, 11:58 PM - Ana: happy new year!!\n"
    "1/13/26, 2:05 PM - Bob: what time is it?\n"
    "1/13/26, 12:30 AM - Ana: <Media omitted>\n"
    "1/14/26, 9:00 AM - Bob: This message was deleted\n"
)


def test_parse_android_english_us_dates(tmp_path):
    d = parse_text(tmp_path, ANDROID_EN_US)
    m = d["messages"]
    assert d["meta"]["date_order"] == "mdy"
    assert m[0]["ts"] == "2025-12-31T23:58:00" and m[1]["ts"] == "2026-01-13T14:05:00"
    assert m[2]["ts"] == "2026-01-13T00:30:00"
    assert [x["type"] for x in m] == ["text", "text", "omitted", "deleted"]
    assert d["meta"]["lang"]["main"] == "en"


def test_zip_input_ignores_paths(tmp_path):
    z = tmp_path / "chat.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("_chat.txt", IOS_ES)
        f.writestr("../../evil.txt", "x")
    d = P.parse(z, tmp_path / "out", {})
    assert len(d["messages"]) == 11
    assert not (tmp_path / "evil.txt").exists() and not (tmp_path.parent / "evil.txt").exists()


# ─── heurísticas ──────────────────────────────────────────────────────────

def msg(author, minute, text, typ="text"):
    return {"author": author, "type": typ, "text": text, "dt": datetime(2026, 3, 1, 10, 0) + timedelta(minutes=minute)}


def test_ignored_question_window():
    msgs = [msg("A", 0, "¿Alguien se toma algo?"), msg("A", 5, "hola?"), msg("B", 120, "perdón"),
            msg("B", 200, "¿vamos?"), msg("A", 210, "sí")]
    status = [(q["m"]["text"], q["answered"]) for q in I.ignored_questions(msgs)]
    assert status == [("¿Alguien se toma algo?", False), ("hola?", False), ("¿vamos?", True)]


def test_writing_errors_ignore_catalan_and_laughs():
    assert I.writing_errors("No sabia d'aquesta foto")[0] == 0         # catalán correcto
    assert I.writing_errors("q pk tambien siiii jajajaja")[0] == 4     # q, pk, tambien, siiii


def test_runs_and_silence():
    msgs = [msg("A", 0, "1"), msg("A", 1, "2"), msg("A", 2, "3"), msg("B", 3, "x"), msg("B", 600, "revivo")]
    assert max(len(r) for r in I.runs(msgs)) == 3
    r = I.block_revive(msgs)
    assert r["reviver"]["name"] == "B" and r["silence"]["breaker"] == "B"


def test_anger_ignores_catalan_and_caps_laughs():
    assert I.anger_score("Jo ara passo a comprar") == 0
    assert I.anger_score("HSHSHSHSHAHAHA") == 0
    assert I.anger_score("PERO DE Q VAS") >= 3
    assert I.anger_score("Vale.") == 2


# ─── flujo completo ───────────────────────────────────────────────────────

LINES_ES = ["¿quedamos el sábado?", "vale", "jajajaja", "q pereza", "mañana no puedo", "¿alguien sabe algo?",
            "qué fuerte", "pues nada", "te lo juro", "cállate", "ok.", "me apunto", "¿a qué hora?", "😂😂",
            "LLEGO TARDE", "tambien voy", "uf", "cena en casa"]
LINES_EN = ["see you tomorrow", "what time?", "lol", "i can't today", "this is great", "ok", "are you coming?",
            "just arrived", "haha", "the train is late", "that was fun"]


def synth(people, lines, n, android=False, seed=1):
    rnd = random.Random(seed)
    t = datetime(2026, 1, 3, 10, 0)
    out = []
    for _ in range(n):
        t += timedelta(minutes=rnd.choice([1, 2, 3, 5, 20, 90, 600, 1500]))
        if t.year > 2026:
            break
        who, body = rnd.choice(people), rnd.choice(lines)
        if android:
            out.append(f"{t.month}/{t.day}/{t.year % 100}, {t.strftime('%I:%M %p').lstrip('0')} - {who}: {body}")
        else:
            out.append(f"[{t.day}/{t.month}/{t.year % 100}, {t:%H:%M:%S}] {who}: {body}")
    return "\n".join(out) + "\n"


def run(args):
    r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "run.py"), *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_end_to_end_spanish_group(tmp_path):
    folder = write_chat(tmp_path, "[1/1/26, 00:00:01] Los de siempre: ‎Los mensajes y las llamadas están cifrados "
                                  "de extremo a extremo.\n" + synth(["Ana", "Bob", "Carla", "Dani"], LINES_ES, 900))
    fi = run([str(folder), "--inspect", "--out", str(tmp_path / "o")])
    assert fi["grupo"] == "Los de siempre" and fi["año_por_defecto"] == 2026 and len(fi["personas"]) == 4
    res = run([str(folder), "--out", str(tmp_path / "o"), "--alias", "Dani=Daniela"])
    html = Path(res["html"]).read_text()
    assert res["html"].endswith("wrapped-los-de-siempre-2026.html")
    assert "Daniela" in html and "Los de siempre · Wrapped 2026" in html
    assert res["pantallas_ocultas"] == [] or set(res["pantallas_ocultas"]) <= {"stickers", "audios", "suspects", "history", "swears"}
    assert not (tmp_path / "o" / "stickers").exists() and not (tmp_path / "o" / ".work").exists()


def test_soft_tone_hides_spicy_screens(tmp_path):
    folder = write_chat(tmp_path, synth(["Ana", "Bob", "Carla"], LINES_ES, 600))
    res = run([str(folder), "--out", str(tmp_path / "o"), "--tone", "suave"])
    assert {"writing", "swears", "angry"} <= set(res["pantallas_ocultas"])


def test_english_group_hides_lexicon_screens(tmp_path):
    folder = write_chat(tmp_path, synth(["Amy", "Ben", "Cal"], LINES_EN, 500, android=True))
    res = run([str(folder), "--out", str(tmp_path / "o")])
    assert {"writing", "swears", "angry"} <= set(res["pantallas_ocultas"])
    assert Path(res["html"]).exists()


def test_tiny_two_person_chat_still_builds(tmp_path):
    folder = write_chat(tmp_path, synth(["Ana", "Bob"], LINES_ES, 60))
    res = run([str(folder), "--out", str(tmp_path / "o")])
    assert Path(res["html"]).exists()
