// La pantalla de logs: lo que registra el servidor (registro.py), en directo por /ws/logs.
// Arriba, cómo va el servidor; luego filtros, la actividad del último minuto y la lista, lo más nuevo arriba.
navegacion("4");
atajos([["/", "Buscar"], ["Espacio", "Pausar o seguir en directo"], ["E", "Exportar lo filtrado"], ["Esc", "Borrar la búsqueda"]]);

const NIVELES = ["debug", "info", "aviso", "error"];
const MAX = 6000, FILAS = 600;
const todas = [];
const verNiveles = new Set(guardado.leer("logs-niveles", ["info", "aviso", "error"]));
const ocultas = new Set(guardado.leer("logs-ocultas", []));
const abiertas = new Set();
let texto = "", pausado = false, sinVer = 0;

const $ = (id) => document.getElementById(id);
const filas = $("filas"), vivo = $("vivo");

// Formatos
const dos = (n) => String(n).padStart(2, "0");
const horaLarga = (t) => {
  const d = new Date(t * 1000), p = new Intl.DateTimeFormat("es-ES", { timeZone: "Europe/Madrid", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false }).format(d);
  return `${p}.${String(d.getMilliseconds()).padStart(3, "0")}`;
};
const duracion = (s) => (s < 60 ? `${s} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h ${dos(Math.floor((s % 3600) / 60))}`);
const resaltar = (s) => {
  const e = esc(s);
  if (!texto) return e;
  const re = new RegExp(texto.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
  return e.replace(re, (m) => `<mark>${m}</mark>`);
};

// Filtros
function pasa(e) {
  if (!verNiveles.has(e.nivel) || ocultas.has(e.fuente)) return false;
  if (!texto) return true;
  const t = texto.toLowerCase();
  return e.msg.toLowerCase().includes(t) || e.fuente.includes(t) || (e.datos && JSON.stringify(e.datos).toLowerCase().includes(t));
}

function fila(e, nueva) {
  const abierta = abiertas.has(e.id);
  return `<tr class="fila ${e.nivel}${nueva ? " nueva" : ""}" data-id="${e.id}" aria-expanded="${abierta}">
    <td class="c-hora">${horaLarga(e.t)}</td><td class="c-noche">${e.noche ? hora(e.noche) : ""}</td>
    <td class="c-nivel"><span class="nivel ${e.nivel}">${e.nivel}</span></td><td class="c-fuente">${resaltar(e.fuente)}</td>
    <td class="c-msg${e.datos ? " tiene-datos" : ""}">${resaltar(e.msg)}</td></tr>` +
    (abierta ? `<tr class="datos" data-de="${e.id}"><td colspan="5"><pre>${resaltar(JSON.stringify({ id: e.id, ...e.datos }, null, 2))}</pre></td></tr>` : "");
}

function pintar() {
  const vistas = [];
  for (let i = todas.length - 1; i >= 0 && vistas.length < FILAS; i--) if (pasa(todas[i])) vistas.push(todas[i]);
  filas.innerHTML = vistas.map((e) => fila(e)).join("");
  $("vacia").hidden = vistas.length > 0;
  contar();
}

function contar() {
  const n = Object.fromEntries(NIVELES.map((k) => [k, 0])), fuentes = new Map();
  for (const e of todas) { n[e.nivel]++; fuentes.set(e.fuente, (fuentes.get(e.fuente) || 0) + 1); }
  $("niveles").innerHTML = NIVELES.map((k) => `<button type="button" data-nivel="${k}" aria-pressed="${verNiveles.has(k)}">${k} <small>${n[k]}</small></button>`).join("");
  $("fuentes").innerHTML = [...fuentes].sort((a, b) => a[0].localeCompare(b[0]))
    .map(([f, c]) => `<button type="button" data-fuente="${esc(f)}" aria-pressed="${!ocultas.has(f)}" title="${c} entradas">${esc(f)}</button>`).join("");
}

function entrar(nuevas, deGolpe) {
  for (const e of nuevas) todas.push(e);
  if (todas.length > MAX) todas.splice(0, todas.length - MAX);
  if (deGolpe) return pintar();
  if (pausado) { sinVer += nuevas.filter(pasa).length; botonPausa(); contarLuego(); return; }
  const html = nuevas.filter(pasa).reverse().map((e) => fila(e, true)).join("");
  if (html) {
    filas.insertAdjacentHTML("afterbegin", html);
    while (filas.querySelectorAll("tr.fila").length > FILAS) filas.lastElementChild.remove();
    $("vacia").hidden = true;
  }
  contarLuego();
}
let cuentaPendiente = false;
const contarLuego = () => { if (!cuentaPendiente) { cuentaPendiente = true; setTimeout(() => { cuentaPendiente = false; contar(); }, 500); } };

// Interacción
$("niveles").addEventListener("click", (ev) => {
  const b = ev.target.closest("button"); if (!b) return;
  const k = b.dataset.nivel;
  verNiveles.has(k) ? verNiveles.delete(k) : verNiveles.add(k);
  guardado.poner("logs-niveles", [...verNiveles]); pintar();
});
$("fuentes").addEventListener("click", (ev) => {
  const b = ev.target.closest("button"); if (!b) return;
  const f = b.dataset.fuente;
  if (ev.altKey || ev.metaKey) {           // alt + clic: solo esta fuente
    const todasF = [...new Set(todas.map((e) => e.fuente))];
    ocultas.clear(); todasF.filter((x) => x !== f).forEach((x) => ocultas.add(x));
  } else ocultas.has(f) ? ocultas.delete(f) : ocultas.add(f);
  guardado.poner("logs-ocultas", [...ocultas]); pintar();
});
let espera;
$("buscar").addEventListener("input", (ev) => { clearTimeout(espera); espera = setTimeout(() => { texto = ev.target.value.trim(); pintar(); }, 120); });
$("buscar").addEventListener("keydown", (ev) => { if (ev.key === "Escape") { ev.target.value = ""; texto = ""; pintar(); ev.target.blur(); } });
filas.addEventListener("click", (ev) => {
  const tr = ev.target.closest("tr.fila"); if (!tr || getSelection().toString()) return;
  const id = +tr.dataset.id, e = todas.find((x) => x.id === id);
  if (abiertas.has(id)) { abiertas.delete(id); filas.querySelector(`tr.datos[data-de="${id}"]`)?.remove(); tr.setAttribute("aria-expanded", "false"); }
  else if (e) { abiertas.add(id); tr.insertAdjacentHTML("afterend", `<tr class="datos" data-de="${id}"><td colspan="5"><pre>${resaltar(JSON.stringify({ id: e.id, ...e.datos }, null, 2))}</pre></td></tr>`); tr.setAttribute("aria-expanded", "true"); }
});

function botonPausa() {
  const b = $("pausar");
  b.classList.toggle("pausado", pausado);
  b.lastElementChild.textContent = pausado ? `Seguir en directo${sinVer ? ` (+${sinVer})` : ""}` : "Pausar";
}
function pausa() { pausado = !pausado; if (!pausado) { sinVer = 0; pintar(); } botonPausa(); }
$("pausar").onclick = pausa;
$("limpiar").onclick = () => { todas.length = 0; abiertas.clear(); pintar(); aviso("Vista limpia (el servidor guarda lo suyo)"); };

function exportar() {
  const lineas = todas.filter(pasa).map((e) => JSON.stringify(e)).join("\n");
  const a = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(new Blob([lineas + "\n"], { type: "application/x-ndjson" })),
    download: `vision-network-logs-${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "")}.jsonl`,
  });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  aviso(`${todas.filter(pasa).length} entradas exportadas`);
}
$("exportar").onclick = exportar;

