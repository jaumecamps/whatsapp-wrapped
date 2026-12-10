#!/usr/bin/env python3
"""WhatsApp Wrapped: export del chat → HTML interactivo del año.

Dos modos:

  Ficha (no genera nada, solo describe el chat para decidir año y nombres):
    python3 -I run.py <export> --inspect

  Wrapped:
    python3 -I run.py <export> --out <carpeta> [--year 2026] [--tone picante|suave]
                      [--alias "Nombre en el chat=Nombre visible"]... [--group "Nombre del grupo"]
                      [--viewonce-from <_chat.txt del export de escritorio>]

<export> es el .zip de "Exportar chat", la carpeta descomprimida o el _chat.txt.
Imprime un JSON con la ruta del HTML y los titulares del año.
"""

import argparse
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # con -I, la carpeta del script no está en el path
import build as B      # noqa: E402
import insights as I   # noqa: E402
import parse as P      # noqa: E402


def ficha(chat):
    msgs = [m for m in chat["messages"] if m["type"] != "system"]
    years = Counter(m["ts"][:4] for m in msgs)
    meta = chat["meta"]
    return {
        "formato": meta["format"], "orden_fecha": meta["date_order"], "grupo": meta["group"],
        "idioma": meta["lang"], "con_multimedia": meta["has_media"],
        "desde": msgs[0]["ts"][:10] if msgs else None, "hasta": msgs[-1]["ts"][:10] if msgs else None,
        "mensajes_por_año": dict(sorted(years.items())),
        "año_por_defecto": I.default_year(I.load(chat)[0]) if msgs else None,
        "personas": meta["people"], "contactos_sin_nombre": meta["phone_authors"],
        "bots": [a for a in meta["people"] if a in I.BOTS],
        "stickers_con_imagen": len(chat["stickers"]),
    }


def headlines(ins):
    """Cinco titulares para contar en la conversación (sin citar mensajes)."""
    out = []
    t, r = ins.get("totals") or {}, ins.get("ranking")
    if t:
        out.append(f"{t['messages']} mensajes de {t['people']} personas en {t['active_days']} días con actividad.")
    if r:
        out.append(f"Quien más habla: {r['rows'][0]['name']} ({r['rows'][0]['pct']}% del grupo).")
    if ins.get("ignored"):
        v = ins["ignored"]["victim"]
        out.append(f"La persona más ignorada: {v['name']} ({v['ignored']} de {v['questions']} preguntas sin respuesta).")
    if ins.get("busiest"):
        out.append(f"El día más caótico: {ins['busiest']['label']}, con {ins['busiest']['n']} mensajes.")
    if ins.get("angry"):
        out.append(f"Quien más se pica: {ins['angry']['top']['name']}.")
    elif ins.get("laughs"):
        out.append(f"Quien más se ríe: {ins['laughs']['top']['name']}.")
    return out[:5]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export")
    ap.add_argument("--out", default="wrapped-out")
    ap.add_argument("--inspect", action="store_true")
    ap.add_argument("--year", type=int)
    ap.add_argument("--tone", choices=["picante", "suave"], default="picante")
    ap.add_argument("--alias", action="append", default=[], metavar="CHAT=VISIBLE")
    ap.add_argument("--group")
    ap.add_argument("--viewonce-from")
    args = ap.parse_args()

    aliases = dict(a.split("=", 1) for a in args.alias if "=" in a)
    out = Path(args.out).expanduser().resolve()
    chat = P.parse(Path(args.export), out, {k.strip(): v.strip() for k, v in aliases.items()},
                   args.group or "", args.viewonce_from)
    if args.inspect:
        print(json.dumps(ficha(chat), ensure_ascii=False, indent=1))
        shutil.rmtree(out / "stickers", ignore_errors=True)
        return
    ins = I.make(chat, args.year, args.tone)
    if args.group:
        ins["group"] = args.group
    name = f"wrapped-{B.slug(ins.get('group'))}-{ins['year']}.html"
    res = B.build(ins, out / "stickers", out / name)
    shutil.rmtree(out / "stickers", ignore_errors=True)
    print(json.dumps({"html": res["path"], "kb": res["kb"], "stickers_incrustados": res["stickers"],
                      "año": ins["year"], "tono": args.tone, "pantallas_ocultas": ins["hidden"],
                      "titulares": headlines(ins)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
