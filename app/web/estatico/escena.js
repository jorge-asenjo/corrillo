// La sala como la enseñaría un sistema de visión: la Nova House en líneas de luz sobre el azul de la marca,
// sacada del plano de casa.json (metros), y la gente como figuras de luz. Es una sola escena en 3D
// con una cámara que se mueve: el plano es la misma escena vista desde arriba y sin perspectiva, así
// que pasar de una vista a otra, o de la entrada a la casa entera, es un movimiento de cámara y
// nunca un corte. Canvas 2D, sin librerías ni imágenes.
// Qué significa cada cosa: figura blanca, alguien con nombre; figura hueca y gris, alguien sin él;
// estela, por dónde acaba de pasar; línea blanca entre dos, están en el mismo corrillo (de puntos
// hasta el minuto, que es cuando cuenta como encuentro, y más intensa cuanto más rato llevan).

const ESCENA = (() => {
  const CORTE = 0.32, GR = Math.PI / 180;
  const VISTAS = {
    iso: { az: -45 * GR, el: 32 * GR, fov: 30 * GR, margen: 28 },      // desde la esquina de la tele hacia la puerta
    plano: { az: 90 * GR, el: 90 * GR, fov: 0, margen: 46 },           // cenital y sin perspectiva; el pavés, abajo
  };
  const LINEA = "170,198,228", AMBAR = "238,244,251";
  const COLOR = { gente: "#C4D6EC", sinNombre: "#8DAED3", A: "#FFFFFF", B: "#FF7A6B" };

  // Estilo de la casa: 0, panel de luz sobre fondo oscuro; 1, la casa real (tecla N). Entre medias, mezcla.
  let real = 0, realDe = 0, realA = 0, realT0 = -1e9;
  const REAL_DUR = 1400;
  const mz = (o, r, k = real) => `rgba(${Math.round(o[0] + (r[0] - o[0]) * k)},${Math.round(o[1] + (r[1] - o[1]) * k)},${Math.round(o[2] + (r[2] - o[2]) * k)},${(o[3] + (r[3] - o[3]) * k).toFixed(3)})`;
  const tono = (c, f, a = c[3] ?? 1) => `rgba(${Math.round(c[0] * f)},${Math.round(c[1] * f)},${Math.round(c[2] * f)},${a})`;
  const LIN = [150, 186, 204];
  const MAT = { blanco: [228, 224, 216, 1], zocalo: [214, 208, 198, 1], azulejo: [228, 224, 216, 1], ladrillo: [170, 96, 70, 1], verde: [70, 132, 66, 1], cristal: [170, 205, 220, 0.4] };
  const OSC = { blanco: [150, 180, 200, 0.045], zocalo: [150, 180, 200, 0.045], azulejo: [170, 195, 205, 0.06], ladrillo: [205, 125, 95, 0.07], verde: [95, 175, 85, 0.15], cristal: [140, 200, 220, 0.05] };
  const SUELO = { hormigon: [[21, 60, 107, 1], [124, 120, 112, 1]], damero: [[24, 66, 116, 1], [168, 160, 148, 1]], patio: [[18, 52, 94, 1], [96, 104, 92, 1]] };
  // La hora de la noche, de 0 (19:00, atardecer) a 1 (20:00, noche cerrada), en pasos pequeños para que la
  // casa no se repinte en cada fotograma. AMB oscurece la casa a medida que cae la noche.
  let NOCHE = 0.5, AMB = 1;
  const mezclar = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
  const luzCasa = (c) => [c[0] * AMB, c[1] * AMB, c[2] * AMB * (0.94 + 0.06 * AMB), c[3]];

  // Cámara de cine (tecla A): un balanceo lento alrededor de la vista, que se suma a la cámara sin tocarla.
  const ORB = { on: false, k: 0, fase: 0, ult: 0, az: 0, el: 0 };
  function cine(on) { ORB.on = on ?? !ORB.on; return ORB.on; }
  function avanzarCine() {
    const ahora = reloj(), dt = Math.min(0.1, Math.max(0, (ahora - (ORB.ult || ahora)) / 1000)); ORB.ult = ahora;
    const k0 = ORB.k;
    ORB.k = entre(ORB.k + (ORB.on ? dt : -dt) / 2.5, 0, 1);
    const e = ORB.k * ORB.k * (3 - 2 * ORB.k), tope = 1 - suave(50 * GR, 80 * GR, cam.el);   // en la vista en plano no se mueve
    if (e > 0) ORB.fase += dt * ((2 * Math.PI) / 46) * e;
    ORB.az = 0.68 * Math.sin(ORB.fase) * e * tope;
    ORB.el = (0.09 * Math.sin(ORB.fase * 0.73) - 0.03 * (1 - Math.cos(ORB.fase * 1.3))) * e * tope;
    return e > 0 || k0 !== ORB.k;
  }

  // Lo que mueve quien mira con el ratón: giro, inclinación, acercamiento y desplazamiento (metros), que se suman a
  // la cámara. Cada valor va hacia su objetivo con suavidad, así que arrastrar o la rueda no dan saltos.
  const USR = { az: 0, el: 0, zoom: 1, px: 0, py: 0 }, USR_A = { ...USR };
  let ultUsr = 0;
  function avanzarUsuario() {
    const ahora = reloj(), dt = Math.min(0.1, Math.max(0, (ahora - (ultUsr || ahora)) / 1000)); ultUsr = ahora;
    const k = 1 - Math.exp(-dt * 11);
    let mueve = false;
    for (const c in USR) { const d = USR_A[c] - USR[c]; if (Math.abs(d) > (c === "px" || c === "py" ? 1e-3 : 1e-4)) { USR[c] += d * k; mueve = true; } else USR[c] = USR_A[c]; }
    return mueve;
  }
  // De píxeles de la pantalla a metros del suelo, con la cámara de ahora.
  function aSuelo(mx, my) {
    const AZ = cam.az + ORB.az + USR.az, se = Math.max(0.35, Math.sin(cam.el + ORB.el + USR.el)), ca = Math.cos(AZ), sa = Math.sin(AZ);
    return [(sa * mx) / S + (ca * -my) / (S * se), (-ca * mx) / S + (sa * -my) / (S * se)];
  }
  const raton = {
    mover(dx, dy) { const [wx, wy] = aSuelo(dx, dy); USR_A.px -= wx; USR_A.py -= wy; },
    girar(dx, dy) {
      USR_A.az -= dx * 0.006;
      USR_A.el = entre(USR_A.el + dy * 0.005, 12 * GR - cam.el, 89 * GR - cam.el);
    },
    acercar(delta, x, y) {
      const f = entre(USR_A.zoom * Math.exp(delta * 0.0015), 0.22, 1.7) / USR_A.zoom;
      const [wx, wy] = aSuelo(x - ANCHO / 2, y - ALTO / 2);      // acerca hacia donde está el ratón
      USR_A.zoom *= f; USR_A.px += wx * (1 - f); USR_A.py += wy * (1 - f);
    },
    volver() { Object.assign(USR_A, { az: 0, el: 0, zoom: 1, px: 0, py: 0 }); },
  };

  function cambiarEstilo(k) {
    realDe = real; realA = k ?? (realA ? 0 : 1); realT0 = reloj();
    return realA;
  }
  function avanzarEstilo() {
    const t = entre((reloj() - realT0) / REAL_DUR, 0, 1), e = t * t * t * (t * (6 * t - 15) + 10);
    const antes = real; real = realDe + (realA - realDe) * e;
    return real !== antes || t < 1;
  }

  const entre = (v, a, b) => Math.min(b, Math.max(a, v));
  const suave = (a, b, v) => { const t = entre((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  // ---------- Cámara ----------

  // Lo que se anima: qué trozo de la casa se encuadra, desde dónde se mira y cuánta perspectiva hay.
  // La escala y el centro salen de encajar ese trozo en el lienzo en cada fotograma.
  const cam = { enc: null, az: 0, el: 0, fov: 0, margen: 28 };
  let desde = null, hacia = null, t0 = 0, dur = 1600, AHORA = 0;
  const reloj = () => AHORA || performance.now();
  let S = 40, ox = 0, oy = 0, kap = 0, tx = 0, ty = 0;
  let rx = 0, ry = 0, ux = 0, uy = 0, uz = 0, fx = 0, fy = 0, fz = 0;
  let X = 0, Y = 0, Q = 1;                  // el último punto proyectado y su escala (píxeles por metro)

  // La vista de la Imou (?vista=camara): la proyección de la cámara real (calibracion.json) sin el barril de la
  // lente, para fundir la imagen de la cámara, ya enderezada, con la sala dibujada desde el mismo sitio.
  let IMOU = null;
  function vistaCamara(cal) {
    if (!cal) { IMOU = null; return; }
    const p = cal.parametros, r = p.rumbo * GR, pi = p.picado * GR, g = p.giro * GR;
    const fw = [Math.cos(pi) * Math.cos(r), Math.cos(pi) * Math.sin(r), -Math.sin(pi)];
    const n = Math.hypot(fw[0], fw[1]), der = [fw[1] / n, -fw[0] / n, 0];
    const aba = [fw[1] * der[2] - fw[2] * der[1], fw[2] * der[0] - fw[0] * der[2], fw[0] * der[1] - fw[1] * der[0]];
    const cg = Math.cos(g), sg = Math.sin(g);
    IMOU = { C: [p.x, p.y, p.z], fw, f: p.f, W: cal.ancho, H: cal.alto, k: 1, cx: 0, cy: 0,
      der: der.map((v, i) => cg * v + sg * aba[i]), aba: der.map((v, i) => -sg * v + cg * aba[i]) };
  }

  // Para los vídeos (grabadora.js, &alejar): de la vista de la Imou a la de la demo sin corte. MEZ va de 0 (la Imou)
  // a 1 (la vista iso): cada punto se proyecta con las dos cámaras y se mezcla, así que la sala y la gente van a
  // su sitio a la vez.
  let MEZ = 0;
  const alejar = (t) => { t = Math.max(0, Math.min(1, t)); MEZ = t * t * t * (t * (t * 6 - 15) + 10); };

  function prImou(x, y, z) {
    const { C, der, aba, fw } = IMOU, px = x - C[0], py = y - C[1], pz = z - C[2];
    const zc = Math.max(0.05, px * fw[0] + py * fw[1] + pz * fw[2]);
    Q = IMOU.k / zc;
    X = IMOU.cx + (px * der[0] + py * der[1] + pz * der[2]) * Q; Y = IMOU.cy + (px * aba[0] + py * aba[1] + pz * aba[2]) * Q;
  }

  function prIso(x, y, z) {
    const dx = x - tx, dy = y - ty, w = 1 + kap * (dx * fx + dy * fy + z * fz);
    Q = S / (w > 0.05 ? w : 0.05);
    X = ox + (dx * rx + dy * ry) * Q; Y = oy - (dx * ux + dy * uy + z * uz) * Q;
  }

  function pr(x, y, z) {
    if (!IMOU || MEZ >= 1) return prIso(x, y, z);
    prImou(x, y, z);
    if (MEZ <= 0) return;
    const a = X, b = Y, q = Q;
    prIso(x, y, z);
    X = a + (X - a) * MEZ; Y = b + (Y - b) * MEZ; Q = q + (Q - q) * MEZ;
  }

  function ir(vista, encuadre, ya) {
    if (!G) return;
    raton.volver();
    const v = VISTAS[vista] || VISTAS.iso;
    hacia = { ...v, enc: (G.casa.encuadres[encuadre] || G.casa.encuadres.zona).slice() };
    if (ya || !cam.enc) { Object.assign(cam, hacia); hacia = null; return; }
    // Alejarse a la casa entera es un plano largo; subir a la vista en plano, algo más corto.
    const lejos = Math.abs(hacia.enc[3] - cam.enc[3]) > 3;
    dur = lejos ? 2400 : 1700;
    desde = { ...cam, enc: cam.enc.slice() }; t0 = reloj();
  }

  function moverCamara(w, h) {
    if (IMOU) {
      // La imagen de la cámara cubre el lienzo; las paredes, enteras.
      const s = Math.max(w / IMOU.W, h / IMOU.H);
      IMOU.k = s * IMOU.f; IMOU.cx = w / 2; IMOU.cy = h / 2;
      [fx, fy, fz] = IMOU.fw;
      for (const m of G.muros) m.hA = m.tope;
      const clave = [w, h, MEZ].join();
      const mueve = IMOU.clave !== clave; IMOU.clave = clave;
      if (MEZ <= 0) return mueve;
      const imouF = IMOU.fw, alto = G.muros.map((m) => m.tope);
      moverIso(w, h);
      if (MEZ < 1) {
        const e = MEZ; fx = imouF[0] + (fx - imouF[0]) * e; fy = imouF[1] + (fy - imouF[1]) * e; fz = imouF[2] + (fz - imouF[2]) * e;
        G.muros.forEach((m, i) => { m.hA = alto[i] + (m.hA - alto[i]) * e; });
      }
      return mueve;
    }
    return moverIso(w, h);
  }

  function moverIso(w, h) {
    const seMueve = avanzarUsuario() | avanzarCine() || !!hacia;
    if (hacia) {
      // Arranca y frena sin aceleraciones bruscas (curva de quinto grado: velocidad y aceleración nulas en los extremos).
      const t = Math.min(1, (reloj() - t0) / dur), e = t * t * t * (t * (t * 6 - 15) + 10);
      for (const k of ["az", "el", "fov", "margen"]) cam[k] = desde[k] + (hacia[k] - desde[k]) * e;
      cam.enc = desde.enc.map((v, i) => v + (hacia.enc[i] - v) * e);
      if (t >= 1) hacia = null;
    }
    const AZ = cam.az + ORB.az + USR.az, EL = cam.el + ORB.el + USR.el;
    const ca = Math.cos(AZ), sa = Math.sin(AZ), ce = Math.cos(EL), se = Math.sin(EL);
    rx = sa; ry = -ca; ux = ca * se; uy = sa * se; uz = ce; fx = ca * ce; fy = sa * ce; fz = -se;
    // El encuadre, movido y acercado con el ratón.
    const mx = (cam.enc[0] + cam.enc[2]) / 2 + USR.px, my = (cam.enc[1] + cam.enc[3]) / 2 + USR.py, hx = ((cam.enc[2] - cam.enc[0]) / 2) * USR.zoom, hy = ((cam.enc[3] - cam.enc[1]) / 2) * USR.zoom;
    const ENC = [mx - hx, my - hy, mx + hx, my + hy];
    tx = mx; ty = my;

    // Las paredes que quedarían delante se bajan para ver dentro.
    const [x0, y0, x1, y1] = ENC, pts = [x0, y0, 0, x1, y0, 0, x1, y1, 0, x0, y1, 0];
    for (const m of G.muros) {
      m.hA = m.bajo ? m.tope : CORTE + (m.tope - CORTE) * suave(-0.1, 0.3, -(ca * m.n[0] + sa * m.n[1]));
      // Lo más alto de las paredes puede salirse. Lo que queda fuera del encuadre cuenta menos cuanto más fuera
      // está, en vez de entrar o salir de golpe: así, al cambiar de encuadre, la escala no da saltos.
      for (const [x, y] of m.muestras) {
        const fuera = Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(y0 - y, 0, y - y1)), k = 1 - suave(0, 0.6, fuera);
        if (k > 0) pts.push(entre(x, x0, x1), entre(y, y0, y1), Math.min(m.hA, 2.4) * k);
      }
    }
    // Encajar: la escala y el centro con los que el encuadre cabe en el lienzo.
    const mg = cam.margen;
    for (let i = 0; i < 4; i++) {
      kap = (2 * S * Math.tan(cam.fov / 2)) / h;
      let a = Infinity, b = -Infinity, c = Infinity, d = -Infinity;
      for (let k = 0; k < pts.length; k += 3) { prIso(pts[k], pts[k + 1], pts[k + 2]); a = Math.min(a, X); b = Math.max(b, X); c = Math.min(c, Y); d = Math.max(d, Y); }
      const f = Math.min((w - 2 * mg) / (b - a), (h - 2 * mg) / (d - c));
      ox += w / 2 - (ox + ((a + b) / 2 - ox) * f); oy += h / 2 - (oy + ((c + d) / 2 - oy) * f); S *= f;
    }
    kap = (2 * S * Math.tan(cam.fov / 2)) / h;
    return seMueve;
  }

  // ---------- La casa: se prepara una vez ----------

  let G = null;

  function montar(casa) {
    const b = { rejilla: [], mueble: [], tenue: [], pilar: [], techo: [], comida: [], alfombra: [], muebleC: [], comidaC: [] }, tapas = [], cajas = [];
    let color = [190, 160, 120];                               // el color de lo que se está montando, para la vista real
    const solido = (x0, y0, x1, y1, z0, z1, col = color) => cajas.push({ x0, y0, x1, y1, z0, z1, color: col });
    const cilindro = (x, y, r, z0, z1, col = color) => cajas.push({ cil: true, x, y, r, x0: x - r, y0: y - r, x1: x + r, y1: y + r, z0, z1, color: col });
    const claro = (c, f) => c.map((v) => Math.min(255, v * f));
    const asientos = [], ANG = { N: Math.PI / 2, S: -Math.PI / 2, E: 0, O: Math.PI };
    // Una pieza orientada: centrada en (x, y), con medio ancho «a» a lo largo del borde y medio fondo «f» según n.
    const pieza = (x, y, n, a, f, z0, z1, col) => (n[0] === 0 ? solido(x - a, y - f, x + a, y + f, z0, z1, col) : solido(x - f, y - a, x + f, y + a, z0, z1, col));
    const PANTALLA = [[64, 128, 196], [214, 224, 232], [34, 44, 60], [86, 156, 136], [226, 214, 196]];
    // Un puesto de trabajo mirando a una silla: monitor con su pie, pantalla encendida, teclado y ratón.
    const puesto = (cx, cy, borde, n, T, semilla) => {
      const at = (d) => [cx + n[0] * d, cy + n[1] * d], lado = n[0] === 0 ? [1, 0] : [0, 1];
      const [mx, my] = at(0.07); pieza(mx, my, n, 0.27, 0.016, T + 0.15, T + 0.47, [26, 28, 32]);
      const [px, py] = at(0.09); pieza(px, py, n, 0.25, 0.004, T + 0.17, T + 0.45, PANTALLA[Math.floor(azar(semilla) * PANTALLA.length)]);
      const [nx, ny] = at(0.04); pieza(nx, ny, n, 0.025, 0.02, T, T + 0.16, [70, 72, 76]);
      pieza(nx, ny, n, 0.11, 0.075, T, T + 0.012, [70, 72, 76]);
      const [kx, ky] = [borde[0] - n[0] * 0.22, borde[1] - n[1] * 0.22]; pieza(kx, ky, n, 0.21, 0.065, T, T + 0.02, [208, 210, 214]);
      pieza(kx + lado[0] * 0.3, ky + lado[1] * 0.3, n, 0.03, 0.05, T, T + 0.025, [208, 210, 214]);
    };
    // Un portátil abierto en una mesa de reuniones.
    const portatil = (bx, by, n, T) => {
      pieza(bx - n[0] * 0.2, by - n[1] * 0.2, n, 0.16, 0.11, T, T + 0.018, [176, 180, 186]);
      pieza(bx - n[0] * 0.32, by - n[1] * 0.32, n, 0.16, 0.008, T + 0.018, T + 0.23, [176, 180, 186]);
      pieza(bx - n[0] * 0.312, by - n[1] * 0.312, n, 0.145, 0.002, T + 0.03, T + 0.22, [56, 110, 170]);
    };
    const lin = (v, x0, y0, z0, x1, y1, z1) => v.push(x0, y0, z0, x1, y1, z1);
    const rect = (v, x0, y0, x1, y1, z) => { lin(v, x0, y0, z, x1, y0, z); lin(v, x1, y0, z, x1, y1, z); lin(v, x1, y1, z, x0, y1, z); lin(v, x0, y1, z, x0, y0, z); };
    const caja = (v0, x0, y0, x1, y1, z0, z1, tapa) => {
      // Las cajas macizas llevan sus aristas aparte: en la vista real las tapan sus caras.
      const v = tapa ? (v0 === b.mueble ? b.muebleC : v0 === b.comida ? b.comidaC : v0) : v0;
      if (tapa) cajas.push({ x0, y0, x1, y1, z0: z0 < 0.2 ? 0 : z0, z1, color });
      rect(v, x0, y0, x1, y1, z1);
      if (z0 > 0.2) rect(v, x0, y0, x1, y1, z0);
      for (const [x, y] of [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) lin(v, x, y, z0, x, y, z1);
      if (tapa) tapas.push([x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1]);
    };
    const aro = (v, x, y, z, r, n = 16) => { for (let i = 0; i < n; i++) { const a = (i / n) * 2 * Math.PI, c = ((i + 1) / n) * 2 * Math.PI; lin(v, x + Math.cos(a) * r, y + Math.sin(a) * r, z, x + Math.cos(c) * r, y + Math.sin(c) * r, z); } };
    const patas = (v, x0, y0, x1, y1, z, d = 0.06) => { for (const [x, y] of [[x0 + d, y0 + d], [x1 - d, y0 + d], [x1 - d, y1 - d], [x0 + d, y1 - d]]) lin(v, x, y, 0, x, y, z); };
    const azar = (s) => { let h = 2166136261; for (const ch of String(s)) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return ((h >>> 0) % 100000) / 100000; };

    // Rejilla de un metro, solo sobre el suelo de hormigón.
    const hormigon = casa.suelos.find((s) => s.tipo === "hormigon").pol;
    const cortes = (fijo, eje) => {                            // por dónde cruza el suelo una línea de la rejilla
      const out = [];
      for (let i = 0; i < hormigon.length; i++) {
        const p = hormigon[i], q = hormigon[(i + 1) % hormigon.length], a = p[eje], c = q[eje];
        if (a > fijo !== c > fijo) out.push(p[1 - eje] + ((fijo - a) / (c - a)) * (q[1 - eje] - p[1 - eje]));
      }
      return out.sort((u, v) => u - v);
    };
    for (let x = 1; x < 13; x++) { const c = cortes(x + 1e-4, 0); for (let i = 0; i + 1 < c.length; i += 2) lin(b.rejilla, x, c[i], 0, x, c[i + 1], 0); }
    for (let y = 1; y < 24; y++) { const c = cortes(y + 1e-4, 1); for (let i = 0; i + 1 < c.length; i += 2) lin(b.rejilla, c[i], y, 0, c[i + 1], y, 0); }

    // Paredes: medidas, puertas y por dónde encajar el encuadre.
    const muros = casa.muros.map((m) => {
      const dx = m.a[0] - m.de[0], dy = m.a[1] - m.de[1], L = Math.hypot(dx, dy), u = [dx / L, dy / L];
      const huecos = (m.adornos || []).filter((a) => a.t === "paso" || a.t === "puerta_nova").map((a) => ({ s: a.s, z: a.t === "paso" ? a.z[1] : a.montante || a.z[1] })).sort((p, q) => p.s[0] - q.s[0]);
      const tramos = [];
      let s = 0;
      for (const hu of [...huecos, { s: [L, L] }]) { if (hu.s[0] - s > 0.02) tramos.push([s, hu.s[0]]); s = Math.max(s, hu.s[1]); }
      // Lo que se rellena de pared en la vista real: todo menos los pasos abiertos (la puerta de Nova pinta la suya).
      const pasos = (m.adornos || []).filter((a) => a.t === "paso").sort((p, q) => p.s[0] - q.s[0]), macizo = [];
      s = 0;
      for (const pa of [...pasos, { s: [L, L], z: [0, 0] }]) { if (pa.s[0] - s > 0.02) macizo.push([s, pa.s[0], 0]); if (pa.z[1] > 0) macizo.push([pa.s[0], pa.s[1], pa.z[1]]); s = Math.max(s, pa.s[1]); }
      const muestras = [];
      for (let t = 0; t <= L; t += 0.5) muestras.push([m.de[0] + u[0] * t, m.de[1] + u[1] * t]);
      return { ...m, L, u, n: [-u[1], u[0]], tope: m.alto ?? casa.techo, bajo: (m.alto ?? 9) <= 1.5, tramos, huecos, macizo, muestras, hA: CORTE };
    });

    // Pilares, con el número que llevan pintado.
    const numeros = [];
    color = [206, 203, 196];
    for (const p of casa.pilares) {
      const w = (p.w ?? 0.45) / 2, d = (p.d ?? 0.45) / 2, h = p.bajo ? CORTE : casa.techo;
      caja(b.pilar, p.x - w, p.y - d, p.x + w, p.y + d, 0, h, true);
      if (p.n) numeros.push({ t: p.n, x: p.x, y: p.y, z: Math.min(2.05, h) });
    }

    // Muebles, en alambre.
    const respaldo = (r, mira, g = 0.22) => ({ N: [r[0], r[1], r[2], r[1] + g], S: [r[0], r[3] - g, r[2], r[3]], E: [r[0], r[1], r[0] + g, r[3]], O: [r[2] - g, r[1], r[2], r[3]] }[mira]);
    const sofa = (r, mira) => {
      caja(b.mueble, ...r, 0.13, 0.44, true); caja(b.mueble, ...respaldo(r, mira), 0.44, 0.84);
      // Cojines sobre el asiento, separados por una raya.
      const g = 0.22, a = { N: [r[0], r[1] + g, r[2], r[3]], S: [r[0], r[1], r[2], r[3] - g], E: [r[0] + g, r[1], r[2], r[3]], O: [r[0], r[1], r[2] - g, r[3]] }[mira] || r;
      const enX = a[2] - a[0] >= a[3] - a[1], largo = enX ? a[2] - a[0] : a[3] - a[1], n = Math.max(1, Math.round(largo / 0.62)), col = claro(color, 1.22);
      for (let i = 0; i < n; i++) {
        const u0 = (enX ? a[0] : a[1]) + (largo * i) / n + 0.025, u1 = (enX ? a[0] : a[1]) + (largo * (i + 1)) / n - 0.025;
        enX ? solido(u0, a[1] + 0.03, u1, a[3] - 0.03, 0.44, 0.52, col) : solido(a[0] + 0.03, u0, a[2] - 0.03, u1, 0.44, 0.52, col);
        const um = (u0 + u1) / 2; asientos.push({ x: enX ? um : (a[0] + a[2]) / 2, y: enX ? (a[1] + a[3]) / 2 : um, z: 0.5, ang: ANG[mira] ?? null, tipo: "sofa" });
      }
    };
    const SILLA = [62, 66, 74];
    const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    let colorSilla = SILLA;
    const sillaDe = (x, y, dx, dy, T = 0.75) => {
      asientos.push({ x, y, z: 0.46, ang: Math.atan2(-dy, -dx), tipo: "mesa", mesa: T });
      rect(b.tenue, x - 0.2, y - 0.2, x + 0.2, y + 0.2, 0.45);
      solido(x - 0.2, y - 0.2, x + 0.2, y + 0.2, 0.42, 0.46, colorSilla);           // asiento y respaldo, del lado de fuera
      solido(dx > 0 ? x + 0.16 : dx < 0 ? x - 0.2 : x - 0.2, dy > 0 ? y + 0.16 : dy < 0 ? y - 0.2 : y - 0.2, dx > 0 ? x + 0.2 : dx < 0 ? x - 0.16 : x + 0.2, dy > 0 ? y + 0.2 : dy < 0 ? y - 0.16 : y + 0.2, 0.46, 0.84, colorSilla);
    };
    const COLORES = { inodoro: [244, 244, 240], lavabo: [244, 244, 240], sofa: [74, 84, 100], sillon: [150, 104, 66], mesa_pales: [178, 140, 92], mesa_comida: [214, 196, 168], banco: [196, 168, 128], mesa: [184, 150, 108], cabina: [64, 70, 76], encimera: [226, 223, 216], nevera: [204, 208, 210] };
    for (const m of casa.muebles) {
      color = m.col ? rgb(m.col) : m.madera ? [190, 150, 104] : COLORES[m.t] || [190, 160, 120];
      colorSilla = typeof m.sillas === "string" ? rgb(m.sillas) : SILLA;
      const r = m.r, alX = r && r[2] - r[0] >= r[3] - r[1];
      if (m.t === "alfombra") { rect(b.alfombra, ...r, 0.005); tapas.push([r[0], r[1], 0, r[2], r[1], 0, r[2], r[3], 0, r[0], r[3], 0]); }
      else if (m.t === "sofa") sofa(r, m.mira);
      else if (m.t === "sillon") sofa([m.x - 0.38, m.y - 0.38, m.x + 0.38, m.y + 0.38], m.mira);
      else if (m.t === "silla") { caja(b.mueble, m.x - 0.21, m.y - 0.21, m.x + 0.21, m.y + 0.21, 0.42, 0.47); patas(b.mueble, m.x - 0.21, m.y - 0.21, m.x + 0.21, m.y + 0.21, 0.42, 0.03); caja(b.mueble, ...respaldo([m.x - 0.21, m.y - 0.21, m.x + 0.21, m.y + 0.21], m.mira, 0.04), 0.47, 0.86);
        solido(m.x - 0.21, m.y - 0.21, m.x + 0.21, m.y + 0.21, 0.42, 0.47, [120, 88, 60]); asientos.push({ x: m.x, y: m.y, z: 0.47, ang: ANG[m.mira] ?? null, tipo: "silla" }); solido(...respaldo([m.x - 0.21, m.y - 0.21, m.x + 0.21, m.y + 0.21], m.mira, 0.04), 0.47, 0.86, [120, 88, 60]); }
      else if (m.t === "mariposa") { aro(b.mueble, m.x, m.y, 0.42, 0.28, 10); for (const [dx, dy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) lin(b.mueble, m.x + dx * 0.25, m.y + dy * 0.25, 0, m.x - dx * 0.12, m.y - dy * 0.12, 0.85); cilindro(m.x, m.y, 0.3, 0.36, 0.44, [124, 74, 44]); asientos.push({ x: m.x, y: m.y, z: 0.42, ang: null, tipo: "silla" }); }
      else if (m.t === "perchero") { aro(b.mueble, m.x, m.y, 0, 0.17, 10); lin(b.mueble, m.x, m.y, 0, m.x, m.y, 1.78); for (const [d, z] of [[0.14, 1.25], [-0.14, 1.4], [0.12, 1.55]]) lin(b.mueble, m.x, m.y, z, m.x + d, m.y - d, z + 0.18); }
      else if (m.t === "puf") { aro(b.mueble, m.x, m.y, 0, 0.42); aro(b.mueble, m.x, m.y, 0.3, 0.34); cilindro(m.x, m.y, 0.4, 0, 0.36, [158, 98, 70]); asientos.push({ x: m.x, y: m.y, z: 0.36, ang: null, tipo: "silla" }); }
      else if (m.t === "mesa_redonda") { const ra = m.radio || 0.45; aro(b.mueble, m.x, m.y, 0.72, ra); for (const a of [0.5, 2.6, 4.7]) lin(b.mueble, m.x, m.y, 0.7, m.x + Math.cos(a) * ra * 0.75, m.y + Math.sin(a) * ra * 0.75, 0); cilindro(m.x, m.y, ra, 0.69, 0.73, [184, 150, 108]); }
      else if (m.t === "mesa_pales") caja(b.mueble, ...r, 0.07, 0.36, true);
      else if (m.t === "mesa_comida") {                        // la mesa de las paellas, donde el simulador pone la barra
        caja(b.comida, ...r, 0.87, 0.92, true); patas(b.comida, ...r, 0.87);
        const largo = alX ? r[2] - r[0] : r[3] - r[1], n = Math.ceil(largo / 0.7), ra = Math.min(0.23, (alX ? r[3] - r[1] : r[2] - r[0]) * 0.46);
        for (let i = 0; i < n; i += 2) { const t = (i + 0.5) / n; const px = alX ? r[0] + largo * t : (r[0] + r[2]) / 2, py = alX ? (r[1] + r[3]) / 2 : r[1] + largo * t;
          aro(b.comida, px, py, 0.93, ra, 12);
          cilindro(px, py, ra, 0.92, 0.96, [64, 64, 68]); cilindro(px, py, ra * 0.84, 0.96, 0.975, [226, 168, 66]);    // paellera y arroz
        }
      } else if (m.t === "banco" || m.t === "mesa") {
        const alto = m.t === "banco" ? 0.75 : m.alto, sep = m.t === "banco" ? 0.32 : 0.25;
        caja(b.mueble, ...r, alto - 0.04, alto, true); patas(b.mueble, ...r, alto - 0.04);
        const largo = alX ? r[2] - r[0] : r[3] - r[1], n = Math.max(1, Math.round(largo / (m.t === "banco" ? 0.8 : 0.75)));
        for (let j = 0; j < n; j++) {
          const p = (alX ? r[0] : r[1]) + (largo * (j + 0.5)) / n, cx = (r[0] + r[2]) / 2, cy = (r[1] + r[3]) / 2;
          if (m.t === "banco") {                               // pantallas en el centro y sillas a los dos lados
            alX ? caja(b.tenue, p - 0.27, cy - 0.02, p + 0.27, cy + 0.02, 0.86, 1.2) : caja(b.tenue, cx - 0.02, p - 0.27, cx + 0.02, p + 0.27, 0.86, 1.2);
            for (const lado of [0, 1]) if (azar(r.join() + j + lado) < 0.8) {
              const n = alX ? [0, lado ? 1 : -1] : [lado ? 1 : -1, 0], borde = alX ? [p, lado ? r[3] : r[1]] : [lado ? r[2] : r[0], p];
              alX ? sillaDe(p, lado ? r[3] + sep : r[1] - sep, 0, n[1], alto) : sillaDe(lado ? r[2] + sep : r[0] - sep, p, n[0], 0, alto);
              puesto(alX ? p : cx, alX ? cy : p, borde, n, alto, r.join() + j + lado + "p");
            }
          } else if (m.sillas) for (const lado of [0, 1]) {
            const n = alX ? [0, lado ? 1 : -1] : [lado ? 1 : -1, 0], borde = alX ? [p, lado ? r[3] : r[1]] : [lado ? r[2] : r[0], p];
            alX ? sillaDe(p, lado ? r[3] + sep : r[1] - sep, 0, n[1], alto) : sillaDe(lado ? r[2] + sep : r[0] - sep, p, n[0], 0, alto);
            if (m.portatiles !== false && azar(r.join() + j + lado + "l") < 0.55) portatil(borde[0], borde[1], n, alto);
          }
          else if (m.taburetes) aro(b.tenue, r[0] - 0.3, p, 0.7, 0.16, 8);
        }
      } else if (m.t === "cabina") caja(b.mueble, ...r, 0, 2.2, true);
      else if (m.t === "encimera") {
        // Muebles blancos de cajones con encimera de madera. Encima, lo que diga «cosas» ([qué, metros desde el
        // principio]): microondas, cafetera, la vinoteca negra, el hervidor y el fregadero.
        caja(b.muebleC, ...r, 0, 0.9, false);
        const n = { N: [0, 1], S: [0, -1], E: [1, 0], O: [-1, 0] }[m.mira] || (alX ? [0, 1] : [-1, 0]);
        const largo = alX ? r[2] - r[0] : r[3] - r[1], u0 = alX ? r[0] : r[1], fondo = alX ? r[3] - r[1] : r[2] - r[0];
        const c0 = alX ? (r[1] + r[3]) / 2 : (r[0] + r[2]) / 2;
        const en = (u, f) => (alX ? [u, c0 + n[1] * f] : [c0 + n[0] * f, u]);
        solido(...r, 0, 0.1, [196, 196, 192]);                                         // zócalo
        const fr = 0.01, fz = 0.86;                                                    // el frente, un poco hacia dentro
        alX ? solido(r[0], r[1] + (n[1] < 0 ? fr : 0), r[2], r[3] - (n[1] > 0 ? fr : 0), 0.1, fz, [242, 242, 238]) : solido(r[0] + (n[0] < 0 ? fr : 0), r[1], r[2] - (n[0] > 0 ? fr : 0), r[3], 0.1, fz, [242, 242, 238]);
        const z = 0.86, k = 0.03;
        solido(r[0] - (n[0] < 0 ? k : 0), r[1] - (n[1] < 0 ? k : 0), r[2] + (n[0] > 0 ? k : 0), r[3] + (n[1] > 0 ? k : 0), z, z + 0.04, [184, 128, 70]);
        const pz = (u, a, f, z0, z1, col, df = 0) => { const [x, y] = en(u0 + u, df); alX ? solido(x - a, y - f, x + a, y + f, z0, z1, col) : solido(x - f, y - a, x + f, y + a, z0, z1, col); };
        const Z = z + 0.04;
        for (const [q, u] of m.cosas || [["microondas", largo * 0.18], ["cafetera", largo * 0.38], ["fregadero", largo * 0.62], ["hervidor", largo * 0.84]]) {
          if (q === "microondas") { pz(u, 0.25, 0.18, Z, Z + 0.3, [232, 232, 228], -0.06); pz(u - 0.05, 0.15, 0.005, Z + 0.05, Z + 0.25, [34, 36, 40], -0.06 + 0.18); }
          else if (q === "cafetera") { pz(u, 0.17, 0.2, Z, Z + 0.46, [24, 24, 26], -0.06); pz(u, 0.07, 0.005, Z + 0.26, Z + 0.38, [70, 150, 220], -0.06 + 0.2); }
          else if (q === "vinoteca") { pz(u, 0.15, 0.2, Z, Z + 0.42, [22, 22, 24], -0.06); pz(u, 0.1, 0.005, Z + 0.06, Z + 0.36, [120, 170, 210], -0.06 + 0.2); }
          else if (q === "hervidor") { const [x, y] = en(u0 + u, -0.12); cilindro(x, y, 0.08, Z, Z + 0.24, [32, 32, 34]); }
          else if (q === "fregadero") { pz(u, 0.24, fondo * 0.3, Z - 0.005, Z + 0.003, [150, 156, 160]); const [x, y] = en(u0 + u, -fondo * 0.38); cilindro(x, y, 0.018, Z, Z + 0.3, [170, 174, 178]); }
        }
        // Los cajones: una raya de luz en el panel y en la vista real.
        const nc = Math.max(1, Math.round(largo / 0.6));
        for (let i = 1; i < nc; i++) { const [x, y] = en(u0 + (largo * i) / nc, fondo / 2 + 0.002); lin(b.tenue, x, y, 0.12, x, y, 0.84); }
        for (const zc of [0.5]) { const [xa, ya] = en(u0, fondo / 2 + 0.002), [xb, yb] = en(u0 + largo, fondo / 2 + 0.002); lin(b.tenue, xa, ya, zc, xb, yb, zc); }
      } else if (m.t === "nevera") {
        // Dos neveras de acero juntas, cada una con su nevera arriba, el congelador abajo y los tiradores.
        caja(b.muebleC, ...r, 0, 1.9, false);
        const np = m.puertas || 1, largo = alX ? r[2] - r[0] : r[3] - r[1];
        const fuera = { N: [0, 1], S: [0, -1], E: [1, 0], O: [-1, 0] }[m.mira] || [1, 0];
        for (let i = 0; i < np; i++) {
          const a = (alX ? r[0] : r[1]) + (largo * i) / np + 0.01, b2 = (alX ? r[0] : r[1]) + (largo * (i + 1)) / np - 0.01, alto = i ? 1.85 : 1.9;
          alX ? solido(a, r[1], b2, r[3], 0, alto, [178, 182, 186]) : solido(r[0], a, r[2], b2, 0, alto, [178, 182, 186]);
          const t = alX ? [a + 0.06, (m.mira === "N" ? r[3] : r[1])] : [(m.mira === "O" ? r[0] : r[2]), a + 0.06];
          const pared = (z0, z1, col, d = 0.004) => (alX ? solido(a, t[1] - (fuera[1] > 0 ? 0 : d), b2, t[1] + (fuera[1] > 0 ? d : 0), z0, z1, col) : solido(t[0] - (fuera[0] > 0 ? 0 : d), a, t[0] + (fuera[0] > 0 ? d : 0), b2, z0, z1, col));
          pared(0.72, 0.735, [86, 88, 92]);                                            // la junta entre nevera y congelador
          lin(b.muebleC, t[0], t[1], 0.72, alX ? b2 : t[0], alX ? t[1] : b2, 0.72);
          lin(b.muebleC, t[0], t[1], 0.9, t[0], t[1], 1.5); solido(t[0] - 0.012, t[1] - 0.012, t[0] + 0.012, t[1] + 0.012, 0.9, 1.5, [70, 72, 76]);
          solido(t[0] - 0.012, t[1] - 0.012, t[0] + 0.012, t[1] + 0.012, 0.45, 0.66, [70, 72, 76]);
          if (!i) { const c = alX ? [(a + b2) / 2, t[1]] : [t[0], (a + b2) / 2]; solido(c[0] - 0.06, c[1] - 0.06, c[0] + 0.06, c[1] + 0.06, 1.42, 1.5, [24, 26, 30]); }   // la pantalla de la Beko
        }
      } else if (m.t === "inodoro") {
        // Inodoro cuadrado, blanco, con la cisterna contra la pared de atrás.
        const d = { N: [0, -1], S: [0, 1], E: [-1, 0], O: [1, 0] }[m.mira] || [1, 0];
        // Una caja que va de f0 a f1 hacia la pared y ±a de lado.
        const bx = (f0, f1, a) => { const p = [m.x + d[0] * f0, m.y + d[1] * f0], q = [m.x + d[0] * f1, m.y + d[1] * f1], ax = Math.abs(d[1]) * a, ay = Math.abs(d[0]) * a;
          return [Math.min(p[0], q[0]) - ax, Math.min(p[1], q[1]) - ay, Math.max(p[0], q[0]) + ax, Math.max(p[1], q[1]) + ay]; };
        const taza = bx(-0.32, 0.18, 0.18), cis = bx(0.16, 0.32, 0.19);
        caja(b.muebleC, ...taza, 0, 0.42, false); caja(b.muebleC, ...cis, 0.3, 0.8, false);
        solido(...taza, 0, 0.4, [238, 238, 234]); solido(taza[0] + 0.02, taza[1] + 0.02, taza[2] - 0.02, taza[3] - 0.02, 0.4, 0.43, [248, 248, 246]);
        solido(...cis, 0.3, 0.8, [244, 244, 240]);
      } else if (m.t === "lavabo") {
        // Encimera de madera con un lavabo blanco encima, como en los aseos.
        const rr = r || [m.x - 0.25, m.y - 0.2, m.x + 0.25, m.y + 0.2], cx = (rr[0] + rr[2]) / 2, cy = (rr[1] + rr[3]) / 2;
        caja(b.muebleC, ...rr, 0.8, 0.85, false); patas(b.muebleC, ...rr, 0.8, 0.04);
        solido(...rr, 0.8, 0.85, [176, 124, 72]);
        solido(cx - 0.2, cy - 0.14, cx + 0.2, cy + 0.14, 0.85, 0.97, [246, 246, 244]); solido(cx - 0.16, cy - 0.1, cx + 0.16, cy + 0.1, 0.97, 0.972, [200, 208, 212]);
        rect(b.muebleC, cx - 0.2, cy - 0.14, cx + 0.2, cy + 0.14, 0.97);
      } else if (m.t === "carrito") {
        // Carrito blanco de cajones, con ruedas.
        caja(b.muebleC, ...r, 0.05, 0.78, false); solido(...r, 0.05, 0.78, [236, 236, 232]);
        for (const zc of [0.3, 0.54]) { lin(b.tenue, r[0], r[1] - 0.002, zc, r[2], r[1] - 0.002, zc); lin(b.tenue, r[0] - 0.002, r[1], zc, r[0] - 0.002, r[3], zc); }
      } else if (m.t === "estanteria") {
        // Estantería metálica de ángulo ranurado: cuatro postes, baldas grises y, si las tiene, libros y una caja.
        const z1 = 1.9, baldas = [0.12, 0.6, 1.08, 1.56, 1.88];
        for (const [x, y] of [[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]]) { lin(b.muebleC, x, y, 0, x, y, z1); solido(x - 0.015, y - 0.015, x + 0.015, y + 0.015, 0, z1, [40, 44, 52]); }
        for (const zb of baldas) { rect(b.muebleC, ...r, zb); solido(r[0] + 0.01, r[1] + 0.01, r[2] - 0.01, r[3] - 0.01, zb - 0.02, zb, [176, 180, 182]); }
        const alX2 = r[2] - r[0] >= r[3] - r[1], L2 = alX2 ? r[2] - r[0] : r[3] - r[1], LIB = [[176, 52, 44], [40, 70, 120], [222, 206, 170], [60, 110, 80], [200, 150, 60], [90, 60, 110]];
        for (const [k, zb] of baldas.slice(0, 4).entries()) {
          if (m.libros ? k === 0 : k === 3) continue;
          let u = 0.04 + azar(r.join() + k) * 0.1;
          while (u < L2 * (m.libros ? 0.62 : 0.85)) {
            const w = m.libros ? 0.025 + azar(r.join() + k + u) * 0.03 : 0.2 + azar(r.join() + k + u) * 0.12, h = m.libros ? 0.18 + azar(u + k) * 0.08 : 0.16 + azar(u * 3) * 0.14;
            const col = m.libros ? LIB[Math.floor(azar(k + "l" + u) * LIB.length)] : [196, 170, 128];
            const a = (alX2 ? r[0] : r[1]) + u;
            alX2 ? solido(a, r[1] + 0.05, a + w, r[3] - 0.05, zb, zb + h, col) : solido(r[0] + 0.05, a, r[2] - 0.05, a + w, zb, zb + h, col);
            u += w + (m.libros ? 0.004 : 0.05);
          }
        }
        if (m.libros) { const a = (alX2 ? r[0] : r[1]) + L2 * 0.72; alX2 ? solido(a, r[1] + 0.05, a + 0.24, r[3] - 0.05, 0.6, 0.76, [240, 240, 238]) : solido(r[0] + 0.05, a, r[2] - 0.05, a + 0.24, 0.6, 0.76, [240, 240, 238]); }   // el botiquín
      } else if (m.t === "barra") {
        // Barra de madera pegada a la pared, con dos patas de acero y taburetes de metal delante.
        const alto = m.alto || 1.05, n = { N: [0, 1], S: [0, -1], E: [1, 0], O: [-1, 0] }[m.mira] || [-1, 0];
        caja(b.muebleC, ...r, alto - 0.05, alto, false); solido(...r, alto - 0.05, alto, [184, 128, 70]);
        const largo = alX ? r[2] - r[0] : r[3] - r[1], fr = n[0] < 0 ? r[0] + 0.06 : n[0] > 0 ? r[2] - 0.06 : 0, fy = n[1] < 0 ? r[1] + 0.06 : n[1] > 0 ? r[3] - 0.06 : 0;
        for (const t of [0.12, 0.88]) {
          const [x, y] = alX ? [r[0] + largo * t, fy] : [fr, r[1] + largo * t];
          lin(b.muebleC, x, y, 0, x, y, alto - 0.05); solido(x - 0.02, y - 0.02, x + 0.02, y + 0.02, 0, alto - 0.05, [150, 154, 158]);
        }
        const nt = m.taburetes || 0, metal = [128, 132, 136];
        for (let i = 0; i < nt; i++) {
          const u = largo * (i + 0.5) / nt, sx = alX ? r[0] + u : (n[0] < 0 ? r[0] - 0.3 : r[2] + 0.3), sy = alX ? (n[1] < 0 ? r[1] - 0.3 : r[3] + 0.3) : r[1] + u;
          caja(b.mueble, sx - 0.17, sy - 0.17, sx + 0.17, sy + 0.17, 0.7, 0.74, false);
          for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { lin(b.mueble, sx + dx * 0.22, sy + dy * 0.22, 0, sx + dx * 0.16, sy + dy * 0.16, 0.7); solido(sx + dx * 0.19 - 0.015, sy + dy * 0.19 - 0.015, sx + dx * 0.19 + 0.015, sy + dy * 0.19 + 0.015, 0, 0.7, metal); }
          solido(sx - 0.17, sy - 0.17, sx + 0.17, sy + 0.17, 0.7, 0.74, metal);
        }
      } else if (m.t === "basura") {
        // Junto al tabique: el bidón azul, el cubo de pedal de acero y unas bolsas negras.
        aro(b.muebleC, m.x, m.y, 0.84, 0.24, 12); aro(b.muebleC, m.x + 0.36, m.y - 0.02, 0.44, 0.14, 10);
        cilindro(m.x, m.y, 0.24, 0, 0.84, [40, 84, 176]); cilindro(m.x, m.y, 0.17, 0.84, 0.88, [30, 30, 32]);
        cilindro(m.x + 0.36, m.y - 0.02, 0.14, 0, 0.44, [176, 180, 184]);
        cilindro(m.x - 0.12, m.y + 0.34, 0.2, 0, 0.32, [28, 28, 30]); cilindro(m.x + 0.22, m.y + 0.36, 0.17, 0, 0.26, [36, 36, 38]);
      }
    }

    // Lo que cuelga del techo: lámparas y conductos, apenas marcados.
    for (const [x, y] of casa.lamparas) { lin(b.techo, x, y, casa.techo, x, y, 2.65); aro(b.techo, x, y, 2.45, 0.24, 12); }
    for (const d of casa.conductos) for (const [dz, dl] of [[d.r, 0], [-d.r, 0], [0, d.r], [0, -d.r]]) {
      const L = Math.hypot(d.a[0] - d.de[0], d.a[1] - d.de[1]), nx = -(d.a[1] - d.de[1]) / L, ny = (d.a[0] - d.de[0]) / L;
      lin(b.techo, d.de[0] + nx * dl, d.de[1] + ny * dl, d.z + dz, d.a[0] + nx * dl, d.a[1] + ny * dl, d.z + dz);
    }

    G = { casa, muros, numeros, tapas: tapas.map((t) => new Float32Array(t)), hormigon, cajas, asientos };
    for (const k in b) G[k] = new Float32Array(b[k]);
    CAM = casa.camara ? geoCamara(casa.camara) : null;
    cam.enc = null; fondoDe = ""; claveGL = "";
  }

  // ---------- Dibujo de la casa ----------
  // Cada línea se traza suelta: en el lienzo acelerado, un trazo con muchas líneas a la vez va por
  // el camino lento (se pinta en la CPU) y sueltas van unas quince veces más deprisa.

  let ANCHO = 0, ALTO = 0;
  function linea(c, x0, y0, x1, y1) {
    if ((x0 < 0 && x1 < 0) || (y0 < 0 && y1 < 0) || (x0 > ANCHO && x1 > ANCHO) || (y0 > ALTO && y1 > ALTO)) return;      // fuera del lienzo
    c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke();
  }
  function trazos(c, v, color, ancho) {
    c.strokeStyle = color; c.lineWidth = ancho;
    for (let i = 0; i < v.length; i += 6) { pr(v[i], v[i + 1], v[i + 2]); const x = X, y = Y; pr(v[i + 3], v[i + 4], v[i + 5]); linea(c, x, y, X, Y); }
  }
  function camino(c, pol, z = 0) { c.beginPath(); pol.forEach(([x, y], i) => { pr(x, y, z); i ? c.lineTo(X, Y) : c.moveTo(X, Y); }); c.closePath(); }
  const enMuro = (m, s, z) => pr(m.de[0] + m.u[0] * s, m.de[1] + m.u[1] * s, z);
  function cuadro(c, m, s0, s1, z0, z1) { c.beginPath(); enMuro(m, s0, z0); c.moveTo(X, Y); enMuro(m, s1, z0); c.lineTo(X, Y); enMuro(m, s1, z1); c.lineTo(X, Y); enMuro(m, s0, z1); c.lineTo(X, Y); c.closePath(); }
  function raya(c, m, s0, z0, s1, z1) { enMuro(m, s0, z0); const x = X, y = Y; enMuro(m, s1, z1); linea(c, x, y, X, Y); }
  function marco(c, m, s0, s1, z0, z1) { raya(c, m, s0, z0, s1, z0); raya(c, m, s1, z0, s1, z1); raya(c, m, s1, z1, s0, z1); raya(c, m, s0, z1, s0, z0); }

  function suelos(c) {
    for (const s of G.casa.suelos) { camino(c, s.pol); const [o, r] = SUELO[s.tipo] || SUELO.hormigon; c.fillStyle = mz(o, luzCasa(r)); c.fill(); }
    if (real > 0.01) {
      // El damero de baldosas y la luz que dejan las lámparas en el suelo.
      const d = G.casa.suelos.find((s) => s.tipo === "damero");
      if (d) {
        // Baldosa pequeña de cemento en damero: gris claro y gris pardo, como en el pasillo de los baños.
        const xs = d.pol.map((p) => p[0]), ys = d.pol.map((p) => p[1]), L = 0.16, x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
        const tinta = luzCasa([86, 78, 70]).slice(0, 3).map(Math.round);
        let fuera = 0;                                          // si cae entero fuera de la pantalla, no se dibuja
        for (const [x, y] of [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) { pr(x, y, 0); fuera |= 1 << (X < 0 ? 0 : X > ANCHO ? 1 : Y < 0 ? 2 : Y > ALTO ? 3 : 4); }
        if (fuera & 16 || [1, 2, 4, 8].filter((b) => fuera & b).length > 1) {
          if (Q * L < 2.5) { camino(c, d.pol); c.fillStyle = `rgba(${tinta},${(0.45 * real).toFixed(3)})`; c.fill(); }   // de lejos, su tono medio
          else {
            c.save(); camino(c, d.pol); c.clip(); c.fillStyle = `rgba(${tinta},${(0.9 * real).toFixed(3)})`;
            c.beginPath();                                      // todas las baldosas oscuras en un solo relleno
            for (let x = x0, i = 0; x < x1; x += L, i++) for (let y = y0, j = 0; y < y1; y += L, j++) if ((i + j) % 2) {
              pr(x, y, 0); c.moveTo(X, Y); pr(x + L, y, 0); c.lineTo(X, Y); pr(x + L, y + L, 0); c.lineTo(X, Y); pr(x, y + L, 0); c.lineTo(X, Y); c.closePath();
            }
            c.fill(); c.restore();
          }
        }
      }
      c.save(); camino(c, G.hormigon); c.clip();
      const fuerza = 0.5 + 1.3 * NOCHE;
      for (const [x, y] of G.casa.lamparas) for (const [ra, al0] of [[2.8, 0.045], [1.9, 0.055], [1.15, 0.065], [0.6, 0.06]]) {
        const al = al0 * fuerza;
        c.beginPath(); for (let i = 0; i < 20; i++) { const a = (i / 20) * 6.2832; pr(x + Math.cos(a) * ra, y + Math.sin(a) * ra, 0); i ? c.lineTo(X, Y) : c.moveTo(X, Y); }
        c.closePath(); c.fillStyle = `rgba(255,226,170,${(al * real).toFixed(3)})`; c.fill();
      }
      c.restore();
      // Donde la pared se junta con el suelo llega menos luz: dos franjas oscuras a cada lado.
      for (const m of G.muros) for (const [d, al] of [[0.34, 0.09], [0.14, 0.11]]) for (const lado of [1, -1]) {
        const nx = m.n[0] * d * lado, ny = m.n[1] * d * lado;
        c.beginPath(); pr(m.de[0], m.de[1], 0.003); c.moveTo(X, Y); pr(m.a[0], m.a[1], 0.003); c.lineTo(X, Y);
        pr(m.a[0] + nx, m.a[1] + ny, 0.003); c.lineTo(X, Y); pr(m.de[0] + nx, m.de[1] + ny, 0.003); c.lineTo(X, Y); c.closePath();
        c.fillStyle = `rgba(0,0,0,${(al * real).toFixed(3)})`; c.fill();
      }
    }
    trazos(c, G.rejilla, mz([...LIN, 0.075], [40, 36, 32, 0.13]), 1);
    const alf = [[150, 74, 58], [92, 104, 122]];
    G.tapas.filter((t) => t[2] === 0).forEach((t, k) => {
      c.beginPath(); for (let i = 0; i < t.length; i += 3) { pr(t[i], t[i + 1], t[i + 2]); i ? c.lineTo(X, Y) : c.moveTo(X, Y); }
      c.fillStyle = mz([...LIN, 0.035], [...alf[k % 2], 0.92]); c.fill();
    });
    trazos(c, G.alfombra, mz([...LIN, 0.16], [40, 30, 26, 0.35]), 1);
  }

  function paredes(c) {
    // En la vista real las paredes son opacas: se pintan de la más lejana a la más cercana, con la luz
    // según hacia dónde miran.
    const lista = real > 0.01 ? G.muros.slice().sort((p, q) => ((q.de[0] + q.a[0]) * fx + (q.de[1] + q.a[1]) * fy) - ((p.de[0] + p.a[0]) * fx + (p.de[1] + p.a[1]) * fy)) : G.muros;
    for (const m of lista) {
      const luz = 0.8 + 0.2 * Math.abs(m.n[0] * 0.55 - m.n[1] * 0.83), mat = MAT[m.mat] || MAT.blanco;
      c.fillStyle = mz(OSC[m.mat] || OSC.blanco, luzCasa([mat[0] * luz, mat[1] * luz, mat[2] * luz, mat[3]]));
      for (const [s0, s1, z0] of m.macizo) if (m.hA > z0) { cuadro(c, m, s0, s1, z0, m.hA); c.fill(); }   // los pasos quedan abiertos
      if (real > 0.01 && m.mat === "cristal") cristalera(c, m, luz);
      if (real > 0.01 && m.hA > 0.15) textura(c, m, luz);
      if (real > 0.01) {                                       // el canto de la pared, con su grosor: desde arriba se ve como en un plano
        const g = m.bajo ? 0.05 : 0.075, nx = m.n[0] * g, ny = m.n[1] * g, z = m.hA;
        c.fillStyle = m.mat === "cristal" ? `rgba(30,32,34,${real.toFixed(3)})` : `rgba(${luzCasa(m.mat === "azulejo" ? MAT.blanco : mat).slice(0, 3).map((v) => Math.round(v * 0.72))},${real.toFixed(3)})`;
        for (const [s0, s1, z0] of m.macizo) if (z > z0) {
          const p0 = [m.de[0] + m.u[0] * s0, m.de[1] + m.u[1] * s0], p1 = [m.de[0] + m.u[0] * s1, m.de[1] + m.u[1] * s1];
          c.beginPath(); pr(p0[0] + nx, p0[1] + ny, z); c.moveTo(X, Y); pr(p1[0] + nx, p1[1] + ny, z); c.lineTo(X, Y);
          pr(p1[0] - nx, p1[1] - ny, z); c.lineTo(X, Y); pr(p0[0] - nx, p0[1] - ny, z); c.lineTo(X, Y); c.closePath(); c.fill();
        }
      }
      if (real > 0.01 && m.hA > 0.15) {                       // rodapié, menos en los pasos
        c.fillStyle = `rgba(70,64,58,${(0.6 * real).toFixed(3)})`;
        for (const [s0, s1, z0] of m.macizo) if (!z0) { cuadro(c, m, s0, s1, 0, Math.min(0.1, m.hA)); c.fill(); }
      }
    }
    // Arriba y a los lados, tenue; a ras de suelo, la línea de luz que dibuja la sala.
    c.strokeStyle = mz([...LIN, 0.3], [70, 64, 58, 0.5]); c.lineWidth = 1;
    for (const m of G.muros) {
      raya(c, m, 0, m.hA, m.L, m.hA); raya(c, m, 0, 0, 0, m.hA); raya(c, m, m.L, 0, m.L, m.hA);
      for (const hu of m.huecos) {
        const z = Math.min(hu.z, m.hA);
        raya(c, m, hu.s[0], 0, hu.s[0], z); raya(c, m, hu.s[1], 0, hu.s[1], z);
        if (m.hA >= hu.z) raya(c, m, hu.s[0], hu.z, hu.s[1], hu.z);
      }
    }
    for (const m of G.muros) {
      const verde = m.mat === "verde";
      c.strokeStyle = verde ? mz([120, 205, 105, 0.95], [40, 80, 36, 0.9]) : mz([...LIN, 0.9], [60, 56, 50, 0.85]); c.lineWidth = verde ? 2.5 : 1.7;
      for (const [a, b] of m.tramos) raya(c, m, a, 0, b, 0);
    }

    // Lo que hay en cada pared, si la pared está levantada hasta ahí.
    for (const m of G.muros) for (const a of m.adornos || []) {
      if (!Array.isArray(a.z)) {
        if (a.t === "logo_nova") logoNova(c, m, a);
        else if (real > 0.01 && Array.isArray(a.s) && a.t === "bombillas" && m.hA > a.z + 0.1) {
          // La tira de bombillas de filamento: una barra fina y, en cada bombilla, su luz cálida.
          c.strokeStyle = `rgba(40,38,36,${(0.9 * real).toFixed(3)})`; c.lineWidth = 1.5; raya(c, m, a.s[0], a.z, a.s[1], a.z);
          for (let i = 0; i < (a.n || 3); i++) {
            const sv = a.s[0] + ((a.s[1] - a.s[0]) * (i + 0.5)) / (a.n || 3);
            enMuro(m, sv, a.z - 0.06);
            for (const [r, al] of [[0.3, 0.08], [0.15, 0.16], [0.05, 0.9]]) { c.beginPath(); c.arc(X, Y, Math.max(1.2, r * Q), 0, 6.2832); c.fillStyle = `rgba(255,${r < 0.1 ? 214 : 176},${r < 0.1 ? 140 : 80},${(al * real * (r < 0.1 ? 1 : 0.5 + 0.5 * NOCHE)).toFixed(3)})`; c.fill(); }
          }
        } else if (real > 0.01 && !Array.isArray(a.s) && m.hA > a.z + 0.2) {
          if (a.t === "salida") cartel(c, m, a.s, a.z, 0.36, 0.13, `rgba(30,140,80,${real.toFixed(3)})`, `rgba(240,250,240,${(0.9 * real).toFixed(3)})`);
          else if (a.t === "sin_salida") cartel(c, m, a.s, a.z, 0.4, 0.12, `rgba(196,44,40,${real.toFixed(3)})`, `rgba(250,236,232,${(0.9 * real).toFixed(3)})`);
          else if (a.t === "extintor") { cuadro(c, m, a.s - 0.08, a.s + 0.08, a.z - 0.45, a.z + 0.1); c.fillStyle = `rgba(190,30,30,${real.toFixed(3)})`; c.fill(); cartel(c, m, a.s, a.z + 0.28, 0.16, 0.22, `rgba(200,40,36,${real.toFixed(3)})`, `rgba(250,236,232,${(0.8 * real).toFixed(3)})`); }
        }
        continue;
      }
      const [s0, s1] = a.s, z0 = a.z[0], z1 = Math.min(a.z[1], m.hA);
      if (z1 < z0 + 0.08) continue;
      c.lineWidth = 1;
      if (a.t === "paves") {
        cuadro(c, m, s0, s1, z0, z1); c.fillStyle = mz([190, 226, 242, 0.1], [...mezclar([252, 214, 168], [64, 86, 116], NOCHE), 0.95]); c.fill();
        c.strokeStyle = mz([190, 226, 242, 0.2], [236, 244, 246, 0.9]);
        for (let i = 1; i < a.cols; i++) raya(c, m, s0 + ((s1 - s0) * i) / a.cols, z0, s0 + ((s1 - s0) * i) / a.cols, z1);
        for (let j = 1; j < a.filas; j++) { const z = z0 + ((a.z[1] - z0) * j) / a.filas; if (z < z1) raya(c, m, s0, z, s1, z); }
        c.strokeStyle = mz([190, 226, 242, 0.55], [150, 160, 162, 0.9]); marco(c, m, s0, s1, z0, z1);
      } else if (a.t === "ventana") {
        cuadro(c, m, s0, s1, z0, z1); c.fillStyle = mz([120, 160, 205, 0.07], [...mezclar([244, 178, 112], [30, 46, 78], NOCHE), 0.95]); c.fill();
        if (real > 0.01) { cuadro(c, m, s0, s1, z0, z0 + (z1 - z0) * 0.45); c.fillStyle = `rgba(${mezclar([255, 226, 160], [70, 96, 140], NOCHE).map(Math.round)},${(0.35 * real).toFixed(3)})`; c.fill(); }   // el cielo, más claro abajo
        c.strokeStyle = mz([...LIN, 0.45], [48, 52, 56, 0.95]); c.lineWidth = 1 + real; marco(c, m, s0, s1, z0, z1); raya(c, m, (s0 + s1) / 2, z0, (s0 + s1) / 2, z1);
      } else if (a.t === "puerta") {
        // Puerta blanca con marco, tirador y, en los aseos, el cartel.
        cuadro(c, m, s0, s1, z0, z1); c.fillStyle = mz([150, 186, 204, 0.06], luzCasa([240, 238, 232, 1])); c.fill();
        if (a.corredera && real > 0.01) {                      // corredera entreabierta: el hueco oscuro del cuarto
          const sa = s0 + (s1 - s0) * a.corredera;
          cuadro(c, m, sa, s1, z0, z1); c.fillStyle = `rgba(28,26,26,${real.toFixed(3)})`; c.fill();
          c.strokeStyle = `rgba(150,154,158,${(0.8 * real).toFixed(3)})`; c.lineWidth = 1;   // la estantería que se ve dentro
          for (const zz of [0.5, 0.95, 1.4]) if (zz < z1) raya(c, m, sa + 0.02, zz, s1 - 0.02, zz);
          raya(c, m, sa, z0, sa, z1);
        }
        c.strokeStyle = mz([...LIN, 0.5], [176, 172, 164, 1]); c.lineWidth = 1.2; marco(c, m, s0, s1, z0, z1);
        if (z1 > 1.1 && !a.corredera) { c.strokeStyle = mz([...LIN, 0.6], [70, 70, 74, 1]); c.lineWidth = 2; raya(c, m, s1 - 0.08, 1.0, s1 - 0.17, 1.0); }
        if (a.aseo && z1 > 1.7 && real > 0.01) { c.fillStyle = `rgba(30,30,32,${real.toFixed(3)})`; cuadro(c, m, (s0 + s1) / 2 - 0.05, (s0 + s1) / 2 + 0.05, 1.5, 1.66); c.fill(); }
      } else if (a.t === "paso" && real > 0.01) {             // el marco blanco del paso abierto
        c.strokeStyle = `rgba(${luzCasa([214, 210, 202]).slice(0, 3).map(Math.round)},${real.toFixed(3)})`; c.lineWidth = 2.5;
        raya(c, m, s0, 0, s0, z1); raya(c, m, s1, 0, s1, z1); if (z1 >= a.z[1]) raya(c, m, s0, z1, s1, z1);
      } else if (a.t === "tele") {
        cuadro(c, m, s0, s1, z0, z1); c.fillStyle = mz([228, 240, 245, 0.14], [22, 26, 30, 1]); c.fill();
        c.strokeStyle = mz([228, 240, 245, 0.7], [10, 10, 12, 1]); c.lineWidth = 1.2; marco(c, m, s0, s1, z0, z1);
      } else if (a.t === "puerta_nova") {
        // La puerta: marco, dos hojas y la marca de Nova en la de la izquierda.
        const medio = (s0 + s1) / 2;
        cuadro(c, m, s0, s1, 0, z1); c.fillStyle = mz([58, 165, 143, 0.1], [44, 70, 68, 0.92]); c.fill();
        c.strokeStyle = mz([80, 205, 178, 0.95], [30, 34, 36, 1]); raya(c, m, medio, 0, medio, z1);
        c.lineWidth = 1.8; marco(c, m, s0, s1, 0, z1);
        if (m.hA > 1.75) {
          const an = (medio - s0) * 0.62, sa = s0 + (medio - s0 - an) / 2, mk = (u, v) => enMuro(m, sa + an * u, 1.72 - 0.86 * v);
          for (const [x2, al] of [[0, 0.95], [1, 0.55]]) {
            c.beginPath(); mk(0.5, 0); c.moveTo(X, Y); mk(x2, 1); c.lineTo(X, Y); mk(0.5, 0.66); c.lineTo(X, Y); c.closePath();
            c.fillStyle = `rgba(80,205,178,${al})`; c.fill();
          }
        }
      }
    }
  }

  // Textura de las paredes en la vista real: hojas en la pared verde (es un jardín vertical) y juntas en el ladrillo.
  function textura(c, m, luz) {
    if (m.mat === "verde") {
      let h = 12345;
      const azar = () => ((h = (Math.imul(h, 1103515245) + 12345) >>> 0) / 4294967296);
      const n = Math.round(m.L * Math.min(m.hA, 3) * 26), tonos = [[46, 98, 44], [72, 140, 60], [98, 160, 70], [38, 80, 40]];
      c.globalAlpha = real;
      for (let i = 0; i < n; i++) {
        const sv = azar() * m.L, z = azar() * Math.min(m.hA, 3.4), t = 0.07 + azar() * 0.08, col = tonos[(azar() * 4) | 0];
        if (z + t > m.hA) continue;
        c.beginPath(); enMuro(m, sv, z + t); c.moveTo(X, Y); enMuro(m, sv + t * 0.8, z); c.lineTo(X, Y); enMuro(m, sv, z - t); c.lineTo(X, Y); enMuro(m, sv - t * 0.8, z); c.lineTo(X, Y); c.closePath();
        c.fillStyle = tono(luzCasa(col), luz, 1); c.fill();
      }
      c.globalAlpha = 1;
    } else if (m.mat === "azulejo") {
      // Azulejo blanco de metro, brillante, de la encimera a 1,6 m, con su junta gris; encima, pared blanca.
      const z1 = Math.min(m.hA, 1.62);
      if (z1 > 0.9) {
        cuadro(c, m, 0, m.L, 0.9, z1); c.fillStyle = `rgba(${luzCasa([246, 246, 242]).slice(0, 3).map((v) => Math.round(v * luz))},${real.toFixed(3)})`; c.fill();
        c.strokeStyle = `rgba(150,150,146,${(0.5 * real).toFixed(3)})`; c.lineWidth = 1;
        for (let z = 0.9, f = 0; z < z1; z += 0.075, f++) {
          raya(c, m, 0, z, m.L, z);
          if (Q * 0.075 > 4) for (let sv = (f % 2) * 0.075; sv < m.L; sv += 0.15) raya(c, m, sv, z, sv, Math.min(z + 0.075, z1));
        }
      }
    } else if (m.mat === "ladrillo") {
      c.strokeStyle = `rgba(232,200,180,${(0.28 * real).toFixed(3)})`; c.lineWidth = 1;
      for (let z = 0.075, f = 0; z < m.hA; z += 0.075, f++) {
        raya(c, m, 0, z, m.L, z);
        if (Q * 0.075 > 5) for (let sv = (f % 2) * 0.12; sv < m.L; sv += 0.24) raya(c, m, sv, z - 0.075, sv, z);
      }
    }
  }

  // Cristalera de perfil negro: el murete blanco de abajo (si tiene «base») y los montantes y el travesaño negros.
  function cristalera(c, m, luz) {
    const base = Math.min(m.base || 0, m.hA);
    if (base > 0.02) { cuadro(c, m, 0, m.L, 0, base); c.fillStyle = `rgba(${luzCasa(MAT.blanco).slice(0, 3).map((v) => Math.round(v * luz))},${real.toFixed(3)})`; c.fill(); }
    c.strokeStyle = `rgba(22,22,24,${(0.92 * real).toFixed(3)})`; c.lineWidth = 1.6;
    const n = Math.max(1, Math.round(m.L / 1.05));
    for (let i = 0; i <= n; i++) raya(c, m, (m.L * i) / n, base, (m.L * i) / n, m.hA);
    for (const z of [base, 2.1, m.hA - 0.01]) if (z > base - 0.01 && z <= m.hA) raya(c, m, 0, z, m.L, z);
  }

  // Un cartel pequeño en la pared, centrado en s y con la base a z: verde de salida o rojo de «sin salida».
  function cartel(c, m, s, z, an, al, fondo, letra) {
    cuadro(c, m, s - an / 2, s + an / 2, z, z + al); c.fillStyle = fondo; c.fill();
    c.strokeStyle = letra; c.lineWidth = 1; raya(c, m, s - an * 0.32, z + al / 2, s + an * 0.32, z + al / 2);
  }

  // El rótulo de la pared verde, escrito sobre la pared.
  function logoNova(c, m, a) {
    if (m.hA < a.z + 0.4) return;
    enMuro(m, a.s - 0.78, a.z); let p0 = [X, Y]; enMuro(m, a.s + 0.78, a.z); let p1 = [X, Y];
    if (p1[0] < p0[0]) [p0, p1] = [p1, p0];
    enMuro(m, a.s, a.z); const bx = X, by = Y; enMuro(m, a.s, a.z + 1); const zx = X - bx, zy = Y - by;
    const ax = (p1[0] - p0[0]) / 1.56, ay = (p1[1] - p0[1]) / 1.56;
    if (Math.abs(ax * zy - ay * zx) < 40) return;             // de canto no se lee
    c.save(); c.transform(ax, ay, -zx, -zy, p0[0], p0[1]);    // a partir de aquí, metros sobre la pared
    c.fillStyle = "rgba(235,248,235,0.92)";
    c.beginPath(); c.moveTo(0.18, -0.25); c.lineTo(0, 0.25); c.lineTo(0.18, 0.08); c.closePath(); c.fill();
    c.globalAlpha = 0.6; c.beginPath(); c.moveTo(0.18, -0.25); c.lineTo(0.36, 0.25); c.lineTo(0.18, 0.08); c.closePath(); c.fill(); c.globalAlpha = 1;
    c.scale(0.01, 0.01); c.font = "700 46px Arial, Helvetica, sans-serif"; c.textAlign = "left"; c.textBaseline = "alphabetic";
    const ancho = c.measureText("NOVA").width; c.translate(46, 22); c.scale(110 / ancho, 1); c.fillText("NOVA", 0, 0);
    c.restore();
  }

  function muebles(c) {
    const osc = 1 - real;
    if (osc > 0.01) {
      c.globalAlpha = osc; c.fillStyle = `rgba(${LINEA},0.06)`;
      for (const t of G.tapas) if (t[2] > 0) { c.beginPath(); for (let i = 0; i < t.length; i += 3) { pr(t[i], t[i + 1], t[i + 2]); i ? c.lineTo(X, Y) : c.moveTo(X, Y); } c.fill(); }
      trazos(c, G.muebleC, `rgba(${LINEA},0.42)`, 1);
      trazos(c, G.comidaC, "rgba(226,180,110,0.6)", 1.1);
      trazos(c, G.pilar, "rgba(196,212,222,0.6)", 1.2);
      c.globalAlpha = 1;
    }
    if (real > 0.01) macizos(c);
    trazos(c, G.tenue, mz([...LIN, 0.17], [60, 54, 48, 0.55]), 1);
    trazos(c, G.mueble, mz([...LIN, 0.42], [58, 50, 44, 0.8]), 1 + 0.4 * real);
    trazos(c, G.comida, mz([226, 180, 110, 0.6], [120, 90, 60, 0.8]), 1.1);
    if (real > 0.01) lamparas(c);
    if (plano < 0.98 && osc > 0.01) trazos(c, G.techo, `rgba(${LINEA},${(0.16 * (1 - plano) * osc).toFixed(3)})`, 1);
  }

  function disco(c, x, y, z, r) { c.beginPath(); for (let i = 0; i < 18; i++) { const a = (i / 18) * 6.2832; pr(x + Math.cos(a) * r, y + Math.sin(a) * r, z); i ? c.lineTo(X, Y) : c.moveTo(X, Y); } c.closePath(); }
  function casco(p) {                                          // envolvente convexa (cadena monótona)
    p.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const giro = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], hi = [];
    for (const q of p) { while (lo.length > 1 && giro(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
    for (let i = p.length - 1; i >= 0; i--) { const q = p[i]; while (hi.length > 1 && giro(hi[hi.length - 2], hi[hi.length - 1], q) <= 0) hi.pop(); hi.push(q); }
    return lo.slice(0, -1).concat(hi.slice(0, -1));
  }
  // Las lámparas del techo: pantalla, cable y, a medida que cae la noche, su luz.
  function lamparas(c) {
    const techo = G.casa.techo;
    // Los conductos de chapa que se ven en las fotos (los marcados con «real»): un tubo plateado con sus juntas.
    // Desde arriba se esconden, para no tapar lo que hay debajo.
    if (plano < 0.98) for (const d of G.casa.conductos) if (d.real) {
      c.globalAlpha = real * (1 - plano);
      const L = Math.hypot(d.a[0] - d.de[0], d.a[1] - d.de[1]);
      pr(d.de[0], d.de[1], d.z); const x0 = X, y0 = Y; pr(d.a[0], d.a[1], d.z);
      c.lineWidth = 2 * d.r * Q; c.strokeStyle = `rgba(${luzCasa([150, 156, 162]).slice(0, 3).map(Math.round)},1)`; linea(c, x0, y0, X, Y);
      pr(d.de[0], d.de[1], d.z + d.r * 0.45); const x1 = X, y1 = Y; pr(d.a[0], d.a[1], d.z + d.r * 0.45);
      c.lineWidth = 0.5 * d.r * Q; c.strokeStyle = `rgba(${luzCasa([214, 220, 224]).slice(0, 3).map(Math.round)},1)`; linea(c, x1, y1, X, Y);
      c.lineWidth = 1; c.strokeStyle = "rgba(90,94,98,0.7)";
      for (let t = 0.6; t < L; t += 1.2) { const k = t / L, x = d.de[0] + (d.a[0] - d.de[0]) * k, y = d.de[1] + (d.a[1] - d.de[1]) * k; pr(x, y, d.z - d.r); const xa = X, ya = Y; pr(x, y, d.z + d.r); linea(c, xa, ya, X, Y); }
    }
    c.globalAlpha = real;
    for (const [x, y] of G.casa.lamparas) {
      if (plano < 0.98) { c.strokeStyle = "rgba(40,38,36,0.7)"; c.lineWidth = 1; pr(x, y, techo); const a = X, b = Y; pr(x, y, 2.55); linea(c, a, b, X, Y); }
      for (const [r, al] of [[0.75, 0.07], [0.48, 0.12], [0.3, 0.22]]) { disco(c, x, y, 2.42, r); c.fillStyle = `rgba(255,214,150,${(al * (0.25 + 0.75 * NOCHE)).toFixed(3)})`; c.fill(); }
      disco(c, x, y, 2.47, 0.22); c.fillStyle = "rgba(34,34,36,0.95)"; c.fill();
      disco(c, x, y, 2.43, 0.15); c.fillStyle = `rgba(255,236,196,${(0.5 + 0.5 * NOCHE).toFixed(3)})`; c.fill();
    }
    c.globalAlpha = 1;
  }

  // Los muebles de la vista real: cajas macizas, de la más lejana a la más cercana, con su sombra en el
  // suelo, las caras que dan a la cámara algo más oscuras que la de arriba y las aristas marcadas.
  function macizos(c) {
    const cara = (pts, color) => { c.beginPath(); for (let i = 0; i < pts.length; i += 3) { pr(pts[i], pts[i + 1], pts[i + 2]); i ? c.lineTo(X, Y) : c.moveTo(X, Y); } c.closePath(); c.fillStyle = color; c.fill(); };
    const lejos = (k) => (k.x0 + k.x1) * fx + (k.y0 + k.y1) * fy;
    c.globalAlpha = real;
    // Sombras: la luz entra en diagonal, así que cada mueble echa una sombra más larga cuanto más alto es.
    const SX = 0.32, SY = 0.22, som = 0.16 + 0.08 * (1 - NOCHE);
    for (const k of G.cajas) {
      // Lo que no toca el suelo (lo de encima de mesas y encimeras, los libros) y lo muy fino (patas, postes) no se nota
      // en el suelo: sin sombra, que son cientos y cada una cuesta.
      if (k.z0 > 0.5 || (k.x1 - k.x0) * (k.y1 - k.y0) < 0.006) continue;
      const a = Math.min(k.z0, 3.2), b = Math.min(k.z1, 3.2);
      for (const [d, al] of [[0.1, 0.45], [0, 1]]) {
        if (k.cil) { disco(c, k.x + SX * (a + b) / 2, k.y + SY * (a + b) / 2, 0.004, k.r + d + 0.05 * (b - a)); c.fillStyle = `rgba(0,0,0,${(som * al).toFixed(3)})`; c.fill(); continue; }
        const pts = [];
        for (const z of [a, b]) for (const [x, y] of [[k.x0 - d, k.y0 - d], [k.x1 + d, k.y0 - d], [k.x1 + d, k.y1 + d], [k.x0 - d, k.y1 + d]]) pts.push([x + SX * z, y + SY * z]);
        const h = casco(pts); c.beginPath(); h.forEach(([x, y], i) => { pr(x, y, 0.004); i ? c.lineTo(X, Y) : c.moveTo(X, Y); }); c.closePath();
        c.fillStyle = `rgba(0,0,0,${(som * al).toFixed(3)})`; c.fill();
      }
    }
    for (const k of G.cajas.slice().sort((p, q) => lejos(q) - lejos(p))) {
      const { x0, y0, x1, y1, z0, z1 } = k, color = luzCasa(k.color);
      if (k.cil) {
        disco(c, k.x, k.y, z0, k.r); c.fillStyle = tono(color, 0.62); c.fill();
        disco(c, k.x, k.y, z1, k.r); c.fillStyle = tono(color, 1); c.fill(); c.strokeStyle = tono(color, 0.5, 0.9); c.lineWidth = 1; c.stroke();
        continue;
      }
      if (plano < 0.98) {
        if (fx > 0) cara([x0, y0, z0, x0, y1, z0, x0, y1, z1, x0, y0, z1], tono(color, 0.72));        // la cara que mira a -x
        else cara([x1, y0, z0, x1, y1, z0, x1, y1, z1, x1, y0, z1], tono(color, 0.84));
        if (fy > 0) cara([x0, y0, z0, x1, y0, z0, x1, y0, z1, x0, y0, z1], tono(color, 0.8));
        else cara([x0, y1, z0, x1, y1, z0, x1, y1, z1, x0, y1, z1], tono(color, 0.66));
      }
      cara([x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1], tono(color, 1));
      c.strokeStyle = tono(color, 0.55, 0.9); c.lineWidth = 1; c.stroke();
    }
    c.globalAlpha = 1;
  }

  // La zona que cubre la cámara (o donde se ha colocado la noche simulada) y lo que la cámara ve.
  function zona(c, s, mono) {
    const casa = G.casa, ev = casa.evento, cm = casa.camara;
    const T = (x, y) => [ev.esquina[0] + x * ev.eje_x[0] + y * ev.eje_y[0], ev.esquina[1] + x * ev.eje_x[1] + y * ev.eje_y[1]];
    const esquinas = [T(0, 0), T(ev.ancho, 0), T(ev.ancho, ev.alto), T(0, ev.alto)];
    if (CAM) {                                                 // el suelo que ve la cámara, siempre a media luz
      c.save(); camino(c, G.hormigon); c.clip();
      camino(c, CAM.huella); c.fillStyle = `rgba(198,220,245,${(0.03 + 0.04 * plano).toFixed(3)})`; c.fill();
      c.setLineDash([3, 6]); c.strokeStyle = `rgba(198,220,245,${(0.22 + 0.25 * plano).toFixed(3)})`; c.lineWidth = 1;
      camino(c, CAM.huella); c.stroke();
      c.setLineDash([]); c.restore();
    }
    c.setLineDash([10, 8]); c.strokeStyle = `rgba(${AMBAR},0.5)`; c.lineWidth = 1.4;
    let abajo = null;                                          // el rótulo, en la esquina que quede más abajo en pantalla
    for (let i = 0; i < 4; i++) {
      pr(esquinas[i][0], esquinas[i][1], 0); const x = X, y = Y; if (!abajo || y > abajo[1]) abajo = [x, y];
      pr(esquinas[(i + 1) % 4][0], esquinas[(i + 1) % 4][1], 0); linea(c, x, y, X, Y);
    }
    c.setLineDash([]);
    c.font = `500 11px ${mono}`; c.textAlign = "center"; c.textBaseline = "alphabetic"; c.fillStyle = `rgba(${AMBAR},0.75)`;
    c.fillText(s.sim ? `NOCHE SIMULADA · ${ev.ancho} × ${ev.alto} m` : "ZONA CON CÁMARA", abajo[0], abajo[1] + 16);
    if (cm) {
      const zc = cm.z * (1 - plano), r = cm.rumbo * GR, dx = Math.cos(r), dy = Math.sin(r);
      pr(cm.x, cm.y, zc); const px = X, py = Y;
      pr(cm.x, cm.y, 0); c.strokeStyle = "rgba(198,220,245,0.35)"; c.lineWidth = 1; linea(c, X, Y, px, py);
      // El cuerpo de la cámara, apuntando adonde apunta, y su brazo hasta el techo.
      c.strokeStyle = "rgba(214,230,250,0.9)"; c.lineWidth = 1.2;
      if (plano < 0.9) { pr(cm.x - dx * 0.04, cm.y - dy * 0.04, G.casa.techo * (1 - plano)); linea(c, X, Y, px, py); }
      const v8 = [];
      for (const [u, v, w] of [[-0.07, -0.06, -0.05], [0.1, -0.06, -0.05], [0.1, 0.06, -0.05], [-0.07, 0.06, -0.05], [-0.07, -0.06, 0.05], [0.1, -0.06, 0.05], [0.1, 0.06, 0.05], [-0.07, 0.06, 0.05]]) { pr(cm.x + dx * u - dy * v, cm.y + dy * u + dx * v, zc + w); v8.push(X, Y); }
      for (const [i, j] of [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]) linea(c, v8[i * 2], v8[i * 2 + 1], v8[j * 2], v8[j * 2 + 1]);
      c.fillStyle = "#EEF4FB"; c.beginPath(); c.arc(px, py, 4.5, 0, 7); c.fill();
      c.textAlign = "right"; c.fillText("CÁMARA", px - 10, py - 7);
    }
  }

  // Lo que solo se lee bien desde arriba: nombres de las zonas, el origen y la escala.
  function rotulos(c, mono) {
    if (plano < 0.02) return;
    c.globalAlpha = plano; c.fillStyle = mz([111, 120, 128, 1], [52, 50, 46, 1]); c.textAlign = "center"; c.textBaseline = "alphabetic"; c.font = `500 12px ${mono}`;
    for (const r of G.casa.rotulos || []) {
      pr(r.x, r.y, 0);
      if (!r.gira) { c.fillText(r.t, X, Y + 4); continue; }
      c.save(); c.translate(X, Y); c.rotate(Math.PI / 2); c.fillText(r.t, 0, 4); c.restore();
    }
    pr(0, 0, 0); const [x0, y0] = [X, Y]; pr(1, 0, 0); const [x1, y1] = [X, Y]; pr(0, 1, 0); const [x2, y2] = [X, Y];
    c.strokeStyle = c.fillStyle; c.lineWidth = 1.5; c.textAlign = "left";
    linea(c, x2, y2, x0, y0); linea(c, x0, y0, x1, y1);
    c.beginPath(); c.arc(x0, y0, 3.5, 0, 7); c.fill();
    c.fillText("origen · 1 m", x0 + 4, y0 + 18); c.fillText("x", x1 + 5, y1 + 4); c.fillText("y", x2 - 4, y2 - 6);
    c.globalAlpha = 1;
  }

  // ---------- La gente ----------
  // En este lienzo las líneas rectas, los círculos y los rectángulos cuestan 1 µs; un polígono
  // relleno o un extremo redondeado, 8. Todo lo que se mueve está hecho solo con lo barato.

  // Un círculo del suelo visto desde la cámara: una elipse tumbada. Deja el camino hecho.
  function elipse(c, x, y, r) { pr(x, y, 0.02); c.beginPath(); c.ellipse(X, Y, r * Q, Math.max(0.5, r * Q * Math.abs(fz)), 0, 0, 6.2832); }

  // Una persona: un cuerpo sencillo en 3D (cabeza, hombros, tronco, brazos y piernas), así que se ve
  // bien desde cualquier altura de la cámara; desde arriba quedan la cabeza y los hombros.
  const J = new Float32Array(22);
  // Dónde cae en pantalla cada articulación (J) y a qué escala (devuelve los píxeles por metro de la cabeza).
  // Cada articulación en 3D, de pie y sentado; se mezclan según a.sienta (0 de pie, 1 sentado) y luego se proyectan.
  const P3 = new Float32Array(33), S3 = new Float32Array(33), U3 = new Float32Array(33);
  let PX = 0, PY = 0;                                          // dónde está el cuerpo (sentado, en su asiento)
  const giroA = (a, b) => { let d = (a - b) % 6.2832; if (d > 3.1416) d -= 6.2832; if (d < -3.1416) d += 6.2832; return d; };
  function pose(a, t, gesto) {
    // a.sitio: el asiento que trae la propia persona (la grabadora, con su postura medida en el vídeo).
    const k = a.sitio || (a.sienta > 0 && a.asiento != null ? G.asientos[a.asiento] : null), s = k ? a.sienta * a.sienta * (3 - 2 * a.sienta) : 0;
    const ang = k && k.ang != null ? a.ang + giroA(k.ang, a.ang) * s : a.ang;
    const co = Math.cos(ang), si = Math.sin(ang), lx = -si, ly = co, h = a.h;
    const anda = Math.min(1, (a.vel || 0) / 0.9) * (1 - s), calma = 1 - anda;
    // Quien está quieto no se congela: cambia el peso de pierna, respira y gira un poco el cuerpo.
    const peso = Math.sin(t * (0.45 + (h % 7) * 0.05) + (h % 10)) * 0.028 * calma * (1 - s);
    const resp = Math.sin(t * 1.5 + (h % 5)) * 0.006;
    const talla = a.talla ?? 0.94 + (h % 13) * 0.008, ancho = a.ancho ?? 0.19 + ((h >> 6) % 5) * 0.008;     // a.talla: la estatura medida (vídeos)
    const zan = Math.sin(a.fase) * 0.3 * anda, bote = Math.abs(Math.cos(a.fase)) * 0.025 * anda;
    const bx = a.x + lx * peso + co * 0.03 * anda, by = a.y + ly * peso + si * 0.03 * anda;
    const zc = 0.9 * talla + bote, zh = 1.42 * talla + bote + resp, zk = 1.63 * talla + bote + resp;
    const tor = Math.sin(t * 0.3 + (h % 9)) * 0.12 * calma * (1 - 0.6 * s) - Math.sin(a.fase) * 0.12 * anda;     // giro de hombros
    const hx = lx * Math.cos(tor) + co * Math.sin(tor), hy = ly * Math.cos(tor) + si * Math.sin(tor);
    const g = gesto * calma;
    const pon = (A, i, x, y, z) => { A[i * 3] = x; A[i * 3 + 1] = y; A[i * 3 + 2] = z; };
    const f2 = (i, x, y, z) => pon(P3, i, x, y, z);
    f2(0, bx + lx * 0.09, by + ly * 0.09, zc); f2(1, bx - lx * 0.09, by - ly * 0.09, zc);                 // caderas
    const p2x = a.x + lx * 0.09 + co * zan, p2y = a.y + ly * 0.09 + si * zan, p3x = a.x - lx * 0.09 - co * zan, p3y = a.y - ly * 0.09 - si * zan;
    const z2 = 0.03 + Math.max(0, Math.cos(a.fase)) * 0.07 * anda, z3 = 0.03 + Math.max(0, -Math.cos(a.fase)) * 0.07 * anda;
    f2(2, p2x, p2y, z2); f2(3, p3x, p3y, z3);                                                             // pies
    f2(4, bx + hx * ancho, by + hy * ancho, zh); f2(5, bx - hx * ancho, by - hy * ancho, zh);             // hombros
    f2(6, bx + hx * (ancho + 0.04) - co * zan * 0.6 + co * 0.24 * g, by + hy * (ancho + 0.04) - si * zan * 0.6 + si * 0.24 * g, (0.97 + 0.38 * g) * talla + bote);   // manos
    f2(7, bx - hx * (ancho + 0.04) + co * zan * 0.6, by - hy * (ancho + 0.04) + si * zan * 0.6, 0.97 * talla + bote);
    f2(8, bx + co * 0.02, by + si * 0.02, zk);                                                            // cabeza
    f2(9, (P3[0] + p2x) / 2 + co * 0.04, (P3[1] + p2y) / 2 + si * 0.04, (zc + z2) / 2 + 0.02);           // rodillas
    f2(10, (P3[3] + p3x) / 2 + co * 0.04, (P3[4] + p3y) / 2 + si * 0.04, (zc + z3) / 2 + 0.02);
    PX = a.x; PY = a.y;
    // Solo en los vídeos: quien está quieto de pie, con las rodillas y los pies medidos en la imagen real (desde su sitio).
    if (a.piernasPie && calma > 0) {
      const q = a.piernasPie, w = calma;
      const va = (i, x, y, z) => { P3[i * 3] += (x - P3[i * 3]) * w; P3[i * 3 + 1] += (y - P3[i * 3 + 1]) * w; P3[i * 3 + 2] += (z - P3[i * 3 + 2]) * w; };
      va(9, a.x + q[0], a.y + q[1], q[2]); va(10, a.x + q[3], a.y + q[4], q[5]); va(2, a.x + q[6], a.y + q[7], 0.03); va(3, a.x + q[8], a.y + q[9], 0.03);
    }
    if (s > 0) {
      // Sentado: caderas en el asiento, rodillas delante, pies en el suelo y la espalda algo hacia atrás.
      // En una mesa, las manos van al teclado; en un sofá, sobre las piernas.
      const cx = k.x, cy = k.y, z = k.z, sp = (i, x, y, zz) => pon(S3, i, x, y, zz);
      const atras = k.tipo === "sofa" ? 0.1 : 0.04, mano = k.tipo === "mesa";
      sp(0, cx + lx * 0.1 - co * 0.04, cy + ly * 0.1 - si * 0.04, z + 0.07); sp(1, cx - lx * 0.1 - co * 0.04, cy - ly * 0.1 - si * 0.04, z + 0.07);
      sp(9, cx + lx * 0.11 + co * 0.4, cy + ly * 0.11 + si * 0.4, z + 0.1); sp(10, cx - lx * 0.1 + co * 0.4, cy - ly * 0.1 + si * 0.4, z + 0.1);
      sp(2, cx + lx * 0.12 + co * 0.46, cy + ly * 0.12 + si * 0.46, 0.03); sp(3, cx - lx * 0.1 + co * 0.44, cy - ly * 0.1 + si * 0.44, 0.03);
      const zs = z + 0.07 + 0.53 * talla + resp, bxs = cx - co * atras, bys = cy - si * atras;
      sp(4, bxs + hx * ancho, bys + hy * ancho, zs); sp(5, bxs - hx * ancho, bys - hy * ancho, zs);
      if (mano) { sp(6, cx + lx * 0.15 + co * 0.48, cy + ly * 0.15 + si * 0.48, k.mesa + 0.05); sp(7, cx - lx * 0.13 + co * 0.48, cy - ly * 0.13 + si * 0.48, k.mesa + 0.05); }
      else { sp(6, cx + lx * 0.16 + co * 0.26 + co * 0.2 * g, cy + ly * 0.16 + si * 0.26 + si * 0.2 * g, z + 0.2 + 0.3 * g); sp(7, cx - lx * 0.15 + co * 0.24, cy - ly * 0.15 + si * 0.24, z + 0.19); }
      // Solo en los vídeos (grabadora.js): en el suelo con las rodillas arriba y las manos en ellas, o con las piernas estiradas.
      if (k.tipo === "suelo") {
        sp(9, cx + lx * 0.12 + co * 0.3, cy + ly * 0.12 + si * 0.3, 0.4); sp(10, cx - lx * 0.11 + co * 0.28, cy - ly * 0.11 + si * 0.28, 0.38);
        sp(2, cx + lx * 0.14 + co * 0.48, cy + ly * 0.14 + si * 0.48, 0.03); sp(3, cx - lx * 0.12 + co * 0.46, cy - ly * 0.12 + si * 0.46, 0.03);
        sp(6, cx + lx * 0.13 + co * 0.33, cy + ly * 0.13 + si * 0.33, 0.36); sp(7, cx - lx * 0.12 + co * 0.31, cy - ly * 0.12 + si * 0.31, 0.34);
      } else if (k.tipo === "butaca") {                      // butaca baja, con las piernas largas hacia delante
        sp(9, cx + lx * 0.11 + co * 0.45, cy + ly * 0.11 + si * 0.45, z + 0.08); sp(10, cx - lx * 0.1 + co * 0.43, cy - ly * 0.1 + si * 0.43, z + 0.08);
        sp(2, cx + lx * 0.13 + co * 0.85, cy + ly * 0.13 + si * 0.85, 0.05); sp(3, cx - lx * 0.12 + co * 0.82, cy - ly * 0.12 + si * 0.82, 0.05);
      } else if (k.tipo === "estirado") {
        sp(9, cx + lx * 0.11 + co * 0.45, cy + ly * 0.11 + si * 0.45, 0.13); sp(10, cx - lx * 0.1 + co * 0.43, cy - ly * 0.1 + si * 0.43, 0.13);
        sp(2, cx + lx * 0.13 + co * 0.88, cy + ly * 0.13 + si * 0.88, 0.06); sp(3, cx - lx * 0.12 + co * 0.85, cy - ly * 0.12 + si * 0.85, 0.06);
      }
      // Solo en los vídeos: rodillas y pies medidos en la imagen real, desde el asiento ([dx, dy, z] de cada rodilla, [dx, dy] de
      // cada pie; primero la izquierda). En el suelo, las manos van a las rodillas.
      if (a.piernas) {
        const q = a.piernas;
        sp(9, cx + q[0], cy + q[1], q[2]); sp(10, cx + q[3], cy + q[4], q[5]); sp(2, cx + q[6], cy + q[7], q[10] ?? 0.03); sp(3, cx + q[8], cy + q[9], q[11] ?? 0.03);   // pie en alto: pierna cruzada
        if (k.tipo === "suelo") { sp(6, cx + q[0] * 0.85, cy + q[1] * 0.85, q[2] - 0.04); sp(7, cx + q[3] * 0.85, cy + q[4] * 0.85, q[5] - 0.04); }
      }
      sp(8, bxs + co * 0.03, bys + si * 0.03, zs + 0.21 * talla);
      if (a.levanta != null) U3.set(P3);                      // de pie, para levantarse (abajo)
      for (let i = 0; i < 33; i++) P3[i] += (S3[i] - P3[i]) * s;
      PX = a.x + (cx - a.x) * s; PY = a.y + (cy - a.y) * s;
    }
    if (a.levanta != null && k && s > 0) levantar(a, k, talla, ancho, co, si, lx, ly);
    // Solo en los vídeos (grabadora.js): el cuerpo echado hacia un lado, para que cabeza y hombros caigan donde los de la persona real.
    if (a.inclina) for (const [i, w] of [[4, 1], [5, 1], [8, 1], [6, 0.5], [7, 0.5]]) { P3[i * 3] += a.inclina[0] * w; P3[i * 3 + 1] += a.inclina[1] * w; }
    if (a.inclinaCabeza) { P3[24] += a.inclinaCabeza[0]; P3[25] += a.inclinaCabeza[1]; P3[26] += a.inclinaCabeza[2]; }     // la cabeza, aparte (cuello doblado)
    let q = 0;
    for (let i = 0; i < 11; i++) { pr(P3[i * 3], P3[i * 3 + 1], P3[i * 3 + 2]); J[i * 2] = X; J[i * 2 + 1] = Y; if (i === 8) q = Q; }
    Q = q;
    return Q;
  }

  // Levantarse como una persona, solo en los vídeos (grabadora.js pone a.levanta, de 0 sentado a 1 de pie; al
  // sentarse va de 1 a 0). Posturas clave en el asiento (adelante, a la izquierda, arriba; m) unidas con una curva
  // suave que pasa por todas, sin pararse en ninguna:
  //   silla, puf, sofá y butaca: los pies atrás y las manos a los muslos, el tronco adelante, despega del asiento
  //   empujando en las rodillas y se estira;
  //   suelo: se echa a un lado y apoya la mano en el suelo, gira sobre una rodilla, planta el otro pie, apoya las
  //   manos en esa rodilla, empuja y se pone de pie;
  //   estirado: primero dobla las piernas y luego como en el suelo.
  // Las rodillas, los pies y las manos van a mano; caderas, hombros y cabeza salen de la cadera y la inclinación
  // del tronco, con su largo de siempre.
  const C3 = [];
  function levantar(a, k, T, W, co, si, lx, ly) {
    const tipo = k.tipo, zs = k.z, lado = a.h % 2 ? 1 : -1;      // el lado de la mano que va al suelo
    const P = (A, i, f, l, z) => { A[i * 3] = k.x + co * f + lx * l * lado; A[i * 3 + 1] = k.y + si * f + ly * l * lado; A[i * 3 + 2] = z; };
    // Una postura: cadera [adelante, lado, alto], tronco echado adelante (rad) y de lado, rodillas, pies y manos
    // ([f, l, z] de la pierna y la mano del lado +, después las del lado −; mano null: cuelga).
    const pos = (cad, adel, ladeo, r1, r2, p1, p2, m1, m2) => {
      const A = new Float32Array(33), [hf, hl, hz] = cad;
      const df = Math.sin(adel), dl = Math.sin(ladeo), dz = Math.cos(adel) * Math.cos(ladeo), L = 0.52 * T;
      const sf = hf + df * L, sl = hl + dl * L, sz = hz + dz * L;
      // Lado +: cadera 0, pie 2, hombro 4, mano 6, rodilla 9. Lado −: 1, 3, 5, 7, 10 (con lado = -1, al revés).
      const [i0, i1, i2, i3, i4, i5, i6, i7, i9, i10] = lado > 0 ? [0, 1, 2, 3, 4, 5, 6, 7, 9, 10] : [1, 0, 3, 2, 5, 4, 7, 6, 10, 9];
      P(A, i0, hf, hl + 0.09, hz); P(A, i1, hf, hl - 0.09, hz);
      P(A, i4, sf, sl + W, sz); P(A, i5, sf, sl - W, sz);
      const ca = Math.min(1.1, adel * 1.05);
      P(A, 8, sf + Math.sin(ca) * 0.21 * T + 0.03, sl + dl * 0.21 * T, sz + Math.cos(ca) * 0.21 * T);
      P(A, i9, ...r1); P(A, i10, ...r2); P(A, i2, ...p1); P(A, i3, ...p2);
      P(A, i6, ...(m1 || [sf + 0.06, sl + W + 0.03, sz - 0.44 * T])); P(A, i7, ...(m2 || [sf + 0.06, sl - W - 0.03, sz - 0.44 * T]));
      return A;
    };
    let claves;
    if (tipo === "suelo" || tipo === "estirado") {
      const dl = 0.45;                                          // de pie, delante del asiento (grabadora.js, DELANTE)
      claves = [
        [0.18, pos([-0.02, -0.04, 0.12], 0.08, -0.28, [0.3, 0.12, 0.4], [0.27, -0.11, 0.36], [0.48, 0.14, 0.03], [0.45, -0.12, 0.03], [0.3, 0.14, 0.37], [-0.04, -0.4, 0.02])],
        [0.38, pos([0.08, -0.13, 0.31], 0.42, -0.14, [0.38, 0.12, 0.38], [0.22, -0.2, 0.05], [0.5, 0.14, 0.03], [-0.2, -0.22, 0.04], [0.38, 0.1, 0.41], [0.12, -0.4, 0.02])],
        [0.58, pos([0.16, -0.06, 0.5], 0.28, 0, [0.58, 0.12, 0.44], [0.24, -0.12, 0.05], [0.6, 0.13, 0.03], [-0.2, -0.12, 0.04], [0.55, 0.15, 0.48], [0.55, 0.01, 0.49])],
        [0.8, pos([0.38, 0, 0.78], 0.42, 0, [0.62, 0.12, 0.47], [0.33, -0.12, 0.39], [0.6, 0.13, 0.03], [0.1, -0.12, 0.03], [0.55, 0.13, 0.6], [0.52, 0, 0.62])],
      ];
      if (tipo === "estirado")                                  // antes, de piernas estiradas a rodillas arriba
        claves = [[0.22, pos([-0.04, 0, 0.12], 0.12, 0, [0.3, 0.12, 0.4], [0.28, -0.11, 0.38], [0.48, 0.14, 0.03], [0.46, -0.12, 0.03], [0.31, 0.13, 0.37], [0.29, -0.12, 0.35])],
          ...claves.map(([t, A]) => [0.22 + t * 0.78, A])];
      void dl;
    } else {
      const b = zs + 0.07;                                      // la cadera, sentada
      claves = [
        [0.16, pos([0.0, 0, b], 0.18, 0, [0.38, 0.11, zs + 0.1], [0.38, -0.1, zs + 0.1], [0.22, 0.12, 0.03], [0.22, -0.11, 0.03], [0.24, 0.16, zs + 0.17], [0.24, -0.15, zs + 0.17])],
        [0.4, pos([0.04, 0, b], 0.58, 0, [0.38, 0.11, zs + 0.1], [0.38, -0.1, zs + 0.1], [0.22, 0.12, 0.03], [0.22, -0.11, 0.03], [0.36, 0.14, zs + 0.13], [0.36, -0.13, zs + 0.13])],
        [0.55, pos([0.07, 0, Math.max(b + 0.1, 0.6)], 0.6, 0, [0.37, 0.11, 0.47], [0.37, -0.1, 0.47], [0.22, 0.12, 0.03], [0.22, -0.11, 0.03], [0.34, 0.14, 0.53], [0.34, -0.13, 0.53])],
        [0.78, pos([0.15, 0, 0.8 * T], 0.3, 0, [0.28, 0.11, 0.47], [0.28, -0.1, 0.47], [0.22, 0.12, 0.03], [0.22, -0.11, 0.03], null, null)],
      ];
    }
    // La curva: de S3 (sentado) a U3 (de pie), pasando por las claves; tangentes de Catmull-Rom, nulas en los extremos.
    C3.length = 0; C3.push([0, S3], ...claves, [1, U3]);
    const u = Math.max(0, Math.min(1, a.levanta));
    let i = 0;
    while (i < C3.length - 2 && u > C3[i + 1][0]) i++;
    const [t0, A0] = C3[i], [t1, A1] = C3[i + 1], h = t1 - t0, x = h > 0 ? (u - t0) / h : 1;
    const h00 = 2 * x ** 3 - 3 * x ** 2 + 1, h10 = x ** 3 - 2 * x ** 2 + x, h01 = -2 * x ** 3 + 3 * x ** 2, h11 = x ** 3 - x ** 2;
    const tg = (j, c) => (j <= 0 || j >= C3.length - 1 ? 0 : (C3[j + 1][1][c] - C3[j - 1][1][c]) / (C3[j + 1][0] - C3[j - 1][0]));
    for (let c = 0; c < 33; c++) P3[c] = h00 * A0[c] + h10 * h * tg(i, c) + h01 * A1[c] + h11 * h * tg(i + 1, c);
    for (const j of [2, 3, 9, 10, 6, 7]) P3[j * 3 + 2] = Math.max(0.02, P3[j * 3 + 2]);
  }

  // Quien se queda quieto junto a un asiento libre (más de un segundo) se sienta; si echa a andar, se levanta.
  let ultSentar = 0;
  function sentar(gente) {
    const dt = Math.min(0.1, Math.max(0, (AHORA - (ultSentar || AHORA)) / 1000)); ultSentar = AHORA;
    const A = G.asientos, ocup = new Set();
    for (const a of gente) if (a.asiento != null) ocup.add(a.asiento);
    for (const a of gente) {
      if (a.sitio) continue;                                    // ya sabe si está sentado (grabadora.js)
      a.sienta ??= 0;
      const quiere = a.quieto && (a.vel || 0) < 0.15 && a.alfa > 0.8;
      a.calmo = quiere ? (a.calmo || 0) + dt : 0;
      if (a.asiento != null) {
        const k = A[a.asiento], lejos = Math.hypot(k.x - a.x, k.y - a.y) > 1.15;
        if ((!quiere || lejos) && a.sienta <= 0) { ocup.delete(a.asiento); a.asiento = null; }
        else a.sienta = entre(a.sienta + (quiere && !lejos ? dt : -dt * 1.6) / 0.9, 0, 1);
      }
      if (a.asiento == null && a.calmo > 1.2) {
        let mejor = -1, dm = 0.95;
        for (let i = 0; i < A.length; i++) { if (ocup.has(i)) continue; const d = Math.hypot(A[i].x - a.x, A[i].y - a.y); if (d < dm) { dm = d; mejor = i; } }
        if (mejor >= 0) { a.asiento = mejor; ocup.add(mejor); a.sienta = 0; }
      }
    }
  }
  function figura(c, a, t, color, fuerza, gesto) {
    pose(a, t, gesto);
    const q = Q, al = a.alfa * fuerza;
    c.strokeStyle = color; c.fillStyle = color;
    c.globalAlpha = al * 0.5; c.lineWidth = Math.max(1.5, 0.1 * q);                                   // piernas, más tenues: la figura se apaga hacia el suelo
    linea(c, J[0], J[1], J[18], J[19]); linea(c, J[18], J[19], J[4], J[5]); linea(c, J[2], J[3], J[20], J[21]); linea(c, J[20], J[21], J[6], J[7]);
    c.globalAlpha = al * 0.6; c.lineWidth = Math.max(1.2, 0.07 * q);                                  // brazos
    linea(c, J[8], J[9], J[12], J[13]); linea(c, J[10], J[11], J[14], J[15]);
    // Tronco: de los hombros a las caderas, tan ancho como se vean los hombros desde aquí.
    const sx = (J[8] + J[10]) / 2, sy = (J[9] + J[11]) / 2, cx = (J[0] + J[2]) / 2, cy = (J[1] + J[3]) / 2, largo = Math.hypot(cx - sx, cy - sy);
    if (largo > 1) {
      const at = Math.max(0.2 * q, (Math.abs((cx - sx) * (J[11] - J[9]) - (cy - sy) * (J[10] - J[8])) / largo) * 0.92);
      c.globalAlpha = al * 0.13; c.lineWidth = at + 0.2 * q; linea(c, sx, sy, cx, cy);              // resplandor
      c.globalAlpha = al * 0.62; c.lineWidth = at; linea(c, sx, sy, cx, cy);
    }
    c.globalAlpha = al * 0.9; c.lineWidth = Math.max(2, 0.11 * q); linea(c, J[8], J[9], J[10], J[11]);   // hombros
    c.globalAlpha = al * 0.16; c.beginPath(); c.arc(J[16], J[17], 0.21 * q, 0, 7); c.fill();        // resplandor
    c.globalAlpha = al; c.beginPath(); c.arc(J[16], J[17], 0.115 * q, 0, 7); c.fill();                // cabeza
    c.globalAlpha = 1;
  }

  // ---------- Las personas como las ve la cámara ----------
  // Antes del escaneo, cada uno es una persona: piel, pelo y ropa. No sale de ninguna imagen de nadie:
  // el aspecto lo ponen el kit (género, edad, área y cargo) y un sorteo fijo por persona. Sin cara.
  const ROPA = {
    "Tecnología": "#3d6a8c", "Salud": "#7fb0a6", "Finanzas y seguros": "#34425a", "Derecho y consultoría": "#56606b",
    "Cultura, medios y diseño": "#c0603f", "Retail y moda": "#d0a447", "Construcción e inmobiliaria": "#8a6c4c",
    "Marketing y RR. HH.": "#9a5578", "Sector público y tercer sector": "#6a8a50", "Ciencia e investigación": "#e2dccd", "Industria y energía": "#467a6b",
  };
  const ROPA_SUELTA = ["#56606b", "#3d6a8c", "#8a6c4c", "#6a8a50", "#9a5578", "#c0603f", "#e2dccd", "#34425a"];
  const PIEL = ["#f2cba8", "#e3b08a", "#c98f66", "#a66d48", "#7b4c2f"];
  const PELO = ["#1d1815", "#36271d", "#573b27", "#86663f", "#a8743f"];
  const PANTALON = ["#262a33", "#3a3934", "#46505e", "#2d3d55", "#6d6453", "#1f2024"];
  const CHAQUETA = new Set(["C-level", "Director/a", "Mánager"]);
  const mezcla = (a, b, t) => {
    const n = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), x = n(a), y = n(b);
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, "0")).join("");
  };
  const aspectos = new Map();
  function aspecto(a, f) {
    const k = a.h + (f ? "f" : "");
    let r = aspectos.get(k);
    if (r) return r;
    const h = a.h, mujer = f ? f.genero === "Mujer" : h % 2 === 0, edad = f?.edad || "";
    let pelo = PELO[(h >>> 3) % PELO.length];
    if (edad === "55+") pelo = "#d3d0ca"; else if (edad === "45-54" && h % 3 === 0) pelo = "#a9a59e";
    const ropa = f ? ROPA[f.area] || "#5b6470" : ROPA_SUELTA[(h >>> 9) % ROPA_SUELTA.length], chaqueta = !!f && CHAQUETA.has(f.seniority);
    const torso = chaqueta ? mezcla(ropa, "#16181c", 0.6) : ropa, piel = PIEL[h % PIEL.length];
    r = { piel, cuello: mezcla(piel, "#000000", 0.15), pelo, torso, sombra: mezcla(torso, "#000000", 0.32), luz: mezcla(torso, "#ffffff", 0.18),
      camisa: mezcla(ropa, "#ffffff", 0.78), pant: PANTALON[(h >>> 5) % PANTALON.length], chaqueta,
      largo: mujer ? h % 4 !== 0 : h % 9 === 0, falda: mujer && (h >>> 7) % 3 === 0 };
    aspectos.set(k, r);
    return r;
  }

  function humano(c, a, t, f, gesto) {
    const q = pose(a, t, gesto), p = aspecto(a, f), al = a.alfa;
    // Sombra en el suelo.
    c.globalAlpha = al * (0.45 - 0.25 * plano); c.fillStyle = "#000"; elipse(c, PX, PY, 0.3); c.fill();
    c.globalAlpha = al;
    // ¿Mira hacia la cámara de la escena? Decide qué se ve de la cabeza y si el pelo largo va detrás.
    const fh = Math.hypot(fx, fy), deCara = fh > 0.05 ? -(Math.cos(a.ang) * fx + Math.sin(a.ang) * fy) / fh : -1;
    const sx = (J[8] + J[10]) / 2, sy = (J[9] + J[11]) / 2, cx = (J[0] + J[2]) / 2, cy = (J[1] + J[3]) / 2, largo = Math.hypot(cx - sx, cy - sy);
    // Piernas y zapatos.
    c.strokeStyle = p.pant; c.lineWidth = 0.12 * q;
    linea(c, J[0], J[1], J[18], J[19]); linea(c, J[18], J[19], J[4], J[5]); linea(c, J[2], J[3], J[20], J[21]); linea(c, J[20], J[21], J[6], J[7]);
    // Zapatos: un trazo corto y grueso al final de cada pierna (más barato que un relleno).
    c.strokeStyle = "#17140f"; c.lineWidth = 0.13 * q;
    linea(c, J[4], J[5] - 0.05 * q, J[4], J[5] + 0.02 * q); linea(c, J[6], J[7] - 0.05 * q, J[6], J[7] + 0.02 * q);
    if (p.falda) { c.strokeStyle = p.sombra; c.lineWidth = 0.34 * q; linea(c, cx, cy - 0.04 * q, cx + ((J[18] + J[20]) / 2 - cx) * 0.8, cy + ((J[19] + J[21]) / 2 - cy) * 0.8); }
    // Pelo largo por detrás, si mira hacia aquí.
    if (p.largo && deCara > 0) { c.strokeStyle = p.pelo; c.lineWidth = 0.21 * q; linea(c, J[16], J[17], J[16] + (sx - J[16]) * 1.25, J[17] + (sy - J[17]) * 1.25); }
    // Tronco, con un lado en sombra y otro con luz.
    if (largo > 1) {
      const at = Math.max(0.24 * q, (Math.abs((cx - sx) * (J[11] - J[9]) - (cy - sy) * (J[10] - J[8])) / largo) * 1.02);
      const nx = -(cy - sy) / largo, ny = (cx - sx) / largo;
      c.strokeStyle = p.torso; c.lineWidth = at; linea(c, sx, sy, cx, cy);
      c.strokeStyle = p.sombra; c.lineWidth = at * 0.3; linea(c, sx + nx * at * 0.35, sy + ny * at * 0.35, cx + nx * at * 0.35, cy + ny * at * 0.35);
      c.strokeStyle = p.luz; c.lineWidth = at * 0.14; linea(c, sx - nx * at * 0.38, sy - ny * at * 0.38, cx - nx * at * 0.38, cy - ny * at * 0.38);
      if (p.chaqueta && deCara > 0.2) { c.strokeStyle = p.camisa; c.lineWidth = at * 0.22; linea(c, sx, sy, sx + (cx - sx) * 0.42, sy + (cy - sy) * 0.42); }
    }
    c.lineWidth = 0.17 * q; c.strokeStyle = p.torso; linea(c, J[8], J[9], J[10], J[11]);        // hombros (desde arriba, lo que se ve del cuerpo)
    // Brazos y manos.
    c.strokeStyle = p.torso; c.lineWidth = 0.088 * q;
    linea(c, J[8], J[9], J[12], J[13]); linea(c, J[10], J[11], J[14], J[15]);
    c.fillStyle = p.piel; const m = 0.085 * q;
    c.fillRect(J[12] - m / 2, J[13] - m / 2, m, m); c.fillRect(J[14] - m / 2, J[15] - m / 2, m, m);
    // Cuello y cabeza: de cara se ve la piel con el pelo arriba; de espaldas, el pelo.
    c.strokeStyle = p.cuello; c.lineWidth = 0.075 * q; linea(c, sx, sy, J[16], J[17]);
    const rc = 0.112 * q;
    if (deCara > 0.15) {
      c.fillStyle = p.pelo; c.beginPath(); c.arc(J[16], J[17] - rc * 0.16, rc * 1.06, 0, 7); c.fill();
      c.fillStyle = p.piel; c.beginPath(); c.arc(J[16], J[17] + rc * 0.14, rc * 0.86, 0, 7); c.fill();
    } else {
      c.fillStyle = p.piel; c.beginPath(); c.arc(J[16], J[17], rc, 0, 7); c.fill();
      c.fillStyle = p.pelo; c.beginPath(); c.arc(J[16], J[17] - rc * 0.06, rc * 1.03, 0, 7); c.fill();
      if (p.largo) { c.strokeStyle = p.pelo; c.lineWidth = 0.2 * q; linea(c, J[16], J[17], J[16] + (sx - J[16]) * 1.2, J[17] + (sy - J[17]) * 1.2); }
    }
    c.globalAlpha = 1;
  }

  // ---------- La cámara del techo y el paso de personas a datos ----------
  // La cámara de verdad está en casa.json (posición, rumbo, picado y ángulos de visión). De ahí sale su
  // campo de visión: los cuatro rayos de las esquinas de la imagen y el trozo de suelo que ve.
  let CAM = null;
  function geoCamara(cm) {
    const r = cm.rumbo * GR, p = cm.picado * GR, th = Math.tan((cm.fov * GR) / 2), tv = Math.tan(((cm.fov_vertical || 45) * GR) / 2);
    const F = [Math.cos(r) * Math.cos(p), Math.sin(r) * Math.cos(p), -Math.sin(p)], D = [Math.sin(r), -Math.cos(r), 0], U = [Math.cos(r) * Math.sin(p), Math.sin(r) * Math.sin(p), Math.cos(p)];
    const dir = (sx, sy) => [0, 1, 2].map((i) => F[i] + D[i] * sx * th + U[i] * sy * tv);
    const rayos = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => {
      const d = dir(sx, sy);
      if (d[2] < -1e-3) { const t = -cm.z / d[2]; return [cm.x + d[0] * t, cm.y + d[1] * t, 0]; }
      const L = 11 / Math.hypot(d[0], d[1]); return [cm.x + d[0] * L, cm.y + d[1] * L, cm.z + d[2] * L];
    });
    // El suelo que ve: del borde de abajo de la imagen hacia fuera. Si el borde de arriba no llega al suelo
    // (está por encima del horizonte), los lados siguen hasta las paredes.
    let huella;
    if (rayos[2][2] === 0 && rayos[3][2] === 0) huella = [rayos[0], rayos[1], rayos[2], rayos[3]].map((v) => [v[0], v[1]]);
    else {
      const sy0 = Math.min(1, Math.sin(p) / (Math.cos(p) * tv)), lejos = 14;
      const lado = (sx, cerca) => { const d = dir(sx, sy0), L = Math.hypot(d[0], d[1]); return [cerca[0] + (d[0] / L) * lejos, cerca[1] + (d[1] / L) * lejos]; };
      const a = lado(-1, rayos[0]), b = lado(1, rayos[1]);
      huella = [[rayos[0][0], rayos[0][1]], a];
      const a0 = Math.atan2(a[1] - cm.y, a[0] - cm.x), a1 = Math.atan2(b[1] - cm.y, b[0] - cm.x);
      for (let i = 1; i < 8; i++) { const an = a0 + ((a1 - a0) * i) / 8; huella.push([cm.x + Math.cos(an) * lejos, cm.y + Math.sin(an) * lejos]); }
      huella.push(b, [rayos[1][0], rayos[1][1]]);
    }
    return { cm, lente: [cm.x, cm.y, cm.z], rayos, huella, abre: [r - (cm.fov * GR) / 2, r + (cm.fov * GR) / 2] };
  }

  // El efecto: la cámara se enciende, abre su campo de visión y una onda recorre la sala desde ella. A
  // quien toca la onda, la cámara lo escanea de la cabeza a los pies y de la persona solo queda lo que
  // el sistema guarda: un punto en el suelo con sus coordenadas. Con la misma tecla, el camino contrario.
  const EF = { modo: 0, t0: -1e9, R: 14 };
  const ENCIENDE = 1.1, VELO = 4.4, ESCANEO = 0.8, RESTO = 2.8;
  let ultimaGente = [];
  const duraEfecto = () => ENCIENDE + EF.R / VELO + ESCANEO + RESTO;
  const avance = (a, t) => entre((t - EF.t0 - ENCIENDE - Math.hypot(a.x - CAM.cm.x, a.y - CAM.cm.y) / VELO) / ESCANEO, 0, 1);
  const datoDe = (a, t) => (!CAM ? EF.modo : EF.modo ? avance(a, t) : 1 - avance(a, t));
  function cambiarModo() {
    const t = reloj() / 1000;
    if (!CAM || t - EF.t0 < ENCIENDE + EF.R / VELO + ESCANEO) return null;          // a mitad de un escaneo no se cambia
    EF.modo ^= 1; EF.t0 = t;
    EF.R = Math.max(4, ...ultimaGente.map((a) => Math.hypot(a.x - CAM.cm.x, a.y - CAM.cm.y))) + 0.6;
    return { modo: EF.modo, cambio: ENCIENDE + (EF.R / VELO) * 0.45, fin: ENCIENDE + EF.R / VELO + ESCANEO };
  }

  // Un arco en el suelo alrededor de la cámara, de radio r, entre dos ángulos.
  function arco(c, r, a0, a1) {
    c.beginPath();
    for (let i = 0; i <= 40; i++) { const an = a0 + ((a1 - a0) * i) / 40; pr(CAM.cm.x + Math.cos(an) * r, CAM.cm.y + Math.sin(an) * r, 0.02); i ? c.lineTo(X, Y) : c.moveTo(X, Y); }
  }

  // Lo del efecto que va en el suelo, debajo de la gente: el campo de visión y la onda.
  function efectoSuelo(c, t) {
    const te = t - EF.t0, fin = duraEfecto();
    if (!CAM || te > fin) return;
    const vis = suave(0.45, 1.05, te) * (1 - suave(fin - 2.2, fin, te));
    c.save(); camino(c, G.hormigon); c.clip();
    // El trozo de suelo que ve la cámara: se enciende y lo recorren líneas de exploración.
    camino(c, CAM.huella); c.fillStyle = `rgba(198,220,245,${(0.085 * vis).toFixed(3)})`; c.fill();
    c.save(); c.clip();
    const [ab0, ab1] = CAM.abre;
    c.lineWidth = 1;
    for (let r = 1; r < 22; r += 1) {
      const fase = ((r - te * 1.6) % 3 + 3) % 3, al = 0.05 + 0.13 * suave(2.2, 3, fase);
      c.strokeStyle = `rgba(198,220,245,${(al * vis).toFixed(3)})`; arco(c, r, ab0, ab1); c.stroke();
    }
    c.restore();
    c.strokeStyle = `rgba(198,220,245,${(0.75 * vis).toFixed(3)})`; c.lineWidth = 1.4; camino(c, CAM.huella); c.stroke();
    // La onda: sale de la cámara y recorre la sala a 4,4 m/s.
    const r = (te - ENCIENDE) * VELO;
    if (r > 0 && r < EF.R + 1.5) {
      const ap = 1 - suave(EF.R - 0.5, EF.R + 1.5, r), a0 = -25 * GR, a1 = 115 * GR;
      for (let k = 6; k >= 1; k--) { c.strokeStyle = `rgba(214,230,250,${(0.16 * (1 - k / 7) * ap).toFixed(3)})`; c.lineWidth = 2; arco(c, Math.max(0.05, r - k * 0.22), a0, a1); c.stroke(); }
      c.strokeStyle = `rgba(214,230,250,${(0.2 * ap).toFixed(3)})`; c.lineWidth = 12; arco(c, r, a0, a1); c.stroke();
      c.strokeStyle = `rgba(225,255,248,${(0.95 * ap).toFixed(3)})`; c.lineWidth = 2.4; arco(c, r, a0, a1); c.stroke();
    }
    c.restore();
  }

  // Lo del efecto que va en el aire, encima de la gente: la cámara encendida y los rayos de su campo de visión.
  function efectoAire(c, t, mono) {
    const te = t - EF.t0, fin = duraEfecto();
    if (!CAM || te > fin) return;
    const vis = 1 - suave(fin - 2.2, fin, te), crece = suave(0.15, 0.95, te);
    pr(...CAM.lente); const lx = X, ly = Y;
    // Rayos de las cuatro esquinas de la imagen, que salen de la lente.
    for (const [ancho, al] of [[8, 0.13], [1.6, 0.85]]) {
      c.lineWidth = ancho; c.strokeStyle = `rgba(214,230,250,${(al * vis).toFixed(3)})`;
      for (const f of CAM.rayos) { pr(CAM.lente[0] + (f[0] - CAM.lente[0]) * crece, CAM.lente[1] + (f[1] - CAM.lente[1]) * crece, CAM.lente[2] + (f[2] - CAM.lente[2]) * crece); linea(c, lx, ly, X, Y); }
    }
    // Pulsos en la lente mientras trabaja.
    for (let k = 0; k < 3; k++) {
      const f = ((te * 1.2 - k / 3) % 1 + 1) % 1, al = (1 - f) * 0.8 * vis * suave(0, 0.2, te);
      c.strokeStyle = `rgba(214,230,250,${al.toFixed(3)})`; c.lineWidth = 1.5; c.beginPath(); c.arc(lx, ly, 6 + f * 42, 0, 7); c.stroke();
    }
    c.globalAlpha = vis; c.fillStyle = "#ffffff"; c.beginPath(); c.arc(lx, ly, 3.5 + 1.5 * Math.sin(te * 9), 0, 7); c.fill();
    const cm = CAM.cm, izq = lx > ANCHO - 300;                // cerca del borde derecho, el rótulo va a la izquierda
    c.font = `600 12px ${mono}`; c.textAlign = izq ? "right" : "left"; c.textBaseline = "alphabetic"; c.fillStyle = "rgba(170,240,225,0.95)";
    c.fillText(`CÁMARA · ${String(cm.z).replace(".", ",")} m · ${cm.fov}° × ${cm.fov_vertical || 45}°`, lx + (izq ? -16 : 16), ly - 14);
    c.globalAlpha = 1;
  }

  // El escaneo de cada persona: una franja que baja de la cabeza a los pies; por encima ya es dato.
  // De vuelta (haciaDatos falso), por encima de la franja ya es persona otra vez.
  function escaneo(c, a, t, p, color, f, gesto, fuerza, haciaDatos) {
    const zs = 1.95 * (1 - p);
    pr(a.x, a.y, zs); const ys = Y;
    const dato = () => figura(c, a, t, color, fuerza, gesto), persona = () => humano(c, a, t, f, gesto);
    c.save(); c.beginPath(); c.rect(0, 0, ANCHO, ys); c.clip();
    (haciaDatos ? dato : persona)();
    c.restore();
    c.save(); c.beginPath(); c.rect(0, ys, ANCHO, ALTO - ys); c.clip();
    (haciaDatos ? persona : dato)();
    c.restore();
    // La franja de luz y lo que se desprende de ella.
    pr(a.x, a.y, zs); const q = Q;
    c.globalAlpha = a.alfa;
    c.beginPath(); c.ellipse(X, Y, 0.36 * q, Math.max(1, 0.36 * q * Math.abs(fz)), 0, 0, 6.2832);
    c.strokeStyle = "rgba(214,230,250,0.25)"; c.lineWidth = 7; c.stroke();
    c.strokeStyle = "rgba(225,255,248,0.95)"; c.lineWidth = 1.6; c.stroke();
    c.fillStyle = "rgba(190,250,236,0.9)";
    for (let i = 0; i < 9; i++) {
      const sube = ((t * 1.4 + i * 0.137 + (a.h % 97) / 97) % 1), an = (a.h % 13) + i * 2.4;
      pr(a.x + Math.cos(an) * 0.28 * (1 - sube * 0.4), a.y + Math.sin(an) * 0.28 * (1 - sube * 0.4), zs + sube * 0.55);
      c.globalAlpha = a.alfa * (1 - sube); c.fillRect(X - 1.5, Y - 1.5, 3, 3);
    }
    c.globalAlpha = 1;
  }

  // Al acabar su escaneo, cada uno enseña durante un momento lo único que se guarda de él.
  function coordenadas(c, a, t, mono, casaXY) {
    if (!EF.modo || !CAM) return;
    const hecho = t - EF.t0 - ENCIENDE - Math.hypot(a.x - CAM.cm.x, a.y - CAM.cm.y) / VELO - ESCANEO;
    if (hecho < 0 || hecho > 3.2) return;
    const al = a.alfa * suave(0, 0.25, hecho) * (1 - suave(2.4, 3.2, hecho));
    pr(a.x, a.y, 0.02);
    c.globalAlpha = al; c.strokeStyle = "rgba(170,240,225,0.95)"; c.lineWidth = 1.2;
    linea(c, X - 9, Y, X - 3, Y); linea(c, X + 3, Y, X + 9, Y); linea(c, X, Y - 6, X, Y - 2); linea(c, X, Y + 2, X, Y + 6);
    const [xx, yy] = casaXY(a);
    c.font = `500 11px ${mono}`; c.textAlign = "left"; c.textBaseline = "middle"; c.fillStyle = "rgba(170,240,225,0.95)";
    c.fillText(`x ${xx} · y ${yy}`, X + 12, Y);
    c.globalAlpha = 1;
  }
  const casaXY = (a) => [a.x.toFixed(2).replace(".", ","), a.y.toFixed(2).replace(".", ",")];

  const anchos = new Map();
  function etiqueta(c, a, f, color, grande, letra, al = 1) {
    pr(a.x, a.y, 1.62); const sx = X, top = Y - 0.2 * Q - 9;
    const nombre = f?.nombre || a.nombre || "", lin2 = grande && f ? [f.rol, f.empresa].filter(Boolean).join(" · ") : "";
    const f1 = `${grande ? 600 : 500} ${grande ? 19 : 13}px ${letra}`, f2 = `400 13px ${letra}`;
    const mide = (txt, fu) => { const k = fu + txt; if (!anchos.has(k)) { c.font = fu; anchos.set(k, c.measureText(txt).width); } return anchos.get(k); };
    const w = Math.max(mide(nombre, f1), lin2 ? mide(lin2, f2) : 0) + 16, hh = grande ? (lin2 ? 46 : 28) : 22;
    c.globalAlpha = a.alfa * al; c.textAlign = "center"; c.textBaseline = "alphabetic";
    c.fillStyle = grande ? "rgba(14,39,71,0.94)" : "rgba(14,39,71,0.7)";
    c.fillRect(sx - w / 2, top - hh, w, hh); c.fillRect(sx - 0.5, top, 1, 7);
    if (grande) { c.fillStyle = color; c.fillRect(sx - w / 2, top - hh, 3, hh); c.fillRect(sx - 0.5, top, 1, 7); }
    c.font = f1; c.fillStyle = grande ? color : "#dfe8ec"; c.fillText(nombre, sx, top - hh + (grande ? 22 : 16));
    if (lin2) { c.font = f2; c.fillStyle = "#B8CFEA"; c.fillText(lin2, sx, top - 10); }
    c.globalAlpha = 1;
  }

  // Una línea en el suelo, cada vez más viva hacia el final (el presente). Como mucho, `tramos` trazos.
  function rastroSuelo(c, r, rgb, ancho, alfaMax, hasta, tramos) {
    const n = r.length + (hasta ? 1 : 0);
    if (n < 2) return;
    const salto = Math.max(1, Math.ceil((n - 1) / tramos));
    c.lineWidth = ancho;
    let i = (n - 1) % salto;                                    // para acabar justo en el presente
    pr(r[i].x, r[i].y, 0.02);
    for (i += salto; i < n; i += salto) {
      const p = i < r.length ? r[i] : hasta, x = X, y = Y;
      pr(p.x, p.y, 0.02);
      c.strokeStyle = `rgba(${rgb},${(alfaMax * (i / (n - 1)) ** 1.5).toFixed(2)})`; linea(c, x, y, X, Y);
    }
  }

  // ---------- Un fotograma ----------

  let plano = 0;               // 0 en la vista en 3D, 1 con la cámara arriba del todo
  let fondo = null, fondoDe = "", letra = "", mono = "";

  function casaEntera(c, s) {
    suelos(c); zona(c, s, mono); paredes(c); muebles(c);
    c.font = `600 12px ${mono}`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillStyle = mz([196, 212, 222, 0.75], [70, 66, 60, 0.9]);
    if (!s.limpio) for (const n of G.numeros) { pr(n.x, n.y, n.z); c.fillText(n.t, X + 16 * plano, Y); }     // s.limpio: vídeos, sin números de pilar
    rotulos(c, mono);
  }

  // Todo lo que se mueve: corrillos, líneas, estelas y gente. Lo que calcula el sistema (corrillos, líneas,
  // estelas, marcas en el suelo) solo aparece cuando la persona ya es dato (a.dato, de 0 a 1).
  function loVivo(c, s, orden) {
    efectoSuelo(c, s.t);
    // Corrillos: una mancha de luz en el suelo y una línea entre cada dos que están juntos.
    for (const g of s.grupos) {
      const ms = g.miembros.filter((a) => a.llegada > 0.5);
      if (ms.length < 2) continue;
      const cx = ms.reduce((t, a) => t + a.x, 0) / ms.length, cy = ms.reduce((t, a) => t + a.y, 0) / ms.length;
      const al = (g.al ?? 1) * Math.min(...ms.map((a) => a.llegada * a.alfa * a.dato)), r = Math.max(...ms.map((a) => Math.hypot(a.x - cx, a.y - cy))) + 0.36;
      if (al < 0.01) continue;
      elipse(c, cx, cy, r); c.fillStyle = `rgba(${AMBAR},${((g.conAB ? 0.1 : 0.06) * al).toFixed(3)})`; c.fill();
      c.strokeStyle = `rgba(${AMBAR},${((g.conAB ? 0.6 : 0.22) * al).toFixed(3)})`; c.lineWidth = g.conAB ? 1.6 : 1; c.stroke();
    }
    for (const p of s.pares) {
      const al = p.al * Math.min(p.a.llegada * p.a.alfa * p.a.dato, p.b.llegada * p.b.alfa * p.b.dato);
      if (al < 0.02) continue;
      const cuenta = p.seg >= 60, f = cuenta ? Math.min(1, (p.seg - 60) / 420) : 0;      // de 1 a 8 minutos
      pr(p.a.x, p.a.y, 0.02); const x0 = X, y0 = Y; pr(p.b.x, p.b.y, 0.02);
      c.setLineDash(cuenta ? [] : [2, 6]);
      if (cuenta) { c.strokeStyle = `rgba(${AMBAR},${((0.08 + 0.14 * f) * al).toFixed(3)})`; c.lineWidth = 7 + 5 * f; linea(c, x0, y0, X, Y); }     // su resplandor
      c.strokeStyle = `rgba(${AMBAR},${((cuenta ? 0.4 + 0.55 * f : 0.4) * al).toFixed(3)})`; c.lineWidth = cuenta ? 1.2 + 2.4 * f : 1.2;
      linea(c, x0, y0, X, Y);
    }
    c.setLineDash([]);

    // Por dónde han ido los dos que seguimos y la estela corta de quien anda.
    for (const [id, rgb] of [[s.A, AMBAR], [s.B, "255,122,107"]]) {
      const a = s.gente.find((a) => a.persona === id);
      rastroSuelo(c, s.rastro[id] || [], rgb, 2.2, 0.5 * (a ? a.dato : 1), a, 48);
    }
    for (const a of s.gente) if (a.estela.length > 1 && a.dato > 0.01) rastroSuelo(c, a.estela, a.persona === s.A ? AMBAR : a.persona === s.B ? "255,122,107" : a.persona ? "196,214,236" : "141,174,211", 2.6, 0.55 * a.alfa * a.dato, a, 5);

    // En el suelo: dónde está cada uno (lo que sabe el sistema) y una marca hacia donde mira. A los dos que
    // seguimos se les marca siempre.
    for (const a of orden) {
      const seguido = a.persona === s.A || a.persona === s.B;
      c.fillStyle = c.strokeStyle = colorDe(a, s);
      elipse(c, a.x, a.y, seguido ? 0.42 : 0.3); c.globalAlpha = a.alfa * a.dato * (seguido ? 0.2 : a.persona ? 0.1 : 0.05); c.fill();
      if (seguido) { c.globalAlpha = a.alfa * 0.16; c.lineWidth = 9; c.stroke(); c.globalAlpha = a.alfa * 0.9; c.lineWidth = 2.4; c.stroke(); }
    }
    c.lineWidth = 2;
    for (const a of orden) {
      if (a.dato < 0.01 || s.limpio) continue;                // en los vídeos, sin la marca de hacia dónde mira
      const co = Math.cos(a.ang), si = Math.sin(a.ang);
      c.strokeStyle = colorDe(a, s); c.globalAlpha = a.alfa * a.dato * 0.9;
      pr(a.x + co * 0.3, a.y + si * 0.3, 0.02); const x = X, y = Y; pr(a.x + co * 0.48, a.y + si * 0.48, 0.02); linea(c, x, y, X, Y);
    }
    c.globalAlpha = 1;
    // La gente: persona, dato o, mientras la escanean, las dos cosas.
    for (const a of orden) {
      const gesto = a.enGrupo && a.quieto ? Math.min(1, Math.max(0, Math.sin(s.t / 0.9 + (a.h % 100)) - 0.55) * 2.2) : 0;
      const f = a.persona ? s.figuras[a.persona] : null, color = colorDe(a, s), fuerza = a.persona || a.luz ? 1 : 0.5;
      if (a.dato >= 0.999) figura(c, a, s.t, color, fuerza, gesto);
      else if (a.dato <= 0.001) humano(c, a, s.t, f, gesto);
      else escaneo(c, a, s.t, EF.modo ? a.dato : 1 - a.dato, color, f, gesto, fuerza, EF.modo);
    }
    for (const a of orden) coordenadas(c, a, s.t, mono, casaXY);
    efectoAire(c, s.t, mono);
  }
  const colorDe = (a, s) => (a.persona === s.A ? COLOR.A : a.persona === s.B ? COLOR.B : a.persona || a.luz ? COLOR.gente : COLOR.sinNombre);

  // s: { casa, vista, encuadre, gente, grupos, pares, A, B, rastro, figuras, sim, t }
  // c es el lienzo que se ve. cb, si se da, es uno pequeño para el resplandor de la sala: recibe la casa
  // una sola vez, con la cámara quieta, y la página lo desenfoca y lo suma encima; mientras la cámara se
  // mueve, se apaga. Pintar en él en cada fotograma, o copiar un lienzo en otro, cuesta más que la escena entera.
  // gl, si se da, es la casa en WebGL (casa3d.js), en un lienzo debajo de c: la casa solo se vuelve a pintar
  // cuando se mueve la cámara, y la pinta la tarjeta gráfica. Sin gl, como antes: la casa en el lienzo 2D,
  // guardada en una imagen mientras la cámara está quieta, y el resplandor en cb.
  let claveGL = "";
  function pintar(c, w, h, s, cb, gl) {
    AHORA = s.t * 1000;
    if (!G || G.casa !== s.casa) montar(s.casa);
    if (!cam.enc) ir(s.vista, s.encuadre, true);
    if (!letra) { const cs = getComputedStyle(document.body); letra = cs.getPropertyValue("--letra") || "sans-serif"; mono = cs.getPropertyValue("--mono") || "monospace"; }
    ANCHO = w; ALTO = h;
    const seMueve = moverCamara(w, h) | avanzarEstilo();
    NOCHE = Math.round(entre(s.hora ?? 0.5, 0, 1) * 30) / 30; AMB = 1 - 0.24 * NOCHE * real;
    plano = suave(55 * GR, 88 * GR, cam.el);
    for (const a of s.gente) a.dato = datoDe(a, s.t);
    sentar(s.gente);
    ultimaGente = s.gente;
    const orden = s.gente.slice().sort((u, v) => (v.x - u.x) * fx + (v.y - u.y) * fy);      // de atrás hacia delante

    const clave = [c.canvas.width, c.canvas.height, w, h, s.sim, real > 0.01 ? NOCHE : 0].join();
    if (gl && !gl.perdido()) {
      if (seMueve || claveGL !== clave) { gl.empezar(w, h); casaEntera(gl.rec, s); gl.pintar(); claveGL = seMueve ? "" : clave; }
      c.clearRect(0, 0, w, h); c.lineCap = "butt"; c.setLineDash([]); c.globalAlpha = 1;
      gl.textos(c);
    } else {
      // La casa solo cambia cuando se mueve la cámara: con la cámara quieta se pinta una vez y se copia.
      if (!seMueve && fondoDe !== clave) {
        fondo ||= document.createElement("canvas");
        fondo.width = c.canvas.width; fondo.height = c.canvas.height;
        const cf = fondo.getContext("2d"); cf.setTransform(fondo.width / w, 0, 0, fondo.height / h, 0, 0);
        casaEntera(cf, s); fondoDe = clave;
        if (cb) { cb.clearRect(0, 0, w, h); cb.lineCap = "butt"; cb.setLineDash([]); cb.globalAlpha = 1; casaEntera(cb, s); cb.canvas.style.opacity = ""; }
      }
      if (seMueve && fondoDe) { fondoDe = ""; if (cb) cb.canvas.style.opacity = 0; }
      c.clearRect(0, 0, w, h); c.lineCap = "butt"; c.setLineDash([]); c.globalAlpha = 1;
      if (seMueve) casaEntera(c, s); else c.drawImage(fondo, 0, 0, w, h);
    }
    loVivo(c, s, orden);

    // Nombres encima de todo, para que se lean. Con la casa entera, solo los de los dos que seguimos. Los
    // demás salen cuando la persona ya es dato: el nombre lo pone su tarjeta, no la cámara.
    const cerca = 1 - suave(11, 20, cam.enc[3] - cam.enc[1]), dest = [];
    for (const a of orden) {
      if (!a.persona) continue;
      if (a.persona === s.A || a.persona === s.B) { dest.push(a); continue; }
      if (cerca * a.dato > 0.02) etiqueta(c, a, s.figuras[a.persona], null, false, letra, cerca * a.dato);
    }
    for (const a of dest) etiqueta(c, a, s.figuras[a.persona], a.persona === s.A ? COLOR.A : COLOR.B, true, letra);
  }

  // Al cargar, la gente puede empezar ya como datos (/?modo=datos).
  const empezarEn = (m) => { EF.modo = m === "datos" ? 1 : 0; EF.t0 = -1e9; };

  // Para los vídeos (grabadora.js): dónde cae en pantalla cada articulación de una figura (11 puntos x, y).
  const juntas = (a, t) => { pose(a, t, 0); return { J: Array.from(J), P: Array.from(P3) }; };
  return { pintar, ir, cambiarModo, empezarEn, cambiarEstilo, cine, raton, vistaCamara, juntas, alejar };
})();