// Borrar los datos de la demo: dos pulsaciones, para no hacerlo sin querer.
let seguro = 0;
$("borrar-demo").onclick = async (ev) => {
  const b = ev.currentTarget;
  if (Date.now() - seguro > 4000) { seguro = Date.now(); b.textContent = "¿Seguro? Pulsa otra vez"; b.classList.add("rojo"); setTimeout(() => { b.textContent = "Borrar datos de la demo"; b.classList.remove("rojo"); }, 4000); return; }
  seguro = 0;
  await fetch("/api/demo/borrar", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ que: ["presentaciones", "valoraciones"] }) });
  b.textContent = "Borrar datos de la demo"; b.classList.remove("rojo");
  aviso("Presentaciones y valoraciones borradas");
};

addEventListener("keydown", (ev) => {
  if (ev.target.closest("input, textarea")) return;
  if (ev.key === "/") { ev.preventDefault(); $("buscar").focus(); }
  else if (ev.key === " ") { ev.preventDefault(); pausa(); }
  else if (ev.key === "e" || ev.key === "E") exportar();
});

// Estado del servidor
function estado(s) {
  $("e-hora").textContent = s.hora;
  $("e-fuente").textContent = s.fuente === "camara" ? "noche · cámara" : `noche · ${s.pausa ? "en pausa" : "simulador"}${s.preparada ? "" : " · preparando saltos"}`;
  $("e-prog").style.width = s.progreso[1] ? `${(s.progreso[0] / s.progreso[1]) * 100}%` : "0";
  $("e-vel").textContent = s.fuente === "camara" ? "directo" : `×${Math.round(s.vel)}`;
  $("e-fps").textContent = s.fps || "–";
  $("e-fps").classList.toggle("rojo", s.fps > 0 && s.fps < 9);
  $("e-lento").textContent = s.vuelta_max_ms;
  $("e-lento").classList.toggle("rojo", s.vuelta_max_ms > 60);
  $("e-pistas").textContent = `${s.pistas} · ${s.corrillos}`;
  $("e-avisos").textContent = s.avisos;
  $("e-avisos").classList.toggle("rojo", s.avisos > 0);
  $("e-clientes").textContent = `${s.clientes.sala} · ${s.clientes.logs}`;
  $("e-activo").textContent = duracion(s.activo_s);
  $("e-entradas").textContent = `activo · ${s.entradas.toLocaleString("es-ES")} entradas · ${s.hilos.length} hilos`;
}

