const q = new URLSearchParams(location.search);
const pid = q.get("p") || "R066";
if (q.get("marco")) { document.body.classList.add("marco"); navegacion("2"); }
atajos([]);
const hoja = document.getElementById("hoja");
const quitados = new Set(guardado.leer("quitados-" + pid, []));
let pres = { enviadas: [], recibidas: [] };     // presentaciones, del servidor
const mias = new Map();     // persona -> mi recomendación sobre ella (de /api/persona/pid)
const suyas = new Map();    // persona -> su recomendación sobre mí, solo tras el doble sí (null si no la hay)
let yo = { nombre: pid, rol: null };
const api = (ruta, cuerpo) => fetch(ruta, cuerpo ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(cuerpo) } : undefined)
  .then((r) => (r.ok ? r.json() : Promise.reject(r)));

const minutos = (m) => (m < 1 ? "<1 min" : `${Math.round(m)} min`);

// Las de «te faltó conocer» que ya estaban en la lista de antes del evento (/api/lazo): van primero y
// marcadas; dentro de cada grupo, el puesto de siempre. Si /api/lazo falla, la lista queda como estaba.
let antes = new Map();      // persona -> true si le valía la pena a quien lee, false si solo a la otra
const lazo = fetch("/api/lazo?p=" + encodeURIComponent(pid))
  .then((r) => (r.ok ? r.json() : {}))
  .then((l) => new Map((l.persona?.marcadas || []).map((m) => [m.persona, m.suya])))
  .catch(() => new Map());

