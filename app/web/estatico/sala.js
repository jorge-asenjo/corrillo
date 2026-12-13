navegacion("1");
const q = new URLSearchParams(location.search);
const A = q.get("a") || "R066", B = q.get("b") || "R051";
// ?grabar=1: para los vídeos. La gente la mueve grabadora.js con las pistas del vídeo, no el servidor.
const GRABAR = q.has("grabar");

const lienzo = document.getElementById("lienzo"), ctx = lienzo.getContext("2d");
const brillo = document.getElementById("brillo"), bctx = brillo.getContext("2d");
// La casa, en WebGL si se puede (casa3d.js); si no, en el lienzo 2D como siempre. Con WebGL, el resplandor va en la propia casa.
const lienzo3d = document.getElementById("casa3d"), gl = q.get("gl") === "no" ? null : CASA3D.crear(lienzo3d);
if (gl) brillo.style.display = "none"; else lienzo3d.style.display = "none";
ESCENA.empezarEn(q.get("modo"));
if (q.get("estilo") === "real") ESCENA.cambiarEstilo(1);
if (q.get("cine")) ESCENA.cine(true);
// El rótulo de arriba: lo que ve la cámara o lo que se guarda.
function rotulo(datos) {
  document.getElementById("hud-ve").classList.toggle("fuera", datos);
  document.getElementById("hud-guarda").classList.toggle("fuera", !datos);
}
rotulo(q.get("modo") === "datos");
let casa = null;             // el plano de la casa, en metros (casa.json)
let actual = null;           // la última foto de los datos
const rastro = { [A]: [], [B]: [] };
const pares = new Map();     // cada dos que están en el mismo corrillo, y cuánto llevan (segundos de la noche)
let ws;
let vista = q.get("vista") === "plano" ? "plano" : "iso";
// Desde donde mira la Imou, para los vídeos (sin la tecla V: esta vista no se mueve).
if (q.get("vista") === "camara") fetch("/api/calibracion").then((r) => r.json()).then((c) => ESCENA.vistaCamara(c));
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
    pintarAviso(f.aviso);
  };
  ws.onclose = () => { document.getElementById("estado").textContent = "Sin conexión con el servidor…"; setTimeout(conectar, 1000); };
}
if (GRABAR) document.head.append(Object.assign(document.createElement("script"), { src: "/estatico/grabadora.js" }));
if (GRABAR && q.has("cuerpos")) document.head.append(Object.assign(document.createElement("script"), { type: "module", src: "/estatico/cuerpos.js" }));
else conectar();
const orden = (o) => ws?.readyState === 1 && ws.send(JSON.stringify(o));
addEventListener("keydown", (e) => {
  if (e.key === " ") { e.preventDefault(); orden({ orden: "pausa" }); }
  else if (e.key === "r" || e.key === "R") orden({ orden: "reiniciar" });
  else if (e.key === "f" || e.key === "F") medidor.style.display = medidor.style.display === "block" ? "" : "block";
  else if (e.key === "d" || e.key === "D") { const m = ESCENA.cambiarModo(); if (m) setTimeout(() => rotulo(m.modo === 1), m.cambio * 1000); }
  else if (e.key === "n" || e.key === "N") ESCENA.cambiarEstilo();
  else if (e.key === "a" || e.key === "A") ESCENA.cine();
  else if (e.key === "v" || e.key === "V") ESCENA.ir((vista = vista === "iso" ? "plano" : "iso"), encuadre);
  else if (e.key === "c" || e.key === "C") ESCENA.ir(vista, (encuadre = encuadre === "zona" ? "casa" : "zona"));
  else if ((e.key === "+" || e.key === "=") && actual) orden({ orden: "vel", valor: actual.vel * 1.5 });
  else if (e.key === "-" && actual) orden({ orden: "vel", valor: actual.vel / 1.5 });
  else if (e.key === "s" || e.key === "S") orden({ orden: "avisos" });
  else if ((e.key === "l" || e.key === "L") && actual?.aviso) orden({ orden: "aviso_directo" });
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
  if (gl && (lienzo3d.width !== lienzo.width || lienzo3d.height !== lienzo.height)) { lienzo3d.width = lienzo.width; lienzo3d.height = lienzo.height; }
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

// Medidor (tecla F): fotogramas por segundo de los últimos 3 s, el percentil 95 del tiempo entre
// fotogramas y cuántos han tardado más de 1,5 veces lo normal (un salto que se nota).
const medidor = document.getElementById("medidor"), tiempos = [];
let ultimoMedidor = 0;
function medir(dt, ahora) {
  tiempos.push(dt * 1000);
  if (tiempos.length > 600) tiempos.shift();
  if (medidor.style.display !== "block" || ahora - ultimoMedidor < 0.25) return;
  ultimoMedidor = ahora;
  const ord = tiempos.slice(-360).sort((a, b) => a - b), med = ord[ord.length >> 1], p95 = ord[Math.floor(ord.length * 0.95)];
  const saltos = ord.filter((t) => t > med * 1.5).length;
  medidor.textContent = `${Math.round(1000 / med)} fps · p95 ${p95.toFixed(1)} ms\nsaltos ${saltos} de ${ord.length} · ${gl ? "WebGL" : "2D"}`;
}

let antes = performance.now() / 1000;
function dibujar(ms) {
  requestAnimationFrame(dibujar);
  // El reloj de la pantalla (el de requestAnimationFrame) marca el ritmo: los movimientos no tiemblan aunque el código tarde más o menos.
  const ahora = (ms ?? performance.now()) / 1000, dt = Math.min(0.1, Math.max(0, ahora - antes));
  antes = ahora;
  medir(dt, ahora);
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
  ESCENA.pintar(ctx, w, h, { casa, vista, encuadre, gente, grupos, pares: lineas, A, B, rastro, figuras, sim: actual.fuente !== "camara", t: ahora, hora: actual.t0 ? (actual.t - actual.t0) / 3600 : 0.5 }, gl ? null : bctx, gl);
}
if (!GRABAR) requestAnimationFrame(dibujar);

// Moverse con el ratón por la sala: arrastrar mueve el mapa, la rueda (o pellizcar en el trackpad) acerca hacia
// donde está el ratón, arrastrar con el botón derecho (o con mayúsculas) gira la cámara y el doble clic vuelve
// al encuadre. Las teclas V y C también lo devuelven todo a su sitio.
(() => {
  const mapa = lienzo.parentElement;
  let arrastre = null;
  mapa.style.cursor = "grab";
  mapa.addEventListener("contextmenu", (e) => e.preventDefault());
  mapa.addEventListener("pointerdown", (e) => {
    if (e.target.closest("a, button")) return;
    arrastre = { x: e.clientX, y: e.clientY, girar: e.button === 2 || e.shiftKey || e.altKey };
    mapa.setPointerCapture(e.pointerId); mapa.style.cursor = "grabbing";
    ESCENA.cine(false);
  });
  mapa.addEventListener("pointermove", (e) => {
    if (!arrastre) return;
    const dx = e.clientX - arrastre.x, dy = e.clientY - arrastre.y;
    arrastre.x = e.clientX; arrastre.y = e.clientY;
    arrastre.girar ? ESCENA.raton.girar(dx, dy) : ESCENA.raton.mover(dx, dy);
  });
  const soltar = () => { arrastre = null; mapa.style.cursor = "grab"; };
  mapa.addEventListener("pointerup", soltar); mapa.addEventListener("pointercancel", soltar);
  mapa.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = lienzo.getBoundingClientRect(), d = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
    ESCENA.raton.acercar(e.ctrlKey ? d * 4 : d, e.clientX - r.left, e.clientY - r.top);
  }, { passive: false });
  mapa.addEventListener("dblclick", () => ESCENA.raton.volver());
})();

