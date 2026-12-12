navegacion("1");
const q = new URLSearchParams(location.search);
const A = q.get("a") || "R066", B = q.get("b") || "R051";
const COL = { fondo: "#111210", suelo: "#161714", linea: "#2c2d29", texto: "#ecebe4", suave: "#8f8e86", tenue: "#5a5a54", acento: "#f2b134", otro: "#6fc3b2" };

const lienzo = document.getElementById("lienzo");
const ctx = lienzo.getContext("2d");
let casa = null;             // el plano de la casa, en metros (casa.json)
let previa = null, actual = null, llegada = 0, intervalo = 1000 / 12;
const rastro = { [A]: [], [B]: [] };
const edadCorrillo = new Map();
let ws;
let modo = q.get("vista") === "plano" ? "plano" : "iso";
let encuadre = q.get("encuadre") === "casa" ? "casa" : "zona";      // la zona de entrada o la casa entera
let figuras = {};
fetch("/api/figuras").then((r) => r.json()).then((f) => (figuras = f));

fetch(`/api/sala?a=${A}&b=${B}`).then((r) => r.json()).then((s) => {
  casa = s.casa;
  const url = s.url_movil;
  document.getElementById("qr").src = "/qr.svg?texto=" + encodeURIComponent(url);
  document.getElementById("url").textContent = url.replace(/^https?:\/\//, "");
  if (s.nombres?.[A]) document.getElementById("nom-a").textContent = s.nombres[A];
  if (s.nombres?.[B]) document.getElementById("nom-b").textContent = s.nombres[B];
});

function conectar() {
  ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/sala`);
  ws.onmessage = (e) => {
    const f = JSON.parse(e.data);
    const ahora = performance.now();
    if (actual) intervalo = intervalo * 0.8 + Math.min(250, ahora - llegada) * 0.2;
    previa = actual; actual = f; llegada = ahora;
    if (previa && f.t < previa.t) { rastro[A] = []; rastro[B] = []; }   // reinicio
    panel(f);
  };
  ws.onclose = () => { document.getElementById("estado").textContent = "Sin conexión con el servidor…"; setTimeout(conectar, 1000); };
}
conectar();
const orden = (o) => ws?.readyState === 1 && ws.send(JSON.stringify(o));
addEventListener("keydown", (e) => {
  if (e.key === " ") { e.preventDefault(); orden({ orden: "pausa" }); }
  else if (e.key === "r" || e.key === "R") orden({ orden: "reiniciar" });
  else if (e.key === "v" || e.key === "V") modo = modo === "iso" ? "plano" : "iso";
  else if (e.key === "c" || e.key === "C") encuadre = encuadre === "zona" ? "casa" : "zona";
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

// Dibujo: se interpola entre las dos últimas fotos para que el movimiento sea continuo.
function medidas() {
  const dpr = devicePixelRatio || 1;
  const w = lienzo.clientWidth, h = lienzo.clientHeight;
  if (lienzo.width !== Math.round(w * dpr)) { lienzo.width = Math.round(w * dpr); lienzo.height = Math.round(h * dpr); }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { w, h };
}

function puntosAhora() {
  if (!actual) return [];
  const a = Math.min(1, (performance.now() - llegada) / intervalo);
  const antes = new Map((previa?.puntos || []).map((p) => [p.pista, p]));
  return actual.puntos.map((p) => {
    const o = antes.get(p.pista);
    if (!o || Math.hypot(o.x - p.x, o.y - p.y) >= 1.5) return { ...p, vel: 0 };
    const dt = Math.max(0.05, actual.t - previa.t), dx = p.x - o.x, dy = p.y - o.y;
    return { ...p, x: o.x + dx * a, y: o.y + dy * a, dx, dy, vel: Math.hypot(dx, dy) / dt };
  });
}

function gruposAhora(pts) {
  const porPista = new Map(pts.map((p) => [p.pista, p]));
  const ahora = performance.now(), vivos = new Set(), out = [];
  for (const c of actual?.corrillos || []) {
    const miembros = c.map((k) => porPista.get(k)).filter(Boolean);
    if (miembros.length < 2) continue;
    const clave = c.slice().sort().join("-");
    vivos.add(clave);
    if (!edadCorrillo.has(clave)) edadCorrillo.set(clave, ahora);
    out.push({ miembros, al: Math.min(1, (ahora - edadCorrillo.get(clave)) / 500),
               conAB: miembros.some((p) => p.persona === A || p.persona === B) });
  }
  for (const k of edadCorrillo.keys()) if (!vivos.has(k)) edadCorrillo.delete(k);
  return out;
}

function apuntarRastro(pts) {
  for (const id of [A, B]) {
    const p = pts.find((p) => p.persona === id), r = rastro[id];
    if (p && actual && (!r.length || r[r.length - 1].t < actual.t - 2)) r.push({ x: p.x, y: p.y, t: actual.t });
    while (r.length > 220) r.shift();
  }
}

function dibujar() {
  requestAnimationFrame(dibujar);
  if (!casa) return;
  const { w, h } = medidas();
  const pts = puntosAhora();
  apuntarRastro(pts);
  const grupos = gruposAhora(pts);
  if (modo === "iso") return ISO.pintar(ctx, w, h, { casa, encuadre, pts, grupos, A, B, rastro, figuras, dpr: devicePixelRatio || 1 });

  const { X, Y, esc } = PLANO.pintar(ctx, w, h, casa, encuadre, actual?.fuente !== "camara");

  // Corrillos: un círculo alrededor de quienes lo forman; aparece poco a poco.
  for (const g of grupos) {
    const ms = g.miembros, al = g.al;
    const cx = ms.reduce((s, p) => s + p.x, 0) / ms.length, cy = ms.reduce((s, p) => s + p.y, 0) / ms.length;
    const r = Math.max(...ms.map((p) => Math.hypot(p.x - cx, p.y - cy))) + 0.24;
    ctx.beginPath(); ctx.arc(X(cx), Y(cy), r * esc, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(242,177,52,${(g.conAB ? 0.16 : 0.1) * al})`; ctx.fill();
    ctx.strokeStyle = `rgba(242,177,52,${(g.conAB ? 0.95 : 0.6) * al})`; ctx.lineWidth = g.conAB ? 3.5 : 2.5; ctx.stroke();
    ctx.strokeStyle = `rgba(242,177,52,${0.35 * al})`; ctx.lineWidth = 1.5; ctx.beginPath();
    for (const p of ms) { ctx.moveTo(X(cx), Y(cy)); ctx.lineTo(X(p.x), Y(p.y)); }
    ctx.stroke();
    ctx.beginPath(); ctx.arc(X(cx), Y(cy), 3, 0, Math.PI * 2); ctx.fillStyle = `rgba(242,177,52,${0.8 * al})`; ctx.fill();
  }

  // Rastro de los dos que seguimos.
  for (const id of [A, B]) {
    const r = rastro[id];
    ctx.lineWidth = 2;
    for (let i = 1; i < r.length; i++) {
      ctx.strokeStyle = (id === A ? "rgba(242,177,52," : "rgba(111,195,178,") + (0.04 + 0.4 * (i / r.length)) + ")";
      ctx.beginPath(); ctx.moveTo(X(r[i - 1].x), Y(r[i - 1].y)); ctx.lineTo(X(r[i].x), Y(r[i].y)); ctx.stroke();
    }
  }

  // Personas: punto con nombre solo si ha enseñado su tarjeta. Con la casa entera, puntos pequeños
  // y solo los nombres de los dos que seguimos.
  const fuente = getComputedStyle(document.body).getPropertyValue("--letra");
  const cerca = encuadre !== "casa";
  ctx.textAlign = "center";
  const destacados = [];
  for (const p of pts) {
    if (p.persona === A || p.persona === B) { destacados.push(p); continue; }
    ctx.beginPath(); ctx.arc(X(p.x), Y(p.y), cerca ? (p.persona ? 7 : 6) : 3.5, 0, Math.PI * 2);
    if (p.persona) { ctx.fillStyle = COL.texto; ctx.fill(); }
    else { ctx.strokeStyle = COL.suave; ctx.lineWidth = cerca ? 2 : 1.5; ctx.stroke(); }
    if (p.persona && cerca) {
      ctx.font = "500 16px " + fuente; ctx.fillStyle = "#b9b8af";
      ctx.fillText(p.nombre, X(p.x), Y(p.y) + 24);
    }
  }
  for (const p of destacados) {
    const col = p.persona === A ? COL.acento : COL.otro;
    ctx.beginPath(); ctx.arc(X(p.x), Y(p.y), 15, 0, Math.PI * 2); ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.stroke();
    ctx.beginPath(); ctx.arc(X(p.x), Y(p.y), 9, 0, Math.PI * 2); ctx.fillStyle = col; ctx.fill();
    ctx.font = "600 19px " + fuente;
    const tw = ctx.measureText(p.nombre).width;
    ctx.fillStyle = COL.fondo; ctx.fillRect(X(p.x) - tw / 2 - 6, Y(p.y) + 20, tw + 12, 26);
    ctx.fillStyle = col; ctx.fillText(p.nombre, X(p.x), Y(p.y) + 39);
  }
}
requestAnimationFrame(dibujar);
