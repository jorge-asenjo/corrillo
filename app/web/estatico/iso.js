// Vista isométrica de la Nova House. La casa sale del plano de casa.json: metros, con el origen en
// la esquina donde se juntan la pared de pavés y la de ladrillo. Se mira desde la esquina de la tele
// hacia la puerta, así que al fondo quedan el pavés, la entrada y la pared verde, y las paredes de
// delante se cortan bajas para ver dentro. Todo en canvas 2D, sin librerías ni imágenes.
// Las figuras no salen de ninguna foto de nadie: el aspecto lo ponen el kit (género, edad, área,
// cargo) y un sorteo fijo por persona. Quien no tiene nombre es una silueta gris.

const ISO = (() => {
  const CORTE = 0.32, LOSA = 0.24;       // altura de las paredes cortadas y canto del suelo
  const ROPA = {
    "Tecnología": "#3d5a73", "Salud": "#7fa79f", "Finanzas y seguros": "#2f3a4c",
    "Derecho y consultoría": "#4b5059", "Cultura, medios y diseño": "#b5573f", "Retail y moda": "#c49b45",
    "Construcción e inmobiliaria": "#7a6248", "Marketing y RR. HH.": "#8c4f6d",
    "Sector público y tercer sector": "#5f7b4b", "Ciencia e investigación": "#dcd6c8", "Industria y energía": "#3f6b5e",
  };
  const PIEL = ["#f2cba8", "#e3b08a", "#c98f66", "#a66d48", "#7b4c2f"];
  const PELO = ["#1d1815", "#36271d", "#573b27", "#86663f", "#a8743f"];
  const PANTALON = ["#262a33", "#3a3934", "#46505e", "#2d3d55", "#6d6453", "#1f2024"];
  const CHAQUETA = new Set(["C-level", "Director/a", "Mánager"]);
  const LADRILLO = ["#8f4a34", "#9a553c", "#83432f", "#a3604a", "#7c3f2c", "#94503a", "#b07257"];
  const VERDES = ["#3f6a37", "#507d44", "#2a4426", "#6a9256", "#355a30", "#47733d"];
  const BLANCO = "#e9e7e2", NEGRO = "#1d1f22", HORMIGON = "#b4afa5", MADERA = "#b58b5e";
  const TAPA = { blanco: "#f4f3ee", zocalo: "#f4f3ee", azulejo: "#f4f3ee", ladrillo: "#a9654e", verde: "#3c5c33", cristal: NEGRO };
  const FUERA = { blanco: "#bdbab2", zocalo: "#bdbab2", azulejo: "#bdbab2", ladrillo: "#7a4130", verde: "#2a4426", cristal: "rgba(150,190,200,0.3)" };

  let k = 60, kz = 54, ox = 0, oy = 0;
  let fondo = null, clave = "", fijos = [], letra = "sans-serif";
  const mira = new Map();      // pista -> ángulo hacia donde mira
  const paso = new Map();      // pista -> fase de la zancada

  const hash = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const azar = (s) => (hash(s) % 100000) / 100000;
  // Hacia la puerta y hacia la pared verde es hacia arriba; la esquina del origen queda a la derecha.
  const P = (x, y, z = 0) => [ox - (x + y) * k, oy + (y - x) * k * 0.5 - z * kz];
  const poli = (c, pts, relleno, trazo, ancho = 1) => {
    c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath();
    if (relleno) { c.fillStyle = relleno; c.fill(); }
    if (trazo) { c.strokeStyle = trazo; c.lineWidth = ancho; c.stroke(); }
  };
  const llena = (c, pts, col) => poli(c, pts, col, col, 0.7);       // sin rendijas entre caras vecinas
  const mezcla = (a, b, t) => {
    const n = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const [x, y] = [n(a), n(b)];
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, "0")).join("");
  };
  const recorte = (c, pts) => { c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); c.clip(); };
  const suelo = (pol) => pol.map(([x, y]) => P(x, y));

  // ---------- Medidas ----------

  function preparar(casa) {
    for (const m of casa.muros) {
      const dx = m.a[0] - m.de[0], dy = m.a[1] - m.de[1];
      m.L = Math.hypot(dx, dy); m.u = [dx / m.L, dy / m.L]; m.n = [-m.u[1], m.u[0]];   // n apunta al interior
      m.cara = m.n[1] - m.n[0] > 0;                           // ¿se ve su cara interior desde aquí?
      m.h = m.alto ?? (m.fondo || m.cara ? casa.techo : CORTE);
    }
  }

  function medir(w, h, casa, enc) {
    const [x0, y0, x1, y1] = enc;
    let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
    const mete = (x, y, z) => {
      const u = -(x + y), v = (y - x) * 0.5 - z * 0.9;
      u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v);
    };
    for (const s of casa.suelos) for (const [x, y] of s.pol) mete(Math.min(x1, Math.max(x0, x)), Math.min(y1, Math.max(y0, y)), 0);
    for (const m of casa.muros) for (let s = 0; s <= m.L; s += 0.25) {
      const x = m.de[0] + m.u[0] * s, y = m.de[1] + m.u[1] * s;
      if (x >= x0 && x <= x1 && y >= y0 && y <= y1) { mete(x, y, 0); mete(x, y, m.h + 0.1); }
    }
    const mx = 26, arriba = 16, abajo = 22;
    k = Math.min((w - 2 * mx) / (u1 - u0), (h - arriba - abajo) / (v1 - v0));
    kz = k * 0.9;
    ox = mx + (w - 2 * mx - (u1 - u0) * k) / 2 - u0 * k;
    oy = arriba + (h - arriba - abajo - (v1 - v0) * k) / 2 - v0 * k;
  }

  // ---------- Paredes ----------

  const W = (m, s, z) => P(m.de[0] + m.u[0] * s, m.de[1] + m.u[1] * s, z);
  const cuad = (m, s0, s1, z0, z1) => [W(m, s0, z0), W(m, s1, z0), W(m, s1, z1), W(m, s0, z1)];

  function ladrillos(c, m, s0, s1, z0, z1) {
    llena(c, cuad(m, s0, s1, z0, z1), "#6f6a62");
    const hl = 0.075, ll = 0.24;
    for (let f = Math.floor(z0 / hl); f * hl < z1 - 0.005; f++) {
      const za = Math.max(z0, f * hl + 0.009), zb = Math.min(z1, (f + 1) * hl - 0.006);
      if (zb <= za) continue;
      for (let i = Math.floor(s0 / ll) - 1; i * ll + (f % 2) * ll * 0.5 < s1; i++) {
        const s = i * ll + (f % 2) * ll * 0.5, a = Math.max(s0, s + 0.011), b = Math.min(s1, s + ll - 0.011);
        if (b <= a) continue;
        poli(c, cuad(m, a, b, za, zb), LADRILLO[hash(m.id + f + "," + i) % LADRILLO.length]);
      }
    }
  }

  function hojas(c, m, s0, s1, z0, z1) {
    llena(c, cuad(m, s0, s1, z0, z1), "#27401f");
    c.save(); recorte(c, cuad(m, s0, s1, z0, z1));
    const n = Math.round((s1 - s0) * (z1 - z0) * 300);
    for (let i = 0; i < n; i++) {
      const [sx, sy] = W(m, s0 + azar("s" + i) * (s1 - s0), z0 + azar("z" + i) * (z1 - z0));
      c.fillStyle = VERDES[hash("c" + i) % VERDES.length];
      c.beginPath(); c.ellipse(sx, sy, k * 0.036 * (1 + (i % 3) * 0.35), k * 0.02 * (1 + (i % 2) * 0.5), (i % 7) * 0.9, 0, 7); c.fill();
    }
    c.restore();
  }

  function azulejos(c, m, s0, s1, z0, z1) {
    llena(c, cuad(m, s0, s1, z0, z1), "#efeeea");
    c.strokeStyle = "#cfcfca"; c.lineWidth = 0.6; c.beginPath();
    for (let f = Math.ceil(z0 / 0.075); f * 0.075 < z1; f++) {
      const z = f * 0.075;
      c.moveTo(...W(m, s0, z)); c.lineTo(...W(m, s1, z));
      for (let s = Math.ceil(s0 / 0.15) * 0.15 + (f % 2) * 0.075; s < s1; s += 0.15) { c.moveTo(...W(m, s, z)); c.lineTo(...W(m, s, Math.min(z1, z + 0.075))); }
    }
    c.stroke();
  }

  function cristal(c, m, s0, s1, z0, z1) {
    const base = Math.max(z0, m.base || 0);
    if (base > z0) llena(c, cuad(m, s0, s1, z0, base), BLANCO);
    poli(c, cuad(m, s0, s1, base, z1), "rgba(170,206,216,0.17)");
    c.strokeStyle = NEGRO; c.lineWidth = Math.max(1.5, k * 0.035); c.beginPath();
    for (const z of [base, base + (z1 - base) * 0.6, z1]) { c.moveTo(...W(m, s0, z)); c.lineTo(...W(m, s1, z)); }
    for (let s = Math.ceil((s0 - 0.001) / 1.1) * 1.1; s <= s1 + 0.001; s += 1.1) { c.moveTo(...W(m, s, base)); c.lineTo(...W(m, s, z1)); }
    for (const s of [0, m.L]) if (s >= s0 - 0.001 && s <= s1 + 0.001) { c.moveTo(...W(m, s, base)); c.lineTo(...W(m, s, z1)); }
    c.stroke();
  }

  function material(c, m, s0, s1, z0) {
    const h = m.h;
    if (h <= z0) return;
    if (m.mat === "ladrillo") ladrillos(c, m, s0, s1, z0, h);
    else if (m.mat === "zocalo") {
      if (h > 1.2) llena(c, cuad(m, s0, s1, Math.max(z0, 1.2), h), BLANCO);
      if (z0 < 1.2) ladrillos(c, m, s0, s1, z0, Math.min(h, 1.2));
    } else if (m.mat === "verde") hojas(c, m, s0, s1, z0, h);
    else if (m.mat === "azulejo") azulejos(c, m, s0, s1, z0, h);
    else if (m.mat === "cristal") return cristal(c, m, s0, s1, z0, h);
    else llena(c, cuad(m, s0, s1, z0, h), BLANCO);
    const nx = m.cara ? m.n[0] : -m.n[0];                    // las caras que miran a la tele, algo más oscuras
    if (nx < -0.05) poli(c, cuad(m, s0, s1, z0, h), `rgba(35,28,20,${(0.1 * -nx).toFixed(3)})`);
  }

  // Un tramo de pared, de s0 a s1 metros desde su primer punto: la cara que se ve y el canto de arriba.
  function tramo(c, m, s0, s1) {
    const t = m.mat === "cristal" ? 0.05 : 0.18;
    const e = (s, z) => P(m.de[0] + m.u[0] * s - m.n[0] * t, m.de[1] + m.u[1] * s - m.n[1] * t, z);
    const hueco = (m.adornos || []).find((a) => a.t === "paso" && a.s[0] <= s0 + 0.001 && a.s[1] >= s1 - 0.001);
    if (!m.cara && m.h <= CORTE + 0.01) llena(c, [e(s0, 0), e(s1, 0), e(s1, m.h), e(s0, m.h)], FUERA[m.mat] || FUERA.blanco);
    else material(c, m, s0, s1, hueco ? hueco.z[1] : 0);
    llena(c, [W(m, s0, m.h), W(m, s1, m.h), e(s1, m.h), e(s0, m.h)], TAPA[m.mat] || TAPA.blanco);
  }

  // Dibuja sobre la pared como si fuera un papel: x en píxeles a lo largo de ella, y hacia abajo.
  function enPared(c, m, sA, sB, z, fn) {
    let p0 = W(m, sA, z), p1 = W(m, sB, z);
    if (p1[0] < p0[0]) [p0, p1] = [p1, p0];
    c.save(); c.translate(p0[0], p0[1]); c.transform(1, (p1[1] - p0[1]) / (p1[0] - p0[0]), 0, 1, 0, 0);
    fn(p1[0] - p0[0]); c.restore();
  }

  // La marca de Nova, simplificada: una punta con dos velas.
  function marcaNova(c, x, y, an, al, claro, oscuro) {
    c.save(); c.translate(x, y); c.scale(an, al);
    c.fillStyle = oscuro; c.beginPath(); c.moveTo(0.5, 0); c.lineTo(0, 1); c.quadraticCurveTo(0.26, 0.74, 0.5, 0.66); c.closePath(); c.fill();
    c.fillStyle = claro; c.beginPath(); c.moveTo(0.5, 0); c.quadraticCurveTo(0.62, 0.56, 1, 1); c.quadraticCurveTo(0.74, 0.74, 0.5, 0.66); c.closePath(); c.fill();
    c.restore();
  }

  function cieloDeTarde(c, m, s0, s1, z0, z1) {
    const [, ya] = W(m, (s0 + s1) / 2, z1), [, yb] = W(m, (s0 + s1) / 2, z0);
    const g = c.createLinearGradient(0, ya, 0, yb); g.addColorStop(0, "#2b3b58"); g.addColorStop(1, "#665a68");
    poli(c, cuad(m, s0, s1, z0, z1), g);
    for (let i = 0; i < 9; i++) {
      const [sx, sy] = W(m, s0 + 0.08 + azar(m.id + "l" + i + s0) * (s1 - s0 - 0.16), z0 + 0.06 + azar(m.id + "h" + i) * (z1 - z0) * 0.45);
      c.fillStyle = "rgba(255,206,140,0.85)"; c.fillRect(sx, sy, 2, 2);
    }
  }

  function adorno(c, m, a) {
    const s0 = Array.isArray(a.s) ? a.s[0] : a.s, s1 = Array.isArray(a.s) ? a.s[1] : a.s;
    const [z0, z1] = Array.isArray(a.z) ? a.z : [a.z, a.z];
    if (a.t === "paves") {
      llena(c, cuad(m, s0 - 0.05, s1 + 0.05, z0 - 0.05, z1 + 0.05), "#f6f5f1");
      llena(c, cuad(m, s0, s1, z0, z1), "#aebcc2");
      const ds = (s1 - s0) / a.cols, dz = (z1 - z0) / a.filas, g = 0.013;
      for (let i = 0; i < a.cols; i++) for (let j = 0; j < a.filas; j++) {
        const t = azar(m.id + s0 + "," + i + "," + j), sa = s0 + i * ds, za = z0 + j * dz;
        poli(c, cuad(m, sa + g, sa + ds - g, za + g, za + dz - g), t < 0.33 ? "#eaf2f5" : t < 0.66 ? "#dde9ee" : "#cfdde5");
        poli(c, cuad(m, sa + ds * 0.3, sa + ds * 0.7, za + dz * 0.3, za + dz * 0.7), "rgba(255,255,255,0.42)");
      }
    } else if (a.t === "ventana") {
      llena(c, cuad(m, s0 - 0.05, s1 + 0.05, z0 - 0.05, z1 + 0.05), NEGRO);
      cieloDeTarde(c, m, s0, s1, z0, z1);
      c.strokeStyle = NEGRO; c.lineWidth = Math.max(1.5, k * 0.04); c.beginPath();
      c.moveTo(...W(m, (s0 + s1) / 2, z0)); c.lineTo(...W(m, (s0 + s1) / 2, z1));
      c.moveTo(...W(m, s0, z0 + (z1 - z0) * 0.68)); c.lineTo(...W(m, s1, z0 + (z1 - z0) * 0.68)); c.stroke();
    } else if (a.t === "puerta_nova") {
      // Marco negro; la hoja de la derecha, de cristal al ácido con la marca; la otra, oscura.
      const medio = (s0 + s1) / 2, tope = a.montante || z1 + 0.6;
      llena(c, cuad(m, s0 - 0.07, s1 + 0.07, 0, tope + 0.07), NEGRO);
      cieloDeTarde(c, m, s0, medio - 0.03, z1 + 0.07, tope);
      cieloDeTarde(c, m, medio + 0.03, s1, z1 + 0.07, tope);
      poli(c, cuad(m, s0, medio - 0.03, 0.04, z1), "#dfe7ea");
      poli(c, cuad(m, s0, medio - 0.03, 0.04, 0.5), "rgba(120,135,140,0.12)");
      poli(c, cuad(m, medio + 0.03, s1, 0.04, z1), "#272c33");
      poli(c, cuad(m, medio + 0.12, s1 - 0.09, 0.14, z1 - 0.1), "rgba(120,140,160,0.16)");
      const an = (medio - s0) * 0.62;
      enPared(c, m, s0 + (medio - s0 - an) / 2, s0 + (medio - s0 + an) / 2, 1.72, (px) => marcaNova(c, 0, 0, px, 0.86 * kz, "#3aa58f", "#1f7f6d"));
      c.strokeStyle = "#8f979c"; c.lineWidth = 2; c.beginPath(); c.moveTo(...W(m, medio + 0.1, 1.05)); c.lineTo(...W(m, medio + 0.3, 1.05)); c.stroke();
    } else if (a.t === "salida") {
      llena(c, cuad(m, s0 - 0.17, s0 + 0.17, z0, z0 + 0.17), "#2f8a55");
      poli(c, cuad(m, s0 - 0.11, s0 + 0.03, z0 + 0.05, z0 + 0.12), "#e8f3ea");
    } else if (a.t === "sin_salida") {
      llena(c, cuad(m, s0 - 0.3, s0 + 0.3, z0, z0 + 0.15), "#c8352c");
      poli(c, cuad(m, s0 - 0.22, s0 + 0.22, z0 + 0.06, z0 + 0.09), "#f4e9e6");
    } else if (a.t === "extintor") {
      const x = m.de[0] + m.u[0] * s0 + m.n[0] * 0.09, y = m.de[1] + m.u[1] * s0 + m.n[1] * 0.09;
      const [sx, sa] = P(x, y, 0.42), [, sb] = P(x, y, 0.92);
      c.fillStyle = "#c62f28"; c.beginPath(); c.roundRect(sx - k * 0.065, sb, k * 0.13, sa - sb, k * 0.04); c.fill();
      c.fillStyle = NEGRO; c.fillRect(sx - k * 0.03, sb - k * 0.06, k * 0.06, k * 0.07);
      llena(c, cuad(m, s0 - 0.07, s0 + 0.07, 1.52, 1.66), "#c62f28");
    } else if (a.t === "cuadro") {
      llena(c, cuad(m, s0, s1, z0, z1), "#d5d5d1");
      poli(c, cuad(m, s0, s1, z0, z1), null, "#b3b3ae", 1);
      llena(c, cuad(m, (s0 + s1) / 2 - 0.07, (s0 + s1) / 2 + 0.07, z0 + 0.12, z0 + 0.26), "#e3c22e");
    } else if (a.t === "logo_nova") {
      // Letras blancas sobre las hojas, con la marca delante, como en la pared de verdad.
      enPared(c, m, s0 - 0.78, s0 + 0.78, z0, (px) => {
        const pm = px / 1.56, al = 0.5 * kz, cuerpo = 0.34 * kz / 0.72;
        for (const [dx, dy, claro, oscuro, tinta] of [[1.5, 1.5, "rgba(10,25,10,0.45)", "rgba(10,25,10,0.45)", "rgba(10,25,10,0.45)"], [0, 0, "#f6f8f4", "#7fcdb9", "#f6f8f4"]]) {
          marcaNova(c, dx, dy - al / 2, 0.36 * pm, al, claro, oscuro);
          c.font = `700 ${cuerpo}px Arial, Helvetica, sans-serif`; c.textAlign = "left"; c.textBaseline = "alphabetic"; c.fillStyle = tinta;
          const ancho = c.measureText("NOVA").width, hueco = 0.46 * pm;
          c.save(); c.translate(dx + hueco, dy + al / 2 - 0.05 * kz); c.scale((px - hueco) / ancho, 1); c.fillText("NOVA", 0, 0); c.restore();
        }
      });
    }
  }

  function sombraDePared(c, m) {
    const a = W(m, m.L / 2, 0), b = P(m.de[0] + m.u[0] * m.L / 2 + m.n[0] * 0.45, m.de[1] + m.u[1] * m.L / 2 + m.n[1] * 0.45);
    const g = c.createLinearGradient(a[0], a[1], b[0], b[1]);
    g.addColorStop(0, "rgba(30,24,18,0.26)"); g.addColorStop(1, "rgba(30,24,18,0)");
    const dentro = (s) => P(m.de[0] + m.u[0] * s + m.n[0] * 0.45, m.de[1] + m.u[1] * s + m.n[1] * 0.45);
    poli(c, [W(m, 0, 0), W(m, m.L, 0), dentro(m.L), dentro(0)], g);
  }

  // ---------- Suelos ----------

  function canto(c, pol) {
    for (let i = 0; i < pol.length; i++) {
      const a = pol[i], b = pol[(i + 1) % pol.length];
      if (b[0] - a[0] + b[1] - a[1] >= 0) continue;              // solo los bordes que miran hacia aquí
      llena(c, [P(...a), P(...b), P(...b, -LOSA), P(...a, -LOSA)], Math.abs(b[0] - a[0]) < Math.abs(b[1] - a[1]) ? "#5d5b57" : "#6e6b66");
    }
  }

  function charco(c, x, y, r, color, alfa) {
    const [sx, sy] = P(x, y);
    c.save(); c.translate(sx, sy); c.scale(1, 0.5);
    const g = c.createRadialGradient(0, 0, 0, 0, 0, r * k * 1.4);
    g.addColorStop(0, `rgba(${color},${alfa})`); g.addColorStop(1, `rgba(${color},0)`);
    c.fillStyle = g; c.fillRect(-r * k * 1.5, -r * k * 1.5, r * k * 3, r * k * 3); c.restore();
  }

  function hormigon(c, pol, casa) {
    llena(c, suelo(pol), "#a9a59d");
    const xs = pol.map((p) => p[0]), ys = pol.map((p) => p[1]);
    const xa = Math.min(...xs), xb = Math.max(...xs), ya = Math.min(...ys), yb = Math.max(...ys);
    c.save(); recorte(c, suelo(pol));
    for (let i = 0, n = Math.round((xb - xa) * (yb - ya) / 2.5); i < n; i++)      // manchas del pulido
      charco(c, xa + azar("mx" + i) * (xb - xa), ya + azar("my" + i) * (yb - ya), 0.35 + azar("mr" + i) * 1.1, i % 2 ? "255,255,250" : "60,55,50", 0.07);
    // Juntas del hormigón: las líneas de pilares y un rombo alrededor de cada uno.
    const libres = casa.pilares.filter((p) => !p.w && !p.bajo);
    c.strokeStyle = "rgba(60,56,50,0.3)"; c.lineWidth = 1; c.beginPath();
    for (const x of new Set(libres.map((p) => p.x))) { c.moveTo(...P(x, ya)); c.lineTo(...P(x, yb)); }
    for (const y of new Set(libres.map((p) => p.y))) { c.moveTo(...P(xa, y)); c.lineTo(...P(xb, y)); }
    for (const p of libres) { const r = 0.8; c.moveTo(...P(p.x - r, p.y)); c.lineTo(...P(p.x, p.y - r)); c.lineTo(...P(p.x + r, p.y)); c.lineTo(...P(p.x, p.y + r)); c.closePath(); }
    c.stroke();
    for (const [x, y] of casa.lamparas) charco(c, x, y, 2.1, "255,224,170", 0.2);                // luz de las lámparas
    for (const m of casa.muros) for (const a of (m.fondo && m.adornos) || []) {                   // brillo del pavés y de la puerta
      if (a.t !== "paves" && a.t !== "puerta_nova") continue;
      const lejos = (s) => P(m.de[0] + m.u[0] * s + m.n[0] * 2.6, m.de[1] + m.u[1] * s + m.n[1] * 2.6);
      const p0 = W(m, (a.s[0] + a.s[1]) / 2, 0), p1 = lejos((a.s[0] + a.s[1]) / 2);
      const g = c.createLinearGradient(p0[0], p0[1], p1[0], p1[1]);
      g.addColorStop(0, "rgba(236,246,250,0.3)"); g.addColorStop(1, "rgba(236,246,250,0)");
      poli(c, [W(m, a.s[0], 0), W(m, a.s[1], 0), lejos(a.s[1] + 0.25), lejos(a.s[0] - 0.25)], g);
    }
    c.restore();
  }

  function damero(c, pol) {
    const xs = pol.map((p) => p[0]), ys = pol.map((p) => p[1]), g = 0.22;
    llena(c, suelo(pol), "#e6e4de");
    c.save(); recorte(c, suelo(pol));
    for (let i = 0, x = Math.min(...xs); x < Math.max(...xs); x += g, i++)
      for (let j = 0, y = Math.min(...ys); y < Math.max(...ys); y += g, j++)
        if ((i + j) % 2) poli(c, [P(x, y), P(x + g, y), P(x + g, y + g), P(x, y + g)], "#26262a");
    c.restore();
  }

  function patio(c, pol) {
    llena(c, suelo(pol), "#716f69");
    const xs = pol.map((p) => p[0]), ys = pol.map((p) => p[1]);
    c.save(); recorte(c, suelo(pol));
    c.strokeStyle = "rgba(30,28,25,0.22)"; c.lineWidth = 1; c.beginPath();
    for (let x = Math.min(...xs); x < Math.max(...xs); x += 0.6) { c.moveTo(...P(x, Math.min(...ys))); c.lineTo(...P(x, Math.max(...ys))); }
    for (let y = Math.min(...ys); y < Math.max(...ys); y += 0.6) { c.moveTo(...P(Math.min(...xs), y)); c.lineTo(...P(Math.max(...xs), y)); }
    c.stroke(); c.restore();
  }

  function alfombra(c, m) {
    const [x0, y0, x1, y1] = m.r, pts = [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)];
    poli(c, pts, m.col, mezcla(m.col, "#000000", 0.25), 1.5);
    if (m.dibujo !== "triangulos") return;
    c.save(); recorte(c, pts);
    const g = 0.2, osc = mezcla(m.col, "#000000", 0.16);
    for (let i = 0, x = x0; x < x1; x += g, i++) for (let j = 0, y = y0; y < y1; y += g, j++)
      poli(c, (i + j) % 2 ? [P(x, y), P(x + g, y), P(x, y + g)] : [P(x + g, y), P(x + g, y + g), P(x, y + g)], osc);
    c.restore();
  }

  // La zona de la noche simulada, marcada en el suelo.
  function zona(c, casa) {
    const ev = casa.evento;
    const T = (x, y) => [ev.esquina[0] + x * ev.eje_x[0] + y * ev.eje_y[0], ev.esquina[1] + x * ev.eje_x[1] + y * ev.eje_y[1]];
    const pan = ([x, y]) => [-(x + y), (y - x) / 2];
    c.save(); recorte(c, suelo(casa.suelos.find((s) => s.tipo === "hormigon").pol));
    c.setLineDash([10, 8]);
    poli(c, [[0, 0], [ev.ancho, 0], [ev.ancho, ev.alto], [0, ev.alto]].map(([x, y]) => P(...T(x, y))), null, "rgba(242,177,52,0.55)", 1.5);
    c.setLineDash([]);
    const bx = pan(ev.eje_x), by = pan(ev.eje_y);
    c.translate(...P(...T(ev.ancho * 0.22, ev.alto - 0.12))); c.transform(bx[0], bx[1], by[0], by[1], 0, 0);
    c.font = `600 ${Math.max(10, k * 0.2)}px ui-monospace, Menlo, Consolas, monospace`; c.fillStyle = "rgba(242,177,52,0.8)";
    c.fillText("ZONA CON CÁMARA", 0, 0);
    c.restore();
  }

  function camara(c, cam) {
    if (!cam) return;
    const [sx, sy] = P(cam.x, cam.y, cam.z);
    c.strokeStyle = "#8a8d90"; c.lineWidth = 2; c.beginPath(); c.moveTo(...P(cam.x + 0.14, cam.y, cam.z + 0.12)); c.lineTo(sx, sy); c.stroke();
    c.fillStyle = "#f4f4f1"; c.beginPath(); c.roundRect(sx - k * 0.09, sy - k * 0.07, k * 0.18, k * 0.13, k * 0.04); c.fill();
    c.fillStyle = "#16181b"; c.beginPath(); c.arc(sx + k * 0.035, sy + k * 0.015, k * 0.04, 0, 7); c.fill();
  }

  function pintarFondo(w, h, dpr, casa) {
    fondo = document.createElement("canvas");
    fondo.width = Math.round(w * dpr); fondo.height = Math.round(h * dpr);
    const c = fondo.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (const s of casa.suelos) if (s.tipo !== "damero") canto(c, s.pol);
    for (const s of casa.suelos) if (s.tipo === "patio") patio(c, s.pol);
    for (const s of casa.suelos) if (s.tipo === "hormigon") hormigon(c, s.pol, casa);
    for (const s of casa.suelos) if (s.tipo === "damero") damero(c, s.pol);
    for (const m of casa.muebles) if (m.t === "alfombra") alfombra(c, m);
    zona(c, casa);
    for (const m of casa.muros) if (m.fondo) sombraDePared(c, m);
    for (const m of casa.muros) if (m.fondo) { tramo(c, m, 0, m.L); for (const a of m.adornos || []) adorno(c, m, a); }
    camara(c, casa.camara);
  }

  // ---------- Lo que tapa o queda tapado: pilares, muebles, paredes de dentro ----------

  // Caja con las tres caras que se ven desde aquí: arriba, la de x0 y la de y1.
  function caja(c, x0, y0, x1, y1, z0, z1, arriba, lado, frente) {
    llena(c, [P(x0, y0, z0), P(x0, y1, z0), P(x0, y1, z1), P(x0, y0, z1)], lado);
    llena(c, [P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], frente);
    llena(c, [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], arriba);
  }
  const cubo = (c, x0, y0, x1, y1, z0, z1, col) => caja(c, x0, y0, x1, y1, z0, z1, mezcla(col, "#ffffff", 0.16), col, mezcla(col, "#000000", 0.2));
  const cajas = (c, piezas, col) => piezas
    .sort((a, b) => a[4] - b[4] || (a[1] + a[3] - a[0] - a[2]) - (b[1] + b[3] - b[0] - b[2]))
    .forEach((p) => cubo(c, ...p.slice(0, 6), p[6] || col));
  const sombra = (c, x0, y0, x1, y1, a = 0.2) => poli(c, [P(x0 - 0.05, y0 - 0.05), P(x1 + 0.05, y0 - 0.05), P(x1 + 0.05, y1 + 0.05), P(x0 - 0.05, y1 + 0.05)], `rgba(22,16,10,${a})`);
  const palo = (c, x, y, z0, x2, y2, z1, col, ancho) => { c.strokeStyle = col; c.lineWidth = ancho; c.lineCap = "round"; c.beginPath(); c.moveTo(...P(x, y, z0)); c.lineTo(...P(x2, y2, z1)); c.stroke(); };
  const disco = (c, x, y, z, r, col) => { const [sx, sy] = P(x, y, z); c.fillStyle = col; c.beginPath(); c.ellipse(sx, sy, r * k * Math.SQRT2, r * k * Math.SQRT2 / 2, 0, 0, 7); c.fill(); };

  // Apunta algo en la lista: su caja en metros (para saber cuánto ocupa en pantalla) y cómo se pinta.
  function pon(lista, [x0, y0, x1, y1, z1], pintar, centro) {
    lista.push({ caja: [x0, y0, x1, y1, z1], prof: centro ?? (y0 + y1) / 2 - (x0 + x1) / 2, pintar });
  }

  function pilar(lista, p, techo) {
    const w = p.w ?? 0.45, d = p.d ?? 0.45, h = p.bajo ? CORTE : techo;
    const x0 = p.x - w / 2, x1 = p.x + w / 2, y0 = p.y - d / 2, y1 = p.y + d / 2;
    pon(lista, [x0, y0, x1, y1, h], (c) => {
      if (!p.bajo) sombra(c, x0, y0, x1, y1, 0.28);
      const col = p.blanco ? "#e6e4de" : HORMIGON;
      caja(c, x0, y0, x1, y1, 0, h, mezcla(col, "#ffffff", 0.2), col, mezcla(col, "#000000", 0.13));
      if (p.bajo) return;
      if (!p.blanco) {                                           // marcas del encofrado
        c.strokeStyle = "rgba(70,64,56,0.2)"; c.lineWidth = 1; c.beginPath();
        for (let z = 0.6; z < h; z += 0.6) { c.moveTo(...P(x0, y0, z)); c.lineTo(...P(x0, y1, z)); c.lineTo(...P(x1, y1, z)); }
        c.stroke();
        for (let i = 0; i < 26; i++) { const cara = i % 2, t = azar(p.x + "t" + i), z = azar(p.y + "z" + i) * h; const [sx, sy] = cara ? P(x0, y0 + t * d, z) : P(x0 + t * w, y1, z); c.fillStyle = i % 3 ? "rgba(60,55,48,0.1)" : "rgba(255,255,250,0.1)"; c.fillRect(sx - 2, sy - 1, 5, 3); }
      } else { llena(c, [P(x0, p.y - 0.1, 1.45), P(x0, p.y + 0.1, 1.45), P(x0, p.y + 0.1, 1.74), P(x0, p.y - 0.1, 1.74)], "#fbfbf8"); }
      if (!p.n) return;
      // El número, pintado con plantilla.
      c.save(); c.translate(...P(x0, p.y, 2.05)); c.transform(1, -0.5, 0, 1, 0, 0);
      c.font = `700 ${0.32 * kz}px "Arial Narrow", Arial, sans-serif`; c.textAlign = "center"; c.textBaseline = "middle";
      c.fillStyle = "rgba(48,44,40,0.75)"; c.fillText(p.n, 0, 0); c.restore();
    });
  }

  // Las paredes que no son del fondo van a trozos, para ordenarlas con la gente y los muebles.
  function trocear(lista, m) {
    const caben = (m.adornos || []).filter((a) => Array.isArray(a.s) && (a.t === "paso" || a.z[1] <= m.h + 0.01));
    const cortes = [...new Set([0, m.L, ...caben.flatMap((a) => a.s)])].sort((a, b) => a - b);
    for (let i = 0; i + 1 < cortes.length; i++) {
      const a = cortes[i], b = cortes[i + 1];
      const n = caben.some((d) => d.s[0] <= a && d.s[1] >= b) ? 1 : Math.ceil((b - a) / 1.2);
      for (let j = 0; j < n; j++) {
        const s0 = a + ((b - a) * j) / n, s1 = a + ((b - a) * (j + 1)) / n;
        const xa = m.de[0] + m.u[0] * s0, ya = m.de[1] + m.u[1] * s0, xb = m.de[0] + m.u[0] * s1, yb = m.de[1] + m.u[1] * s1;
        pon(lista, [Math.min(xa, xb) - 0.2, Math.min(ya, yb) - 0.2, Math.max(xa, xb) + 0.2, Math.max(ya, yb) + 0.2, m.h], (c) => {
          tramo(c, m, s0, s1);
          for (const d of m.adornos || []) {
            const s = Array.isArray(d.s) ? (d.s[0] + d.s[1]) / 2 : d.s, z = Array.isArray(d.z) ? d.z[1] : d.z;
            if (m.cara && d.t !== "paso" && s >= s0 && s < s1 && z <= m.h) adorno(c, m, d);
          }
        });
      }
    }
  }

  function sofa(lista, [x0, y0, x1, y1], hacia, col, m = {}) {
    const alX = hacia === "N" || hacia === "S", largo = alX ? x1 - x0 : y1 - y0, n = Math.max(1, Math.round(largo / 0.75));
    const g = 0.22, b = 0.17;                                   // grosor del respaldo y de los brazos
    for (let i = 0; i < n; i++) {
      const a0 = alX ? x0 + (largo * i) / n : x0, a1 = alX ? x0 + (largo * (i + 1)) / n : x1;
      const b0 = alX ? y0 : y0 + (largo * i) / n, b1 = alX ? y1 : y0 + (largo * (i + 1)) / n;
      pon(lista, [a0, b0, a1, b1, 0.9], (c) => {
        sombra(c, a0, b0, a1, b1);
        if (i === 0) palo(c, x0 + 0.06, y1 - 0.06, 0, x0 + 0.06, y1 - 0.06, 0.14, m.patas || MADERA, 3);
        const piezas = [[a0, b0, a1, b1, 0.13, 0.44]];
        piezas.push([...{ N: [a0, y0, a1, y0 + g], S: [a0, y1 - g, a1, y1], E: [x0, b0, x0 + g, b1], O: [x1 - g, b0, x1, b1] }[hacia], 0.44, 0.84]);
        if (i === 0) piezas.push(alX ? [x0, y0, x0 + b, y1, 0.44, 0.64] : [x0, y0, x1, y0 + b, 0.44, 0.64]);
        if (i === n - 1) piezas.push(alX ? [x1 - b, y0, x1, y1, 0.44, 0.64] : [x0, y1 - b, x1, y1, 0.44, 0.64]);
        cajas(c, piezas, col);
        if (m.retales) {                                        // la butaca de retales
          const cs = ["#4f81bd", "#f2c230", "#6fae7b", "#e8e1d4"], xm = (x0 + x1 - g) / 2, ym = (y0 + y1) / 2;
          [[x0, y0 + b, xm, ym], [xm, y0 + b, x1 - g, ym], [x0, ym, xm, y1 - b], [xm, ym, x1 - g, y1 - b]].forEach(([p, q, r, s], j) => llena(c, [P(p, q, 0.445), P(r, q, 0.445), P(r, s, 0.445), P(p, s, 0.445)], cs[j]));
          llena(c, [P(x1 - g, y0, 0.44), P(x1 - g, ym, 0.44), P(x1 - g, ym, 0.84), P(x1 - g, y0, 0.84)], "#6fae7b");
          llena(c, [P(x1 - g, ym, 0.44), P(x1 - g, y1, 0.44), P(x1 - g, y1, 0.84), P(x1 - g, ym, 0.84)], "#4f81bd");
        } else if (n > 1 && i > 0) {                            // costura entre cojines
          c.strokeStyle = mezcla(col, "#000000", 0.3); c.lineWidth = 1; c.beginPath();
          c.moveTo(...P(a0, b0, 0.44)); c.lineTo(...(alX ? P(a0, b1, 0.44) : P(a1, b0, 0.44))); c.stroke();
        }
      });
    }
  }

  function unaSilla(c, x, y, hacia, col, tipo) {
    const r = 0.21, alto = tipo === "oficina" ? 1.02 : 0.84;
    disco(c, x, y, 0, 0.24, "rgba(22,16,10,0.2)");
    if (tipo === "oficina") { palo(c, x, y, 0.05, x, y, 0.44, "#2a2c2f", 3); for (const [dx, dy] of [[0.24, 0], [-0.24, 0], [0, 0.24], [0, -0.24]]) palo(c, x, y, 0.06, x + dx, y + dy, 0.03, "#2a2c2f", 2.5); }
    else for (const [dx, dy] of [[r, -r], [-r, -r], [r, r], [-r, r]]) palo(c, x + dx * 0.7, y + dy * 0.7, 0.42, x + dx, y + dy, 0, tipo === "eames" ? MADERA : mezcla(col, "#000000", 0.15), 2);
    const resp = { N: [x - r, y - r, x + r, y - r + 0.05], S: [x - r, y + r - 0.05, x + r, y + r], E: [x - r, y - r, x - r + 0.05, y + r], O: [x + r - 0.05, y - r, x + r, y + r] }[hacia];
    cajas(c, [[x - r, y - r, x + r, y + r, 0.42, 0.47], [...resp, 0.47, alto]], col);
  }
  const silla = (lista, m) => pon(lista, [m.x - 0.3, m.y - 0.3, m.x + 0.3, m.y + 0.3, 1.1], (c) => unaSilla(c, m.x, m.y, m.mira, m.tipo === "oficina" ? "#26282b" : m.col, m.tipo));

  function mariposa(lista, m) {
    pon(lista, [m.x - 0.4, m.y - 0.4, m.x + 0.4, m.y + 0.4, 1.0], (c) => {
      const [sx, sy] = P(m.x, m.y);
      disco(c, m.x, m.y, 0, 0.3, "rgba(22,16,10,0.2)");
      c.strokeStyle = "#1b1b1b"; c.lineWidth = 2; c.lineCap = "round";
      c.beginPath(); c.moveTo(sx - k * 0.25, sy); c.lineTo(sx + k * 0.1, sy - kz * 0.85); c.moveTo(sx + k * 0.25, sy); c.lineTo(sx - k * 0.1, sy - kz * 0.85); c.stroke();
      c.fillStyle = m.tela;
      c.beginPath(); c.moveTo(sx - k * 0.22, sy - kz * 0.88); c.quadraticCurveTo(sx, sy - kz * 0.2, sx + k * 0.22, sy - kz * 0.88);
      c.lineTo(sx + k * 0.16, sy - kz * 0.5); c.quadraticCurveTo(sx, sy - kz * 0.25, sx - k * 0.16, sy - kz * 0.5); c.fill();
    });
  }

  function perchero(lista, m) {
    pon(lista, [m.x - 0.3, m.y - 0.3, m.x + 0.3, m.y + 0.3, 1.9], (c) => {
      disco(c, m.x, m.y, 0, 0.17, NEGRO);
      palo(c, m.x, m.y, 0, m.x, m.y, 1.78, NEGRO, 3);
      for (const [d, z] of [[0.14, 1.25], [-0.14, 1.4], [0.12, 1.55], [-0.1, 1.68]]) palo(c, m.x, m.y, z - 0.14, m.x + d * 0.7, m.y - d * 0.7, z + 0.06, NEGRO, 2.5);
    });
  }

  function puf(lista, m) {
    pon(lista, [m.x - 0.45, m.y - 0.45, m.x + 0.45, m.y + 0.45, 0.6], (c) => {
      disco(c, m.x, m.y, 0, 0.42, "rgba(22,16,10,0.25)");
      const [sx, sy] = P(m.x, m.y, 0.2);
      c.fillStyle = "#1c1d1f"; c.beginPath(); c.ellipse(sx, sy, k * 0.48, k * 0.3, 0, 0, 7); c.fill();
      c.fillStyle = "#2c2e31"; c.beginPath(); c.ellipse(sx - k * 0.06, sy - k * 0.1, k * 0.3, k * 0.14, -0.2, 0, 7); c.fill();
    });
  }

  function mesaRedonda(lista, m) {
    const r = m.radio || 0.45;
    pon(lista, [m.x - r, m.y - r, m.x + r, m.y + r, 0.8], (c) => {
      disco(c, m.x, m.y, 0, r * 0.8, "rgba(22,16,10,0.18)");
      for (const a of [0.5, 2.6, 4.7]) palo(c, m.x, m.y, 0.68, m.x + Math.cos(a) * r * 0.75, m.y + Math.sin(a) * r * 0.75, 0, MADERA, 3);
      disco(c, m.x, m.y, 0.69, r, "#c9c8c2"); disco(c, m.x, m.y, 0.72, r, "#f1f0eb");
    });
  }

  function mesaPales(lista, m) {
    const [x0, y0, x1, y1] = m.r;
    pon(lista, [x0, y0, x1, y1, 0.8], (c) => {
      sombra(c, x0, y0, x1, y1);
      cubo(c, x0, y0, x1, y1, 0.07, 0.34, "#e2dccf");
      c.strokeStyle = "#a9a08e"; c.lineWidth = 1.5; c.beginPath();
      for (const z of [0.16, 0.25]) { c.moveTo(...P(x0, y0, z)); c.lineTo(...P(x0, y1, z)); c.lineTo(...P(x1, y1, z)); }
      c.stroke();
      llena(c, [P(x0, y0, 0.36), P(x1, y0, 0.36), P(x1, y1, 0.36), P(x0, y1, 0.36)], "rgba(190,220,228,0.45)");
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, [sx, sy] = P(cx, cy, 0.4);
      for (let i = 0; i < 9; i++) { c.fillStyle = i % 3 ? "#3d7043" : "#b8322a"; c.beginPath(); c.ellipse(sx + Math.cos(i * 0.7) * k * 0.12, sy - k * 0.1 + Math.sin(i * 1.3) * k * 0.06, k * 0.1, k * 0.05, i, 0, 7); c.fill(); }
    });
  }

  // Mesa larga de trabajo: tablero blanco, pantallas en el centro y sillas a los dos lados.
  function banco(lista, m) {
    const [x0, y0, x1, y1] = m.r, alX = x1 - x0 >= y1 - y0, largo = alX ? x1 - x0 : y1 - y0, n = Math.max(1, Math.round(largo / 1.6));
    const tabla = m.madera ? "#c59a66" : "#eceae5";
    for (let i = 0; i < n; i++) {
      const a0 = alX ? x0 + (largo * i) / n : x0, a1 = alX ? x0 + (largo * (i + 1)) / n : x1;
      const b0 = alX ? y0 : y0 + (largo * i) / n, b1 = alX ? y1 : y0 + (largo * (i + 1)) / n;
      const sitios = Math.max(1, Math.round((alX ? a1 - a0 : b1 - b0) / 0.8)), cx = (a0 + a1) / 2, cy = (b0 + b1) / 2;
      const sitio = (j) => (alX ? a0 + ((a1 - a0) * (j + 0.5)) / sitios : b0 + ((b1 - b0) * (j + 0.5)) / sitios);
      const hay = (j, lado) => azar(m.r.join() + i + "," + j + lado) < 0.8;
      pon(lista, [a0 - (alX ? 0 : 0.6), b0 - (alX ? 0.6 : 0), a1 + (alX ? 0 : 0.6), b1 + (alX ? 0.6 : 0), 1.25], (c) => {
        for (let j = 0; j < sitios; j++) if (hay(j, "a")) alX ? unaSilla(c, sitio(j), b0 - 0.32, "S", "#26282b", "oficina") : unaSilla(c, a1 + 0.32, sitio(j), "O", "#26282b", "oficina");
        sombra(c, a0, b0, a1, b1, 0.16);
        for (const [x, y] of [[a1 - 0.05, b0 + 0.05], [a0 + 0.05, b0 + 0.05], [a1 - 0.05, b1 - 0.05], [a0 + 0.05, b1 - 0.05]]) palo(c, x, y, 0, x, y, 0.71, m.madera ? "#2a2c2f" : "#dedcd6", 3);
        cubo(c, a0, b0, a1, b1, 0.71, 0.75, tabla);
        for (let j = sitios - 1; j >= 0; j--) {
          const p = sitio(j), pant = alX ? [p - 0.27, cy - 0.02, p + 0.27, cy + 0.02] : [cx - 0.02, p - 0.27, cx + 0.02, p + 0.27];
          alX ? palo(c, p, cy, 0.75, p, cy, 0.9, "#2a2c2f", 3) : palo(c, cx, p, 0.75, cx, p, 0.9, "#2a2c2f", 3);
          caja(c, ...pant, 0.86, 1.2, "#3a3d42", "#17181b", "#202226");
        }
        for (let j = 0; j < sitios; j++) if (hay(j, "b")) alX ? unaSilla(c, sitio(j), b1 + 0.32, "N", "#26282b", "oficina") : unaSilla(c, a0 - 0.32, sitio(j), "E", "#26282b", "oficina");
      }, cy - cx);
    }
  }

  function mesa(lista, m) {
    const [x0, y0, x1, y1] = m.r, alX = x1 - x0 >= y1 - y0, n = Math.max(1, Math.round((alX ? x1 - x0 : y1 - y0) / 0.75));
    pon(lista, [x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6, 1.1], (c) => {
      const lugar = (j) => (alX ? x0 + ((x1 - x0) * (j + 0.5)) / n : y0 + ((y1 - y0) * (j + 0.5)) / n);
      if (m.sillas) for (let j = 0; j < n; j++) alX ? unaSilla(c, lugar(j), y0 - 0.25, "S", m.sillas) : unaSilla(c, x1 + 0.25, lugar(j), "O", m.sillas);
      sombra(c, x0, y0, x1, y1, 0.16);
      for (const [x, y] of [[x1 - 0.06, y0 + 0.06], [x0 + 0.06, y0 + 0.06], [x1 - 0.06, y1 - 0.06], [x0 + 0.06, y1 - 0.06]]) palo(c, x, y, 0, x, y, m.alto - 0.05, mezcla(m.col, "#000000", 0.25), 3);
      cubo(c, x0, y0, x1, y1, m.alto - 0.05, m.alto, m.col);
      if (m.sillas) for (let j = 0; j < n; j++) alX ? unaSilla(c, lugar(j), y1 + 0.25, "N", m.sillas) : unaSilla(c, x0 - 0.25, lugar(j), "E", m.sillas);
      if (m.taburetes) for (let j = 0; j < n; j++) { const y = lugar(j), x = x0 - 0.3; disco(c, x, y, 0, 0.16, "rgba(22,16,10,0.2)"); palo(c, x, y, 0, x, y, 0.68, "#2a2c2f", 3); disco(c, x, y, 0.7, 0.16, "#2f3134"); }
    }, (y0 + y1) / 2 - (x0 + x1) / 2);
  }

  const MUEBLE = {
    sofa: (l, m) => sofa(l, m.r, m.mira, m.col, m),
    sillon: (l, m) => sofa(l, [m.x - 0.38, m.y - 0.38, m.x + 0.38, m.y + 0.38], m.mira, m.col, m),
    silla, mariposa, perchero, puf, banco, mesa, mesa_redonda: mesaRedonda, mesa_pales: mesaPales, mesa_comida: mesaComida,
    cabina: (l, m) => pon(l, [...m.r, 2.2], (c) => {
      const [x0, y0, x1, y1] = m.r;
      sombra(c, x0, y0, x1, y1); cubo(c, x0, y0, x1, y1, 0, 2.2, "#8d9093");
      llena(c, [P(x0, y0 + 0.12, 0.05), P(x0, y1 - 0.12, 0.05), P(x0, y1 - 0.12, 2.05), P(x0, y0 + 0.12, 2.05)], "rgba(190,215,222,0.35)");
    }),
    encimera: (l, m) => pon(l, [...m.r, 0.95], (c) => { const [x0, y0, x1, y1] = m.r; cubo(c, x0, y0, x1, y1, 0, 0.86, "#e9e8e3"); cubo(c, x0, y0, x1, y1, 0.86, 0.9, "#b98f5c"); }),
    nevera: (l, m) => pon(l, [...m.r, 1.9], (c) => { const [x0, y0, x1, y1] = m.r; cubo(c, x0, y0, x1, y1, 0, 1.85, "#a8adb2"); palo(c, x0, (y0 + y1) / 2, 0.05, x0, (y0 + y1) / 2, 1.8, "#7d8287", 1.5); }),
  };

  // La mesa de la comida, con las paellas: donde el simulador pone la barra.
  function mesaComida(lista, m) {
    const [x0, y0, x1, y1] = m.r;
    const alX = x1 - x0 >= y1 - y0, largo = alX ? x1 - x0 : y1 - y0, n = Math.ceil(largo / 0.7), alto = 0.92;
    for (let i = 0; i < n; i++) {
      const a0 = alX ? x0 + (largo * i) / n : x0, a1 = alX ? x0 + (largo * (i + 1)) / n : x1;
      const b0 = alX ? y0 : y0 + (largo * i) / n, b1 = alX ? y1 : y0 + (largo * (i + 1)) / n;
      pon(lista, [a0, b0, a1, b1, 1.1], (c) => {
        sombra(c, a0, b0, a1, b1, 0.16);
        if (i === 0 || i === n - 1) { const x = i ? a1 - 0.06 : a0 + 0.06, y = alX ? b1 - 0.06 : i ? b1 - 0.06 : b0 + 0.06; palo(c, alX ? x : a0 + 0.06, y, 0, alX ? x : a0 + 0.06, y, alto - 0.05, "#c8a77d", 3); }
        cubo(c, a0, b0, a1, b1, alto - 0.05, alto, "#d8b68a");
        if (i % 2) return;
        const cx = (a0 + a1) / 2, cy = (b0 + b1) / 2, [sx, sy] = P(cx, cy, alto + 0.02);          // paellas
        const r = Math.min(0.23, (alX ? y1 - y0 : x1 - x0) * 0.46);
        disco(c, cx, cy, alto + 0.01, r, "#1f1f21"); disco(c, cx, cy, alto + 0.02, r * 0.83, i % 4 ? "#d9a441" : "#c98a35");
        for (let j = 0; j < 7; j++) { c.fillStyle = j % 2 ? "#b8322a" : "#5f7b4b"; c.fillRect(sx + Math.cos(j * 2.1) * k * r * 0.7, sy + Math.sin(j * 2.1) * k * r * 0.35, 2.5, 2.5); }
        c.fillStyle = "#b8322a"; c.fillRect(sx - k * r * 1.62, sy - 2, k * 0.05, 4); c.fillRect(sx + k * r * 1.4, sy - 2, k * 0.05, 4);
      });
    }
  }

  // Lámpara negra de campana, colgada del techo.
  function lampara(lista, x, y, techo) {
    pon(lista, [x - 0.35, y - 0.35, x + 0.35, y + 0.35, techo], (c) => {
      const [sx, sy] = P(x, y, 2.45), [, ty] = P(x, y, techo);
      c.strokeStyle = "#1c1c1c"; c.lineWidth = 1; c.beginPath(); c.moveTo(sx, ty); c.lineTo(sx, sy - k * 0.2); c.stroke();
      const g = c.createRadialGradient(sx, sy + k * 0.1, 0, sx, sy + k * 0.1, k * 0.42);
      g.addColorStop(0, "rgba(255,226,160,0.5)"); g.addColorStop(1, "rgba(255,226,160,0)");
      c.fillStyle = g; c.fillRect(sx - k * 0.45, sy - k * 0.1, k * 0.9, k * 0.62);
      c.fillStyle = "#232426";
      c.beginPath(); c.moveTo(sx - k * 0.07, sy - k * 0.2); c.lineTo(sx + k * 0.07, sy - k * 0.2); c.lineTo(sx + k * 0.1, sy - k * 0.08);
      c.quadraticCurveTo(sx + k * 0.22, sy - k * 0.04, sx + k * 0.24, sy + k * 0.06); c.lineTo(sx - k * 0.24, sy + k * 0.06);
      c.quadraticCurveTo(sx - k * 0.22, sy - k * 0.04, sx - k * 0.1, sy - k * 0.08); c.fill();
      c.fillStyle = "#17181a"; c.beginPath(); c.ellipse(sx, sy + k * 0.06, k * 0.24, k * 0.055, 0, 0, 7); c.fill();
      c.strokeStyle = "#ffdc9a"; c.lineWidth = 1.5; c.beginPath(); c.ellipse(sx, sy + k * 0.06, k * 0.2, k * 0.035, 0, 0.15, Math.PI - 0.15); c.stroke();
    }, y - x);
  }

  // Conducto de chapa en espiral, cerca del techo.
  function conducto(lista, d, techo) {
    const largo = Math.hypot(d.a[0] - d.de[0], d.a[1] - d.de[1]), n = Math.ceil(largo / 1.2), r = d.r;
    const en = (t) => [d.de[0] + (d.a[0] - d.de[0]) * t, d.de[1] + (d.a[1] - d.de[1]) * t];
    for (let i = 0; i < n; i++) {
      const A = en(i / n), B = en((i + 1) / n);
      pon(lista, [Math.min(A[0], B[0]) - r, Math.min(A[1], B[1]) - r, Math.max(A[0], B[0]) + r, Math.max(A[1], B[1]) + r, techo], (c) => {
        let p0 = P(...A, d.z), p1 = P(...B, d.z);
        if (p1[0] < p0[0]) [p0, p1] = [p1, p0];
        const lp = p1[0] - p0[0], al = r * k * 0.95;
        if (i % 2 === 0) { const [mx, my] = P(...en((i + 0.5) / n), d.z + r), [, ty] = P(...en((i + 0.5) / n), techo); c.strokeStyle = "#6d7074"; c.lineWidth = 1; c.beginPath(); c.moveTo(mx, my); c.lineTo(mx, ty); c.stroke(); }
        c.save(); c.translate(p0[0], p0[1]); c.transform(1, (p1[1] - p0[1]) / lp, 0, 1, 0, 0);
        const g = c.createLinearGradient(0, -al, 0, al); g.addColorStop(0, "#f1f3f4"); g.addColorStop(0.45, "#b9bec2"); g.addColorStop(1, "#7f858a");
        c.fillStyle = g; c.fillRect(-0.5, -al, lp + 1, al * 2);
        c.strokeStyle = "rgba(80,86,92,0.45)"; c.lineWidth = 1; c.beginPath();
        for (let x = (i * 7) % 5; x < lp; x += k * 0.3) { c.moveTo(x, -al); c.quadraticCurveTo(x + al * 0.5, 0, x, al); }
        c.stroke();
        if (d.toberas && i >= n / 2 && i < n - 1) { c.fillStyle = "#3b3f44"; for (let x = k * 0.15; x < lp; x += k * 0.26) { c.beginPath(); c.arc(x, al * 0.25, k * 0.045, 0, 7); c.fill(); } }
        c.restore();
      }, (A[1] + B[1]) / 2 - (A[0] + B[0]) / 2);
    }
  }

  // Cada cosa se pinta una vez en su propio lienzo; en cada fotograma solo se copia.
  function aSprite(o, w, h, dpr) {
    const [x0, y0, x1, y1, z1] = o.caja;
    let a = Infinity, b = -Infinity, t = Infinity, d = -Infinity;
    for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [-0.05, z1]) {
      const [sx, sy] = P(x, y, z);
      a = Math.min(a, sx); b = Math.max(b, sx); t = Math.min(t, sy); d = Math.max(d, sy);
    }
    a -= 8; b += 8; t -= 8; d += 8;
    if (b < 0 || a > w || d < 0 || t > h) return null;            // fuera del lienzo
    a = Math.floor(a * dpr) / dpr; t = Math.floor(t * dpr) / dpr;
    const img = document.createElement("canvas");
    img.width = Math.ceil((b - a) * dpr); img.height = Math.ceil((d - t) * dpr);
    const c = img.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, -a * dpr, -t * dpr);
    o.pintar(c);
    return { prof: o.prof, img, x: a, y: t, w: img.width / dpr, h: img.height / dpr };
  }

  function construir(casa, w, h, dpr) {
    const lista = [];
    for (const m of casa.muros) if (!m.fondo) trocear(lista, m);
    for (const p of casa.pilares) pilar(lista, p, casa.techo);
    for (const m of casa.muebles) MUEBLE[m.t]?.(lista, m);
    for (const [x, y] of casa.lamparas) lampara(lista, x, y, casa.techo);
    for (const d of casa.conductos) conducto(lista, d, casa.techo);
    return lista.map((o) => aSprite(o, w, h, dpr)).filter(Boolean);
  }

  // ---------- Personas ----------

  // Una persona. a: ángulo hacia donde mira (en el suelo). f: datos del kit o null si no tiene nombre.
  function persona(c, p, f, a, fase, gesto, marca) {
    const [sx, sy] = P(p.x, p.y);
    const h = hash(p.persona || p.pista);
    const gris = !f;
    const mujer = f?.genero === "Mujer";
    const piel = gris ? "#8b8a84" : PIEL[h % PIEL.length];
    const edad = f?.edad || "";
    let pelo = gris ? "#6f6e69" : PELO[(h >> 3) % PELO.length];
    if (edad === "55+") pelo = "#d3d0ca"; else if (edad === "45-54" && h % 3 === 0) pelo = "#a9a59e";
    const ropa = gris ? "#74736d" : ROPA[f.area] || "#5b6470";
    const chaqueta = !gris && CHAQUETA.has(f.seniority);
    const torso = chaqueta ? mezcla(ropa, "#16181c", 0.55) : ropa;
    const pant = gris ? "#5f5e59" : PANTALON[(h >> 5) % PANTALON.length];
    const largo = mujer ? h % 4 !== 0 : h % 9 === 0;
    const falda = mujer && (h >> 7) % 3 === 0;

    // Hacia dónde mira, en pantalla.
    const fx = -(Math.cos(a) + Math.sin(a)), fy = (Math.sin(a) - Math.cos(a)) / 2;
    const deEspaldas = fy < -0.05, lado = Math.sign(fx) || 1;
    const esc = (m) => m * k, alt = (m) => m * kz;
    const ancho = mujer ? 0.36 : 0.42;

    // Sombra y marca en el suelo.
    c.fillStyle = "rgba(25,15,8,0.32)"; c.beginPath(); c.ellipse(sx, sy, esc(0.3), esc(0.15), 0, 0, 7); c.fill();
    if (marca) {
      c.strokeStyle = marca; c.lineWidth = 3; c.beginPath(); c.ellipse(sx, sy, esc(0.42), esc(0.21), 0, 0, 7); c.stroke();
      c.globalAlpha = 0.25; c.fillStyle = marca; c.fill(); c.globalAlpha = 1;
    }

    // Piernas (o falda) con zancada si anda.
    const zan = Math.sin(fase) * 0.11;
    const cadera = alt(0.88);
    c.lineCap = "round";
    for (const s of [-1, 1]) {
      const pie = s * zan * lado;
      c.strokeStyle = pant; c.lineWidth = esc(0.13);
      c.beginPath(); c.moveTo(sx + s * esc(0.08), sy - cadera); c.lineTo(sx + s * esc(0.08) + esc(pie), sy - alt(0.06)); c.stroke();
      c.fillStyle = mujer ? "#3a2c2a" : "#24201d";
      c.beginPath(); c.ellipse(sx + s * esc(0.08) + esc(pie) + lado * esc(0.03), sy - alt(0.03), esc(0.08), esc(0.045), 0, 0, 7); c.fill();
    }
    if (falda) {
      c.fillStyle = mezcla(torso, "#000000", 0.25);
      c.beginPath(); c.moveTo(sx - esc(ancho / 2), sy - alt(0.95)); c.lineTo(sx + esc(ancho / 2), sy - alt(0.95));
      c.lineTo(sx + esc(0.25), sy - alt(0.5)); c.lineTo(sx - esc(0.25), sy - alt(0.5)); c.fill();
    }

    // Pelo largo por detrás del cuerpo.
    const cabeza = alt(1.6), rc = esc(0.12);
    if (largo && !deEspaldas) { c.fillStyle = pelo; c.beginPath(); c.roundRect(sx - rc * 1.05, sy - cabeza - rc * 0.4, rc * 2.1, rc * 2.3, rc * 0.6); c.fill(); }

    // Torso con un lado en sombra.
    const t0 = alt(1.44), t1 = alt(0.86);
    c.fillStyle = torso; c.beginPath(); c.roundRect(sx - esc(ancho / 2), sy - t0, esc(ancho), t0 - t1, esc(0.08)); c.fill();
    c.fillStyle = "rgba(0,0,0,0.18)"; c.beginPath(); c.roundRect(sx + esc(ancho / 2) * 0.35, sy - t0, esc(ancho / 2) * 0.65, t0 - t1, esc(0.06)); c.fill();
    if (chaqueta && !deEspaldas) {
      c.fillStyle = mezcla(ropa, "#ffffff", 0.75);
      c.beginPath(); c.moveTo(sx - esc(0.07), sy - t0); c.lineTo(sx + esc(0.07), sy - t0); c.lineTo(sx, sy - alt(1.18)); c.fill();
    }
    if (!chaqueta && !deEspaldas && !gris) { c.fillStyle = "rgba(0,0,0,0.12)"; c.beginPath(); c.ellipse(sx, sy - t0 + 2, esc(0.07), esc(0.035), 0, 0, 7); c.fill(); }

    // Brazos: uno se mueve de vez en cuando si está en corrillo.
    c.lineWidth = esc(0.095); c.strokeStyle = torso;
    for (const s of [-1, 1]) {
      const hombro = [sx + s * esc(ancho / 2 - 0.02), sy - alt(1.38)];
      const sube = s === lado ? gesto : 0;
      const balanceo = -s * zan * 0.8 * lado;
      const mano = [hombro[0] + s * esc(0.05) + esc(balanceo) + (sube ? lado * esc(0.12) * sube : 0), sy - alt(0.9 + 0.28 * sube)];
      c.beginPath(); c.moveTo(...hombro); c.lineTo(...mano); c.stroke();
      c.fillStyle = piel; c.beginPath(); c.arc(mano[0], mano[1], esc(0.05), 0, 7); c.fill();
    }

    // Cuello y cabeza.
    c.fillStyle = mezcla(piel, "#000000", 0.12); c.fillRect(sx - esc(0.045), sy - alt(1.5), esc(0.09), alt(0.08));
    c.fillStyle = piel; c.beginPath(); c.arc(sx, sy - cabeza, rc, 0, 7); c.fill();
    c.fillStyle = pelo;
    if (deEspaldas) {
      c.beginPath(); c.arc(sx, sy - cabeza - rc * 0.05, rc * 1.03, 0, 7); c.fill();
      if (largo) { c.beginPath(); c.roundRect(sx - rc * 1.05, sy - cabeza, rc * 2.1, rc * 1.9, rc * 0.5); c.fill(); }
    } else {
      c.beginPath(); c.arc(sx, sy - cabeza - rc * 0.08, rc * 1.04, Math.PI * 1.02, Math.PI * 1.98); c.fill();
      c.beginPath(); c.ellipse(sx - lado * rc * 0.2, sy - cabeza - rc * 0.45, rc * 0.85, rc * 0.45, 0, 0, 7); c.fill();
      if (!gris) {   // ojos, hacia el lado al que mira
        c.fillStyle = "#1c1612";
        const ex = sx + lado * rc * 0.28 * Math.min(1, Math.abs(fx) + 0.2);
        c.fillRect(ex - rc * 0.38, sy - cabeza + rc * 0.02, rc * 0.17, rc * 0.17);
        c.fillRect(ex + rc * 0.22, sy - cabeza + rc * 0.02, rc * 0.17, rc * 0.17);
      }
    }
  }

  function etiqueta(c, p, f, color, grande) {
    const [sx, sy] = P(p.x, p.y);
    const top = sy - kz * 1.9;
    c.textAlign = "center"; c.textBaseline = "alphabetic";
    c.font = `${grande ? 600 : 500} ${grande ? 19 : 13}px ${letra}`;
    const nombre = f?.nombre || p.nombre;
    const lin2 = grande && f ? [f.rol, f.empresa].filter(Boolean).join(" · ") : "";
    const w1 = c.measureText(nombre).width;
    c.font = `400 13px ${letra}`; const w2 = lin2 ? c.measureText(lin2).width : 0;
    const w = Math.max(w1, w2) + 16, hh = grande ? (lin2 ? 46 : 28) : 22;
    c.fillStyle = grande ? "rgba(17,18,16,0.92)" : "rgba(17,18,16,0.62)";
    c.beginPath(); c.roundRect(sx - w / 2, top - hh, w, hh, 3); c.fill();
    if (grande) { c.fillStyle = color; c.fillRect(sx - w / 2, top - hh, 3, hh); }
    c.beginPath(); c.moveTo(sx - 5, top); c.lineTo(sx + 5, top); c.lineTo(sx, top + 6); c.fill();
    c.font = `${grande ? 600 : 500} ${grande ? 19 : 13}px ${letra}`;
    c.fillStyle = grande ? color : "#e9e6dc";
    c.fillText(nombre, sx, top - hh + (grande ? 22 : 16));
    if (lin2) { c.font = `400 13px ${letra}`; c.fillStyle = "#b9b6ab"; c.fillText(lin2, sx, top - 10); }
  }

  // s: { casa, encuadre, pts, grupos: [{miembros, al, conAB}], A, B, rastro, figuras, dpr }
  function pintar(c, w, h, s) {
    const casa = s.casa, clv = [w, h, s.dpr, s.encuadre].join();
    if (clv !== clave) {
      clave = clv;
      letra = getComputedStyle(document.body).getPropertyValue("--letra") || "sans-serif";
      preparar(casa); medir(w, h, casa, casa.encuadres[s.encuadre] || casa.encuadres.zona);
      pintarFondo(w, h, s.dpr, casa); fijos = construir(casa, w, h, s.dpr);
    }
    c.fillStyle = "#111210"; c.fillRect(0, 0, w, h);
    c.drawImage(fondo, 0, 0, w, h);
    const ahora = performance.now();

    // Corrillos en el suelo.
    const centroDe = new Map();
    for (const g of s.grupos) {
      const ms = g.miembros;
      const cx = ms.reduce((t, p) => t + p.x, 0) / ms.length, cy = ms.reduce((t, p) => t + p.y, 0) / ms.length;
      ms.forEach((p) => centroDe.set(p.pista, [cx, cy]));
      const r = Math.max(...ms.map((p) => Math.hypot(p.x - cx, p.y - cy))) + 0.34;
      const [sx, sy] = P(cx, cy);
      c.beginPath(); c.ellipse(sx, sy, r * k * Math.SQRT2, r * k * Math.SQRT2 / 2, 0, 0, 7);
      c.fillStyle = `rgba(242,177,52,${(g.conAB ? 0.2 : 0.13) * g.al})`; c.fill();
      c.setLineDash(g.conAB ? [] : [8, 6]);
      c.strokeStyle = `rgba(242,177,52,${(g.conAB ? 0.95 : 0.7) * g.al})`; c.lineWidth = g.conAB ? 3 : 2; c.stroke();
      c.setLineDash([]);
    }

    // Rastro de los dos que seguimos, en el suelo.
    for (const [id, rgb] of [[s.A, "242,177,52"], [s.B, "111,195,178"]]) {
      const r = s.rastro[id] || [];
      c.lineWidth = 3;
      for (let i = 1; i < r.length; i++) {
        c.strokeStyle = `rgba(${rgb},${0.05 + 0.5 * (i / r.length)})`;
        c.beginPath(); c.moveTo(...P(r[i - 1].x, r[i - 1].y)); c.lineTo(...P(r[i].x, r[i].y)); c.stroke();
      }
    }

    // Personas, muebles y paredes de dentro, de atrás hacia delante.
    const cosas = fijos.slice();
    for (const p of s.pts) {
      const centro = centroDe.get(p.pista);
      let a = mira.get(p.pista) ?? (hash(p.pista) % 628) / 100;
      if (centro && Math.hypot(centro[0] - p.x, centro[1] - p.y) > 0.05) a = Math.atan2(centro[1] - p.y, centro[0] - p.x);
      else if (p.vel > 0.25 && p.dx !== undefined) a = Math.atan2(p.dy, p.dx);
      mira.set(p.pista, a);
      const anda = p.vel > 0.25 && !centro;
      const fase = anda ? (paso.get(p.pista) || 0) + 0.32 : 0;
      paso.set(p.pista, fase);
      const hs = hash(p.persona || p.pista);
      const gesto = centro ? Math.max(0, Math.sin(ahora / 900 + (hs % 100)) - 0.55) * 2.2 : 0;
      const f = p.persona ? s.figuras[p.persona] || { nombre: p.nombre } : null;
      const marca = p.persona === s.A ? "#f2b134" : p.persona === s.B ? "#6fc3b2" : null;
      cosas.push({ prof: p.y - p.x, pintar: (cc) => persona(cc, p, f, a, fase, Math.min(1, gesto), marca) });
    }
    cosas.sort((u, v) => u.prof - v.prof);
    for (const o of cosas) o.img ? c.drawImage(o.img, o.x, o.y, o.w, o.h) : o.pintar(c);

    // Nombres encima de todo, para que se lean. Con la casa entera, solo los de los dos que seguimos.
    const dest = [];
    for (const p of s.pts.slice().sort((u, v) => u.y - u.x - (v.y - v.x))) {
      if (!p.persona) continue;
      if (p.persona === s.A || p.persona === s.B) { dest.push(p); continue; }
      if (s.encuadre !== "casa") etiqueta(c, p, s.figuras[p.persona], null, false);
    }
    for (const p of dest) etiqueta(c, p, s.figuras[p.persona], p.persona === s.A ? "#f2b134" : "#6fc3b2", true);
  }

  return { pintar };
})();
