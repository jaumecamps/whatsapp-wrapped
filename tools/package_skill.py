#!/usr/bin/env python3
"""Empaqueta skills/whatsapp-wrapped en dist/whatsapp-wrapped.zip para subirlo a claude.ai
(Settings → Capabilities → Skills). Excluye cachés y cualquier cosa que no sea código o docs."""

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "whatsapp-wrapped"
ALLOWED = {".md", ".py", ".html", ".css", ".js"}


def main():
    out = ROOT / "dist" / "whatsapp-wrapped.zip"
    out.parent.mkdir(exist_ok=True)
    files = sorted(p for p in SKILL.rglob("*") if p.is_file() and p.suffix in ALLOWED and "__pycache__" not in p.parts)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, Path("whatsapp-wrapped") / p.relative_to(SKILL))
    print(f"{out} · {len(files)} ficheros · {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
