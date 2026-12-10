/* WhatsApp Wrapped — motor de pantallas y pantallas del grupo. */
(function () {
  "use strict";
  const D = JSON.parse(document.getElementById("data").textContent);

  // ── utilidades ────────────────────────────────────────────────────
  const nf = new Intl.NumberFormat("es-ES", { useGrouping: "always" });
  const fmt = (n) => (n == null ? "—" : nf.format(n));
  const compact = (n) => {
    if (n == null) return "—";
    if (n >= 1e6) return (n / 1e6).toFixed(n >= 1e7 ? 0 : 1).replace(".", ",") + " M";
    if (n >= 1e4) return Math.round(n / 1e3) + " k";
    return fmt(n);
  };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pct = (n) => (n == null ? "—" : String(n).replace(".", ",") + "%");
  const dateLong = (iso) => {
    if (!iso) return "—";
    const d = new Date(iso + "T12:00:00Z");
    return d.toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
  };
  const dateShort = (iso) => {
    if (!iso) return "—";
    const d = new Date(iso.slice(0, 10) + "T12:00:00Z");
    return d.toLocaleDateString("es-ES", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  };
  const hours = (h) => {
    if (h == null) return "—";
    if (h < 1) return Math.round(h * 60) + " min";
    if (h < 48) return String(Math.round(h * 10) / 10).replace(".", ",") + " h";
    return Math.round(h / 24) + " días";
  };
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const first = (name) => String(name || "").split(/\s+/)[0];
  const orbs = '<div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div>';
  const count = (n, cls = "") => `<span class="${cls}" data-count="${n}">0</span>`;

  function barChart(values, labels, opts = {}) {
    const W = 1000, H = opts.h || 300, pad = 34, max = Math.max(1, ...values);
    const bw = (W - pad) / values.length;
    const color = opts.color || "currentColor";
    const peak = values.indexOf(Math.max(...values));
    let s = `<svg viewBox="0 0 ${W} ${H + 40}" role="img" aria-label="${esc(opts.label || "")}">`;
    values.forEach((v, i) => {
      const bh = Math.max(v ? 4 : 0, (v / max) * (H - 30));
      const x = pad / 2 + i * bw + bw * 0.14, w = bw * 0.72, y = H - bh;
      const fill = i === peak ? (opts.peak || "#FF327A") : color;
      const op = i === peak ? 1 : 0.55;
      s += `<rect class="bar-anim" style="transition-delay:${0.05 * i}s" x="${x}" y="${y}" width="${w}" height="${bh}" rx="6" fill="${fill}" opacity="${op}"/>`;
      if (v && (opts.showAll || i === peak)) s += `<text x="${x + w / 2}" y="${y - 10}" text-anchor="middle" font-size="22" font-weight="800">${fmt(v)}${opts.suffix || ""}</text>`;
      if (labels && (values.length <= 14 || i % 2 === 0)) s += `<text x="${x + w / 2}" y="${H + 30}" text-anchor="middle" font-size="19" opacity=".75">${esc(labels[i])}</text>`;
    });
    return s + "</svg>";
  }

  function hbars(rows, opts = {}) {
    const max = Math.max(1, ...rows.map((r) => r.v));
    return rows.map((r) => `<div class="hbar"><span class="lab" title="${esc(r.label)}">${esc(r.label)}</span>
      <span class="track"><span class="fill" data-w="${(100 * r.v) / max}"></span></span>
      <span class="num">${opts.pct ? pct(r.v) : compact(r.v)}</span></div>`).join("");
  }

  function rank(rows, valFn, subFn, n = 8) {
    const k = Math.min(n, rows.length);
    return `<ol class="rank${k > 4 ? " cols" : ""}" style="--rows:${Math.ceil(k / 2)}">${rows.slice(0, n).map((r, i) => `<li class="rv d${Math.min(i + 1, 6)}"><span class="pos">${i + 1}</span>
      <span class="who">${esc(r.name)}${subFn ? `<small>${subFn(r)}</small>` : ""}</span><span class="val">${valFn(r)}</span></li>`).join("")}</ol>`;
  }

  // ── pantallas del grupo ───────────────────────────────────────────
  const T = D.totals || {};
  const Y = D.year || "";
  const GRP = D.group || "El grupo";
  const STK = JSON.parse(document.getElementById("stickers").textContent || "{}");
  const stk = (id, cls = "") => (id && STK[id] ? `<img class="sticker ${cls}" alt="sticker" src="data:image/webp;base64,${STK[id]}">` : "");
  const bubble = (text, who, ts, me) => `<div class="bubble${me ? " me" : ""}">${who ? `<b class="who">${esc(who)}</b>` : ""}${esc(text)}${ts ? `<span class="ts">${esc(ts)}</span>` : ""}</div>`;
  const num = (n) => String(n).replace(".", ",");
  const tiles = (rows, cols = "g3") => `<div class="grid ${cols}">${rows.filter(Boolean).map((t, i) => `<div class="tile rv d${Math.min(i + 2, 6)}"><div class="n">${t[0]}</div><div class="l">${t[1]}</div>${t[2] ? `<div class="s">${t[2]}</div>` : ""}</div>`).join("")}</div>`;
  const label = (x) => `<div class="l" style="margin:0 0 6px;text-transform:uppercase;letter-spacing:.08em;font-size:12px">${x}</div>`;

  function sIntro() {
    return { theme: "t-grad", html: `${orbs}<div class="inner">
      <div class="kicker rv">${esc(GRP)} · Wrapped ${Y}</div>
      <h1 class="rv d1">Lo que pasó<br>en el grupo,<br><span class="accent">sale aquí.</span></h1>
      <p class="lead rv d2">Del ${dateShort(T.start)} al ${dateShort(T.end)}: ${[`${fmt(T.messages)} mensajes`, T.stickers ? `${fmt(T.stickers)} stickers` : "", D.plans && D.plans.quedamos ? `${fmt(D.plans.quedamos)} veces alguien escribió "quedamos"` : ""].filter(Boolean).join(", ").replace(/, ([^,]*)$/, " y $1")}. Vamos a repasar quién es quién.</p>
      <p class="small rv d3" style="margin-top:28px">Toca la derecha para avanzar y la izquierda para volver. Si no te gusta lo que ves, la culpa es de los datos.</p></div>` };
  }

  function sTotals() {
    return { theme: "t-navy", html: `${orbs}<div class="inner">
      <div class="kicker rv">El año en cifras</div>
      <div class="mega rv d1">${count(T.messages)}</div>
      <h3 class="rv d1">mensajes en ${fmt(T.active_days)} días con actividad</h3>
      ${tiles([
        [count(T.words), "palabras", "una novela corta, pero peor escrita"],
        [count(T.stickers), "stickers", T.unique_stickers ? `${fmt(T.unique_stickers)} distintos con imagen` : ""],
        [count(T.photos + T.videos), "fotos y vídeos", ""],
        [count(T.polls), "encuestas", "porque decidir hablando no funciona"],
        [count(T.audios), "audios", T.audios < 50 ? "pocos, gracias a Dios" : "podcasters en potencia"],
        [num(T.per_day), "mensajes por día activo", "de media"],
      ])}</div>` };
  }

  function sMonthly() {
    const M = D.monthly;
    if (!M) return null;
    return { theme: "t-blue", html: `${orbs}<div class="inner">
      <div class="kicker rv">Mes a mes</div>
      <h2 class="rv d1">En <span class="accent">${esc(M.peak.name)}</span> no había quien os callara</h2>
      <p class="lead rv d2">${fmt(M.peak.n)} mensajes. Y en ${esc(M.low.name)}, ${fmt(M.low.n)}: el gran apagón.</p>
      <div class="chart rv d3">${barChart(M.months.map((m) => m.n), M.months.map((m) => m.label), { label: "Mensajes por mes", color: "#FFFFFF", peak: "#FFE14D", showAll: true })}</div></div>` };
  }

  function sSilence() {
    const R = D.revive;
    if (!R) return null;
    const S = R.silence;
    return { theme: "t-crimson", html: `${orbs}<div class="inner">
      <div class="kicker rv">El silencio más largo</div>
      <div class="mega rv d1">${Math.round(S.days)} días</div>
      <h3 class="rv d2">sin un solo mensaje, del ${esc(S.from)} al ${esc(S.to)}</h3>
      <div class="bubbles rv d3" style="margin-top:20px">
        ${bubble(S.last_text, S.last, S.from)}
        <div class="small" style="margin:6px 0 6px 6px">… ${Math.round(S.days)} días de nada …</div>
        ${bubble(S.breaker_text, S.breaker, S.to)}
      </div>
      ${S.last === S.breaker ? `<p class="lead rv d4">Sí: ${esc(first(S.last))} mató el grupo y ${esc(first(S.last))} lo resucitó. Hablando solo.</p>` : ""}</div>` };
  }

  function sBusiest() {
    const B = D.busiest;
    if (!B) return null;
    return { theme: "t-pink", html: `${orbs}<div class="inner">
      <div class="kicker rv">El día más caótico</div>
      <h2 class="rv d1">${esc(cap(B.label))}</h2>
      <div class="big rv d2" style="margin-top:12px">${count(B.n)} mensajes</div>
      <p class="lead rv d3">De ${B.from} a ${B.to}. Lo empezó ${esc(B.opener)} con un inocente "${esc(B.opener_text)}" y se lió.</p>
      <div class="chips rv d4">${B.who.map((w) => `<span class="chip">${esc(w.name)} · ${w.n}</span>`).join("")}</div></div>` };
  }

  function sHeat() {
    const H = D.heatmap;
    if (!H) return null;
    const max = Math.max(1, ...H.grid.flat());
    const days = ["L", "M", "X", "J", "V", "S", "D"];
    let cells = '<span></span>' + Array.from({ length: 24 }, (_, h) => `<span class="h">${h}</span>`).join("");
    H.grid.forEach((row, d) => {
      cells += `<span class="d">${days[d]}</span>` + row.map((v, h) => `<span class="c" data-o="${v ? 0.12 + 0.88 * (v / max) : 0.04}" title="${days[d]} ${h}h: ${v}"></span>`).join("");
    });
    return { theme: "t-navy", html: `${orbs}<div class="inner">
      <div class="kicker rv">Cuándo habla el grupo</div>
      <h2 class="rv d1">Hora punta: las <span class="accent">${H.peak_hour}h</span>. Día favorito: el ${esc(H.peak_weekday)}</h2>
      <div class="heat rv d2">${cells}</div>
      ${tiles([
        [pct(H.work_pct), "en horario laboral", "entre semana, de 9 a 18. Vuestros jefes, encantados"],
        [pct(H.weekend_pct), "en fin de semana", ""],
        [pct(H.night_pct), "de madrugada", "entre las 0 y las 6"],
      ])}</div>` };
  }

  function sRanking() {
    const R = D.ranking;
    if (!R) return null;
    return { theme: "t-lav", html: `${orbs}<div class="inner">
      <div class="kicker rv">Ranking de bocazas</div>
      <h2 class="rv d1"><span class="accent">${esc(R.rows[0].name)}</span> no se calla ni debajo del agua</h2>
      ${rank(R.rows.map((r) => ({ ...r })), (r) => fmt(r.n), (r) => `${pct(r.pct)} del grupo`, 8)}
      <p class="lead rv d6">Entre los dos primeros escriben el ${pct(R.top2_share)} del grupo. ${esc(R.ghost.name)} aporta un ${pct(R.ghost.pct)}: si estás leyendo esto, hola, te echamos de menos.</p></div>` };
  }

  function sIgnored() {
    const I = D.ignored;
    if (!I) return null;
    const v = I.victim;
    return { theme: "t-grad2", html: `${orbs}<div class="inner">
      <div class="kicker rv">La persona más ignorada</div>
      <h2 class="rv d1">${esc(v.name)}: ${pct(v.pct)} de sus preguntas, al vacío</h2>
      <p class="lead rv d2">${fmt(v.ignored)} de ${fmt(v.questions)} preguntas sin que nadie contestara en una hora. Su mayor éxito:</p>
      ${I.quote ? `<div class="rv d3">${bubble(I.quote.text, v.name, I.quote.date)}</div>
      <p class="lead rv d4">Siguiente mensaje de otra persona: <b>${hours(I.quote.wait_h)}</b> después. Nadie se tomó nada.</p>` : ""}
      <p class="small rv d5" style="margin-top:14px">Quien menos ignoráis: ${esc(I.best.name)} (${pct(I.best.pct)}). En total, ${fmt(I.ignored)} de ${fmt(I.total)} preguntas murieron solas.</p></div>` };
  }

  function sWriting() {
    const W = D.writing;
    if (!W) return null;
    const w = W.worst;
    return { theme: "t-rose", html: `${orbs}<div class="inner">
      <div class="kicker rv">Premio RAE a la contra</div>
      <h2 class="rv d1">La ortografía de <span class="accent">${esc(w.name)}</span> necesita un abrazo</h2>
      <p class="lead rv d2">${num(w.index)} pecados cada 100 palabras: abreviaturas, tildes desaparecidas, letras estiradas y algún "aver". Su obra maestra:</p>
      ${w.worst ? `<div class="rv d3">${bubble(w.worst, w.name)}</div>` : ""}
      <div class="rv d4" style="margin-top:18px">${hbars(W.rows.map((r) => ({ label: r.name, v: r.index })))}</div>
      <p class="small rv d5" style="margin-top:12px">Abreviaturas del año: ${W.top_abbr.slice(0, 6).map((x) => `<b>${esc(x.w)}</b> ×${x.n}`).join(" · ")}. Quien mejor escribe: ${esc(W.best.name)}.</p></div>` };
  }

  function sSpeed() {
    const S = D.speed;
    if (!S) return null;
    const t = (m) => (m < 1 ? Math.round(m * 60) + " s" : num(m) + " min");
    return { theme: "t-blue", html: `${orbs}<div class="inner">
      <div class="kicker rv">Velocidad de respuesta</div>
      <h2 class="rv d1"><span class="accent">${esc(S.fastest.name)}</span> contesta en ${t(S.fastest.median_min)}</h2>
      <p class="lead rv d2">Mediana entre el mensaje de otra persona y su respuesta. Está pegada al móvil y lo sabe.</p>
      <div class="rv d3" style="margin-top:18px">${hbars(S.rows.map((r) => ({ label: r.name, v: r.median_min })))}</div>
      <p class="lead rv d4">En el otro extremo, ${esc(S.slowest.name)}: ${t(S.slowest.median_min)} de media. WhatsApp en modo avión.</p></div>` };
  }

  function sRevive() {
    const R = D.revive;
    if (!R) return null;
    return { theme: "t-pink", html: `${orbs}<div class="inner">
      <div class="kicker rv">Resucitadores y asesinos</div>
      <h2 class="rv d1">Unos encienden el grupo y otros lo apagan</h2>
      <div class="grid g2">
        <div class="tile rv d2">${label("Desfibrilador oficial")}<div class="n">${esc(R.reviver.name)}</div><div class="s">${R.reviver.n} veces escribiendo tras más de 8 horas de silencio</div></div>
        <div class="tile rv d3">${label("Mata conversaciones")}<div class="n">${esc(R.killer.name)}</div><div class="s">${R.killer.n} veces dejando el último mensaje antes de 6 horas de nada</div></div>
      </div>
      ${R.reviver.name === R.killer.name ? `<p class="lead rv d4">Lo mismo te mata que te resucita. Muy de telenovela.</p>` : ""}</div>` };
  }

  function sGun() {
    const G = D.machinegun;
    if (!G) return null;
    const r = G.record;
    return { theme: "t-crimson", html: `${orbs}<div class="inner">
      <div class="kicker rv">La ametralladora</div>
      <h2 class="rv d1">${esc(r.name)}: ${r.n} mensajes seguidos en ${r.minutes} minutos</h2>
      <div class="bubbles rv d2" style="margin-top:16px">${r.sample.map((t) => bubble(t, "", "")).join("")}${r.n > r.sample.length ? '<div class="small" style="margin-left:6px">…</div>' : ""}</div>
      <p class="small rv d3" style="margin-top:12px">${esc(r.date)}. Nadie más tuvo tiempo de escribir.</p></div>` };
  }

  function sLength() {
    const L = D.length;
    if (!L) return null;
    return { theme: "t-navy", html: `${orbs}<div class="inner">
      <div class="kicker rv">Novelistas y telegrafistas</div>
      <h3 class="rv d1">El mensaje más largo del año, ${L.longest.words} palabras de ${esc(L.longest.name)}:</h3>
      <div class="rv d2">${bubble(L.longest.text, L.longest.name, L.longest.date)}</div>
      <p class="lead rv d3">En el otro extremo, ${esc(L.telegraph.name)}: ${num(L.telegraph.avg_words)} palabras por mensaje de media. Economía del lenguaje.</p>
      <div class="chips rv d4">${L.one_word.map((x) => `<span class="chip">"${esc(x.w)}" ×${x.n}</span>`).join("")}</div>
      <p class="small rv d4" style="margin-top:8px">Las respuestas de una sola palabra más repetidas.</p></div>` };
  }

  function sLaughs() {
    const L = D.laughs;
    if (!L) return null;
    return { theme: "t-grad3", html: `${orbs}<div class="inner">
      <div class="kicker rv">El jajómetro</div>
      <h2 class="rv d1"><span class="accent">${esc(L.top.name)}</span> se ríe de todo</h2>
      <p class="lead rv d2">${pct(L.top.pct)} de sus mensajes llevan jaja, xd o 🤣. El jajaja más largo del año, cortesía de ${esc(L.longest.name)}:</p>
      <div class="quote rv d3" style="font-size:clamp(18px,2.4vw,30px);font-weight:800">${esc(L.longest.text)}</div>
      <p class="lead rv d4">${L.longest.len} letras. Y la persona más seca del grupo es ${esc(L.dry.name)}, con un ${pct(L.dry.pct)}. Le cuesta.</p></div>` };
  }

  function sEmojis() {
    const E = D.emojis;
    if (!E) return null;
    const sig = Object.entries(E.signature);
    return { theme: "t-navy", html: `${orbs}<div class="inner">
      <div class="kicker rv">Emojis</div>
      <h2 class="rv d1">El emoji del año: <span class="emoji-big" style="font-size:1.3em">${E.top[0].e}</span></h2>
      <div class="emoji-row rv d2">${E.top.slice(0, 10).map((x) => `<span>${x.e}<small>${x.n}</small></span>`).join("")}</div>
      <p class="lead rv d3">El emoji firma de cada uno:</p>
      <div class="chips rv d4">${sig.map(([a, s]) => `<span class="chip">${esc(first(a))} ${s.emoji}</span>`).join("")}</div>
      <p class="small rv d5" style="margin-top:12px">${esc(E.top_user.name)} pone ${E.top_user.n} de los ${E.total} emojis del grupo.</p></div>` };
  }

  function sStickers() {
    const S = D.stickers;
    if (!S || !S.top.length) return null;
    const top = S.top[0];
    return { theme: "t-grad", html: `${orbs}<div class="inner">
      <div class="kicker rv">El sticker del año</div>
      <div class="rv d1" style="display:flex;gap:28px;align-items:center;flex-wrap:wrap">${stk(top.id)}<div><h2>${top.n} veces</h2><p class="lead" style="margin-top:6px">Fan número uno: ${esc(top.fan)}</p></div></div>
      <div class="stickers rv d2">${S.top.slice(1).map((s) => `<figure>${stk(s.id, "sm")}<figcaption>×${s.n}</figcaption></figure>`).join("")}</div>
      <p class="lead rv d3"><b>${esc(S.rank[0].name)}</b> manda ${S.rank[0].n} de los ${S.total} stickers del año. Ha escrito menos de lo que parece.</p>
      </div>` };
  }

  function sSwears() {
    const S = D.swears;
    if (!S) return null;
    return { theme: "t-crimson", html: `${orbs}<div class="inner">
      <div class="kicker rv">Boca sucia</div>
      <h2 class="rv d1">Premio a la boca más sucia: <span class="accent">${esc(S.top.name)}</span></h2>
      <p class="lead rv d2">${fmt(S.total)} tacos en el año. Ranking en tacos por cada 100 mensajes, que aquí solo contamos: hay menores mirando.</p>
      <div class="rv d3" style="margin-top:14px">${hbars(S.rows.map((r) => ({ label: `${r.name} (${r.n})`, v: r.per100 })), { pct: false })}</div>
      <p class="lead rv d4">Y el alma más pura: ${esc(S.saint.name)}, con ${S.saint.n}. Sospechoso.</p></div>` };
  }

  function sAngry() {
    const A = D.angry;
    if (!A) return null;
    const H = D.history || {};
    return { theme: "t-crimson", html: `${orbs}<div class="inner">
      <div class="kicker rv">Mecha corta</div>
      <h2 class="rv d1">Quien más se pica: <span class="accent">${esc(A.top.name)}</span></h2>
      <p class="lead rv d2">${num(A.top.index)} puntos de enfado cada 100 mensajes: "cállate", "de qué vas", "uf", 😤, gritos en mayúsculas sin reírse y algún "Vale." con punto final.${A.quote ? " Su momento cumbre:" : ""}</p>
      ${A.quote ? `<div class="rv d3">${bubble(A.quote.text, A.quote.name, A.quote.date)}</div>` : ""}
      <div class="rv d4" style="margin-top:16px">${hbars(A.rows.map((r) => ({ label: r.name, v: r.index })))}</div>
      <p class="lead rv d5">${A.provoker ? `Y quien más pica a los demás: <b>${esc(A.provoker[0])}</b>, justo antes de ${A.provoker[1]} mensajes picados. ` : ""}${(() => { const m = Math.min(...A.rows.map((r) => r.index)); const z = A.rows.filter((r) => r.index === m).map((r) => first(r.name)); return z.length > 1 ? `Zen absoluto: ${esc(z.slice(0, -1).join(", "))} y ${esc(z[z.length - 1])}, sin un solo mensaje picado.` : `Zen del año: ${esc(z[0])}.`; })()}</p>
      ${H.angriest_ever ? `<p class="small rv d6" style="margin-top:10px">Récord histórico del grupo: "${esc(H.angriest_ever.text)}", de ${esc(H.angriest_ever.name)} (${esc(H.angriest_ever.date)}).</p>` : ""}</div>` };
  }

  function sHistory() {
    const H = D.history;
    if (!H) return null;
    return { theme: "t-blue", html: `${orbs}<div class="inner">
      <div class="kicker rv">Esto viene de lejos</div>
      <h2 class="rv d1">Desde el ${esc(H.since)}: <span class="accent">${fmt(H.total)}</span> mensajes</h2>
      <div class="chart rv d2">${barChart(H.years.map((y) => y.n), H.years.map((y) => String(y.year)), { label: "Mensajes por año", color: "#FFFFFF", peak: "#FFE14D", showAll: true, h: 170 })}</div>
      <p class="lead rv d3">Podio histórico: ${H.top.map((x, i) => `${i + 1}. ${esc(x.name)} (${fmt(x.n)})`).join(" · ")}.</p></div>` };
  }

  function sMeta() {
    const H = D.history;
    if (!H || !H.meta.length) return null;
    return { theme: "t-navy", html: `${orbs}<div class="inner">
      <div class="kicker rv">Bonus histórico</div>
      <h2 class="rv d1">El día que metisteis a <span class="accent">Meta AI</span> en el grupo</h2>
      <p class="lead rv d2">${esc(H.meta[0].date)}. Duró poco, pero dejó esto:</p>
      <div class="bubbles rv d3" style="margin-top:14px">${H.meta.map((m) => bubble(m.text + " @Meta AI", m.name)).join("")}${H.meta_answer ? bubble(H.meta_answer, "Meta AI") : ""}</div>
      <p class="lead rv d4">La IA pidiendo que habléis de vuestros sentimientos. En este grupo. Valiente.</p></div>` };
  }

  function sPlans() {
    const P = D.plans;
    if (!P) return null;
    return { theme: "t-lav", html: `${orbs}<div class="inner">
      <div class="kicker rv">Planes, encuestas y quedadas</div>
      <h2 class="rv d1">${fmt(P.quedamos)} veces "quedamos". <span class="accent">${fmt(P.polls)}</span> encuestas para decidirlo</h2>
      ${tiles([
        P.pollers[0] && [esc(P.pollers[0].name), "quien más encuestas monta", `${P.pollers[0].n} de ${P.polls}`],
        P.proposers[0] && [esc(P.proposers[0].name), "quien más planes propone", `${P.proposers[0].n} propuestas con interrogante`],
        P.best_poll && [esc(P.best_poll.q || "—"), "la encuesta más votada", P.best_poll.options.map((o) => `${o.text}: ${o.votes}`).join(" · ")],
      ])}</div>` };
  }

  function sWords() {
    const P = D.plans;
    if (!P || !P.words.length) return null;
    const max = P.words[0].n;
    const colors = ["#25D366", "#FFE14D", "#FF4F9A", "#FFFFFF", "#B98CFF"];
    return { theme: "t-navy", html: `${orbs}<div class="inner">
      <div class="kicker rv">La palabra del año</div>
      <h2 class="rv d1">La palabra más escrita del año es… <span class="accent">${esc(P.words[0].w)}</span></h2>
      <div class="cloud rv d2">${P.words.slice(0, 26).map((w, i) => `<span style="font-size:calc(${14 + 46 * Math.sqrt(w.n / max)}px * var(--cs));color:${colors[i % colors.length]}">${esc(w.w)}</span>`).join("")}</div></div>` };
  }

  function sDuo() {
    const U = D.duo;
    if (!U) return null;
    return { theme: "t-pink", html: `${orbs}<div class="inner">
      <div class="kicker rv">Dúo dinámico</div>
      <h2 class="rv d1">${esc(first(U.a))} y ${esc(first(U.b))}, que os pidan habitación</h2>
      <p class="lead rv d2">${fmt(U.n)} veces contestándose en menos de 10 minutos. Los demás somos público.</p>
      ${rank(U.top.map((p) => ({ name: `${first(p.a)} + ${first(p.b)}`, n: p.n })), (r) => fmt(r.n), null, 5)}</div>` };
  }

  function sSuspects() {
    const S = D.suspects;
    if (!S) return null;
    const vo = S.viewonce && S.viewonce[0];
    return { theme: "t-grad2", html: `${orbs}<div class="inner">
      <div class="kicker rv">Sospechosos habituales</div>
      <h2 class="rv d1">¿Qué escondes, <span class="accent">${esc(first(S.top))}</span>?</h2>
      ${tiles([
        vo && [fmt(vo.n), `fotos de "ver una vez" de ${esc(vo.name)}`, "lo que pasa en el grupo…"],
        S.deleted[0] && [fmt(S.deleted.reduce((a, x) => a + x.n, 0)), "mensajes eliminados", S.deleted.map((x) => `${esc(first(x.name))} ${x.n}`).join(" · ")],
        S.edited[0] && [fmt(S.edited[0].n), `mensajes editados por ${esc(S.edited[0].name)}`, "escribir bien a la primera, nunca"],
      ])}
      ${S.mentions[0] ? `<p class="lead rv d5">La persona más reclamada con @: ${esc(S.mentions[0].name)} (${S.mentions[0].n} veces). Quien más @ hace: ${esc(S.mentioner[0])}.</p>` : ""}</div>` };
  }

  function sAwards() {
    const A = D.awards;
    if (!A || !A.length) return null;
    return { theme: "t-grad3", html: `${orbs}<div class="inner">
      <div class="kicker rv">Premios ${esc(GRP)} ${Y}</div>
      <h2 class="rv d1">Y los premios son para…</h2>
      <div class="grid g3">${A.map((a, i) => `<div class="tile rv d${Math.min(i + 2, 6)}">${label(esc(a.title))}<div class="n" style="font-size:clamp(20px,min(2.3vw,3.4vh),30px)">${esc(a.who)}</div><div class="s">${esc(a.detail)}</div></div>`).join("")}</div></div>` };
  }

  function sPicker() {
    const Y = D.you;
    if (!Y) return null;
    return { theme: "t-pink", id: "picker", html: `${orbs}<div class="inner">
      <div class="kicker rv">Tu Wrapped</div>
      <h2 class="rv d1">Ahora te toca a ti. Sin llorar.</h2>
      <p class="lead rv d2">Elige tu nombre. O el de otra persona, que es más divertido.</p>
      <div class="people-grid interactive rv d3">${Y.order.map((a) => `<button data-person="${esc(a)}">${esc(a)}<small>${fmt(Y.people[a].n)} mensajes</small></button>`).join("")}</div>
      <div class="picker rv d4"><button class="btn ghost" data-action="skip">Saltar al final →</button></div></div>` };
  }

  function sFinal() {
    const R = D.ranking, I = D.ignored, W = D.writing, S = D.stickers, E = D.emojis, U = D.duo;
    return { theme: "t-grad", id: "final", html: `${orbs}<div class="inner">
      <div class="card-final rv d1">
        <div class="head"><b>${esc(GRP)} · ${Y}</b><span class="small" style="opacity:1">Wrapped</span></div>
        <div class="row">${[
          ["Mensajes", fmt(T.messages)],
          T.stickers && ["Stickers", fmt(T.stickers)],
          R && ["Bocazas", esc(R.rows[0].name)],
          I && ["Más ignorado", esc(I.victim.name)],
          W && ["Enemistad con la RAE", esc(W.worst.name)],
          D.angry && ["Mecha corta", esc(D.angry.top.name)],
          U && ["Dúo del año", esc(first(U.a) + " + " + first(U.b))],
          E && ["Emoji", E.top[0].e],
          S && S.top[0] && STK[S.top[0].id] && ["Sticker", stk(S.top[0].id, "sm")],
        ].filter(Boolean).map(([k, v]) => `<div><div class="k">${k}</div><div class="v">${v}</div></div>`).join("")}
        </div>
      </div>
      <div class="picker rv d3" style="justify-content:center"><button class="btn" data-action="restart">Otra vez</button><button class="btn ghost" data-action="picker">Ver el Wrapped de alguien</button></div>
      <p class="small rv d4" style="text-align:center;margin-top:14px">Hecho con el export del chat. Lo que pasa en el grupo, se queda en el grupo.</p></div>` };
  }

  // ── pantallas personales ──────────────────────────────────────────
  function personSlides(p) {
    const n = first(p.name);
    const hourChart = barChart(p.hours, Array.from({ length: 24 }, (_, h) => (h % 3 === 0 ? h + "h" : "")), { label: "Mensajes por hora", color: "#FFFFFF", peak: "#FFE14D", h: 170 });
    const s = [];
    s.push({ theme: "t-grad", personal: true, html: `${orbs}<div class="inner">
      <div class="kicker rv">El ${Y} de ${esc(p.name)}</div>
      <div class="mega rv d1">${count(p.n)}</div>
      <h3 class="rv d2">mensajes, el ${pct(p.pct)} de todo el grupo</h3>
      <p class="lead rv d3">Puesto <b>#${p.rank}</b> de ${p.of} en el ranking de bocazas. Tu primer mensaje del año, el ${esc(p.first.date)}:</p>
      <div class="rv d4">${bubble(p.first.text, p.name)}</div></div>` });
    s.push({ theme: "t-blue", personal: true, html: `${orbs}<div class="inner">
      <div class="kicker rv">Tu reloj</div>
      <h2 class="rv d1">${esc(n)}, tu hora es la de las <span class="accent">${p.peak_hour}h</span> y tu día, el ${esc(p.peak_weekday)}</h2>
      <div class="chart rv d2">${hourChart}</div>
      ${tiles([
        p.reply_min != null && [p.reply_min < 1 ? Math.round(p.reply_min * 60) + " s" : num(p.reply_min) + " min", "tardas en contestar", "mediana"],
        [fmt(p.max_run), "mensajes seguidos, tu récord", "ametralladora en potencia"],
        p.buddy && [esc(first(p.buddy.name)), "tu persona en el grupo", `${p.buddy.n} intercambios rápidos`],
      ])}</div>` });
    s.push({ theme: "t-lav", personal: true, html: `${orbs}<div class="inner">
      <div class="kicker rv">Tu estilo</div>
      <div class="rv d1" style="display:flex;gap:30px;align-items:center;flex-wrap:wrap">
        ${p.emoji ? `<div><div class="emoji-big">${p.emoji.emoji}</div><div class="small">tu emoji firma (${p.emoji.n})</div></div>` : ""}
        ${p.sticker ? `<div>${stk(p.sticker.id)}<div class="small">tu sticker favorito (×${p.sticker.n})</div></div>` : ""}
      </div>
      ${p.words.length ? `<p class="lead rv d2">Las palabras que más te delatan:</p><div class="chips rv d3">${p.words.map((w) => `<span class="chip">${esc(w)}</span>`).join("")}</div>` : ""}
      ${tiles([
        [fmt(p.stickers), "stickers enviados", ""],
        p.laugh_pct != null && [pct(p.laugh_pct), "de mensajes con risa", ""],
      ], "g2")}</div>` });
    if (p.rae_index != null || p.ignored_pct != null) {
      s.push({ theme: "t-grad2", personal: true, html: `${orbs}<div class="inner">
        <div class="kicker rv">Tu lado oscuro</div>
        <h2 class="rv d1">Hablemos de lo que no te gusta oír</h2>
        ${tiles([
          p.ignored_pct != null && [pct(p.ignored_pct), "de tus preguntas, ignoradas", `de ${p.questions} preguntas`],
          p.angry_rank != null && [`#${p.angry_rank}`, "en el ranking de quién se pica más", `de ${p.angry_of}`],
          p.rae_index != null && [`#${p.rae_rank}`, "en el ranking de peor ortografía", `${num(p.rae_index)} pecados cada 100 palabras${p.fav_abbr ? `; tu abreviatura favorita: "${esc(p.fav_abbr)}"` : ""}`],
        ], "g3")}
        ${p.rae_worst ? `<p class="lead rv d4">Tu joya del año:</p><div class="rv d4">${bubble(p.rae_worst, p.name)}</div>` : ""}</div>` });
    }
    s.push({ theme: "t-crimson", personal: true, html: `${orbs}<div class="inner">
      <div class="kicker rv">Tu personalidad en el grupo</div>
      <div class="rv d1"><span class="persona">${esc(p.persona.label)}</span></div>
      <p class="lead rv d2">${esc(p.persona.line)}</p>
      <div class="picker rv d3"><button class="btn" data-action="picker" style="background:#FFE14D;color:#0B141A">Ver el de otra persona</button><button class="btn ghost" data-action="final">Ir al resumen →</button></div></div>` });
    return s;
  }

  const builders = [sIntro, sTotals, sMonthly, sSilence, sBusiest, sHeat, sRanking, sIgnored, sWriting, sSpeed, sRevive,
    sGun, sLength, sLaughs, sEmojis, sStickers, sSwears, sAngry, sPlans, sWords, sDuo, sSuspects, sHistory, sMeta, sAwards, sPicker, sFinal];
  let specs = builders.map((b) => { try { return b(); } catch (e) { console.warn("pantalla omitida", b.name, e); return null; } }).filter(Boolean);

  const stage = document.getElementById("stage");
  const bars = document.getElementById("bars");
  const autoBtn = document.getElementById("auto");
  let els = [], cur = 0, auto = false, paused = false, t0 = 0, elapsed = 0, raf = null;
  const DURATION = 9000;

  function render() {
    stage.innerHTML = specs.map((s, i) => `<section class="slide ${s.theme}" data-i="${i}">${s.html}</section>`).join("");
    els = [...stage.querySelectorAll(".slide")];
    bars.innerHTML = specs.map(() => "<span><i></i></span>").join("");
  }

  function animateIn(el) {
    el.querySelectorAll("[data-count]").forEach((n) => {
      const target = +n.dataset.count, start = performance.now(), dur = 1400;
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (reduce) { n.textContent = fmt(target); return; }
      const step = (now) => {
        const k = Math.min(1, (now - start) / dur), e = 1 - Math.pow(1 - k, 3);
        n.textContent = fmt(Math.round(target * e));
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
    setTimeout(() => {
      el.querySelectorAll(".fill[data-w]").forEach((f) => (f.style.width = f.dataset.w + "%"));
      el.querySelectorAll(".heat .c").forEach((c, i) => { c.style.transitionDelay = (i % 24) * 15 + "ms"; c.style.opacity = c.dataset.o; });
    }, 250);
  }
  function resetOut(el) {
    el.querySelectorAll(".fill[data-w]").forEach((f) => (f.style.width = "0"));
    el.querySelectorAll(".heat .c").forEach((c) => (c.style.opacity = 0));
  }

  function go(i) {
    i = Math.max(0, Math.min(specs.length - 1, i));
    if (els[cur]) { els[cur].classList.remove("active"); resetOut(els[cur]); }
    cur = i;
    const el = els[cur];
    el.classList.add("active");
    el.querySelector(".inner") && (el.querySelector(".inner").scrollTop = 0);
    document.body.classList.toggle("light-slide", /t-(lav|rose)/.test(el.className));
    [...bars.children].forEach((b, k) => { b.classList.toggle("done", k < cur); b.firstChild.style.width = k < cur ? "100%" : "0"; });
    if (!auto) bars.children[cur].firstChild.style.width = "100%";
    elapsed = 0; t0 = performance.now();
    animateIn(el);
    const s = specs[cur];
    history.replaceState(null, "", s.personal && current ? `#persona=${encodeURIComponent(current)}` : `#${cur}`);
  }
  const next = () => go(cur + 1), prev = () => go(cur - 1);

  function tick(now) {
    if (auto && !paused) {
      const k = Math.min(1, (elapsed + now - t0) / DURATION);
      bars.children[cur].firstChild.style.width = k * 100 + "%";
      if (k >= 1) { if (cur < specs.length - 1 && specs[cur].id !== "picker") next(); else setAuto(false); }
    }
    raf = requestAnimationFrame(tick);
  }
  function setAuto(v) {
    auto = v; autoBtn.textContent = v ? "Pausa" : "Auto ▶";
    elapsed = 0; t0 = performance.now();
    bars.children[cur].firstChild.style.width = v ? "0" : "100%";
  }

  let current = null;
  function openPerson(login) {
    const p = D.you && D.you.people[login];
    if (!p) return;
    current = login;
    specs = specs.filter((s) => !s.personal);
    const at = specs.findIndex((s) => s.id === "picker");
    specs.splice(at + 1, 0, ...personSlides(p));
    render();
    cur = 0;
    go(at + 1);
  }
  const idx = (id) => specs.findIndex((s) => s.id === id);

  // eventos
  document.querySelector(".nav-zone.next").addEventListener("click", next);
  document.querySelector(".nav-zone.prev").addEventListener("click", prev);
  stage.addEventListener("click", (e) => {
    const b = e.target.closest("[data-person],[data-action]");
    if (b) {
      e.stopPropagation();
      if (b.dataset.person) return openPerson(b.dataset.person);
      const a = b.dataset.action;
      if (a === "restart") go(0);
      if (a === "picker") go(idx("picker"));
      if (a === "final" || a === "skip") go(idx("final"));
      return;
    }
    if (e.target.closest(".interactive")) return;
    const x = e.clientX / innerWidth;
    x < 0.3 ? prev() : next();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" || e.key === "PageDown") next();
    else if (e.key === "ArrowLeft" || e.key === "PageUp") prev();
    else if (e.key === " ") { e.preventDefault(); setAuto(!auto); }
    else if (e.key === "Home") go(0);
    else if (e.key === "End") go(specs.length - 1);
  });
  autoBtn.addEventListener("click", (e) => { e.stopPropagation(); setAuto(!auto); });
  document.getElementById("restart").addEventListener("click", (e) => { e.stopPropagation(); go(0); });
  let holdT = null;
  stage.addEventListener("pointerdown", () => { holdT = setTimeout(() => { paused = true; elapsed += performance.now() - t0; }, 220); });
  const release = () => { clearTimeout(holdT); if (paused) { paused = false; t0 = performance.now(); } };
  stage.addEventListener("pointerup", release);
  stage.addEventListener("pointerleave", release);
  // el clic real lo gestiona el stage; las zonas quedan para lectores de pantalla y como respaldo
  document.querySelectorAll(".nav-zone").forEach((z) => (z.style.pointerEvents = "none"));

  render();
  const h = decodeURIComponent(location.hash.slice(1));
  if (h.startsWith("persona=")) openPerson(h.slice(8));
  else go(/^\d+$/.test(h) ? +h : 0);
  if (!els.some((e) => e.classList.contains("active"))) go(0);
  raf = requestAnimationFrame(tick);
})();