Promise.all([fetch("/api/persona/" + encodeURIComponent(pid)).then((r) => (r.ok ? r.json() : Promise.reject())), lazo])
  .then(([{ resumen: r, recomendaciones: todas }, marcadas]) => {
    antes = marcadas;
    const recs = [...todas].sort((a, b) => (antes.has(b.persona) - antes.has(a.persona)) || a.puesto - b.puesto);
    const nombre = r.nombre || pid, pila = nombre.split(" ")[0];
    yo.nombre = nombre;
    todas.forEach((x) => mias.set(x.persona, x));
    document.title = `Vision Network · ${nombre}`;
    const lado = document.getElementById("lado-1");
    if (lado) lado.textContent = `Al salir, ${pila} abre su resumen en el móvil.`;
    const vistos = r.coincidiste || [];
    const nuevos = vistos.filter((c) => !c.ya_os_conociais).length;
    const conocidos = vistos.length - nuevos;
    const totalMin = vistos.reduce((s, c) => s + (c.minutos || 0), 0);
    const maxMin = Math.max(1, ...vistos.map((c) => c.minutos || 0));

    hoja.innerHTML = `
      <div class="arriba"><img class="logo chico" src="/estatico/logo/logo-blanco.svg" alt="Vision Network"><span class="etiqueta">Tu noche en Nova House</span></div>
      <section id="ahora"></section>
      <div class="portada">
        <div class="etiqueta">Hola, ${esc(pila)}</div>
        <h1>Esto es lo que vio la sala.</h1>
        ${r.frase ? `<p class="frase">${esc(r.frase)}</p>` : ""}
        <div class="kpis">
          <div><b>${conocidos}</b><span>ya conocías</span></div>
          <div><b>${nuevos}</b><span>nuevas</span></div>
          <div><b class="rojo">${recs.length}</b><span>te faltaron</span></div>
        </div>
      </div>

      <nav class="indice" aria-label="Secciones">
        <a href="#faltan">Te faltó conocer · ${recs.length}</a>
        <a href="#nova" id="ir-nova" hidden>Fuera de la sala</a>
        <a href="#visto">Coincidiste · ${vistos.length}</a>
        <a href="#valorar">Valorar</a>
      </nav>

      <section class="bloque" id="recibidas" hidden></section>

      <section class="bloque" id="faltan">
        <h2 class="etiqueta">Te faltó conocer</h2>
        <p>Estaban en la sala y no coincidisteis.</p>
        <ol class="faltan">${recs.map((x, i) => tarjeta(x, i)).join("") ||
          `<li class="panel">Esta vez no hay nadie claro. Has coincidido con mucha gente.</li>`}
        </ol>
      </section>

      <section class="bloque" id="nova"></section>

      <section class="bloque" id="visto">
        <h2 class="etiqueta">Coincidiste con</h2>
        <p>En el mismo corrillo un minuto o más. Si no fue así, quítalo.</p>
        <div class="total-min"><b class="vn-cifra">${Math.round(totalMin)}</b><span>minutos en corrillo esta noche</span></div>
        <ul class="visto">${vistos.map((c) => `
          <li data-p="${esc(c.persona)}" class="${quitados.has(c.persona) ? "quitado" : ""}">
            <span>${esc(c.nombre)}${c.ya_os_conociais ? ` <span class="ya">· ya os conocíais</span>` : ""}</span>
            <span class="min">${minutos(c.minutos)}</span>
            <span class="rol">${esc(c.rol)}</span><span></span>
            <span class="barrita"><i style="width:${((c.minutos || 0) / maxMin) * 100}%"></i></span>
            <button type="button">${quitados.has(c.persona) ? "Deshacer" : "No coincidimos"}</button>
          </li>`).join("")}
        </ul>
      </section>

      <section class="bloque" id="valorar">
        <h2 class="etiqueta">¿Qué tal la noche?</h2>
        <p>Una nota del 1 al 5. La organización solo ve la media cuando hay 5 o más, nunca la tuya.</p>
        <div class="notas" role="radiogroup" aria-label="Nota de la noche">${[1, 2, 3, 4, 5].map((n) => `<button type="button" role="radio" aria-checked="false" data-nota="${n}">${n}</button>`).join("")}</div>
        <div class="notas-pie"><span>Floja</span><span>Muy buena</span></div>
        <textarea id="comentario" maxlength="400" placeholder="Si quieres, cuéntanos qué cambiarías (opcional)" aria-label="Comentario"></textarea>
        <button class="btn" id="enviar-nota" type="button" disabled>Enviar</button>
        <p class="nota-guardada" id="nota-guardada" hidden></p>
      </section>

      <p class="pie">Vision Network solo sabe dónde estaba cada uno, no lo que se dijo. Nada de vídeo ni de fotos: la cámara da puntos y tu nombre aparece porque enseñaste tu tarjeta. Nadie recibe nada tuyo si no lo pides tú, y una presentación solo se hace si las dos personas dicen que sí.</p>`;

    pintarNova();
    pintarAhora();
    hoja.querySelectorAll("ul.visto button").forEach((b) => b.addEventListener("click", () => {
      const li = b.closest("li"), p = li.dataset.p;
      quitados.has(p) ? quitados.delete(p) : quitados.add(p);
      li.classList.toggle("quitado", quitados.has(p));
      b.textContent = quitados.has(p) ? "Deshacer" : "No coincidimos";
      guardado.poner("quitados-" + pid, [...quitados]);
    }));
    hoja.querySelectorAll("[data-copiar]").forEach((b) => b.addEventListener("click", async () => {
      const texto = b.closest("li").querySelector(".empezar").dataset.texto;
      try { await navigator.clipboard.writeText(texto); aviso("Copiado"); } catch { aviso("No se pudo copiar"); }
    }));
    hoja.addEventListener("click", async (ev) => {      // el mensaje de la presentación (se repinta cada 4 s)
      const b = ev.target.closest("[data-copiar-mensaje]"); if (!b) return;
      const texto = b.closest(".presentada").querySelector(".mensaje p").textContent;
      try { await navigator.clipboard.writeText(texto); aviso("Mensaje copiado"); } catch { aviso("No se pudo copiar"); }
    });
    hoja.querySelectorAll("[data-pedir]").forEach((b) => b.addEventListener("click", async () => {
      const para = b.dataset.pedir, ya = pres.enviadas.find((x) => x.para === para);
      if (hechas().has(para)) return;
      b.disabled = true;
      try {
        pres = await api("/api/presentacion", { de: pid, para, accion: ya ? "anular" : "pedir" });
        const ahora = pres.enviadas.find((x) => x.para === para);
        if (hechas().has(para)) presentadas?.add(para);     // el aviso ya lo da este botón
        aviso(hechas().has(para) ? `¡${b.dataset.nombre} también quería conocerte!` : !ahora ? "Petición retirada" : `Pedida. Si ${b.dataset.nombre} acepta, os presentamos`);
      } catch { aviso("No se pudo enviar. Prueba otra vez"); }
      b.disabled = false;
      pintarPresentaciones();
    }));
    hoja.querySelector("#recibidas").addEventListener("click", async (ev) => {
      const b = ev.target.closest("[data-responder]"); if (!b) return;
      b.disabled = true;
      try {
        pres = await api("/api/presentacion", { de: pid, para: b.dataset.de, accion: b.dataset.responder });
        presentadas?.add(b.dataset.de);
        aviso(b.dataset.responder === "aceptar" ? "Hecho: os presentamos" : "Vale. No le llegará ningún «no»");
      } catch { aviso("No se pudo enviar. Prueba otra vez"); }
      pintarPresentaciones();
    });
    valoracion();
    actualizarPresentaciones();
    setInterval(actualizarPresentaciones, 4000);     // por si la otra persona responde mientras lo miras
    vigilarIndice();
  })
  .catch(() => { hoja.innerHTML = `<p class="error">No hay resumen para ${esc(pid)}.</p>`; });

