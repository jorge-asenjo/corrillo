// Vista isométrica de la sala: suelo, paredes, barra y personas dibujadas como figuras.
// Todo en canvas 2D, sin librerías. Las coordenadas de entrada son metros sobre el suelo.
// Las figuras no salen de ninguna imagen de nadie: el aspecto lo ponen el kit (género, edad, área,
// cargo) y un sorteo fijo por persona. Quien no tiene nombre es una silueta gris.

const ISO = (() => {
  const ALTO_PARED = 3.1, LOSA = 0.22;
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
  const MADERA = ["#a87d55", "#a27650", "#ad8259", "#9c7250", "#b1885f", "#a47a54"];

  let k = 80, kz = 72, ox = 0, oy = 0, fondo = null, clave = "", fijos = null;
  const mira = new Map();      // pista -> ángulo hacia donde mira
  const paso = new Map();      // pista -> fase de la zancada

  const hash = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const P = (x, y, z = 0) => [ox + (x - y) * k, oy + (x + y) * k * 0.5 - z * kz];
  const poli = (c, pts, relleno, trazo, ancho = 1) => {
    c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath();
    if (relleno) { c.fillStyle = relleno; c.fill(); }
    if (trazo) { c.strokeStyle = trazo; c.lineWidth = ancho; c.stroke(); }
  };
  const mezcla = (a, b, t) => {
    const n = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const [x, y] = [n(a), n(b)];
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, "0")).join("");
  };

  // La sala es la zona de entrada de la Nova House. La zona de la cámara (sala.ancho × sala.alto, la
  // del simulador) va dentro, con margen alrededor para muebles donde nadie del simulador pisa.
  const M = { izq: 1.5, fondo: 1.8, der: 0.6, frente: 1.0 };

  function medir(w, h, sala) {
    const W = sala.ancho, D = sala.alto;
    const x0 = -M.izq, x1 = W + M.der, y0 = -M.fondo, y1 = D + M.frente;
    const anchoU = (x1 - y0) - (x0 - y1);                      // en unidades de k
    const altoU = ((x1 + y1) - (x0 + y0)) * 0.5;
    k = Math.min((w - 40) / anchoU, (h - 30) / (altoU + (ALTO_PARED + LOSA) * 0.9));
    kz = k * 0.9;
    ox = 20 + (w - 40 - anchoU * k) / 2 - (x0 - y1) * k;
    oy = 15 + (h - 30 - (altoU * k + (ALTO_PARED + LOSA) * kz)) / 2 + ALTO_PARED * kz - (x0 + y0) * 0.5 * k;
  }

  // Caja con las tres caras que se ven: arriba, la de delante (y1) y la de la derecha (x1).
  function caja(c, x0, y0, x1, y1, z0, z1, arriba, delante, lado) {
    poli(c, [P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], lado);
    poli(c, [P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], delante);
    poli(c, [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], arriba);
  }

  function ladrillo(c, cara, a, b, z0, z1) {
    // cara "y": pared del fondo (y fija) de x=a a x=b; cara "x": pared izquierda (x fija) de y=a a y=b.
    const pos = (u, z) => (cara.eje === "y" ? P(u, cara.v, z) : P(cara.v, u, z));
    poli(c, [pos(a, z0), pos(b, z0), pos(b, z1), pos(a, z1)], "#6f6a62");
    const hl = 0.075, ll = 0.24;
    for (let f = 0, z = z0; z < z1 - 0.01; f++, z += hl) {
      for (let u = a - (f % 2) * ll * 0.5; u < b; u += ll) {
        const u0 = Math.max(a, u + 0.012), u1 = Math.min(b, u + ll - 0.012);
        if (u1 <= u0) continue;
        const n = hash(f * 131 + Math.round(u * 100));
        const col = ["#8f4a34", "#9a553c", "#83432f", "#a3604a", "#7c3f2c", "#94503a", "#b07257"][n % 7];
        poli(c, [pos(u0, z + 0.01), pos(u1, z + 0.01), pos(u1, Math.min(z1, z + hl - 0.008)), pos(u0, Math.min(z1, z + hl - 0.008))], col);
      }
    }
  }

  function sofa(c, x0, y0, x1, y1, col, patas = "#b58b5e") {
    const osc = mezcla(col, "#000000", 0.25), clar = mezcla(col, "#ffffff", 0.12);
    for (const [px, py] of [[x0 + 0.08, y1 - 0.08], [x1 - 0.08, y1 - 0.08]]) { const [sx, sy] = P(px, py); c.fillStyle = patas; c.fillRect(sx - 2, sy - kz * 0.12, 4, kz * 0.12); }
    caja(c, x0, y0, x1, y1, 0.12, 0.42, clar, col, osc);              // asiento
    caja(c, x0, y0, x1, y0 + 0.22, 0.42, 0.82, clar, col, osc);       // respaldo
    caja(c, x0, y0, x0 + 0.18, y1, 0.42, 0.62, clar, col, osc);       // brazos
    caja(c, x1 - 0.18, y0, x1, y1, 0.42, 0.62, clar, col, osc);
    const n = Math.max(2, Math.round((x1 - x0) / 0.6));
    c.strokeStyle = osc; c.lineWidth = 1;
    for (let i = 1; i < n; i++) { const x = x0 + ((x1 - x0) * i) / n; c.beginPath(); c.moveTo(...P(x, y0 + 0.22, 0.42)); c.lineTo(...P(x, y1, 0.42)); c.stroke(); }
  }

  function mariposa(c, x, y, tela) {
    const [sx, sy] = P(x, y);
    c.strokeStyle = "#1b1b1b"; c.lineWidth = 2;
    c.beginPath(); c.moveTo(sx - k * 0.25, sy); c.lineTo(sx + k * 0.1, sy - kz * 0.85); c.moveTo(sx + k * 0.25, sy); c.lineTo(sx - k * 0.1, sy - kz * 0.85); c.stroke();
    c.fillStyle = tela;
    c.beginPath(); c.moveTo(sx - k * 0.22, sy - kz * 0.88); c.quadraticCurveTo(sx, sy - kz * 0.2, sx + k * 0.22, sy - kz * 0.88);
    c.lineTo(sx + k * 0.16, sy - kz * 0.5); c.quadraticCurveTo(sx, sy - kz * 0.25, sx - k * 0.16, sy - kz * 0.5); c.fill();
  }

  function lampara(c, x, y, z) {
    const [sx, sy] = P(x, y, z), [, ty] = P(x, y, ALTO_PARED);
    c.strokeStyle = "#1c1c1c"; c.lineWidth = 1; c.beginPath(); c.moveTo(sx, ty); c.lineTo(sx, sy - k * 0.2); c.stroke();
    c.fillStyle = "#2b2c2e";
    c.beginPath(); c.moveTo(sx - k * 0.07, sy - k * 0.2); c.lineTo(sx + k * 0.07, sy - k * 0.2); c.lineTo(sx + k * 0.1, sy - k * 0.08);
    c.quadraticCurveTo(sx + k * 0.22, sy - k * 0.04, sx + k * 0.24, sy + k * 0.06); c.lineTo(sx - k * 0.24, sy + k * 0.06);
    c.quadraticCurveTo(sx - k * 0.22, sy - k * 0.04, sx - k * 0.1, sy - k * 0.08); c.fill();
    c.fillStyle = "#ffe3a8"; c.beginPath(); c.ellipse(sx, sy + k * 0.06, k * 0.22, k * 0.04, 0, 0, 7); c.fill();
  }

  function pintarFondo(w, h, dpr, sala) {
    const W = sala.ancho, D = sala.alto, H = ALTO_PARED;
    const X0 = -M.izq, X1 = W + M.der, Y0 = -M.fondo, Y1 = D + M.frente;
    fondo = document.createElement("canvas");
    fondo.width = w * dpr; fondo.height = h * dpr;
    const c = fondo.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Losa vista de canto y suelo de hormigón pulido.
    poli(c, [P(X1, Y0), P(X1, Y1), P(X1, Y1, -LOSA), P(X1, Y0, -LOSA)], "#5d5b57");
    poli(c, [P(X0, Y1), P(X1, Y1), P(X1, Y1, -LOSA), P(X0, Y1, -LOSA)], "#6e6b66");
    poli(c, [P(X0, Y0), P(X1, Y0), P(X1, Y1), P(X0, Y1)], "#a9a59d");
    c.save(); poli(c, [P(X0, Y0), P(X1, Y0), P(X1, Y1), P(X0, Y1)]); c.clip();
    for (let i = 0; i < 70; i++) {     // manchas del hormigón
      const [sx, sy] = P(X0 + ((hash(i * 17) % 1000) / 1000) * (X1 - X0), Y0 + ((hash(i * 29) % 1000) / 1000) * (Y1 - Y0));
      const r = k * (0.4 + (hash(i * 7) % 100) / 60);
      const g = c.createRadialGradient(sx, sy, 0, sx, sy, r);
      const claro = i % 2 ? "255,255,250" : "60,55,50";
      g.addColorStop(0, `rgba(${claro},0.07)`); g.addColorStop(1, `rgba(${claro},0)`);
      c.fillStyle = g; c.fillRect(sx - r, sy - r, 2 * r, 2 * r);
    }
    c.strokeStyle = "rgba(60,56,50,0.35)"; c.lineWidth = 1;           // juntas de dilatación en diagonal
    for (let d = -8; d < 22; d += 3.2) { c.beginPath(); c.moveTo(...P(X0, d - X0 + Y0)); c.lineTo(...P(d - Y1 + X0 + (Y1 - Y0), Y1)); c.stroke(); }
    for (let d = -10; d < 20; d += 4.1) { c.beginPath(); c.moveTo(...P(d, Y0)); c.lineTo(...P(d - 5, Y1)); c.stroke(); }
    // Luz de las lámparas y reflejo del suelo pulido.
    for (const [x, y, r, a] of [[2.6, 1.2, 2.4, 0.22], [6.8, 1.0, 2.4, 0.22], [3, 4.4, 2.6, 0.16], [7.6, 4, 2.6, 0.16], [-0.6, 3, 1.6, 0.18]]) {
      const [sx, sy] = P(x, y);
      c.save(); c.translate(sx, sy); c.scale(1, 0.5);
      const g = c.createRadialGradient(0, 0, 0, 0, 0, r * k * 1.3);
      g.addColorStop(0, `rgba(255,225,170,${a})`); g.addColorStop(1, "rgba(255,225,170,0)");
      c.fillStyle = g; c.fillRect(-r * k * 1.4, -r * k * 1.4, r * k * 2.8, r * k * 2.8); c.restore();
    }
    c.restore();

    // Paredes: blanco arriba, ladrillo visto abajo; en la parte derecha del fondo, ladrillo entero.
    poli(c, [P(X0, Y0), P(X1, Y0), P(X1, Y0, H), P(X0, Y0, H)], "#e9e7e2");
    poli(c, [P(X0, Y0), P(X0, Y1), P(X0, Y1, H), P(X0, Y0, H)], "#d6d3cc");
    const xLad = 5.2;
    ladrillo(c, { eje: "y", v: Y0 }, X0, xLad, 0, 1.2);
    ladrillo(c, { eje: "y", v: Y0 }, xLad, X1, 0, H - 0.2);
    ladrillo(c, { eje: "x", v: X0 }, 3.9, Y1, 0, 1.2);
    // Ventanas de pavés en la parte blanca y de marco negro en la de ladrillo.
    for (const [a, b] of [[-0.6, 0.6], [2.4, 3.3]]) {
      poli(c, [P(a, Y0, 1.3), P(b, Y0, 1.3), P(b, Y0, 2.45), P(a, Y0, 2.45)], "#c9ccc8");
      for (let u = a + 0.02; u < b - 0.02; u += 0.13) for (let z = 1.32; z < 2.43; z += 0.13) {
        poli(c, [P(u, Y0, z), P(Math.min(b - 0.02, u + 0.11), Y0, z), P(Math.min(b - 0.02, u + 0.11), Y0, z + 0.11), P(u, Y0, z + 0.11)], (hash(u * 99 + z * 7) % 3) ? "#eef1ef" : "#dfe4e3");
      }
    }
    for (const [a, b] of [[6.0, 7.3], [8.3, 9.8]]) {
      poli(c, [P(a, Y0, 1.25), P(b, Y0, 1.25), P(b, Y0, 2.4), P(a, Y0, 2.4)], "#1f2329");
      const [, ya] = P(a, Y0, 1.25), [, yb] = P(a, Y0, 2.4);
      const g = c.createLinearGradient(0, yb, 0, ya); g.addColorStop(0, "#2e3f5c"); g.addColorStop(1, "#5b5466");
      poli(c, [P(a + 0.05, Y0, 1.3), P(b - 0.05, Y0, 1.3), P(b - 0.05, Y0, 2.35), P(a + 0.05, Y0, 2.35)], g);
      for (let i = 0; i < 14; i++) { const [sx, sy] = P(a + 0.1 + ((hash(i * 3 + a) % 100) / 100) * (b - a - 0.2), Y0, 1.35 + ((hash(i * 5 + b) % 100) / 100) * 0.4); c.fillStyle = "rgba(255,210,140,0.8)"; c.fillRect(sx, sy, 2, 2); }
      c.strokeStyle = "#16181b"; c.lineWidth = 3; c.beginPath(); c.moveTo(...P((a + b) / 2, Y0, 1.25)); c.lineTo(...P((a + b) / 2, Y0, 2.4)); c.stroke();
    }
    // Pared verde y tele en la pared de la izquierda; puerta de entrada.
    poli(c, [P(X0, Y0 + 0.3, 0), P(X0, 1.4, 0), P(X0, 1.4, H - 0.15), P(X0, Y0 + 0.3, H - 0.15)], "#2f4a2a");
    for (let i = 0; i < 900; i++) {
      const u = Y0 + 0.3 + ((hash(i * 11) % 1000) / 1000) * (1.4 - Y0 - 0.3), z = ((hash(i * 23) % 1000) / 1000) * (H - 0.2);
      const [sx, sy] = P(X0, u, z); c.fillStyle = ["#3f6a37", "#507d44", "#2a4426", "#6a9256"][i % 4];
      c.beginPath(); c.arc(sx, sy, 1.4 + (i % 3), 0, 7); c.fill();
    }
    const py = sala.puerta[1];
    poli(c, [P(X0, py - 0.75, 0), P(X0, py + 0.75, 0), P(X0, py + 0.75, 2.4), P(X0, py - 0.75, 2.4)], "#222428");
    poli(c, [P(X0, py - 0.68, 0), P(X0, py + 0.68, 0), P(X0, py + 0.68, 2.32), P(X0, py - 0.68, 2.32)], "#d7dde2");
    poli(c, [P(X0, py - 0.02, 0), P(X0, py + 0.02, 0), P(X0, py + 0.02, 2.32), P(X0, py - 0.02, 2.32)], "#222428");
    poli(c, [P(X0, py - 0.3, 2.5), P(X0, py + 0.3, 2.5), P(X0, py + 0.3, 2.64), P(X0, py - 0.3, 2.64)], "#2f8a55");
    poli(c, [P(X0, 4.6, 1.15), P(X0, 5.9, 1.15), P(X0, 5.9, 1.9), P(X0, 4.6, 1.9)], "#141518");
    poli(c, [P(X0 + 0.05, py - 0.7), P(-0.1, py - 0.7), P(-0.1, py + 0.7), P(X0 + 0.05, py + 0.7)], "#4b4f55");
    // Pilares de hormigón contra la pared del fondo.
    for (const x of [1.6, xLad]) caja(c, x - 0.22, Y0, x + 0.22, Y0 + 0.45, 0, H, "#bdb8ae", "#a8a297", "#958f84");
    // Conducto de chapa en espiral, cerca del techo.
    const yc = Y0 + 0.55, zc = H - 0.25, rc = 0.2;
    const ga = P(X0, yc, zc + rc), gb = P(X0, yc, zc - rc);
    const g = c.createLinearGradient(ga[0], ga[1], gb[0], gb[1]); g.addColorStop(0, "#eef0f1"); g.addColorStop(0.5, "#b7bcc0"); g.addColorStop(1, "#8b9095");
    poli(c, [P(X0, yc, zc + rc), P(X1, yc, zc + rc), P(X1, yc, zc - rc), P(X0, yc, zc - rc)], g);
    c.strokeStyle = "rgba(90,95,100,0.5)"; c.lineWidth = 1;
    for (let x = X0 + 0.3; x < X1; x += 0.35) { c.beginPath(); c.moveTo(...P(x, yc, zc + rc)); c.lineTo(...P(x + 0.06, yc, zc - rc)); c.stroke(); }

    // Muebles del fondo, detrás de toda la gente.
    poli(c, [P(1.9, Y0 + 0.75), P(4.7, Y0 + 0.75), P(4.7, -0.15), P(1.9, -0.15)], "#9fa7ab");       // alfombra
    sofa(c, 2.3, Y0 + 0.5, 4.1, Y0 + 1.35, "#c9c5bd");
    caja(c, 4.4, Y0 + 0.55, 4.8, Y0 + 0.95, 0.42, 0.46, "#3f86c9", "#2f6fae", "#2a5f94");      // silla azul
    caja(c, 4.4, Y0 + 0.55, 4.8, Y0 + 0.6, 0.46, 0.85, "#3f86c9", "#2f6fae", "#2a5f94");
    caja(c, 0.5, Y0 + 0.6, 0.95, Y0 + 1.05, 0.4, 0.5, "#26282b", "#1b1c1e", "#141516");      // silla de oficina
    caja(c, 0.5, Y0 + 0.6, 0.95, Y0 + 0.68, 0.5, 1.1, "#26282b", "#1b1c1e", "#141516");
    mariposa(c, 6.3, Y0 + 0.9, "#7a4a2b");
    mariposa(c, 7.1, Y0 + 0.9, "#e7e2d8");
    sofa(c, 7.8, Y0 + 0.5, 9.9, Y0 + 1.3, "#2c3a5a");
    caja(c, 8.3, -0.75, 9.3, -0.2, 0, 0.34, "#e8e1d4", "#d9cfbe", "#c9bea9");                // mesa de palés
    for (let x = 8.38; x < 9.3; x += 0.18) { c.strokeStyle = "#b9ad97"; c.beginPath(); c.moveTo(...P(x, -0.2, 0.06)); c.lineTo(...P(x, -0.2, 0.28)); c.stroke(); }
    sofa(c, X0 + 0.1, 4.5, X0 + 0.95, 6.0, "#5a3524", "#2a1d16");                             // chester marrón
    caja(c, X0 + 0.2, 0.0, X0 + 0.75, 0.55, 0.42, 0.5, "#c9a43a", "#b39030", "#9e7f2a");      // butaca mostaza
    caja(c, X0 + 0.2, 0.0, X0 + 0.3, 0.55, 0.5, 0.9, "#c9a43a", "#b39030", "#9e7f2a");
    // Lámparas sobre los sofás.
    for (const x of [3.2, 6.7, 8.9]) lampara(c, x, Y0 + 1.0, 2.1);
    lampara(c, -0.6, 3.0, 2.2);

    // La zona que ve la cámara, marcada en el suelo.
    c.setLineDash([10, 8]); c.strokeStyle = "rgba(242,177,52,0.55)"; c.lineWidth = 1.5;
    poli(c, [P(0, 0), P(W, 0), P(W, D), P(0, D)], null, "rgba(242,177,52,0.55)", 1.5);
    c.setLineDash([]);
    const [tx, ty] = P(0.15, D - 0.1);
    c.save(); c.translate(tx, ty); c.transform(1, -0.5, 1, 0.5, 0, 0);
    c.font = `600 ${Math.max(9, k * 0.16)}px ui-monospace, Menlo, monospace`; c.fillStyle = "rgba(242,177,52,0.75)";
    c.rotate(0); c.fillText("ZONA CON CÁMARA", 0, -4); c.restore();
  }

  // Lo que puede tapar a alguien o quedar tapado: la mesa de la comida, sillas y plantas de delante.
  function muebles(sala) {
    const [bx0, bx1, by] = sala.barra, y0 = by + 0.25, y1 = by + 0.75, hb = 0.95;
    const out = [];
    const tramos = Math.ceil((bx1 - bx0) / 0.6);
    for (let i = 0; i < tramos; i++) {
      const a = bx0 + (i * (bx1 - bx0)) / tramos, b = bx0 + ((i + 1) * (bx1 - bx0)) / tramos, ultimo = i === tramos - 1, primero = i === 0;
      out.push({ prof: (a + b) / 2 + y1 + 0.3, pintar: (c) => {
        for (const [px, py] of [[a + 0.05, y1 - 0.05], [b - 0.05, y1 - 0.05]]) if ((primero && px < a + 0.1) || (ultimo && px > b - 0.1)) { c.strokeStyle = "#c8a77d"; c.lineWidth = 3; c.beginPath(); c.moveTo(...P(px, py, 0)); c.lineTo(...P(px, py, hb)); c.stroke(); }
        caja(c, a, y0, b, y1, hb - 0.05, hb, "#d8b68a", "#c29d70", "#b08b60");
        // Paelleras encima.
        if (i % 2 === 0) {
          const [sx, sy] = P((a + b) / 2, (y0 + y1) / 2, hb);
          c.fillStyle = "#2a2a2c"; c.beginPath(); c.ellipse(sx, sy, k * 0.36, k * 0.18, 0, 0, 7); c.fill();
          c.fillStyle = i % 4 ? "#2b2622" : "#c8763b"; c.beginPath(); c.ellipse(sx, sy, k * 0.3, k * 0.15, 0, 0, 7); c.fill();
          c.fillStyle = "#b8322a"; c.fillRect(sx - k * 0.42, sy - 2, k * 0.06, 4); c.fillRect(sx + k * 0.36, sy - 2, k * 0.06, 4);
        }
      } });
      if (i % 2 === 1) {      // sillas amarillas por delante de la mesa
        const x = (a + b) / 2, y = y1 + 0.3;
        out.push({ prof: x + y, pintar: (c) => {
          caja(c, x - 0.2, y - 0.2, x + 0.2, y + 0.2, 0.42, 0.46, "#f2c230", "#d9a81f", "#c4961b");
          caja(c, x - 0.2, y + 0.14, x + 0.2, y + 0.2, 0.46, 0.85, "#f2c230", "#d9a81f", "#c4961b");
          c.strokeStyle = "#d9a81f"; c.lineWidth = 2;
          for (const [px, py] of [[x - 0.17, y + 0.17], [x + 0.17, y + 0.17], [x + 0.17, y - 0.17]]) { c.beginPath(); c.moveTo(...P(px, py, 0)); c.lineTo(...P(px, py, 0.42)); c.stroke(); }
        } });
      }
    }
    const W = sala.ancho, D = sala.alto;
    for (const [x, y, t] of [[W + 0.3, -0.6, 1.1], [W + 0.3, D + 0.5, 0.9], [-1.1, D + 0.6, 1.0]]) out.push({ prof: x + y, pintar: (c) => planta(c, x, y, t) });
    return out;
  }

  function planta(c, x, y, t) {
    const [sx, sy] = P(x, y);
    c.fillStyle = "rgba(0,0,0,0.25)"; c.beginPath(); c.ellipse(sx, sy, k * 0.26, k * 0.13, 0, 0, 7); c.fill();
    const r = k * 0.17, hp = kz * 0.42;
    c.fillStyle = "#cbbfae"; c.beginPath(); c.moveTo(sx - r, sy - hp); c.lineTo(sx + r, sy - hp); c.lineTo(sx + r * 0.78, sy); c.lineTo(sx - r * 0.78, sy); c.fill();
    c.fillStyle = "#b3a796"; c.fillRect(sx + r * 0.3, sy - hp, r * 0.7, hp);
    c.fillStyle = "#e1d6c6"; c.beginPath(); c.ellipse(sx, sy - hp, r, r * 0.4, 0, 0, 7); c.fill();
    const hojas = 13;
    for (let i = 0; i < hojas; i++) {
      const ang = (i / hojas) * Math.PI * 2 + hash(x * 10 + i) * 0.001;
      const lar = kz * t * (0.55 + (hash(i * 7 + x) % 40) / 100);
      c.save(); c.translate(sx, sy - hp); c.rotate(Math.PI + Math.cos(ang) * 0.9);
      c.fillStyle = ["#2f5b36", "#3d7043", "#4f8650", "#284d2e"][i % 4];
      c.beginPath(); c.ellipse(0, lar * 0.5, k * 0.07, lar * 0.5, Math.sin(ang) * 0.3, 0, 7); c.fill(); c.restore();
    }
  }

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
    const fx = Math.cos(a) - Math.sin(a), fy = (Math.cos(a) + Math.sin(a)) / 2;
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
    c.textAlign = "center";
    const letra = getComputedStyle(document.body).getPropertyValue("--letra");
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

  // s: { sala, pts, grupos: [{miembros, al, conAB}], A, B, rastro, figuras, dpr }
  function pintar(c, w, h, s) {
    const clv = [w, h, s.dpr, s.sala.ancho, s.sala.alto].join();
    if (clv !== clave) { medir(w, h, s.sala); pintarFondo(w, h, s.dpr, s.sala); clave = clv; fijos = muebles(s.sala); }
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

    // Personas y muebles, de atrás hacia delante.
    const cosas = [...fijos];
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
      cosas.push({ prof: p.x + p.y, pintar: (cc) => persona(cc, p, f, a, fase, Math.min(1, gesto), marca) });
    }
    cosas.sort((u, v) => u.prof - v.prof).forEach((o) => o.pintar(c));

    // Nombres encima de todo, para que se lean.
    const dest = [];
    for (const p of s.pts.slice().sort((u, v) => u.x + u.y - (v.x + v.y))) {
      if (!p.persona) continue;
      if (p.persona === s.A || p.persona === s.B) { dest.push(p); continue; }
      etiqueta(c, p, s.figuras[p.persona], null, false);
    }
    for (const p of dest) etiqueta(c, p, s.figuras[p.persona], p.persona === s.A ? "#f2b134" : "#6fc3b2", true);
  }

  return { pintar };
})();
