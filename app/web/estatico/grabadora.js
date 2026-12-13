// Grabadora para los vídeos (sala?vista=camara&grabar=1). La gente no sale del servidor ni anda sola
// hasta su punto (gente.js): cada figura va donde dicen las pistas del vídeo (video_pistas), fotograma a
// fotograma, con la postura medida (de pie, en una silla o en el suelo) y sin buscar asiento. El tiempo
// avanza a pasos fijos de 1/25 s y lo manda quien graba (app/vision/video_digital.py):
//   GRABADORA.cargar({ fps: 25, foco: [x, y], cuadros: [[[pista, x, y, postura], ...], ...] })
//   GRABADORA.ir(k)   // pinta el fotograma k (de 0 en adelante)
// Con alejar: [k0, k1], entre esos fotogramas la cámara pasa de la vista de la Imou a la de la demo (ESCENA.alejar)
// y, al llegar, se encienden las marcas del suelo, los corrillos (corrillos: por fotograma, listas de pistas, del
// Detector) y las líneas entre los que están juntos.

const GRABADORA = (() => {
  const GIRO = 3.8, ZANCADA = 1.4, ESTELA = 1.1;
  // Altura y forma del asiento según la postura (la de video_digital.TIPOS): silla, suelo (rodillas dobladas),
  // puf, sofá (algo echado hacia atrás), estirado en el suelo y butaca baja con las piernas largas.
  const ASIENTO = { 1: 0.45, 2: 0.05, 3: 0.3, 4: 0.42, 5: 0.05, 6: 0.4 };
  const FORMA = { 2: "suelo", 4: "sofa", 5: "estirado", 6: "butaca" };
  // Con eventos (video_digital.levantar): dónde queda de pie, delante del asiento (m), igual que DELANTE allí.
  const DELANTE = { 1: 0.22, 2: 0.45, 3: 0.3, 4: 0.3, 5: 0.45, 6: 0.3 };
  // Y de pie, cómo va hasta su pista: a lo sumo 1,5 m/s y 2,5 m/s² (sin saltos aunque la pista salte).
  const VMAX = 1.5, ACEL = 2.5, TAU = 0.35;
  const evento = (pista, n) => (datos.eventos?.[pista] || []).find((e) => n >= e[0] && n < e[0] + e[1]);
  let datos = null, k = -1, DT = 1 / 25, gente = new Map(), idos = [], pares = new Map();

  const hash = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const giro = (a, b) => { let d = (a - b) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d; };

  function cargar(d) {
    datos = d; DT = 1 / (d.fps || 25); k = -1; gente = new Map(); idos = []; pares = new Map();
  }

  // Los que están en el mismo corrillo y cuánto llevan juntos (segundos), como hace sala.js con el servidor.
  function juntar(n) {
    const vivos = new Set();
    for (const c of datos.corrillos?.[n] || []) for (let i = 0; i < c.length; i++) for (let j = i + 1; j < c.length; j++) {
      const key = c[i] < c[j] ? c[i] + "-" + c[j] : c[j] + "-" + c[i];
      vivos.add(key);
      if (!pares.has(key)) pares.set(key, { a: c[i], b: c[j], seg: 0, al: 0 });
      const p = pares.get(key); p.seg += DT; p.al = Math.min(1, p.al + DT / 0.6);
    }
    for (const [key, p] of pares) if (!vivos.has(key)) { p.al -= DT / 0.4; if (p.al <= 0) pares.delete(key); }
  }

  function nuevo(pista, x, y, p) {
    const h = hash("v" + pista), foco = datos.foco;
    return {
      pista, h, luz: true, x, y, vx: 0, vy: 0, vel: 0, fase: 0, alfa: 0, viva: true, quieto: true, llegada: 1,
      ang: datos.angulos?.[pista] ?? (foco ? Math.atan2(foco[1] - y, foco[0] - x) : (h % 628) / 100),
      cx: null, cy: null, enGrupo: 0, estela: [], tEstela: 0,
      sienta: p ? 1 : 0, sitio: { x, y, z: ASIENTO[p] ?? 0.45, ang: null, tipo: FORMA[p] || "silla" },
    };
  }

  // Un paso de 1/25 s: cada pista a su sitio del fotograma, con la velocidad que sale de moverse.
  function paso(cuadro, t, n) {
    const vistos = new Set();
    for (let [pista, x, y, p] of cuadro) {
      vistos.add(pista);
      // Ajustes a mano para un vídeo: el asiento de verdad (silla, suelo, puf, sofá) y su sitio mientras está sentado.
      // Con eventos ya vienen puestos (video_digital.levantar), solo en el primer rato sentado.
      if (!datos.eventos && p > 0 && datos.tipos?.[pista] != null) p = datos.tipos[pista];
      const fijo = !datos.eventos && p > 0 && datos.pos?.[pista];
      const antes = gente.get(pista)?.desvio || [0, 0];
      const meta = fijo ? [fijo[0] - x, fijo[1] - y] : [0, 0];
      const r = fijo ? 1 : Math.min(1, DT / 0.8);                        // al levantarse vuelve a su pista poco a poco
      const desvio = [antes[0] + (meta[0] - antes[0]) * r, antes[1] + (meta[1] - antes[1]) * r];
      x += desvio[0]; y += desvio[1];
      let a = gente.get(pista);
      if (!a) { a = nuevo(pista, x, y, p); a.ropa = datos.ropa?.[pista]; a.inclina = datos.inclina?.[pista]; a.talla = datos.talla?.[pista]; a.piernas = datos.piernas?.[pista]; a.piernasPie = datos.piernas_pie?.[pista]; a.inclinaCabeza = datos.inclina_cabeza?.[pista]; a.ancho = datos.ancho?.[pista]; gente.set(pista, a); }
      a.desvio = desvio;
      // Levantarse y sentarse como una persona (escena.js, a.levanta): mientras dura, quieto en su asiento.
      if (datos.eventos) {
        const ev = evento(pista, n);
        if (ev) {
          const u = (n - ev[0]) / ev[1], dl = DELANTE[ev[3]] ?? 0.3, c = Math.cos(a.ang), s = Math.sin(a.ang);
          if (ev[2] < 0 && !a.bajar) a.bajar = { x: a.x - c * dl, y: a.y - s * dl };      // se sienta donde está
          const sx = ev[2] > 0 ? ev[4] : a.bajar.x, sy = ev[2] > 0 ? ev[5] : a.bajar.y;
          a.levanta = ev[2] > 0 ? u : 1 - u; a.sienta = 1; p = ev[3];
          a.sitio.x = sx; a.sitio.y = sy; a.sitio.z = ASIENTO[p] ?? 0.45; a.sitio.tipo = FORMA[p] || "silla";
          a.x = sx + c * dl; a.y = sy + s * dl; a.vx = a.vy = a.vel = 0; a.sv = { x: 0, y: 0 }; a.p = p; a.quieto = true;
          a.alfa = Math.min(1, a.alfa + DT * 2.5);
          continue;
        }
        a.levanta = null;
        if (p > 0) {                                                     // sentado: en su asiento, sin moverse
          if (a.bajar) { x = a.bajar.x; y = a.bajar.y; }
          a.sienta = 1; a.sitio.x = x; a.sitio.y = y; a.sitio.z = ASIENTO[p] ?? 0.45; a.sitio.tipo = FORMA[p] || "silla";
          a.vx = a.vy = a.vel = 0; a.x = x; a.y = y; a.p = p; a.quieto = true; a.sv = { x: 0, y: 0 };
          a.alfa = Math.min(1, a.alfa + DT * 2.5);
          continue;
        }
        a.bajar = null; a.sienta = 0;
        // De pie: hacia su pista, con velocidad y aceleración de persona.
        const sv = (a.sv ||= { x: 0, y: 0 }), dx = x - a.x, dy = y - a.y, d = Math.hypot(dx, dy);
        const quiere = Math.min(VMAX, d / TAU), wx = d > 1e-6 ? (dx / d) * quiere : 0, wy = d > 1e-6 ? (dy / d) * quiere : 0;
        let ax = wx - sv.x, ay = wy - sv.y; const am = Math.hypot(ax, ay), lim = ACEL * DT;
        if (am > lim) { ax *= lim / am; ay *= lim / am; }
        sv.x += ax; sv.y += ay;
        x = a.x + sv.x * DT; y = a.y + sv.y * DT;
      }
      const vx = (x - a.x) / DT, vy = (y - a.y) / DT;
      a.vx += (vx - a.vx) * 0.35; a.vy += (vy - a.vy) * 0.35;           // las pistas ya vienen suavizadas: solo quita el temblor
      a.x = x; a.y = y; a.p = p;
      a.vel = Math.hypot(a.vx, a.vy);
      a.quieto = a.vel < 0.15;
      a.alfa = Math.min(1, a.alfa + DT * 2.5);
      // Mira hacia donde anda; sentado o quieto, poco a poco hacia la charla (foco).
      let quiere = null;
      if (datos.angulos?.[pista] != null) quiere = datos.angulos[pista];
      else if (a.vel > 0.3) quiere = Math.atan2(a.vy, a.vx);
      else if (datos.foco && (p || a.quieto)) quiere = Math.atan2(datos.foco[1] - a.y, datos.foco[0] - a.x);
      if (quiere !== null) { const d = giro(quiere, a.ang), lim = (a.vel > 0.3 ? GIRO : 1.2) * DT; a.ang += Math.max(-lim, Math.min(lim, d * 7 * DT)); }
      a.fase += a.vel * DT * (2 * Math.PI / ZANCADA);
      // Sentarse y levantarse en 0,9 s, en el sitio donde está (sin eventos: los vídeos de antes).
      if (!datos.eventos) {
        a.sienta = Math.max(0, Math.min(1, a.sienta + (p ? 1 : -1) * DT / 0.9));
        a.sitio.x = x; a.sitio.y = y;
        if (p) { a.sitio.z = ASIENTO[p] ?? 0.45; a.sitio.tipo = FORMA[p] || "silla"; }
      }
      if (a.vel > 0.2 && t - a.tEstela > 0.07) { a.estela.push({ x, y, t }); a.tEstela = t; }
      while (a.estela.length && t - a.estela[0].t > ESTELA) a.estela.shift();
    }
    for (const [pista, a] of gente) if (!vistos.has(pista)) { gente.delete(pista); a.viva = false; idos.push(a); }
    for (const a of idos) {
      a.alfa = Math.max(0, a.alfa - DT * 2.5); a.vx *= 0.9; a.vy *= 0.9; a.vel = 0;
      while (a.estela.length && t - a.estela[0].t > ESTELA) a.estela.shift();
    }
    idos = idos.filter((a) => a.alfa > 0);
  }

  // Pinta el fotograma n. Si es el siguiente, un paso; si no, vuelve a empezar desde el principio.
  function ir(n) {
    if (!datos || !casa) return false;
    if (n < k) { gente = new Map(); idos = []; pares = new Map(); k = -1; }
    // Al primer fotograma, ya en su sitio y del todo visibles: es el que se funde con la imagen real.
    while (k < n) { k++; paso(datos.cuadros[k] || [], 100 + k * DT, k); juntar(k); if (k === 0) for (const a of gente.values()) a.alfa = 1; }
    const t = 100 + n * DT, { w, h } = medidas(), todos = [...gente.values(), ...idos];
    // El alejamiento y, ya en la vista de la demo, lo que calcula el sistema, que se enciende en 1,5 s.
    const al = datos.alejar;
    ESCENA.alejar(al ? (n - al[0]) / (al[1] - al[0]) : 0);
    const demo = al ? Math.max(0, Math.min(1, ((n - al[1]) * DT) / 1.5)) : 0;
    let grupos = [], ps = [];
    if (demo > 0) {
      grupos = (datos.corrillos?.[n] || []).map((c) => ({ miembros: c.map((p) => gente.get(p)).filter(Boolean), al: demo }));
      ps = [...pares.values()].filter((p) => gente.has(p.a) && gente.has(p.b)).map((p) => ({ a: gente.get(p.a), b: gente.get(p.b), seg: p.seg, al: p.al * demo }));
    }
    // Con &cuerpos=1 la gente va en 3D (cuerpos.js), encima de la sala; las figuras de líneas no se pintan.
    const en3d = window.CUERPOS?.listo();
    ESCENA.pintar(ctx, w, h, { casa, vista, encuadre, gente: en3d ? [] : todos, grupos, pares: ps, A, B, rastro: {}, figuras, sim: false, t, hora: 0.5, limpio: demo < 0.5 }, gl ? null : bctx, gl);
    if (en3d) CUERPOS.pintar(todos, DT);
    return true;
  }

  // Dónde cae en pantalla cada articulación de cada figura en el fotograma pintado (para casarlas con las de la imagen real).
  const juntas = () => [...gente.values()].map((a) => ({ pista: a.pista, ...ESCENA.juntas(a, 100 + k * DT) }));

  return { cargar, ir, juntas, listo: () => !!casa && (!q.has("cuerpos") || !!window.CUERPOS?.listo()) };
})();
