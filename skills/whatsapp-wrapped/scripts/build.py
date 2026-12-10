#!/usr/bin/env python3
"""Ensambla el HTML autocontenido: plantilla + CSS + JS + insights + stickers usados (base64).

Uso directo (normalmente lo llama run.py):
    python3 -I build.py <insights.json> <carpeta de stickers> <salida.html>
"""

import base64
import json
import re
import sys
import unicodedata
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def used_stickers(ins):
    st = ins.get("stickers") or {}
    ids = {s["id"] for s in st.get("top", [])} | {v["id"] for v in (st.get("fav") or {}).values()}
    for p in ((ins.get("you") or {}).get("people") or {}).values():
        if p.get("sticker"):
            ids.add(p["sticker"]["id"])
    return ids


def slug(text):
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40] or "grupo"


def build(ins, sticker_dir, out_html):
    stickers = {}
    for sid in used_stickers(ins):
        f = Path(sticker_dir) / f"{sid}.webp"
        if f.exists():
            stickers[sid] = base64.b64encode(f.read_bytes()).decode()
    tpl = (ASSETS / "template.html").read_text()
    blob = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"), default=str).replace("</", "<\\/")
    title = f"{ins.get('group') or 'WhatsApp'} · Wrapped {ins.get('year', '')}".strip()
    html = (tpl.replace("/*TITLE*/", title.replace("<", "").replace("&", "y"))
               .replace("/*CSS*/", (ASSETS / "wrapped.css").read_text())
               .replace("/*JS*/", (ASSETS / "wrapped.js").read_text())
               .replace("/*DATA*/", blob(ins))
               .replace("/*STICKERS*/", blob(stickers)))
    Path(out_html).write_text(html)
    return {"path": str(out_html), "kb": len(html.encode()) // 1024, "stickers": len(stickers)}


if __name__ == "__main__":
    ins = json.loads(Path(sys.argv[1]).read_text())
    print(build(ins, sys.argv[2], sys.argv[3]))
