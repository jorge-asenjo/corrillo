navegacion("1");
const q = new URLSearchParams(location.search);
const A = q.get("a") || "R066", B = q.get("b") || "R051";

const lienzo = document.getElementById("lienzo"), ctx = lienzo.getContext("2d");
const brillo = document.getElementById("brillo"), bctx = brillo.getContext("2d");
let casa = null;             // el plano de la casa, en metros (casa.json)
let actual = null;           // la última foto de los datos
const rastro = { [A]: [], [B]: [] };
const pares = new Map();     // cada dos que están en el mismo corrillo, y cuánto llevan (segundos de la noche)
let ws;
let vista = q.get("vista") === "plano" ? "plano" : "iso";
let encuadre = q.get("encuadre") === "casa" ? "casa" : "zona";      // la zona de entrada o la casa entera
let figuras = {};
fetch("/api/figuras").then((r) => r.json()).then((f) => (figuras = f));

fetch(`/api/sala?a=${A}&b=${B}`).then((r) => r.json()).then((s) => {
  casa = s.casa;
  GENTE.preparar(casa);
  if (actual) GENTE.foto(actual, performance.now() / 1000);
  const url = s.url_movil;
  document.getElementById("qr").src = "/qr.svg?texto=" + encodeURIComponent(url);
  document.getElementById("url").textContent = url.replace(/^https?:\/\//, "");
  if (s.nombres?.[A]) document.getElementById("nom-a").textContent = s.nombres[A];
  if (s.nombres?.[B]) document.getElementById("nom-b").textContent = s.nombres[B];
});

function conectar() {
  ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/sala`);
  ws.onmessage = (e) => {
    const f = JSON.parse(e.data), ahora = performance.now() / 1000;
    if (actual && f.t < actual.t) { GENTE.reiniciar(); rastro[A] = []; rastro[B] = []; pares.clear(); }   // reinicio
    const dt = actual ? Math.min(30, Math.max(0, f.t - actual.t)) : 0;
    actual = f;
    if (casa) GENTE.foto(f, ahora);
    const vivos = new Set();
    for (const c of f.corrillos) for (let i = 0; i < c.length; i++) for (let j = i + 1; j < c.length; j++) {
      const k = c[i] < c[j] ? c[i] + "-" + c[j] : c[j] + "-" + c[i];
      vivos.add(k);
      if (!pares.has(k)) pares.set(k, { a: c[i], b: c[j], seg: 0, nace: ahora, fin: 0 });
      const p = pares.get(k); p.seg += dt; p.fin = 0;
    }
    for (const [k, p] of pares) if (!vivos.has(k)) { if (!p.fin) p.fin = ahora; else if (ahora - p.fin > 0.4) pares.delete(k); }
    panel(f);
  };
  ws.onclose = () => { document.getElementById("estado").textContent = "Sin conexión con el servidor…"; setTimeout(conectar, 1000); };
}
conectar();
const orden = (o) => ws?.readyState === 1 && ws.send(JSON.stringify(o));
addEventListener("keydown", (e) => {
  if (e.key === " ") { e.preventDefault(); orden({ orden: "pausa" }); }
  else if (e.key === "r" || e.key === "R") orden({ orden: "reiniciar" });
  else if (e.key === "v" || e.key === "V") ESCENA.ir((vista = vista === "iso" ? "plano" : "iso"), encuadre);
  else if (e.key === "c" || e.key === "C") ESCENA.ir(vista, (encuadre = encuadre === "zona" ? "casa" : "zona"));
  else if ((e.key === "+" || e.key === "=") && actual) orden({ orden: "vel", valor: actual.vel * 1.5 });
  else if (e.key === "-" && actual) orden({ orden: "vel", valor: actual.vel / 1.5 });
});

function panel(f) {
  document.getElementById("reloj").textContent = f.t ? hora(f.t) : "--:--";
  const conNombre = f.puntos.filter((p) => p.persona).length;
  document.getElementById("n-sala").textContent = f.puntos.length;
  document.getElementById("n-corr").textContent = f.corrillos.length;
  document.getElementById("n-sin").textContent = f.puntos.length - conNombre;
  document.getElementById("estado").textContent =
    f.fuente === "camara" ? "En directo desde la cámara" :
    f.fin ? "Fin de la noche simulada · R para volver a empezar" :
    f.pausa ? "En pausa" : "Noche simulada · 48 personas del kit de Madrid";
  document.getElementById("vel").textContent = f.fuente === "camara" ? "" : `×${Math.round(f.vel)}`;
  document.getElementById("progreso").style.width = f.t0 ? Math.min(100, ((f.t - f.t0) / 3600) * 100) + "%" : 0;
  document.getElementById("juntos").textContent = String(f.juntos).replace(".", ",");
  const grupoDe = new Map();
  f.corrillos.forEach((c) => c.forEach((k) => grupoDe.set(k, c.length)));
  for (const [id, el] of [[A, "est-a"], [B, "est-b"]]) {
    const p = f.puntos.find((p) => p.persona === id);
    const n = p && grupoDe.get(p.pista);
    document.getElementById(el).textContent = !p ? "fuera de la sala" : n ? `en un corrillo de ${n}` : "suelto";
  }
}

// Dibujo. La gente no se pinta donde dicen los datos en cada instante, sino andando hacia allí
// (gente.js); la casa, los corrillos y la cámara los pone escena.js.
function medidas() {
  const dpr = Math.min(2, devicePixelRatio || 1);
  const w = lienzo.clientWidth, h = lienzo.clientHeight;
  if (lienzo.width !== Math.round(w * dpr) || lienzo.height !== Math.round(h * dpr)) {
    lienzo.width = Math.round(w * dpr); lienzo.height = Math.round(h * dpr);
    brillo.width = Math.round(w / 4); brillo.height = Math.round(h / 4);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  bctx.setTransform(brillo.width / w, 0, 0, brillo.height / h, 0, 0);
  return { w, h };
}

function apuntarRastro(gente) {
  for (const id of [A, B]) {
    const a = gente.find((a) => a.persona === id && a.viva), r = rastro[id], u = r[r.length - 1];
    if (a && (!u || Math.hypot(a.x - u.x, a.y - u.y) > 0.15)) r.push({ x: a.x, y: a.y, t: actual.t });
    while (r.length > 400 || (r.length && r[0].t < actual.t - 450)) r.shift();      // unos 7 minutos de la noche
  }
}

let antes = performance.now() / 1000;
function dibujar() {
  requestAnimationFrame(dibujar);
  const ahora = performance.now() / 1000, dt = Math.min(0.1, ahora - antes);
  antes = ahora;
  if (!casa || !actual) return;
  const { w, h } = medidas();
  for (let r = dt; r > 1e-4; r -= 0.034) GENTE.paso(Math.min(r, 0.034), ahora);
  const gente = GENTE.todos();
  apuntarRastro(gente);
  const grupos = [];
  for (const c of actual.corrillos) {
    const miembros = c.map((k) => GENTE.de(k)).filter(Boolean);
    if (miembros.length > 1) grupos.push({ miembros, conAB: miembros.some((a) => a.persona === A || a.persona === B) });
  }
  const lineas = [];
  for (const p of pares.values()) {
    const a = GENTE.de(p.a), b = GENTE.de(p.b);
    if (a && b) lineas.push({ a, b, seg: p.seg, al: Math.min(1, (ahora - p.nace) / 0.4) * (p.fin ? Math.max(0, 1 - (ahora - p.fin) / 0.4) : 1) });
  }
  // El segundo lienzo es el resplandor de la sala: la casa en pequeño, que la página desenfoca y suma encima (sala.html).
  ESCENA.pintar(ctx, w, h, { casa, vista, encuadre, gente, grupos, pares: lineas, A, B, rastro, figuras, sim: actual.fuente !== "camara", t: ahora }, bctx);
}
requestAnimationFrame(dibujar);
