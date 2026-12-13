const q = new URLSearchParams(location.search);
const pid = q.get("p") || "R066";
if (q.get("marco")) { document.body.classList.add("marco"); navegacion("2"); }
atajos([]);
const hoja = document.getElementById("hoja");
const quitados = new Set(guardado.leer("quitados-" + pid, []));
const pedidas = new Set(guardado.leer("pedidas-" + pid, []));

const minutos = (m) => (m < 1 ? "<1 min" : `${Math.round(m)} min`);

fetch("/api/persona/" + encodeURIComponent(pid))
  .then((r) => (r.ok ? r.json() : Promise.reject()))
  .then(({ resumen: r, recomendaciones: recs }) => {
    const nombre = r.nombre || pid, pila = nombre.split(" ")[0];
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
      </nav>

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

      <p class="pie">Vision Network solo sabe dónde estaba cada uno, no lo que se dijo. Nada de vídeo ni de fotos: la cámara da puntos y tu nombre aparece porque enseñaste tu tarjeta. Nadie recibe nada tuyo si no lo pides tú, y una presentación solo llega si las dos personas aceptan.</p>`;

    pintarNova();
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
    hoja.querySelectorAll("[data-pedir]").forEach((b) => b.addEventListener("click", () => {
      const p = b.dataset.pedir, li = b.closest("li");
      pedidas.has(p) ? pedidas.delete(p) : pedidas.add(p);
      guardado.poner("pedidas-" + pid, [...pedidas]);
      pintarPedida(li, b, pedidas.has(p));
      if (pedidas.has(p)) aviso(`Pedida. Si ${b.dataset.nombre} acepta, os presentamos`);
    }));
    hoja.querySelectorAll("[data-pedir]").forEach((b) => pintarPedida(b.closest("li"), b, pedidas.has(b.dataset.pedir)));
    vigilarIndice();
  })
  .catch(() => { hoja.innerHTML = `<p class="error">No hay resumen para ${esc(pid)}.</p>`; });

function tarjeta(x, i) {
  const clave = x.persona || x.nombre;
  const senales = [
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
        <button class="btn chico" type="button" data-pedir="${esc(clave)}" data-nombre="${esc(x.nombre.split(" ")[0])}">Pedir presentación</button>
        ${x.como_empezar ? `<button class="btn linea chico" type="button" data-copiar>Copiar</button>` : ""}
      </div>
      <p class="pedida-nota" hidden></p>
    </li>`;
}

function pintarPedida(li, b, si) {
  b.classList.toggle("pedida", si);
  b.textContent = si ? "Pedida · deshacer" : "Pedir presentación";
  const nota = li.querySelector(".pedida-nota");
  nota.hidden = !si;
  nota.textContent = `Solo le llega si ${b.dataset.nombre} también pide conocerte. Si no, no sabrá nada.`;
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
        <p class="nova-falto">${esc(n.falto)} En Nova sí hay.</p>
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
