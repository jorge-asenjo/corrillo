// Cómo se mueve la gente en la pantalla. Los datos (dónde está cada pista) llegan 12 veces por
// segundo y a cámara rápida van a saltos. Aquí cada persona anda hasta su sitio como se anda por una
// sala: a paso real, acelerando y frenando, girando hacia donde va, rodeando muebles y pilares y
// esquivando a los demás. Solo cambia el dibujo: los datos de la noche no se tocan.

const GENTE = (() => {
  const CELDA = 0.2, CUERPO = 0.2, MARGEN = 0.3;      // malla de rutas, radio de una persona y holgura al planear
  const ACEL = 1.3, FRENO = 1.9, GIRO = 3.8;          // m/s², m/s² y rad/s
  const ZANCADA = 1.4;                                // metros que se avanzan con dos pasos
  const ESPACIO = 0.55, MINIMO = 0.34;                // a menos de ESPACIO se apartan; a menos de MINIMO no se llega
  const ESTELA = 1.1;                                 // segundos de recorrido que se guardan
  const agentes = new Map();
  let idos = [], formas = [], M = null, prisa = 1, enVivo = false;

  const hash = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const entre = (v, a, b) => Math.min(b, Math.max(a, v));
  const suave = (a, b, v) => { const t = entre((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const giro = (a, b) => { let d = (a - b) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d; };

  // ---------- Obstáculos: paredes, pilares y muebles, sacados del plano ----------

  // Distancia de un punto al borde de una forma (negativa si está dentro).
  function distancia(f, x, y) {
    if (f.t === "c") return Math.hypot(x - f.x, y - f.y) - f.r;
    if (f.t === "r") {
      const dx = Math.max(f.x0 - x, 0, x - f.x1), dy = Math.max(f.y0 - y, 0, y - f.y1);
      return dx > 0 || dy > 0 ? Math.hypot(dx, dy) : -Math.min(x - f.x0, f.x1 - x, y - f.y0, f.y1 - y);
    }
    const vx = f.bx - f.ax, vy = f.by - f.ay, t = entre(((x - f.ax) * vx + (y - f.ay) * vy) / (vx * vx + vy * vy), 0, 1);
    return Math.hypot(x - f.ax - vx * t, y - f.ay - vy * t) - f.r;
  }

  function dentroDe(pol, x, y) {
    let d = false;
    for (let i = 0, j = pol.length - 1; i < pol.length; j = i++) {
      const [xi, yi] = pol[i], [xj, yj] = pol[j];
      if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d;
    }
    return d;
  }

  function preparar(casa) {
    formas = [];
    for (const m of casa.muros) {                              // cada pared, menos sus puertas
      const L = Math.hypot(m.a[0] - m.de[0], m.a[1] - m.de[1]), u = [(m.a[0] - m.de[0]) / L, (m.a[1] - m.de[1]) / L];
      const huecos = (m.adornos || []).filter((a) => a.t === "paso" || a.t === "puerta_nova").map((a) => a.s).sort((a, b) => a[0] - b[0]);
      let s = 0;
      for (const [a, b] of [...huecos, [L, L]]) {
        if (a - s > 0.05) formas.push({ t: "s", ax: m.de[0] + u[0] * s, ay: m.de[1] + u[1] * s, bx: m.de[0] + u[0] * a, by: m.de[1] + u[1] * a, r: 0.1 });
        s = Math.max(s, b);
      }
    }
    for (const p of casa.pilares) { const w = (p.w ?? 0.45) / 2, d = (p.d ?? 0.45) / 2; formas.push({ t: "r", x0: p.x - w, y0: p.y - d, x1: p.x + w, y1: p.y + d }); }
    const RADIOS = { sillon: 0.4, silla: 0.26, mariposa: 0.32, perchero: 0.2, puf: 0.44 };
    for (const m of casa.muebles) {
      if (m.t === "alfombra") continue;
      if (!m.r) { formas.push({ t: "c", x: m.x, y: m.y, r: m.radio || RADIOS[m.t] || 0.3 }); continue; }
      let [x0, y0, x1, y1] = m.r;
      const sillas = m.t === "banco" ? 0.55 : m.sillas ? 0.45 : 0;     // las sillas, a los lados largos
      if (x1 - x0 >= y1 - y0) { y0 -= sillas; y1 += sillas; } else { x0 -= sillas; x1 += sillas; }
      if (m.taburetes) x0 -= 0.45;
      formas.push({ t: "r", x0, y0, x1, y1 });
    }
    const xs = casa.suelos.flatMap((s) => s.pol.map((p) => p[0])), ys = casa.suelos.flatMap((s) => s.pol.map((p) => p[1]));
    const x0 = Math.min(...xs) - 0.4, y0 = Math.min(...ys) - 0.4;
    const nx = Math.ceil((Math.max(...xs) + 0.4 - x0) / CELDA), ny = Math.ceil((Math.max(...ys) + 0.4 - y0) / CELDA);
    const libre = new Uint8Array(nx * ny), roce = new Uint8Array(nx * ny);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const cx = x0 + (i + 0.5) * CELDA, cy = y0 + (j + 0.5) * CELDA;
      let d = Infinity;
      for (const f of formas) d = Math.min(d, distancia(f, cx, cy));
      libre[j * nx + i] = d > MARGEN && casa.suelos.some((s) => dentroDe(s.pol, cx, cy)) ? 1 : 0;
      roce[j * nx + i] = d < CUERPO + CELDA ? 1 : 0;
    }
    M = { x0, y0, nx, ny, libre, roce, g: new Float32Array(nx * ny), de: new Int32Array(nx * ny), sello: new Uint32Array(nx * ny), vez: 0 };
    for (const a of agentes.values()) a.gx = NaN;              // con otro plano, las rutas se rehacen
  }

  const celda = (x, y) => {
    const i = Math.floor((x - M.x0) / CELDA), j = Math.floor((y - M.y0) / CELDA);
    return i < 0 || j < 0 || i >= M.nx || j >= M.ny ? -1 : j * M.nx + i;
  };
  const centro = (k) => [M.x0 + ((k % M.nx) + 0.5) * CELDA, M.y0 + (Math.floor(k / M.nx) + 0.5) * CELDA];
  const esLibre = (x, y) => { const k = celda(x, y); return k >= 0 && M.libre[k] === 1; };

  // La celda libre más cercana a un punto (él mismo, si ya lo está).
  function celdaLibre(x, y) {
    const k = celda(x, y);
    if (k >= 0 && M.libre[k]) return k;
    const i0 = Math.floor((x - M.x0) / CELDA), j0 = Math.floor((y - M.y0) / CELDA);
    let mejor = -1, dm = Infinity;
    for (let r = 1; r <= 20 && mejor < 0; r++)
      for (let j = j0 - r; j <= j0 + r; j++) for (let i = i0 - r; i <= i0 + r; i++) {
        if (i < 0 || j < 0 || i >= M.nx || j >= M.ny || !M.libre[j * M.nx + i]) continue;
        const d = Math.hypot(M.x0 + (i + 0.5) * CELDA - x, M.y0 + (j + 0.5) * CELDA - y);
        if (d < dm) { dm = d; mejor = j * M.nx + i; }
      }
    return mejor;
  }

  // ¿Se puede ir en línea recta sin rozar nada?
  function visible(xa, ya, xb, yb) {
    const d = Math.hypot(xb - xa, yb - ya), n = Math.ceil(d / (CELDA * 0.5));
    for (let i = 0; i <= n; i++) { const t = n ? i / n : 0; if (!esLibre(xa + (xb - xa) * t, ya + (yb - ya) * t)) return false; }
    return true;
  }

  // Ruta de un punto a otro rodeando los obstáculos: A* sobre la malla y, después, los tramos rectos
  // más largos que se puedan. Devuelve los puntos por los que pasar (el último, la meta) o null.
  function ruta(xa, ya, xb, yb) {
    const a = celdaLibre(xa, ya), b = celdaLibre(xb, yb);
    if (a < 0 || b < 0) return null;
    const fin = esLibre(xb, yb) ? [xb, yb] : centro(b);
    if (visible(xa, ya, fin[0], fin[1])) return [fin];
    const { nx, ny, libre, g, de, sello } = M, vez = ++M.vez;
    const bi = b % nx, bj = Math.floor(b / nx);
    const h = (k) => { const dx = Math.abs((k % nx) - bi), dy = Math.abs(Math.floor(k / nx) - bj); return Math.max(dx, dy) + 0.4142 * Math.min(dx, dy); };
    const cola = [], pf = [];                                  // montículo por coste estimado
    const mete = (k, f) => {
      let i = cola.length; cola.push(k); pf.push(f);
      while (i > 0) { const p = (i - 1) >> 1; if (pf[p] <= f) break; cola[i] = cola[p]; pf[i] = pf[p]; i = p; }
      cola[i] = k; pf[i] = f;
    };
    const saca = () => {
      const k0 = cola[0], k = cola.pop(), f = pf.pop(), n = cola.length;
      if (n) {
        let i = 0;
        for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && pf[c + 1] < pf[c]) c++; if (pf[c] >= f) break; cola[i] = cola[c]; pf[i] = pf[c]; i = c; }
        cola[i] = k; pf[i] = f;
      }
      return k0;
    };
    sello[a] = vez; g[a] = 0; de[a] = -1; mete(a, h(a));
    let hallada = false;
    while (cola.length) {
      const k = saca();
      if (k === b) { hallada = true; break; }
      const i = k % nx, j = Math.floor(k / nx);
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        if (!di && !dj) continue;
        const ii = i + di, jj = j + dj;
        if (ii < 0 || jj < 0 || ii >= nx || jj >= ny) continue;
        const v = jj * nx + ii;
        if (!libre[v] || (di && dj && (!libre[j * nx + ii] || !libre[jj * nx + i]))) continue;    // sin atajar esquinas
        const coste = g[k] + (di && dj ? 1.4142 : 1);
        if (sello[v] === vez && g[v] <= coste) continue;
        sello[v] = vez; g[v] = coste; de[v] = k; mete(v, coste + h(v));
      }
    }
    if (!hallada) return null;
    const pts = [];
    for (let k = b; k !== -1; k = de[k]) pts.push(centro(k));
    pts.reverse(); pts[pts.length - 1] = fin;
    const out = [];
    let desde = [xa, ya];
    for (let i = 0; i < pts.length;) {
      let j = pts.length - 1;
      while (j > i && !visible(desde[0], desde[1], pts[j][0], pts[j][1])) j--;
      out.push(pts[j]); desde = pts[j]; i = j + 1;
    }
    return out;
  }

  // Saca un punto de dentro de un obstáculo (contando lo que ocupa el cuerpo). Devuelve hacia dónde lo ha empujado.
  function sacar(a) {
    const k = celda(a.x, a.y);
    if (k >= 0 && !M.roce[k]) return;
    for (const f of formas) {
      const d = distancia(f, a.x, a.y);
      if (d >= CUERPO) continue;
      const e = 0.02;
      let nx = distancia(f, a.x + e, a.y) - distancia(f, a.x - e, a.y), ny = distancia(f, a.x, a.y + e) - distancia(f, a.x, a.y - e);
      const n = Math.hypot(nx, ny);
      if (n < 1e-9) continue;
      nx /= n; ny /= n;
      a.x += nx * (CUERPO - d); a.y += ny * (CUERPO - d);
      const v = a.vx * nx + a.vy * ny;
      if (v < 0) { a.vx -= v * nx; a.vy -= v * ny; }           // no sigue empujando contra el mueble
    }
  }

  // ---------- Las personas ----------

  function nuevo(p) {
    const h = hash(p.persona || "p" + p.pista);
    return {
      pista: p.pista, persona: p.persona, nombre: p.nombre, h,
      x: p.x, y: p.y, vx: 0, vy: 0, ang: ((h % 628) / 100), pref: 1 + ((h >> 4) % 41) / 100,    // de 1 a 1,4 m/s
      dx: p.x, dy: p.y, mx: p.x, my: p.y, gx: NaN, gy: NaN, ruta: null,
      fase: 0, alfa: 0, viva: true, quieto: true, lento: 0, salto: 0, llegada: 1,
      cx: null, cy: null, enGrupo: 0, estela: [], tEstela: 0, ido: 0,
    };
  }

  // Llega una foto de los datos: dónde está cada pista ahora mismo.
  function foto(f, ahora) {
    if (!M) return;
    enVivo = f.fuente === "camara";
    prisa = enVivo ? 1 : Math.max(1, (f.vel || 1) / 60);       // a mucha cámara rápida, algo más deprisa
    const vistos = new Set(f.puntos.map((p) => p.pista));
    for (const [k, a] of agentes) if (!vistos.has(k)) { agentes.delete(k); a.viva = false; a.ido = ahora; idos.push(a); }
    for (const p of f.puntos) {
      let a = agentes.get(p.pista);
      if (!a) {
        // Si el seguimiento ha perdido a alguien y lo recupera con otro número, es la misma figura.
        const i = idos.findIndex((o) => ahora - o.ido < 0.6 && Math.hypot(o.dx - p.x, o.dy - p.y) < 0.9);
        if (i >= 0) { a = idos.splice(i, 1)[0]; a.viva = true; a.pista = p.pista; }
        else { a = nuevo(p); const k = celdaLibre(p.x, p.y); if (k >= 0 && !M.libre[celda(p.x, p.y)]) [a.x, a.y] = centro(k); }
        agentes.set(p.pista, a);
      }
      a.persona = p.persona; a.nombre = p.nombre; a.cx = null; a.enGrupo = 0;
      // El dato tiembla (10 cm de error, como una cámara): el sitio es su media. Un cambio grande es que se ha ido a otro lado.
      const e = Math.hypot(p.x - a.dx, p.y - a.dy), g = e > 0.7 ? 1 : e < 0.3 ? 0.12 : 0.12 + 0.88 * ((e - 0.3) / 0.4);
      a.dx += (p.x - a.dx) * g; a.dy += (p.y - a.dy) * g;
      if (!(Math.hypot(a.dx - a.gx, a.dy - a.gy) < 0.12)) planear(a);
    }
    for (const c of f.corrillos || []) {                      // en corrillo se mira al centro
      const ms = c.map((k) => agentes.get(k)).filter(Boolean);
      if (ms.length < 2) continue;
      const cx = ms.reduce((t, a) => t + a.dx, 0) / ms.length, cy = ms.reduce((t, a) => t + a.dy, 0) / ms.length;
      for (const a of ms) { a.cx = cx; a.cy = cy; a.enGrupo = ms.length; }
    }
  }

  function planear(a) {
    a.gx = a.dx; a.gy = a.dy;
    const r = ruta(a.x, a.y, a.dx, a.dy);
    if (r) { a.ruta = r; [a.mx, a.my] = r[r.length - 1]; a.salto = 0; return; }
    const k = celdaLibre(a.dx, a.dy);                          // no hay camino: aparecerá allí
    [a.mx, a.my] = k >= 0 ? centro(k) : [a.dx, a.dy];
    a.ruta = null; a.salto = 1;
  }

  function paso(dt, ahora) {
    if (!M) return;
    dt = Math.min(dt, 0.05);
    const L = [...agentes.values()];
    for (const a of L) {
      a.alfa = a.salto === 1 ? Math.max(0, a.alfa - dt * 4) : Math.min(1, a.alfa + dt * 2.5);
      if (a.salto === 1 && a.alfa === 0) { a.x = a.mx; a.y = a.my; a.vx = a.vy = 0; a.estela.length = 0; a.salto = 0; a.quieto = true; a.lento = 0; }

      // Por dónde va: el siguiente punto de su ruta, o el que le sigue si ya lo ve.
      const r = a.ruta;
      if (r) while (r.length > 1 && (Math.hypot(r[0][0] - a.x, r[0][1] - a.y) < 0.35 || visible(a.x, a.y, r[1][0], r[1][1]))) r.shift();
      const tx = r && r.length ? r[0][0] : a.mx, ty = r && r.length ? r[0][1] : a.my;
      const falta = Math.hypot(a.mx - a.x, a.my - a.y);
      let resto = Math.hypot(tx - a.x, ty - a.y);
      if (r) for (let i = 1; i < r.length; i++) resto += Math.hypot(r[i][0] - r[i - 1][0], r[i][1] - r[i - 1][1]);
      if (a.quieto && falta > 0.22) a.quieto = false;
      else if (!a.quieto && falta < 0.05) a.quieto = true;
      a.llegada = 1 - suave(0.5, 1.6, falta);

      const vel = Math.hypot(a.vx, a.vy);
      let vdx = 0, vdy = 0, quiere = null;
      const tope = a.pref * (enVivo ? entre(resto / 1.2, 1, 1.8) : prisa);
      if (!a.quieto && a.salto !== 1) {
        const d = Math.hypot(tx - a.x, ty - a.y) || 1e-6;
        const rumbo = Math.atan2(ty - a.y, tx - a.x);
        // Frena para llegar parado, y quien tiene que darse la vuelta primero gira.
        const v = Math.min(tope, Math.sqrt(2 * FRENO * 0.7 * Math.max(0, resto - 0.02))) * Math.max(0.12, Math.cos(giro(rumbo, a.ang) * 0.75));
        vdx = ((tx - a.x) / d) * v; vdy = ((ty - a.y) / d) * v;
        quiere = rumbo;
      }

      // Los demás: se aparta de quien tiene encima y se desvía de con quien se va a cruzar.
      const peso = a.lento > 1.2 ? 0.3 : 1;                    // si lleva un rato atascado, se abre paso
      let ex = 0, ey = 0;
      for (const o of L) {
        if (o === a) continue;
        const px = o.x - a.x, py = o.y - a.y, d = Math.hypot(px, py);
        if (d > 3 || d < 1e-6) continue;
        if (d < ESPACIO) { const w = ((ESPACIO - d) / ESPACIO) * (a.quieto ? 0.9 : 1.4); ex -= (px / d) * w; ey -= (py / d) * w; }
        if (a.quieto) continue;
        const rx = o.vx - a.vx, ry = o.vy - a.vy, r2 = rx * rx + ry * ry;
        if (r2 < 0.01) continue;
        const t = -(px * rx + py * ry) / r2;
        if (t <= 0 || t > 1.6) continue;                       // no se acercan, o falta mucho
        let qx = px + rx * t, qy = py + ry * t;                // dónde quedará el otro cuando pasen más cerca
        const q = Math.hypot(qx, qy), R = 0.62;
        if (q >= R) continue;
        if (q < 0.05) { const n = Math.sqrt(r2); qx = -ry / n; qy = rx / n; } else { qx /= q; qy /= q; }   // de frente: cada uno por su derecha
        const w = ((R - q) / R) * (1 - t / 1.6) * 1.5;
        ex -= qx * w; ey -= qy * w;
      }
      vdx += ex * peso; vdy += ey * peso;
      const vd = Math.hypot(vdx, vdy);
      if (vd > tope) { vdx *= tope / vd; vdy *= tope / vd; }

      // Hacia la velocidad que quiere, sin acelerar ni frenar más de lo que puede una persona.
      const ax = vdx - a.vx, ay = vdy - a.vy, n = Math.hypot(ax, ay), lim = (Math.min(vd, tope) < vel ? FRENO : ACEL) * dt;
      if (n > lim) { a.vx += (ax / n) * lim; a.vy += (ay / n) * lim; } else { a.vx = vdx; a.vy = vdy; }
      a.x += a.vx * dt; a.y += a.vy * dt;
      sacar(a);

      // Si no avanza, se abre paso; si sigue sin poder, busca otro camino y, al final, aparece en su sitio.
      if (!a.quieto && Math.hypot(a.vx, a.vy) < 0.2 && falta > 0.6) a.lento += dt; else a.lento = Math.max(0, a.lento - dt * 2);
      if (a.lento > 3 && !a.replan) { a.replan = true; planear(a); }
      if (a.lento > 6) { a.salto = 1; a.replan = false; }
      if (a.lento === 0) a.replan = false;

      // Mira hacia donde va; parado en un corrillo, hacia su centro.
      if (quiere === null && a.quieto && a.cx !== null && a.llegada > 0.5 && Math.hypot(a.cx - a.x, a.cy - a.y) > 0.15) quiere = Math.atan2(a.cy - a.y, a.cx - a.x);
      if (quiere !== null) { const d = giro(quiere, a.ang); a.ang += entre(d * 7 * dt, -GIRO * dt, GIRO * dt); }

      const v2 = Math.hypot(a.vx, a.vy);
      a.vel = v2;
      a.fase += v2 * dt * (2 * Math.PI / ZANCADA);
      if (v2 > 0.2 && ahora - a.tEstela > 0.07) { a.estela.push({ x: a.x, y: a.y, t: ahora }); a.tEstela = ahora; }
      while (a.estela.length && ahora - a.estela[0].t > ESTELA) a.estela.shift();
    }

    // Nadie encima de nadie: el que anda cede más que el que está parado.
    for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) {
      const a = L[i], b = L[j], px = b.x - a.x, py = b.y - a.y, d = Math.hypot(px, py);
      if (d >= MINIMO || d < 1e-6 || a.alfa < 0.5 || b.alfa < 0.5) continue;
      const s = Math.min(MINIMO - d, 0.7 * dt) / d, pa = a.quieto === b.quieto ? 0.5 : a.quieto ? 0.25 : 0.75;      // sin empujones bruscos
      a.x -= px * s * pa; a.y -= py * s * pa; b.x += px * s * (1 - pa); b.y += py * s * (1 - pa);
    }
    for (const a of L) sacar(a);

    for (const a of idos) { a.alfa = Math.max(0, a.alfa - dt * 2.5); a.vx *= 0.9; a.vy *= 0.9; a.vel = 0; while (a.estela.length && ahora - a.estela[0].t > ESTELA) a.estela.shift(); }
    idos = idos.filter((a) => a.alfa > 0);
  }

  const reiniciar = () => { agentes.clear(); idos = []; };
  const todos = () => [...agentes.values(), ...idos];
  const de = (pista) => agentes.get(pista);

  return { preparar, foto, paso, todos, de, reiniciar, ruta, formas: () => formas, distancia, CUERPO };
})();

if (typeof module !== "undefined") module.exports = GENTE;
