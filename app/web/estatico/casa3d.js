// La casa pintada por la tarjeta gráfica (WebGL), para que los movimientos de cámara vayan a la
// frecuencia de la pantalla también en equipos modestos. En el lienzo 2D cada línea es una orden de
// dibujo y la casa tiene miles: con la cámara quieta se copiaba de una imagen guardada, pero mientras
// se movía había que volver a trazarla entera en cada fotograma, y ahí es donde iba a tirones.
//
// Aquí la casa se sigue dibujando con el mismo código (escena.js), pero sobre un «grabador» con la
// misma interfaz que un contexto 2D: cada línea se convierte en dos triángulos, cada relleno en los
// suyos, y todo va a la tarjeta en una sola llamada. Los textos (números de los pilares, rótulos) se
// apuntan y se repintan en el lienzo 2D, encima. Sin librerías.

const CASA3D = (() => {
  const VS = `attribute vec2 p; attribute vec4 c; uniform vec2 r; varying vec4 v;
    void main() { gl_Position = vec4(p.x / r.x * 2.0 - 1.0, 1.0 - p.y / r.y * 2.0, 0.0, 1.0); v = c; }`;
  const FS = `precision mediump float; varying vec4 v; void main() { gl_FragColor = vec4(v.rgb * v.a, v.a); }`;

  // ---------- Colores ----------
  const colores = new Map();
  function color(s) {
    let c = colores.get(s);
    if (c) return c;
    const t = String(s).trim();
    if (t[0] === "#") {
      const h = t.length === 4 ? t.slice(1).split("").map((x) => x + x).join("") : t.slice(1, 7);
      c = [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, 1];
    } else {
      const n = t.slice(t.indexOf("(") + 1, t.indexOf(")")).split(",").map(Number);
      c = [n[0] / 255, n[1] / 255, n[2] / 255, n.length > 3 ? n[3] : 1];
    }
    colores.set(s, c);
    return c;
  }

  // ---------- Triangular un polígono (orejas); vale para los cóncavos del suelo ----------
  function triangular(p, out) {
    const n = p.length / 2;
    if (n < 3) return;
    if (n === 3) { out.push(0, 1, 2); return; }
    if (n === 4) {                                            // cuadriláteros (caras, baldosas, paredes): si es convexo, en abanico
      let pos = 0, neg = 0;
      for (let i = 0; i < 4; i++) {
        const a = i * 2, b = ((i + 1) % 4) * 2, c = ((i + 2) % 4) * 2;
        const z = (p[b] - p[a]) * (p[c + 1] - p[b + 1]) - (p[b + 1] - p[a + 1]) * (p[c] - p[b]);
        if (z > 0) pos++; else if (z < 0) neg++;
      }
      if (!pos || !neg) { out.push(0, 1, 2, 0, 2, 3); return; }
    }
    let area = 0;
    for (let i = 0, j = n - 1; i < n; j = i++) area += p[j * 2] * p[i * 2 + 1] - p[i * 2] * p[j * 2 + 1];
    const idx = []; for (let i = 0; i < n; i++) idx.push(area > 0 ? i : n - 1 - i);
    const dentro = (ax, ay, bx, by, cx, cy, px, py) =>
      (bx - ax) * (py - ay) - (by - ay) * (px - ax) >= 0 && (cx - bx) * (py - by) - (cy - by) * (px - bx) >= 0 && (ax - cx) * (py - cy) - (ay - cy) * (px - cx) >= 0;
    let guarda = 0;
    while (idx.length > 3 && guarda++ < 400) {
      let cortada = false;
      for (let k = 0; k < idx.length; k++) {
        const a = idx[(k + idx.length - 1) % idx.length], b = idx[k], c = idx[(k + 1) % idx.length];
        const ax = p[a * 2], ay = p[a * 2 + 1], bx = p[b * 2], by = p[b * 2 + 1], cx = p[c * 2], cy = p[c * 2 + 1];
        if ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax) <= 0) continue;     // vértice cóncavo
        let libre = true;
        for (const q of idx) if (q !== a && q !== b && q !== c && dentro(ax, ay, bx, by, cx, cy, p[q * 2], p[q * 2 + 1])) { libre = false; break; }
        if (!libre) continue;
        out.push(a, b, c); idx.splice(k, 1); cortada = true; break;
      }
      if (!cortada) break;                                    // polígono raro: lo que quede, en abanico
    }
    for (let k = 1; k + 1 < idx.length; k++) out.push(idx[0], idx[k], idx[k + 1]);
  }

  function crear(lienzo) {
    const gl = lienzo.getContext("webgl", { antialias: true, stencil: true, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: false });
    if (!gl) return null;
    const sh = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s); return s; };
    const prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    const buf = gl.createBuffer(), bufR = gl.createBuffer(), aP = gl.getAttribLocation(prog, "p"), aC = gl.getAttribLocation(prog, "c"), uR = gl.getUniformLocation(prog, "r");

    // Lo grabado: vértices (x, y, r, g, b, a) y tramos (con o sin recorte).
    let V = new Float32Array(1 << 20), nV = 0;
    let tramos = [], tramo = null, textos = [];
    const nuevoTramo = (recorte) => { tramo = { desde: nV, recorte }; tramos.push(tramo); };
    function vert(x, y, c, a) {
      if (nV + 6 > V.length) { const W = new Float32Array(V.length * 2); W.set(V); V = W; }
      V[nV++] = x; V[nV++] = y; V[nV++] = c[0]; V[nV++] = c[1]; V[nV++] = c[2]; V[nV++] = a;
    }
    function quad(x0, y0, x1, y1, w, c, a) {
      const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy);
      if (L < 1e-6 || a <= 0.001) return;
      const nx = (-dy / L) * w * 0.5, ny = (dx / L) * w * 0.5;
      vert(x0 + nx, y0 + ny, c, a); vert(x1 + nx, y1 + ny, c, a); vert(x1 - nx, y1 - ny, c, a);
      vert(x0 + nx, y0 + ny, c, a); vert(x1 - nx, y1 - ny, c, a); vert(x0 - nx, y0 - ny, c, a);
    }

    // ---------- El grabador: lo que escena.js usa de un contexto 2D ----------
    const base = () => ({ fillStyle: "#000", strokeStyle: "#000", lineWidth: 1, globalAlpha: 1, font: "10px sans-serif", textAlign: "start", textBaseline: "alphabetic", lineCap: "butt", dash: [], m: [1, 0, 0, 1, 0, 0], recorte: null });
    let st = base(), pila = [], sub = [], actual = null, medidor = null;
    const meter = (arr, x, y) => { const m = st.m; arr.push(m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]); };
    const mult = (a, b) => [a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3], a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5]];

    const rec = {
      get fillStyle() { return st.fillStyle; }, set fillStyle(v) { st.fillStyle = v; },
      get strokeStyle() { return st.strokeStyle; }, set strokeStyle(v) { st.strokeStyle = v; },
      get lineWidth() { return st.lineWidth; }, set lineWidth(v) { st.lineWidth = v; },
      get globalAlpha() { return st.globalAlpha; }, set globalAlpha(v) { st.globalAlpha = v; },
      get font() { return st.font; }, set font(v) { st.font = v; },
      get textAlign() { return st.textAlign; }, set textAlign(v) { st.textAlign = v; },
      get textBaseline() { return st.textBaseline; }, set textBaseline(v) { st.textBaseline = v; },
      get lineCap() { return st.lineCap; }, set lineCap(v) { st.lineCap = v; },
      setLineDash(d) { st.dash = d || []; },
      save() { pila.push({ ...st, m: st.m.slice(), dash: st.dash.slice() }); },
      restore() {
        if (!pila.length) return;
        const antes = st.recorte; st = pila.pop();
        if (antes !== st.recorte) nuevoTramo(st.recorte);
      },
      transform(a, b, c, d, e, f) { st.m = mult(st.m, [a, b, c, d, e, f]); },
      translate(x, y) { st.m = mult(st.m, [1, 0, 0, 1, x, y]); },
      scale(x, y) { st.m = mult(st.m, [x, 0, 0, y, 0, 0]); },
      rotate(a) { const c = Math.cos(a), s = Math.sin(a); st.m = mult(st.m, [c, s, -s, c, 0, 0]); },
      beginPath() { sub = []; actual = null; },
      moveTo(x, y) { actual = []; meter(actual, x, y); sub.push(actual); },
      lineTo(x, y) { if (!actual) { rec.moveTo(x, y); return; } meter(actual, x, y); },
      closePath() { if (actual) actual.cerrado = true; },
      arc(x, y, r, a0, a1) {
        const n = 18, fin = Math.min(a1, a0 + 2 * Math.PI);
        for (let i = 0; i <= n; i++) { const a = a0 + ((fin - a0) * i) / n; rec.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); }
      },
      fill() {
        const c = color(st.fillStyle), a = c[3] * st.globalAlpha, ix = [];
        for (const p of sub) {
          ix.length = 0; triangular(p, ix);
          for (const i of ix) vert(p[i * 2], p[i * 2 + 1], c, a);
        }
      },
      stroke() {
        const c = color(st.strokeStyle), a = c[3] * st.globalAlpha, m = st.m, k = Math.sqrt(Math.abs(m[0] * m[3] - m[1] * m[2])), w = st.lineWidth * k;
        for (const p of sub) {
          const n = p.length / 2, segs = p.cerrado ? n : n - 1;
          for (let i = 0; i < segs; i++) {
            const j = (i + 1) % n, x0 = p[i * 2], y0 = p[i * 2 + 1], x1 = p[j * 2], y1 = p[j * 2 + 1];
            if (a >= 0.3) quad(x0, y0, x1, y1, w * 4 + 3, c, a * 0.075);      // resplandor
            if (!st.dash.length) { quad(x0, y0, x1, y1, w, c, a); continue; }
            const L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L;
            let s = 0, d = 0, on = true;
            while (s < L) { const e = Math.min(L, s + st.dash[d % st.dash.length]); if (on) quad(x0 + ux * s, y0 + uy * s, x0 + ux * e, y0 + uy * e, w, c, a); s = e; d++; on = !on; }
          }
        }
      },
      clip() {
        const ix = [];
        let n = 0;
        for (const p of sub) { ix.length = 0; triangular(p, ix); n += ix.length; }
        const r = new Float32Array(n * 6);
        let k = 0;
        for (const p of sub) { ix.length = 0; triangular(p, ix); for (const i of ix) { r[k] = p[i * 2]; r[k + 1] = p[i * 2 + 1]; k += 6; } }
        st.recorte = r; nuevoTramo(st.recorte);
      },
      fillText(t, x, y) { textos.push({ t, x, y, font: st.font, align: st.textAlign, base: st.textBaseline, color: st.fillStyle, alfa: st.globalAlpha, m: st.m.slice() }); },
      measureText(t) { medidor ||= document.createElement("canvas").getContext("2d"); medidor.font = st.font; return medidor.measureText(t); },
    };

    let W = 1, H = 1, capacidad = 0;
    return {
      rec,
      empezar(w, h) {
        W = w; H = h; nV = 0; tramos = []; textos = []; st = base(); pila = []; sub = []; actual = null;
        nuevoTramo(null);
      },
      // Pinta lo grabado. El lienzo conserva la imagen hasta la siguiente vez: con la cámara quieta no se repinta.
      pintar() {
        gl.viewport(0, 0, lienzo.width, lienzo.height);
        gl.clearColor(0, 0, 0, 0); gl.clearStencil(0); gl.clear(gl.COLOR_BUFFER_BIT | gl.STENCIL_BUFFER_BIT);
        gl.useProgram(prog); gl.uniform2f(uR, W, H);
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        gl.enableVertexAttribArray(aP); gl.enableVertexAttribArray(aC);
        const fijar = () => { gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(aC, 4, gl.FLOAT, false, 24, 8); };
        // Todo lo grabado sube de una vez a un búfer que se reserva una sola vez (y crece si hace falta).
        gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        if (nV > capacidad) { capacidad = Math.max(nV, V.length); gl.bufferData(gl.ARRAY_BUFFER, capacidad * 4, gl.DYNAMIC_DRAW); }
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, V.subarray(0, nV));
        let fin = nV;
        for (let i = tramos.length - 1; i >= 0; i--) { tramos[i].hasta = fin; fin = tramos[i].desde; }
        for (const t of tramos) {
          if (t.hasta <= t.desde) continue;
          if (t.recorte) {
            gl.bindBuffer(gl.ARRAY_BUFFER, bufR); gl.bufferData(gl.ARRAY_BUFFER, t.recorte, gl.DYNAMIC_DRAW); fijar();
            gl.enable(gl.STENCIL_TEST); gl.colorMask(false, false, false, false);
            gl.stencilFunc(gl.ALWAYS, 1, 0xff); gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);
            gl.drawArrays(gl.TRIANGLES, 0, t.recorte.length / 6);
            gl.colorMask(true, true, true, true); gl.stencilFunc(gl.EQUAL, 1, 0xff); gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);
          } else gl.disable(gl.STENCIL_TEST);
          gl.bindBuffer(gl.ARRAY_BUFFER, buf); fijar();
          gl.drawArrays(gl.TRIANGLES, t.desde / 6, (t.hasta - t.desde) / 6);
          if (t.recorte) { gl.clear(gl.STENCIL_BUFFER_BIT); gl.disable(gl.STENCIL_TEST); }
        }
      },
      // Los textos grabados, en el lienzo 2D (que trae la escala de la pantalla en su transformación).
      textos(c) {
        const d = c.getTransform(), k = d.a;
        for (const t of textos) {
          c.setTransform(k * t.m[0], k * t.m[1], k * t.m[2], k * t.m[3], k * t.m[4], k * t.m[5]);
          c.font = t.font; c.textAlign = t.align; c.textBaseline = t.base; c.fillStyle = t.color; c.globalAlpha = t.alfa;
          c.fillText(t.t, t.x, t.y);
        }
        c.setTransform(d); c.globalAlpha = 1;
      },
      perdido: () => gl.isContextLost(),
    };
  }

  return { crear };
})();
