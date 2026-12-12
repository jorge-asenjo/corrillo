// La Nova House vista desde arriba, a partir del mismo plano que la vista en 3D (casa.json).
// La pared de pavés queda abajo y la entrada abajo a la derecha, como en el plano dibujado a mano.

const PLANO = (() => {
  const TRAZO = { zocalo: "#8f8e86", blanco: "#8f8e86", azulejo: "#b9bcb8", ladrillo: "#a3604a", verde: "#4f8a45", cristal: "#5f97a3" };
  const SUELO = "#181916", FONDO = "#111210", TENUE = "#6b6b64";

  // Devuelve cómo pasar de metros a píxeles, para que quien llama pinte encima a la gente.
  function pintar(c, w, h, casa, encuadre, conZona) {
    const [x0, y0, x1, y1] = casa.encuadres[encuadre] || casa.encuadres.zona;
    const m = 46, esc = Math.min((w - 2 * m) / (x1 - x0), (h - 2 * m) / (y1 - y0));
    const ox = (w - (x1 - x0) * esc) / 2, oy = (h - (y1 - y0) * esc) / 2;
    const X = (x) => ox + (x - x0) * esc, Y = (y) => oy + (y1 - y) * esc;
    const mono = getComputedStyle(document.body).getPropertyValue("--mono") || "monospace";
    const camino = (pol) => { c.beginPath(); pol.forEach(([x, y], i) => (i ? c.lineTo(X(x), Y(y)) : c.moveTo(X(x), Y(y)))); c.closePath(); };
    const linea = (a, b, color, ancho) => { c.strokeStyle = color; c.lineWidth = ancho; c.beginPath(); c.moveTo(X(a[0]), Y(a[1])); c.lineTo(X(b[0]), Y(b[1])); c.stroke(); };
    const hormigon = casa.suelos.find((s) => s.tipo === "hormigon").pol;

    c.fillStyle = FONDO; c.fillRect(0, 0, w, h);
    c.lineCap = "butt"; c.textBaseline = "alphabetic";

    // Suelos y rejilla de un metro.
    for (const s of casa.suelos) { camino(s.pol); c.fillStyle = s.tipo === "patio" ? "#131411" : s.tipo === "damero" ? "#1f201d" : SUELO; c.fill(); }
    c.save(); camino(hormigon); c.clip();
    c.strokeStyle = "#1f201c"; c.lineWidth = 1; c.beginPath();
    for (let x = Math.ceil(x0); x < 40; x++) { c.moveTo(X(x), Y(-2)); c.lineTo(X(x), Y(40)); }
    for (let y = Math.ceil(y0); y < 40; y++) { c.moveTo(X(-2), Y(y)); c.lineTo(X(40), Y(y)); }
    c.stroke(); c.restore();

    // Muebles, apenas marcados (la mesa de la comida, algo más).
    const ev = casa.evento;
    const T = (x, y) => [ev.esquina[0] + x * ev.eje_x[0] + y * ev.eje_y[0], ev.esquina[1] + x * ev.eje_x[1] + y * ev.eje_y[1]];
    c.lineWidth = 1;
    const caja = (xa, ya, xb, yb, relleno) => { c.fillStyle = relleno; c.strokeStyle = "#30312c"; c.beginPath(); c.rect(X(Math.min(xa, xb)), Y(Math.max(ya, yb)), Math.abs(xb - xa) * esc, Math.abs(yb - ya) * esc); c.fill(); c.stroke(); };
    for (const mu of casa.muebles) {
      if (mu.r) caja(...mu.r, mu.t === "alfombra" ? "#1b1c19" : mu.t === "mesa_comida" ? "#3a3523" : "#22231f");
      else { const r = mu.radio || (mu.t === "sillon" ? 0.38 : 0.24); c.fillStyle = "#22231f"; c.strokeStyle = "#30312c"; c.beginPath(); c.arc(X(mu.x), Y(mu.y), r * esc, 0, 7); c.fill(); c.stroke(); }
    }

    // Lo que ve la cámara y la zona de la noche simulada.
    const cam = casa.camara;
    if (cam) {
      const R = 16, a0 = ((cam.rumbo - cam.fov / 2) * Math.PI) / 180, a1 = ((cam.rumbo + cam.fov / 2) * Math.PI) / 180;
      c.save(); camino(hormigon); c.clip();
      c.beginPath(); c.moveTo(X(cam.x), Y(cam.y));
      for (let i = 0; i <= 24; i++) { const a = a0 + ((a1 - a0) * i) / 24; c.lineTo(X(cam.x + R * Math.cos(a)), Y(cam.y + R * Math.sin(a))); }
      c.closePath(); c.fillStyle = "rgba(111,195,178,0.07)"; c.fill();
      c.setLineDash([3, 6]); c.strokeStyle = "rgba(111,195,178,0.45)"; c.lineWidth = 1; c.stroke(); c.setLineDash([]);
      c.restore();
    }
    if (conZona) {
      c.setLineDash([10, 8]); c.strokeStyle = "rgba(242,177,52,0.5)"; c.lineWidth = 1.5;
      camino([T(0, 0), T(ev.ancho, 0), T(ev.ancho, ev.alto), T(0, ev.alto)]); c.stroke(); c.setLineDash([]);
    }

    // Paredes, con sus ventanas y puertas.
    for (const mu of casa.muros) {
      const L = Math.hypot(mu.a[0] - mu.de[0], mu.a[1] - mu.de[1]), u = [(mu.a[0] - mu.de[0]) / L, (mu.a[1] - mu.de[1]) / L], n = [-u[1], u[0]];
      const en = (s, d = 0) => [mu.de[0] + u[0] * s + n[0] * d, mu.de[1] + u[1] * s + n[1] * d];
      const bajo = mu.alto && mu.alto < 1.5;
      linea(mu.de, mu.a, TRAZO[mu.mat] || TRAZO.blanco, mu.mat === "verde" ? 7 : mu.mat === "cristal" || bajo ? 2 : 4);
      for (const a of mu.adornos || []) {
        if (a.t === "paves") linea(en(a.s[0]), en(a.s[1]), "#bfe3ef", 5);
        else if (a.t === "ventana") linea(en(a.s[0]), en(a.s[1]), "#5f9bb0", 4);
        else if (a.t === "tele") linea(en(a.s[0], 0.1), en(a.s[1], 0.1), "#ecebe4", 3);
        else if (a.t === "paso") linea(en(a.s[0]), en(a.s[1]), SUELO, 6);
        else if (a.t === "puerta_nova") {
          linea(en(a.s[0]), en(a.s[1]), SUELO, 6);
          linea(en(a.s[0]), en(a.s[1]), "#3aa58f", 2);
          const hoja = (a.s[1] - a.s[0]) / 2, eje = en(a.s[1]);        // la hoja que se abre hacia dentro
          c.strokeStyle = TENUE; c.lineWidth = 1; c.beginPath(); c.moveTo(X(eje[0]), Y(eje[1]));
          for (let i = 0; i <= 12; i++) { const g = (i / 12) * Math.PI / 2, co = Math.cos(g) * hoja, se = Math.sin(g) * hoja; c.lineTo(X(eje[0] + n[0] * co - u[0] * se), Y(eje[1] + n[1] * co - u[1] * se)); }
          c.stroke();
        }
      }
    }

    // Pilares, con el número que llevan pintado.
    c.font = `500 11px ${mono}`; c.textAlign = "left";
    for (const p of casa.pilares) {
      const pw = p.w ?? 0.45, pd = p.d ?? 0.45;
      c.fillStyle = p.blanco ? "#d9d8d0" : "#8f8e86";
      c.fillRect(X(p.x - pw / 2), Y(p.y + pd / 2), pw * esc, pd * esc);
      if (p.n) { c.fillStyle = TENUE; c.fillText(p.n, X(p.x + pw / 2) + 5, Y(p.y) + 4); }
    }

    // Rótulos, cámara, origen y escala.
    c.fillStyle = TENUE; c.textAlign = "center"; c.font = `500 12px ${mono}`;
    for (const r of casa.rotulos || []) {
      if (!r.gira) { c.fillText(r.t, X(r.x), Y(r.y) + 4); continue; }
      c.save(); c.translate(X(r.x), Y(r.y)); c.rotate(Math.PI / 2); c.fillText(r.t, 0, 4); c.restore();
    }
    if (cam) {
      c.fillStyle = "#6fc3b2"; c.beginPath(); c.arc(X(cam.x), Y(cam.y), 6, 0, 7); c.fill();
      c.textAlign = "right"; c.fillText("CÁMARA", X(cam.x) - 12, Y(cam.y) - 8);
    }
    if (conZona) {
      const xs = [T(0, 0), T(ev.ancho, ev.alto)].map((p) => p[0]), ys = [T(0, 0), T(ev.ancho, ev.alto)].map((p) => p[1]);
      c.textAlign = "left"; c.fillStyle = "rgba(242,177,52,0.7)";
      c.fillText(`NOCHE SIMULADA · ${ev.ancho} × ${ev.alto} m`, X(Math.min(...xs)) + 2, Y(Math.min(...ys)) + 16);
    }
    c.strokeStyle = TENUE; c.fillStyle = TENUE; c.lineWidth = 1.5; c.textAlign = "left";
    c.beginPath(); c.moveTo(X(0), Y(1)); c.lineTo(X(0), Y(0)); c.lineTo(X(1), Y(0)); c.stroke();
    c.beginPath(); c.arc(X(0), Y(0), 3.5, 0, 7); c.fill();
    c.fillText("origen · 1 m", X(0) + 4, Y(0) + 18);
    c.fillText("x", X(1) + 5, Y(0) + 4); c.fillText("y", X(0) - 4, Y(1) - 6);
    return { X, Y, esc };
  }

  return { pintar };
})();