function tarjeta(x, i) {
  const senales = [
    antes.has(x.persona) && `<span class="chip" style="border-color: currentColor">${antes.get(x.persona) ? "En tu lista de antes del evento" : "Estabas en su lista de antes"}</span>`,
    x.tiene_lo_que_buscas && `<span class="chip">Tiene lo que buscas</span>`,
    x.le_aportas && `<span class="chip">Le aportas algo</span>`,
    x.en_comun_nombres?.length && `<span class="chip">${x.en_comun_nombres.length} en común</span>`,
  ].filter(Boolean).join("");
  return `
    <li class="panel marcas">
      <div class="cabeza"><span class="n">${String(i + 1).padStart(2, "0")}</span><h3>${esc(x.nombre)}</h3><div class="rol">${esc(x.rol)}</div></div>
      ${senales ? `<div class="senales">${senales}</div>` : ""}
      <details${i === 0 ? " open" : ""}>
        <summary>Por qué</summary>
        <dl>
          ${x.tiene_lo_que_buscas ? `<dt>Tiene lo que buscas</dt><dd>${esc(x.tiene_lo_que_buscas)}</dd>` : ""}
          ${x.le_aportas ? `<dt>Tú le aportas</dt><dd>${esc(x.le_aportas)}</dd>` : ""}
          ${x.te_contestaria ? `<dt>¿Te contestaría?</dt><dd>${esc(x.te_contestaria)}</dd>` : ""}
          ${x.en_comun_nombres?.length ? `<dt>Conocéis los dos a</dt><dd class="comun">${x.en_comun_nombres.map((n) => `<span class="chip">${esc(n)}</span>`).join("")}</dd>` : ""}
        </dl>
      </details>
      ${x.como_empezar ? `<div class="empezar" data-texto="${esc(x.como_empezar)}"><span>Cómo empezar</span>${esc(x.como_empezar)}</div>` : ""}
      <div class="botones">
        <button class="btn chico" type="button" data-pedir="${esc(x.persona)}" data-nombre="${esc(x.nombre.split(" ")[0])}">Pedir presentación</button>
        ${x.como_empezar ? `<button class="btn linea chico" type="button" data-copiar>Copiar</button>` : ""}
      </div>
      <p class="pedida-nota" hidden></p>
      <div class="presentada" hidden></div>
    </li>`;
}

