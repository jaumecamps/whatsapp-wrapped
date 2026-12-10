#!/usr/bin/env python3
"""Export de WhatsApp → chat.json normalizado.

Acepta el export de iPhone y de Android, en castellano, catalán o inglés, con
fecha día/mes o mes/día y hora de 24 h o AM/PM. La entrada puede ser el .zip,
la carpeta descomprimida o el .txt suelto (sin multimedia).

Privacidad: los autores que son un número de teléfono pasan a "Contacto …NN", y
los teléfonos, emails y enlaces dentro de los mensajes se sustituyen por
[teléfono], [email] y [enlace] antes de guardar nada.

Uso directo (normalmente lo llama run.py):
    python3 -I parse.py <export.zip|carpeta|_chat.txt> --out <dir>
"""

import argparse
import hashlib
import json
import re
import shutil
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

# ─── formatos de línea ────────────────────────────────────────────────────
_TIME = r"(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\s?([ap])\.?\s?m\.?)?"
IOS = re.compile(r"^\[(\d{1,2})[/.](\d{1,2})[/.](\d{2,4}),? " + _TIME + r"\] (.*)$", re.I)
ANDROID = re.compile(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{2,4}),? " + _TIME + r" [-–] (.*)$", re.I)
AUTHOR = re.compile(r"^([^:\n]{1,80}?): ?(.*)$", re.S)

# ─── contenido ────────────────────────────────────────────────────────────
ATTACH_IOS = re.compile(r"<(?:adjunto|adjunt|attached): ([^>]+)>")
ATTACH_ANDROID = re.compile(r"^(\S[^\n]*?\.\w{2,5}) \((?:archivo adjunto|fitxer adjunt|arxiu adjunt|file attached)\)\s*",
                            re.I)
OMITTED = re.compile(r"^(.*?)\s*\b(sticker|imagen|image|audio|video|vídeo|gif|documento|document|adhesiu|imatge|àudio|"
                     r"nota de vídeo|video note|tarjeta de contacto|contact card) +(?:omitid[oa]|omès|omesa|omitted)$",
                     re.I | re.S)
OMITTED_ANDROID = re.compile(r"^<(?:Multimedia omitido|Media omitted|Multimèdia omès|Archivo omitido|"
                             r"File omitted)>$", re.I)
EDITED = re.compile(r"\s*<(?:Se editó este mensaje\.?|Aquest missatge s'ha editat\.?|This message was edited\.?|"
                    r"Editaste este mensaje\.?|Has editat aquest missatge\.?)>", re.I)
DELETED = {"se eliminó este mensaje", "eliminaste este mensaje", "aquest missatge s'ha suprimit",
           "has suprimit aquest missatge", "s'ha suprimit aquest missatge", "this message was deleted",
           "you deleted this message", "este mensaje fue eliminado"}
POLL_START = ("ENCUESTA:", "ENQUESTA:", "POLL:")
POLL_OPTION = re.compile(r"^(?:OPCIÓN|OPCIÓ|OPTION): (.*?)(?: \((\d+) (?:votos?|vots?|votes?)\))?$", re.I)
CALL = re.compile(r"^(Videollamada|Llamada|Videotrucada|Trucada|Missed voice call|Missed video call|"
                  r"Missed group (?:voice|video) call)( de voz| de veu| de vídeo)?( perdud?a)?", re.I)
VIEWONCE = re.compile(r"^(Recibiste un mensaje de visualización única|You received a view once message|"
                      r"Has rebut un missatge de visualització única)", re.I)
ENCRYPTED = re.compile(r"(cifrados de extremo a extremo|xifrats d'extrem a extrem|end-to-end encrypted)", re.I)
SYSTEM = re.compile(r"(añadió a|te añadió|cambió la descripción|cambió el asunto|cambió el nombre|cambió la foto|"
                    r"cambió el ícono|eliminó a|salió del grupo|se unió|creó el grupo|cambió la configuración|"
                    r"fijó un mensaje|cambió su número|código de seguridad|"
                    r"ha afegit|t'ha afegit|ha canviat|ha creat el grup|ha sortit|ha eliminat|ha fixat|"
                    r"s'ha unit|codi de seguretat|"
                    r"\badded\b|\bremoved\b|\bleft\b|joined using|created group|changed the subject|"
                    r"changed this group|changed the group|pinned a message|security code|changed their phone)",
                    re.I)