// El aviso en directo (tecla S; L pregunta a Claude ahora mismo). Lo que le llega al móvil a quien lleva
// un rato solo, con lo que hay detrás: por qué, lo que costó y si sale de lo grabado o es en directo.
const cajaAviso = document.getElementById("aviso");
let ultimaTarjeta = "", pensandoDesde = 0;
const coma = (n, d = 1) => (n == null ? "–" : Number(n).toFixed(d).replace(".", ","));
function pintarAviso(av) {
  if (!av) { cajaAviso.className = ""; ultimaTarjeta = ""; return; }
  const t = av.tarjeta, c = av.cuenta;
  const lista = av.lista.filter((x) => !t || x.t !== t.t || x.para !== t.para_nombre).slice(0, 2)
    .map((x) => `${hora(x.t)} · ${esc(x.para)} → ${x.persona ? esc(x.persona) : x.estado}`).join("<br>");
  const pie = `<div class="lista">${c.disparos} veces alguien llevaba 4 min solo o con un conocido · ${c.avisos} avisos · ${c.no} sin aviso · ${coma(c.dolares, 2)} $${lista ? "<br>" + lista : ""}</div>`;
  if (!t) {
    cajaAviso.className = "ver";
    cajaAviso.innerHTML = `<div class="cab"><i></i>Aviso en directo</div><div class="sin">Encendido. Cuando alguien lleve 4 minutos solo o con alguien que ya conocía, Claude mirará la sala.</div>${pie}`;
    ultimaTarjeta = "";
    return;
  }
  const clave = `${t.tipo}-${t.t}-${t.para}-${t.estado}`;
  if (t.estado === "pensando" && !ultimaTarjeta.startsWith(`${t.tipo}-${t.t}-${t.para}-pensando`)) pensandoDesde = performance.now();
  const color = t.persona === A ? "var(--acento)" : t.persona === B ? "var(--otro)" : "#c9c5bd";
  const cab = `<div class="cab"><i></i>${t.tipo === "directo" ? "Claude en directo" : "Aviso en directo"} · ${hora(t.t)} · para ${esc(t.para_nombre)}</div>`;
  let cuerpo;
  if (t.estado === "pensando") {
    cuerpo = `<div class="sin">Claude está mirando la sala… ${coma((performance.now() - pensandoDesde) / 1000, 0)} s</div>`;
  } else if (!t.avisar) {
    cuerpo = `<div class="sin">${t.estado === "listo" ? "Esta vez no avisa." : "Sin respuesta de Claude: no sale ningún aviso."}</div>
      ${t.por_que ? `<div class="porque"><span>Por qué</span>${esc(t.por_que)}</div>` : ""}`;
  } else {
    cuerpo = `<div class="noti">
        <div class="app">Vision Network · ahora</div>
        <div class="quien"><div class="cara" style="background:${color}">${esc(t.iniciales)}</div>
          <div class="nombre">${esc(t.nombre)}</div><div class="rol">${esc(t.rol)}${t.empresa ? " · " + esc(t.empresa) : ""}</div></div>
        <div class="frase">${esc(t.frase)}</div>
      </div>
      <div class="datos">A ${coma(t.entonces_m)} m cuando le llegó · ahora a <b>${coma(t.ahora_m)} m</b> · juntos esta noche: <b>${coma(t.juntos_min, 0)} min</b></div>
      <div class="porque"><span>Por qué</span>${esc(t.por_que)}</div>`;
  }
  const medida = t.estado === "pensando" ? "" :
    `<div class="datos">${esc(t.modelo)} · ${t.fuente === "grabado" ? "reproducido de lo grabado" : t.fuente === "directo" ? "en directo" : esc(t.fuente || "")} · ${coma(t.segundos)} s · ${coma(t.dolares, 3)} $</div>`;
  cajaAviso.className = "ver" + (clave !== ultimaTarjeta && t.avisar ? " nueva" : "");
  cajaAviso.innerHTML = cab + cuerpo + medida + pie;
  ultimaTarjeta = clave;
}