// Actividad del último minuto: una barra por segundo, apilada por nivel.
const lienzo = $("grafica"), ctx = lienzo.getContext("2d");
function grafica() {
  const dpr = devicePixelRatio || 1, w = lienzo.clientWidth, h = lienzo.clientHeight;
  if (lienzo.width !== w * dpr) { lienzo.width = w * dpr; lienzo.height = h * dpr; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
  const ahora = Date.now() / 1000, cubos = Array.from({ length: 60 }, () => ({ debug: 0, info: 0, aviso: 0, error: 0 }));
  for (let i = todas.length - 1; i >= 0; i--) {
    const s = Math.floor(ahora - todas[i].t); if (s >= 60) break;
    if (s >= 0) cubos[59 - s][todas[i].nivel]++;
  }
  const max = Math.max(5, ...cubos.map((c) => c.debug + c.info + c.aviso + c.error));
  const css = getComputedStyle(document.documentElement);
  const color = { debug: css.getPropertyValue("--linea"), info: css.getPropertyValue("--texto"), aviso: css.getPropertyValue("--rojo"), error: css.getPropertyValue("--rojo") };
  const bw = w / 60;
  cubos.forEach((c, i) => {
    let y = h;
    for (const k of NIVELES) {
      const alto = (c[k] / max) * (h - 2);
      if (!alto) continue;
      ctx.fillStyle = color[k].trim(); ctx.globalAlpha = k === "aviso" ? 0.6 : 1;
      ctx.fillRect(i * bw + 1, y - alto, Math.max(1, bw - 2), alto); y -= alto;
    }
  });
  ctx.globalAlpha = 1;
  const ultimos5 = cubos.slice(-5).reduce((s, c) => s + c.debug + c.info + c.aviso + c.error, 0);
  $("ritmo").textContent = `${(ultimos5 / 5).toFixed(1).replace(".", ",")} / s`;
}
setInterval(grafica, 1000);

// Conexión
function conectar() {
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/logs`);
  ws.onopen = () => { vivo.className = "vivo"; vivo.textContent = "En directo"; };
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.tipo === "historial") { todas.length = 0; entrar(m.entradas, true); grafica(); }
    else if (m.tipo === "nuevas") entrar(m.entradas, false);
    else if (m.tipo === "estado") estado(m);
  };
  ws.onclose = () => { vivo.className = "vivo quieto"; vivo.textContent = "Sin conexión"; setTimeout(conectar, 1500); };
}
conectar();
