# Cómo se calcula cada pantalla

Todo sale de `scripts/insights.py`. Solo cuentan los mensajes del año elegido; los de sistema y los bots (Meta AI) quedan fuera.

Los rankings de tasas solo incluyen a quien tiene un mínimo de mensajes. Es 40 en chats grandes y baja proporcionalmente en los pequeños, nunca por debajo de 5.

## Cifras y tiempo

| Pantalla | Cálculo |
|---|---|
| Cifras del año | Recuento por tipo. Las palabras solo se cuentan en mensajes de texto. |
| Mes a mes | Mensajes por mes. "El apagón" es el mes más flojo, sin contar el primero ni el último. |
| El día más caótico | El día con más mensajes. |
| El silencio más largo | El mayor hueco entre dos mensajes seguidos. |
| Cuándo habla el grupo | Mapa de calor por día y hora. "Horario laboral" es de lunes a viernes, de 9 a 18. "Madrugada" es de 0 a 6. |

## Quién habla y cómo

| Pantalla | Cálculo |
|---|---|
| Ranking de bocazas | Mensajes por persona. |
| La persona más ignorada | Una pregunta es un mensaje con "?" o que empieza por qué, quién, cuándo, alguien, etc. Queda ignorada si nadie más escribe nada en los 60 minutos siguientes. El ranking va por el % de preguntas ignoradas. |
| Velocidad de respuesta | Mediana de minutos entre el mensaje de otra persona y el tuyo. Solo cuentan los huecos de menos de 12 h. |
| Resucitadores y asesinos | Resucitar es escribir tras más de 8 h de silencio. Matar es dejar el último mensaje antes de más de 6 h de silencio. |
| La ametralladora | La racha más larga de mensajes seguidos de una persona, con menos de 10 minutos entre ellos. |
| Novelistas y telegrafistas | El mensaje más largo y la media de palabras por mensaje. |
| Dúo dinámico | La pareja que más veces se contesta en menos de 10 minutos. |
| Sospechosos | Mensajes eliminados (×3), fotos de "ver una vez" (×2) y mensajes editados (×1). |

## Estilo

| Pantalla | Cálculo |
|---|---|
| Jajómetro | % de mensajes con jaja, jeje, xd, lol, 😂, 🤣 o 💀. |
| Emojis | El top del grupo. El emoji firma de cada persona es el que más usa en proporción a lo que lo usa el resto. |
| Sticker del año | El más enviado, agrupando los stickers idénticos por su hash. Las imágenes solo salen si el export incluye archivos. |
| Planes | Mensajes con quedamos, plan, cena, finde, etc., y encuestas. |

## Pantallas picantes

Se ocultan en tono suave y en chats que no están en castellano o catalán.

| Pantalla | Cálculo |
|---|---|
| Premio RAE a la contra | Faltas cada 100 palabras: abreviaturas (q, xq, tb…), tildes que faltan en palabras que siempre la llevan, letras estiradas ("siiii") y faltas clásicas ("aver", "hechar"). No penaliza las formas correctas en catalán ni las risas. |
| Boca sucia | Tacos cada 100 mensajes, con una lista cerrada en castellano y catalán. Nunca se citan. |
| Mecha corta | Puntos de enfado cada 100 mensajes. Suman expresiones ("cállate", "de qué vas", "estoy harto"), emojis de enfado, "Vale." con punto, suspiros ("uf", "pff") y mayúsculas que no son risa. Solo se cita un mensaje que no lleve tacos. |

## Personalidad

Cada persona recibe el rasgo en el que más destaca respecto al resto del grupo (z-score). No se repite rasgo entre personas. Quien escribe muy poco es "Fantasma".