KIND_IOS = {"STICKER": "sticker", "PHOTO": "photo", "AUDIO": "audio", "VIDEO": "video", "GIF": "video",
            "DOCUMENT": "doc"}
KIND_ANDROID = {"STK": "sticker", "IMG": "photo", "PTT": "audio", "AUD": "audio", "VID": "video", "DOC": "doc"}
KIND_EXT = {"webp": "sticker", "jpg": "photo", "jpeg": "photo", "png": "photo", "heic": "photo", "opus": "audio",
            "m4a": "audio", "mp3": "audio", "mp4": "video", "mov": "video", "gif": "video", "vcf": "contact"}
OMITTED_KIND = {"sticker": "sticker", "adhesiu": "sticker", "imagen": "photo", "image": "photo", "imatge": "photo",
                "audio": "audio", "àudio": "audio", "video": "video", "vídeo": "video", "gif": "video",
                "nota de vídeo": "video", "video note": "video", "documento": "doc", "document": "doc",
                "tarjeta de contacto": "contact", "contact card": "contact"}

# ─── privacidad ───────────────────────────────────────────────────────────
PHONE = re.compile(r"(?<![\w+])\+?\d(?:[\s.\-]?\d){8,14}(?!\w)")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
PHONE_AUTHOR = re.compile(r"^\+?[\d\s\-().]{7,}$")

# ─── idioma ───────────────────────────────────────────────────────────────
LANG_WORDS = {
    "es": set("que de el la y pero porque para con una esto vale hoy mañana también está pues tengo vamos "
              "nada eso muy bueno donde cuando hay".split()),
    "ca": set("i amb però perquè doncs avui demà també això molt aquí som fem anem tinc gaire res on quan "
              "hi ha jo nosaltres".split()),
    "en": set("the and you is are what this that with for have tomorrow today just don't can't i'm it's "
              "was were will would".split()),
}


def clean(s: str) -> str:
    for code in (0x200E, 0x200F, 0x2068, 0x2069, 0xFEFF):
        s = s.replace(chr(code), "")
    return s.replace(chr(0x202F), " ").replace(chr(0xA0), " ")


def scrub(text: str) -> str:
    """Quita enlaces, emails y teléfonos de un texto."""
    if not text:
        return text
    text = URL.sub("[enlace]", text)
    text = EMAIL.sub("[email]", text)
    return PHONE.sub("[teléfono]", text)


def mask_author(name: str) -> str:
    if PHONE_AUTHOR.match(name):
        digits = re.sub(r"\D", "", name)
        return f"Contacto …{digits[-2:]}"
    return name


