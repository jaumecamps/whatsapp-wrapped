# WhatsApp Wrapped

Pásale a Claude el export de un grupo de WhatsApp y te devuelve un "Wrapped" del año al estilo Spotify. Es un HTML interactivo que se abre en el móvil, con:

- cifras del año, mes a mes, el día más caótico y el silencio más largo;
- el ranking de quién habla más y la persona más ignorada (pregunta y nadie contesta);
- quién peor escribe, quién se pica más y quién tiene la boca más sucia;
- velocidad de respuesta, rachas, risas, emojis, stickers, encuestas y premios;
- un Wrapped para cada persona, con su personalidad en el grupo.

Funciona como plugin de Claude Code y como skill de claude.ai o de la app de escritorio.

## Instalación

**Claude Code** (terminal o la pestaña Code de la app de escritorio):

```
/plugin install whatsapp-wrapped --marketplace jaumecamps/whatsapp-wrapped
```

En versiones antiguas de Claude Code se instala en dos pasos:

```
/plugin marketplace add jaumecamps/whatsapp-wrapped
/plugin install whatsapp-wrapped@whatsapp-wrapped
```

**claude.ai o el chat de la app de escritorio:**

1. Descarga `whatsapp-wrapped.zip` de la [última release](https://github.com/jaumecamps/whatsapp-wrapped/releases/latest).
2. Ve a *Settings → Capabilities*, activa la ejecución de código y, en *Skills*, sube el zip.

## Uso

1. Exporta el chat en WhatsApp.
   - **iPhone:** abre el grupo, toca el nombre y elige *Exportar chat* → *Sin archivos*. Si eliges *Adjuntar archivos*, salen los stickers con imagen, pero el zip pesa más.
   - **Android:** abre el grupo y ve a *⋮ → Más → Exportar chat*.
2. Pásaselo a Claude: *"hazme el wrapped de este grupo"*.
3. Claude te enseña una ficha del chat y te pregunta tres cosas: el año, cómo se llama la gente que sale como número y el tono. El tono picante saca todas las pantallas; el suave quita tacos, enfados y ortografía.
4. Te entrega el HTML. Mándalo al grupo como documento.

## Privacidad

- **Claude no lee el chat.** El análisis lo hacen los scripts de Python (`skills/whatsapp-wrapped/scripts/`), y la skill le prohíbe a Claude abrir el `.txt` y citar mensajes en la conversación.
- **Antes de guardar nada**, los teléfonos, emails y enlaces se sustituyen por `[teléfono]`, `[email]` y `[enlace]`, y los contactos sin nombre pasan a "Contacto …NN".
- **Dónde se procesa el chat:**
  - En Claude Code, todo se queda en tu ordenador.
  - En claude.ai, el export se sube a tu sesión de Claude, con las condiciones de tu cuenta.
- **El HTML lleva mensajes reales del grupo** (la pregunta más ignorada, el mensaje más largo…). Compártelo solo dentro del grupo.

## Formatos soportados

- Exports de iPhone y de Android.
- Castellano, catalán e inglés.
- Fechas día/mes y mes/día, con 24 h o AM/PM.
- Como entrada valen el `.zip`, la carpeta descomprimida o el `_chat.txt` suelto.

Las pantallas de ortografía, tacos y enfados usan un léxico de castellano y catalán: en grupos que escriben en otro idioma se ocultan solas. Los textos del HTML están en castellano.

## Sin Claude

```bash
python3 -I skills/whatsapp-wrapped/scripts/run.py export.zip --inspect   # ficha del chat
python3 -I skills/whatsapp-wrapped/scripts/run.py export.zip --out wrapped-out \
  --year 2026 --tone picante --alias "Nombre en el chat=Nombre visible"
```

Solo usa la librería estándar de Python (3.9 o posterior).

## Desarrollo

```bash
uvx pytest -q tests                  # tests con chats inventados
python3 -I tools/package_skill.py    # genera dist/whatsapp-wrapped.zip para claude.ai
claude plugin validate .
```

Los tests solo usan chats inventados. No subas nunca un export real: `.gitignore` excluye `data/`, los zips, `_chat.txt` y los HTML generados.

## Licencia

MIT