// Presentaciones con doble sí. Pedida: le llega a la otra persona; si acepta, os presentamos.
// Si dice que no, aquí sigue saliendo como pendiente: nadie se entera de un no.
let presentadas = null;     // con quién había ya doble sí, para avisar solo de los nuevos
async function actualizarPresentaciones() {
  try {
    pres = await api("/api/presentaciones/" + encodeURIComponent(pid));
    const ahora = hechas(), nuevas = presentadas ? [...ahora.keys()].filter((p) => !presentadas.has(p)) : [];
    presentadas = new Set([...(presentadas || []), ...ahora.keys()]);
    if (nuevas.length) aviso(`${ahora.get(nuevas[0]).nombre.split(" ")[0]} ha dicho que sí: os presentamos`);
    pintarPresentaciones();
  } catch {}
}
// Con quién hay doble sí: la pedí yo y aceptó, o la pidió la otra persona y acepté (o la pedimos los dos).
function hechas() {
  const h = new Map();
  pres.enviadas.forEach((x) => x.estado === "aceptada" && h.set(x.para, x));
  pres.recibidas.forEach((x) => x.estado === "aceptada" && h.set(x.de, x));
  return h;
}
const pintado = new WeakMap();      // se repinta cada 4 s: solo si cambia, para no perder la selección ni el foco
const pintar = (el, html) => { if (pintado.get(el) !== html) { pintado.set(el, html); el.innerHTML = html; } };
function pintarPresentaciones() {
  const h = hechas();
  completar([...h.keys()]);
  hoja.querySelectorAll("[data-pedir]").forEach((b) => {
    const para = b.dataset.pedir, e = h.has(para) ? "aceptada" : pres.enviadas.find((x) => x.para === para)?.estado;
    const li = b.closest("li"), nota = li.querySelector(".pedida-nota"), caja = li.querySelector(".presentada");
    b.classList.toggle("pedida", e === "pendiente");
    b.classList.toggle("hecha", e === "aceptada");
    b.textContent = e === "aceptada" ? "Os presentamos ✓" : e === "pendiente" ? "Pedida · retirar" : "Pedir presentación";
    nota.hidden = e !== "pendiente";
    nota.textContent = `Le ha llegado a ${b.dataset.nombre}. Si acepta, os presentamos; si no, no te llegará ningún «no».`;
    if (e === "aceptada" && caja.hidden) li.querySelector("details").open = true;     // el porqué, a la vista
    caja.hidden = e !== "aceptada";
    pintar(caja, e === "aceptada" ? presentacion(para, h.get(para), true) : "");
  });
  const caja = hoja.querySelector("#recibidas"), rec = pres.recibidas;
  caja.hidden = !rec.length;
  if (!rec.length) return;
  const pendientes = rec.filter((r) => r.estado === "pedida").length;
  pintar(caja, `
    <h2 class="etiqueta">Quieren conocerte${pendientes ? ` · ${pendientes}` : ""}</h2>
    <p>Han pedido que os presenten. Si dices que no, no se lo decimos.</p>
    <ol class="recibidas">${rec.map((r) => `
      <li class="panel ${r.estado === "aceptada" ? "" : "marcas"}">
        <h3>${esc(r.nombre)}</h3><div class="rol">${esc(r.rol)}</div>
        ${r.estado === "aceptada" ? `<div class="presentada">${presentacion(r.de, r, false)}</div>`
          : `<div class="botones"><button class="btn chico" type="button" data-responder="aceptar" data-de="${esc(r.de)}">Aceptar</button>
             <button class="btn linea chico" type="button" data-responder="rechazar" data-de="${esc(r.de)}">Ahora no</button></div>`}
      </li>`).join("")}
    </ol>`);
}

