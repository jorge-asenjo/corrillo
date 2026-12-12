// Vista isométrica de la sala: suelo, paredes, barra y personas dibujadas como figuras.
// Todo en canvas 2D, sin librerías. Las coordenadas de entrada son metros sobre el suelo.
// Las figuras no salen de ninguna imagen de nadie: el aspecto lo ponen el kit (género, edad, área,
// cargo) y un sorteo fijo por persona. Quien no tiene nombre es una silueta gris.

const ISO = (() => {
  const ALTO_PARED = 2.7, LOSA = 0.22;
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

  function medir(w, h, sala) {
    const W = sala.ancho, D = sala.alto;
    k = Math.min((w - 60) / (W + D), (h - 40) / ((W + D) * 0.5 + ALTO_PARED * 0.9 + LOSA + 0.4));
    kz = k * 0.9;
    ox = (w - (W + D) * k) / 2 + D * k;
    oy = (h - ((W + D) * k * 0.5 + (ALTO_PARED + LOSA) * kz)) / 2 + ALTO_PARED * kz;
  }

  // Lo que no se mueve se pinta una vez en otro lienzo.
  function pintarFondo(w, h, dpr, sala) {
    const W = sala.ancho, D = sala.alto, H = ALTO_PARED;
    fondo = document.createElement("canvas");
    fondo.width = w * dpr; fondo.height = h * dpr;
    const c = fondo.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Losa del suelo vista de canto.
    poli(c, [P(W, 0), P(W, D), P(W, D, -LOSA), P(W, 0, -LOSA)], "#4a382b");
    poli(c, [P(0, D), P(W, D), P(W, D, -LOSA), P(0, D, -LOSA)], "#5e4635");

    // Parqué: tablas a lo largo de x, desplazadas en cada hilera.
    c.save(); poli(c, [P(0, 0), P(W, 0), P(W, D), P(0, D)]); c.clip();
    const anchoT = 0.19, largoT = 1.25;
    for (let j = 0; j * anchoT < D; j++) {
      const y0 = j * anchoT, y1 = Math.min(D, y0 + anchoT);
      for (let x0 = -((j * 0.47) % largoT); x0 < W; x0 += largoT) {
        const a = Math.max(0, x0), b = Math.min(W, x0 + largoT);
        poli(c, [P(a, y0), P(b, y0), P(b, y1), P(a, y1)], MADERA[hash(j * 31 + x0.toFixed(2)) % MADERA.length], "rgba(70,48,30,0.45)", 0.8);
      }
    }
    // Luz cálida de las lámparas sobre el suelo y sombra hacia las esquinas.
    for (const [x, y, r] of [[2.4, 1.8, 2.6], [6.2, 1.6, 2.6], [3.6, 4.4, 2.4], [8, 3.6, 2.4], [8, 5.4, 1.6]]) {
      const [sx, sy] = P(x, y);
      c.save(); c.translate(sx, sy); c.scale(1, 0.5);
      const g = c.createRadialGradient(0, 0, 0, 0, 0, r * k * 1.3);
      g.addColorStop(0, "rgba(255,214,150,0.28)"); g.addColorStop(1, "rgba(255,214,150,0)");
      c.fillStyle = g; c.fillRect(-r * k * 1.4, -r * k * 1.4, r * k * 2.8, r * k * 2.8); c.restore();
    }
    const [cx, cy] = P(W / 2, D / 2);
    const v = c.createRadialGradient(cx, cy, k * 2, cx, cy, k * 9);
    v.addColorStop(0, "rgba(20,12,6,0)"); v.addColorStop(1, "rgba(20,12,6,0.35)");
    c.fillStyle = v; c.fillRect(0, 0, w, h);
    c.restore();

    // Paredes del fondo: la larga (y = 0) y la de la puerta (x = 0).
    poli(c, [P(0, 0), P(W, 0), P(W, 0, H), P(0, 0, H)], "#d8d0c2");
    poli(c, [P(0, 0), P(0, D), P(0, D, H), P(0, 0, H)], "#bdb3a3");
    // Luz de pared y rodapié.
    for (const [x, z] of [[2.4, 2.35], [6.2, 2.35]]) {
      const [sx, sy] = P(x, 0, z);
      const g = c.createRadialGradient(sx, sy, 0, sx, sy, k * 1.6);
      g.addColorStop(0, "rgba(255,226,180,0.45)"); g.addColorStop(1, "rgba(255,226,180,0)");
      c.save(); poli(c, [P(0, 0), P(W, 0), P(W, 0, H), P(0, 0, H)]); c.clip();
      c.fillStyle = g; c.fillRect(sx - k * 2, sy - k * 2, k * 4, k * 4); c.restore();
      poli(c, [P(x - 0.12, 0, z + 0.05), P(x + 0.12, 0, z + 0.05), P(x + 0.09, 0, z - 0.06), P(x - 0.09, 0, z - 0.06)], "#efe6d2");
    }
    poli(c, [P(0, 0), P(W, 0), P(W, 0, 0.11), P(0, 0, 0.11)], "#8f8577");
    poli(c, [P(0, 0), P(0, D), P(0, D, 0.11), P(0, 0, 0.11)], "#7f7568");
    // Canto superior de las paredes.
    poli(c, [P(0, 0, H), P(W, 0, H), P(W + 0.12, -0.12, H), P(-0.12, -0.12, H)], "#ece6db");
    poli(c, [P(0, 0, H), P(0, D, H), P(-0.12, D, H), P(-0.12, -0.12, H)], "#e4ddd1");

    // Ventanales de noche, con luces de la ciudad.
    for (const x0 of [1.4, 4.4, 7.4]) {
      const x1 = x0 + 1.6, z0 = 0.95, z1 = 2.25;
      poli(c, [P(x0, 0, z0), P(x1, 0, z0), P(x1, 0, z1), P(x0, 0, z1)], "#1d2738");
      const [ax, ay] = P(x0, 0, z0), [, by] = P(x0, 0, z1);
      const g = c.createLinearGradient(0, by, 0, ay);
      g.addColorStop(0, "rgba(40,58,92,0.9)"); g.addColorStop(1, "rgba(92,74,84,0.6)");
      poli(c, [P(x0, 0, z0), P(x1, 0, z0), P(x1, 0, z1), P(x0, 0, z1)], g);
      for (let i = 0; i < 26; i++) {
        const hx = x0 + 0.05 + ((hash(i * 7 + x0) % 1000) / 1000) * (x1 - x0 - 0.1);
        const hz = z0 + 0.05 + ((hash(i * 13 + x0) % 1000) / 1000) * 0.45;
        const [sx, sy] = P(hx, 0, hz);
        c.fillStyle = i % 3 ? "rgba(255,212,140,0.85)" : "rgba(200,220,255,0.7)"; c.fillRect(sx, sy, 2, 2);
      }
      for (const z of [z0, z1]) { c.strokeStyle = "#f1ede6"; c.lineWidth = 3; c.beginPath(); c.moveTo(...P(x0, 0, z)); c.lineTo(...P(x1, 0, z)); c.stroke(); }
      for (const x of [x0, (x0 + x1) / 2, x1]) { c.strokeStyle = "#f1ede6"; c.lineWidth = x === (x0 + x1) / 2 ? 2 : 3; c.beginPath(); c.moveTo(...P(x, 0, z0)); c.lineTo(...P(x, 0, z1)); c.stroke(); }
      poli(c, [P(x0 - 0.05, 0, z0), P(x1 + 0.05, 0, z0), P(x1 + 0.05, 0.08, z0 - 0.03), P(x0 - 0.05, 0.08, z0 - 0.03)], "#f6f2eb");
    }

    // Puerta en la pared de la izquierda.
    const [py] = [sala.puerta[1]];
    poli(c, [P(0, py - 0.62, 0), P(0, py + 0.62, 0), P(0, py + 0.62, 2.18), P(0, py - 0.62, 2.18)], "#efe9df");
    poli(c, [P(0, py - 0.52, 0), P(0, py + 0.52, 0), P(0, py + 0.52, 2.1), P(0, py - 0.52, 2.1)], "#2a2522");
    poli(c, [P(0, py - 0.52, 0), P(0, py - 0.1, 0), P(0, py - 0.1, 2.1), P(0, py - 0.52, 2.1)], "#6d5440");
    poli(c, [P(0, py - 0.35, 2.32), P(0, py + 0.35, 2.32), P(0, py + 0.35, 2.5), P(0, py - 0.35, 2.5)], "#2f6b4f");
    c.fillStyle = "#e8f3ec"; c.font = `600 ${Math.max(9, k * 0.11)}px system-ui`; c.textAlign = "center";
    const [tx, ty] = P(0, py, 2.39); c.save(); c.translate(tx, ty); c.transform(1, 0.5, 0, 1, 0, 0); c.fillText("ENTRADA", 0, 3); c.restore();
    // Felpudo de la entrada.
    poli(c, [P(0.05, py - 0.6), P(0.75, py - 0.6), P(0.75, py + 0.6), P(0.05, py + 0.6)], "#3a3330");

    // Cuadros (bloques de color, sin fotos).
    for (const [y0, cols] of [[0.7, ["#c9563c", "#e8c26a", "#2f4a5f"]], [4.3, ["#33524a", "#d9cdb4", "#b5573f"]]]) {
      poli(c, [P(0, y0, 1.25), P(0, y0 + 1.1, 1.25), P(0, y0 + 1.1, 2.05), P(0, y0, 2.05)], "#24211e");
      poli(c, [P(0, y0 + 0.06, 1.31), P(0, y0 + 1.04, 1.31), P(0, y0 + 1.04, 1.99), P(0, y0 + 0.06, 1.99)], "#f2ede3");
      poli(c, [P(0, y0 + 0.16, 1.42), P(0, y0 + 0.6, 1.42), P(0, y0 + 0.6, 1.88), P(0, y0 + 0.16, 1.88)], cols[0]);
      poli(c, [P(0, y0 + 0.6, 1.42), P(0, y0 + 0.94, 1.42), P(0, y0 + 0.94, 1.65), P(0, y0 + 0.6, 1.65)], cols[1]);
      poli(c, [P(0, y0 + 0.6, 1.65), P(0, y0 + 0.94, 1.65), P(0, y0 + 0.94, 1.88), P(0, y0 + 0.6, 1.88)], cols[2]);
    }
  }

  // Muebles que tapan o se dejan tapar: van ordenados con las personas.
  function muebles(sala) {
    const [bx0, bx1, by] = sala.barra, y0 = by + 0.25, y1 = by + 0.65, hb = 1.08;
    const out = [];
    const tramos = Math.ceil((bx1 - bx0) / 0.5);
    for (let i = 0; i < tramos; i++) {
      const a = bx0 + (i * (bx1 - bx0)) / tramos, b = bx0 + ((i + 1) * (bx1 - bx0)) / tramos, ultimo = i === tramos - 1, primero = i === 0;
      out.push({ prof: (a + b) / 2 + y1 + 0.3, pintar: (c) => {
        if (primero) poli(c, [P(a, y0, 0), P(a, y1, 0), P(a, y1, hb), P(a, y0, hb)], "#3b2b21");
        poli(c, [P(a, y1, 0), P(b, y1, 0), P(b, y1, hb), P(a, y1, hb)], "#4c3628");
        poli(c, [P(a, y1, 0.08), P(b, y1, 0.08), P(b, y1, 0), P(a, y1, 0)], "#2a1f19");
        if (ultimo) poli(c, [P(b, y0, 0), P(b, y1, 0), P(b, y1, hb), P(b, y0, hb)], "#3b2b21");
        poli(c, [P(a, y0 - 0.04, hb), P(b + (ultimo ? 0.04 : 0), y0 - 0.04, hb), P(b + (ultimo ? 0.04 : 0), y1 + 0.04, hb), P(a, y1 + 0.04, hb)], "#cfc6b8");
        poli(c, [P(a, y1 + 0.04, hb), P(b + (ultimo ? 0.04 : 0), y1 + 0.04, hb), P(b + (ultimo ? 0.04 : 0), y1 + 0.04, hb - 0.05), P(a, y1 + 0.04, hb - 0.05)], "#a59c8f");
        // Botellas y copas encima.
        for (let j = 0; j < 3; j++) {
          const x = a + 0.1 + j * 0.15, y = y0 + 0.12 + (hash(i * 5 + j) % 3) * 0.08, alta = hash(i + j * 9) % 2;
          const [sx, sy] = P(x, y, hb);
          c.fillStyle = ["#2f5a3a", "#6b2b2b", "#d6c9a3", "#3b4f6b"][hash(i * 3 + j) % 4];
          if (alta) { c.fillRect(sx - 2.5, sy - k * 0.3, 5, k * 0.3); c.fillRect(sx - 1, sy - k * 0.38, 2, k * 0.09); }
          else { c.fillStyle = "rgba(235,240,245,0.75)"; c.fillRect(sx - 2, sy - k * 0.12, 4, k * 0.09); c.fillRect(sx - 0.5, sy - k * 0.04, 1, k * 0.04); }
        }
      } });
    }
    for (const [x, y, t] of [[0.4, 0.45, 1], [9.55, 0.4, 1.15], [9.7, 5.7, 0.9], [0.4, 5.6, 0.95]]) {
      out.push({ prof: x + y, pintar: (c) => planta(c, x, y, t) });
    }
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