def opus_seconds(path: Path):
    """Duración de un .opus: granule position de la última página Ogg / 48 kHz."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    i = data.rfind(b"OggS")
    if i < 0 or i + 14 > len(data):
        return None
    granule = int.from_bytes(data[i + 6:i + 14], "little")
    return round(granule / 48000, 1) if granule else None


# ─── entrada ──────────────────────────────────────────────────────────────

MAX_MEMBER = 60 * 1024 * 1024


def open_export(src: Path, work: Path):
    """Devuelve (texto del chat, carpeta con los adjuntos o None)."""
    src = Path(src).expanduser()
    if src.is_file() and src.suffix.lower() == ".zip":
        media = work / "media"
        media.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                name = Path(info.filename).name          # sin rutas: nada sale de media/
                if info.is_dir() or not name or name.startswith(".") or info.file_size > MAX_MEMBER:
                    continue
                with z.open(info) as fsrc, open(media / name, "wb") as fdst:
                    shutil.copyfileobj(fsrc, fdst)
        return read_chat_txt(media), media
    if src.is_dir():
        return read_chat_txt(src), src
    if src.is_file():
        return src.read_text(encoding="utf-8", errors="replace"), None
    raise SystemExit(f"No encuentro el export: {src}")


def read_chat_txt(folder: Path) -> str:
    cands = [folder / "_chat.txt"] if (folder / "_chat.txt").exists() else sorted(
        folder.glob("*.txt"), key=lambda p: p.stat().st_size, reverse=True)
    if not cands:
        raise SystemExit(f"No hay ningún .txt de chat en {folder}")
    return cands[0].read_text(encoding="utf-8", errors="replace")


# ─── troceo en mensajes ───────────────────────────────────────────────────

def split_messages(text: str) -> tuple:
    """Devuelve (mensajes con fecha cruda, formato, orden de fecha)."""
    lines = [clean(l) for l in text.splitlines()]
    ios = sum(1 for l in lines[:400] if IOS.match(l))
    android = sum(1 for l in lines[:400] if ANDROID.match(l))
    fmt, rx = ("ios", IOS) if ios >= android else ("android", ANDROID)
    raw = []
    for line in lines:
        m = rx.match(line)
        if m:
            raw.append({"g": m.groups(), "body": m.group(8)})
        elif raw:
            raw[-1]["body"] += "\n" + line
    a_max = max((int(r["g"][0]) for r in raw), default=0)
    b_max = max((int(r["g"][1]) for r in raw), default=0)
    order = "mdy" if a_max <= 12 < b_max else "dmy"
    msgs = []
    for r in raw:
        a, b, y, h, mi, s, ampm, _ = r["g"]
        d, mo = (int(b), int(a)) if order == "mdy" else (int(a), int(b))
        y = int(y) + (2000 if len(y) == 2 else 0)
        h = int(h)
        if ampm:
            if ampm.lower() == "p" and h < 12:
                h += 12
            elif ampm.lower() == "a" and h == 12:
                h = 0
        try:
            ts = datetime(y, mo, d, h, int(mi), int(s or 0))
        except ValueError:
            continue
        am = AUTHOR.match(r["body"])
        if am and not (fmt == "android" and SYSTEM.search(am.group(1))):
            author, body = am.group(1).strip(), am.group(2)
        else:
            author, body = None, r["body"]            # línea de sistema de Android, sin autor
        msgs.append({"ts": ts.isoformat(), "author": author, "body": body})
    return msgs, fmt, order


# ─── clasificación ────────────────────────────────────────────────────────

def kind_of(fname: str) -> str:
    up = fname.upper()
    for k, v in KIND_IOS.items():
        if f"-{k}-" in up:
            return v
    for k, v in KIND_ANDROID.items():
        if up.startswith(k + "-"):
            return v
    return KIND_EXT.get(fname.rsplit(".", 1)[-1].lower(), "doc")


def classify(msg: dict, media: Path, stickers: dict, sticker_dir: Path, group: str) -> dict:
    body = msg["body"]
    out = {"ts": msg["ts"], "author": msg["author"] or "", "type": "text", "text": body.strip(), "edited": False}
    if msg["author"] is None or msg["author"] == group:
        out["type"] = "system"
        return out
    if EDITED.search(body):
        out["edited"] = True
        out["text"] = EDITED.sub("", body).strip()
    text = out["text"]

    a = ATTACH_IOS.search(text) or ATTACH_ANDROID.match(text)
    if a:
        fname = a.group(1).strip()
        kind = kind_of(fname)
        out["type"] = kind
        out["text"] = (ATTACH_IOS.sub("", text) if a.re is ATTACH_IOS else text[a.end():]).strip()
        path = media / Path(fname).name if media else None
        if kind == "sticker" and path and path.exists():
            h = hashlib.sha1(path.read_bytes()).hexdigest()[:12]
            if h not in stickers:
                stickers[h] = {"id": h, "bytes": path.stat().st_size}
                shutil.copyfile(path, sticker_dir / f"{h}.webp")
            out["sticker_id"] = h
        if kind == "audio" and path and path.exists() and path.suffix.lower() == ".opus":
            out["seconds"] = opus_seconds(path)
        return out

    o = OMITTED.match(text)
    if o:
        out["type"] = "omitted"
        out["media"] = OMITTED_KIND[o.group(2).lower()]
        out["text"] = o.group(1).strip()          # pie de foto, si lo hay
        return out
    if OMITTED_ANDROID.match(text):
        out["type"] = "omitted"
        out["media"] = "other"
        out["text"] = ""
        return out

    if text.upper().startswith(POLL_START):
        lines = [l.strip() for l in text.split("\n")]
        out["type"] = "poll"
        out["question"] = lines[1] if len(lines) > 1 else ""
        out["options"] = []
        for l in lines[2:]:
            mo = POLL_OPTION.match(l)
            if mo:
                out["options"].append({"text": mo.group(1), "votes": int(mo.group(2) or 0)})
        out["text"] = out["question"]
        return out

    if text.lower().rstrip(". ") in DELETED:
        out["type"], out["text"] = "deleted", ""
        return out
    if VIEWONCE.match(text):
        out["type"], out["text"] = "viewonce", ""
        return out
    if CALL.match(text) and len(text) < 80:
        out["type"] = "call"
        return out
    if ENCRYPTED.search(text) or (SYSTEM.search(text) and len(text) < 200 and text.startswith(msg["author"])):
        out["type"] = "system"
    return out


def detect_group(msgs: list) -> str:
    """En iPhone, el aviso de cifrado lo firma el propio grupo."""
    for m in msgs[:50]:
        if m["author"] and ENCRYPTED.search(m["body"]):
            return m["author"]
    for m in msgs[:50]:
        mm = re.search(r'(?:creó el grupo|ha creat el grup|created group) [“"«](.+?)[”"»]', m["body"])
        if mm:
            return mm.group(1)
    return ""


def guess_lang(msgs: list) -> dict:
    c = Counter()
    for m in msgs:
        if m["type"] != "text":
            continue
        for w in re.findall(r"[a-zà-ÿ']+", m["text"].lower()):
            for lang, words in LANG_WORDS.items():
                if w in words:
                    c[lang] += 1
    tot = sum(c.values()) or 1
    share = {k: round(c[k] / tot, 2) for k in LANG_WORDS}
    main = max(share, key=share.get) if c else "es"
    return {"main": main, "share": share}


def parse(src: Path, out_dir: Path, aliases: dict = None, group: str = "", viewonce_from: Path = None) -> dict:
    """Lee el export, clasifica los mensajes y aplica alias y enmascarado. No escribe el texto del chat a disco."""
    aliases = aliases or {}
    out_dir.mkdir(parents=True, exist_ok=True)
    sticker_dir = out_dir / "stickers"
    sticker_dir.mkdir(exist_ok=True)
    text, media = open_export(Path(src), out_dir / ".work")
    raw, fmt, order = split_messages(text)
    if not raw:
        raise SystemExit("No he reconocido ningún mensaje. ¿Es un export de WhatsApp (Exportar chat)?")
    group = group or detect_group(raw)
    stickers = {}
    msgs = [classify(m, media, stickers, sticker_dir, group) for m in raw]

    if viewonce_from:                       # el export de escritorio sí marca los "ver una vez"
        other, _, _ = split_messages(Path(viewonce_from).read_text(encoding="utf-8"))
        marks = {(m["ts"], m["author"]) for m in other if VIEWONCE.match(m["body"].strip())}
        for m in msgs:
            if (m["ts"], m["author"]) in marks:
                m["type"], m["text"] = "viewonce", ""

    originals = sorted({m["author"] for m in msgs if m["author"]}, key=len, reverse=True)
    rename = {}
    for a in originals:
        masked = mask_author(a)
        rename[a] = aliases.get(a) or aliases.get(masked) or masked
    for m in msgs:
        m["mentions"] = [rename[a] for a in originals if m["text"] and f"@{a}" in m["text"]]
        if m["author"]:
            m["author"] = rename.get(m["author"], m["author"])
        for k in ("text", "question"):
            if m.get(k):
                for a in originals:                     # @+34 6.. → @Contacto …NN
                    if a != rename[a] and f"@{a}" in m[k]:
                        m[k] = m[k].replace(f"@{a}", f"@{rename[a]}")
                m[k] = scrub(m[k])
        for o in m.get("options", []):
            o["text"] = scrub(o["text"])

    people = Counter(m["author"] for m in msgs if m["type"] != "system")
    meta = {"format": fmt, "date_order": order, "group": group or None, "lang": guess_lang(msgs),
            "has_media": media is not None and bool(stickers or any(m.get("seconds") for m in msgs)),
            "phone_authors": sorted({rename[a] for a in originals if PHONE_AUTHOR.match(a) and rename[a].startswith("Contacto")}),
            "people": dict(people.most_common())}
    if media is not None and media.is_relative_to(out_dir):
        shutil.rmtree(media.parent, ignore_errors=True)   # .work/ con el zip descomprimido
    return {"messages": msgs, "stickers": stickers, "meta": meta}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--out", default="wrapped-out")
    args = ap.parse_args()
    out = Path(args.out)
    data = parse(Path(args.src), out)
    (out / "chat.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(json.dumps(data["meta"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