// La presentación, tras el doble sí: lo que ya estaba calculado para la pareja y un primer mensaje
// para copiar. Si no tengo recomendación sobre la otra persona (me pidió ella), uso la suya sobre mí,
// entre comillas porque está escrita para ella. Sin llamadas a Claude: todo sale de lo guardado.
function completar(ids) {
  if (!ids.length) return;
  if (yo.rol === null) {
    yo.rol = "";
    fetch("/api/figuras").then((r) => (r.ok ? r.json() : {}))
      .then((f) => { yo.rol = f[pid]?.rol || ""; pintarPresentaciones(); }).catch(() => {});
  }
  ids.filter((p) => !mias.has(p) && !suyas.has(p)).forEach((p) => {
    suyas.set(p, null);
    fetch("/api/persona/" + encodeURIComponent(p)).then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => { suyas.set(p, (d.recomendaciones || []).find((x) => x.persona === pid) || null); pintarPresentaciones(); })
      .catch(() => {});
  });
}
const enLista = (xs) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} y ${xs.at(-1)}`);
const enMinuscula = (s) => (/^\p{Lu}\p{Ll}/u.test(s) ? s[0].toLowerCase() + s.slice(1) : s);
function presentacion(otro, { nombre, rol }, enTarjeta) {
  const pila = (nombre || otro).split(" ")[0], mia = mias.get(otro), suya = suyas.get(otro);
  const comun = (mia || suya)?.en_comun_nombres || [];
  const fila = (dt, dd, cita) => (dd ? `<dt>${dt}</dt><dd${cita ? ` class="cita"` : ""}>${cita ? `«${esc(dd)}»` : esc(dd)}</dd>` : "");
  const filas = enTarjeta ? "" : mia
    ? fila("Tiene lo que buscas", mia.tiene_lo_que_buscas) + fila("Tú le aportas", mia.le_aportas)
    : suya ? fila(`Lo que le contamos a ${esc(pila)} de ti`, suya.tiene_lo_que_buscas, true) + fila(`Lo que le dijimos que te aporta`, suya.le_aportas, true) : "";
  const comunes = !enTarjeta && comun.length ? `<dt>Conocéis los dos a</dt><dd class="comun">${comun.map((n) => `<span class="chip">${esc(n)}</span>`).join("")}</dd>` : "";
  const mensaje = `Hola ${pila}, soy ${yo.nombre.split(" ")[0]}${yo.rol ? `, ${enMinuscula(yo.rol)}` : ""}. `
    + `Estuvimos en Nova House sin llegar a hablar, y los dos hemos dicho que sí a conocernos.`
    + (comun.length ? ` Conocemos los dos a ${enLista(comun).replace(/\.?$/, ".")}` : "") + ` ¿Te viene bien que hablemos esta semana?`;
  return `
    <div class="etiqueta">Os presentamos</div>
    <p class="lead">${enTarjeta ? `${esc(pila)} también ha dicho que sí.` : `Los dos habéis dicho que sí.`} Ya podéis hablar.</p>
    ${filas || comunes ? `<dl>${filas}${comunes}</dl>` : ""}
    <div class="mensaje"><span>Tu primer mensaje a ${esc(pila)}</span><p>${esc(mensaje)}</p></div>
    <button class="btn chico" type="button" data-copiar-mensaje>Copiar mensaje</button>`;
}

// Valorar la noche: una nota del 1 al 5, que se puede cambiar.
async function valoracion() {
  let nota = 0;
  const botones = [...hoja.querySelectorAll("[data-nota]")], enviar = hoja.querySelector("#enviar-nota"), guardada = hoja.querySelector("#nota-guardada");
  const marcar = (n) => { nota = n; botones.forEach((b) => b.setAttribute("aria-checked", String(+b.dataset.nota === n))); enviar.disabled = !n; };
  botones.forEach((b) => b.addEventListener("click", () => marcar(+b.dataset.nota)));
  try {
    const v = await api("/api/valoracion/" + encodeURIComponent(pid));
    if (v.nota) { marcar(v.nota); hoja.querySelector("#comentario").value = v.comentario || ""; guardada.hidden = false; guardada.textContent = `Tu nota: ${v.nota}/5. Puedes cambiarla.`; }
  } catch {}
  enviar.addEventListener("click", async () => {
    enviar.disabled = true;
    try {
      await api("/api/valoracion", { persona: pid, nota, comentario: hoja.querySelector("#comentario").value });
      guardada.hidden = false; guardada.textContent = `Gracias. Tu nota: ${nota}/5.`; aviso("Gracias por valorar la noche");
    } catch { aviso("No se pudo enviar. Prueba otra vez"); }
    enviar.disabled = false;
  });
}

// El índice de arriba marca la sección que se está leyendo.
function vigilarIndice() {
  const enlaces = [...hoja.querySelectorAll(".indice a")];
  const raiz = document.body.classList.contains("marco") ? hoja : null;
  const obs = new IntersectionObserver((ents) => ents.forEach((e) => {
    if (!e.isIntersecting) return;
    enlaces.forEach((a) => a.classList.toggle("activo", a.getAttribute("href") === "#" + e.target.id));
  }), { root: raiz, rootMargin: "-30% 0px -60% 0px" });
  hoja.querySelectorAll("section.bloque").forEach((s) => obs.observe(s));
}

// Lo que no estaba en la sala, buscado en Nova Recruiter.
function pintarNova() {
  const caja = document.getElementById("nova");
  fetch("/api/nova/" + encodeURIComponent(pid) + (q.get("nova") === "nueva" ? "?nueva=1" : ""))
    .then((r) => (r.ok ? r.json() : Promise.reject()))
    .then((n) => {
      if (!n.perfiles?.length) return;
      document.getElementById("ir-nova").hidden = false;
      caja.innerHTML = `
        <h2 class="etiqueta">Lo que no estaba en la sala</h2>
        <p class="nova-falto">${esc(n.falto)} Fuera de la sala, en Nova:</p>
        <ol class="nova">${n.perfiles.map((x) => `
          <li>
            <h3>${esc(x.nombre)}</h3>
            <div class="rol">${esc(x.puesto)}${x.empresa ? ` · ${esc(x.empresa)}` : ""}${x.ciudad ? ` · ${esc(x.ciudad)}` : ""}</div>
            <p>${esc(x.por_que)}</p>
          </li>`).join("")}
        </ol>
        <p class="nova-pie">${Number(n.total).toLocaleString("es-ES")}${n.total >= 500 ? "+" : ""} perfiles así en Nova Recruiter. Estos son los que mejor encajan con lo que buscabas.</p>`;
    })
    .catch(() => {});
}

// El aviso en directo: si alguien le dijo durante la noche a quién acercarse, sale arriba. Con el aviso
// apagado en el servidor, /api/avisos devuelve una lista vacía y aquí no aparece nada.
function pintarAhora() {
  const caja = document.getElementById("ahora");
  if (!caja) return;
  fetch("/api/avisos/" + encodeURIComponent(pid))
    .then((r) => (r.ok ? r.json() : []))
    .then((avisos) => {
      const a = avisos[0];
      caja.innerHTML = !a ? "" : `
        <div class="ahora">
          <div class="etiqueta">Ahora en la sala · ${hora(a.t)}</div>
          <div class="quien"><span class="cara">${esc(a.iniciales)}</span>
            <div><h3>${esc(a.nombre)}</h3><div class="rol">${esc(a.rol)}${a.empresa ? " · " + esc(a.empresa) : ""}</div></div></div>
          <p>${esc(a.frase)}</p>
          <div class="pie-ahora">Sale de lo que ve la sala. No se le ha dicho nada a ${esc(a.nombre.split(" ")[0])}: decides tú.</div>
        </div>`;
    })
    .catch(() => {})
    .finally(() => setTimeout(pintarAhora, 3000));
}
