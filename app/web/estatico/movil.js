const q = new URLSearchParams(location.search);
const pid = q.get("p") || "R066";
if (q.get("marco")) { document.body.classList.add("marco"); navegacion("2"); }
const hoja = document.getElementById("hoja");
const quitados = new Set(JSON.parse(localStorage.getItem("quitados-" + pid) || "[]"));

const num = (v) => (Array.isArray(v) ? v.length : v ?? "–");
const minutos = (m) => (m < 1 ? "<1 min" : `${Math.round(m)} min`);

fetch("/api/persona/" + encodeURIComponent(pid))
  .then((r) => (r.ok ? r.json() : Promise.reject()))
  .then(({ resumen: r, recomendaciones: recs }) => {
    const nombre = r.nombre || pid;
    document.title = `Vision Network · ${nombre}`;
    const lado = document.getElementById("lado-1");
    if (lado) lado.textContent = `Al salir, ${nombre.split(" ")[0]} abre su resumen en el móvil.`;
    const nuevos = (r.coincidiste || []).filter((c) => !c.ya_os_conociais).length;
    const conocidos = (r.coincidiste || []).length - nuevos;
    hoja.innerHTML = `
      <div class="arriba"><span class="marca">corrillo<i>.</i></span><span class="etiqueta">Tu noche</span></div>
      <section id="ahora"></section>
      <div class="hola">
        <div class="etiqueta">Hola, ${esc(nombre.split(" ")[0])}</div>
        <h1>Esto es lo que vio la sala.</h1>
        ${r.frase ? `<p class="frase">${esc(r.frase)}</p>` : ""}
        <div class="cuenta">
          <div><b>${conocidos}</b>ya conocías</div>
          <div><b>${nuevos}</b>nuevas</div>
          <div><b>${recs.length}</b>te faltaron</div>
        </div>
      </div>

      <h2 class="etiqueta">Te faltó conocer</h2>
      <p>Estaban en la sala y no coincidisteis.</p>
      <ol class="faltan">${recs.map((x, i) => `
        <li>
          <div class="cab"><span class="n">${String(i + 1).padStart(2, "0")}</span><h3>${esc(x.nombre)}</h3><div class="rol">${esc(x.rol)}</div></div>
          <dl>
            ${x.tiene_lo_que_buscas ? `<dt>Tiene lo que buscas</dt><dd>${esc(x.tiene_lo_que_buscas)}</dd>` : ""}
            ${x.le_aportas ? `<dt>Tú le aportas</dt><dd>${esc(x.le_aportas)}</dd>` : ""}
            ${x.te_contestaria ? `<dt>¿Te contestaría?</dt><dd>${esc(x.te_contestaria)}</dd>` : ""}
            ${x.en_comun_nombres?.length ? `<dt>Conocéis los dos a</dt><dd class="comun">${x.en_comun_nombres.map((n) => `<span>${esc(n)}</span>`).join("")}</dd>` : ""}
          </dl>
          ${x.como_empezar ? `<div class="empezar"><span>Cómo empezar</span>${esc(x.como_empezar)}</div>` : ""}
        </li>`).join("") || `<li>Esta vez no hay nadie claro. Has coincidido con mucha gente.</li>`}
      </ol>

      <section id="nova"></section>

      <h2 class="etiqueta">Coincidiste con</h2>
      <p>En el mismo corrillo un minuto o más. Si no es así, quítalo.</p>
      <ul class="visto">${(r.coincidiste || []).map((c) => `
        <li data-p="${esc(c.persona)}" class="${quitados.has(c.persona) ? "quitado" : ""}">
          <span>${esc(c.nombre)}${c.ya_os_conociais ? ` <span class="ya">· ya os conocíais</span>` : ""}</span>
          <span class="min">${minutos(c.minutos)}</span>
          <span class="rol">${esc(c.rol)}</span><span></span>
          <button type="button">${quitados.has(c.persona) ? "Deshacer" : "No coincidimos"}</button>
        </li>`).join("")}
      </ul>

      <p class="pie">Vision Network solo sabe dónde estaba cada uno, no lo que se dijo. Nada de vídeo ni de fotos: la cámara da puntos y tu nombre aparece porque enseñaste tu tarjeta. Nadie recibe un mensaje tuyo si no lo envías tú.</p>`;
    pintarNova();
    pintarAhora();
    hoja.querySelectorAll("ul.visto button").forEach((b) => b.addEventListener("click", () => {
      const li = b.closest("li"), p = li.dataset.p;
      quitados.has(p) ? quitados.delete(p) : quitados.add(p);
      li.classList.toggle("quitado", quitados.has(p));
      b.textContent = quitados.has(p) ? "Deshacer" : "No coincidimos";
      localStorage.setItem("quitados-" + pid, JSON.stringify([...quitados]));
    }));
  })
  .catch(() => { hoja.innerHTML = `<p class="error">No hay resumen para ${esc(pid)}.</p>`; });

// Lo que no estaba en la sala, en Nova Recruiter (lo busca Claude con el MCP de Nova).
function pintarNova() {
  const caja = document.getElementById("nova");
  fetch("/api/nova/" + encodeURIComponent(pid) + (q.get("nova") === "nueva" ? "?nueva=1" : ""))
    .then((r) => (r.ok ? r.json() : Promise.reject()))
    .then((n) => {
      if (!n.perfiles?.length) return;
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
        <p class="nova-pie">${Number(n.total).toLocaleString("es-ES")}${n.total >= 500 ? "+" : ""} perfiles así en Nova Recruiter. Los elige Claude entre los que encontró Nova.</p>`;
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
          <div class="pie-ahora">Lo decide Claude con lo que ve la sala. No se le ha dicho nada a ${esc(a.nombre.split(" ")[0])}: decides tú.</div>
        </div>`;
    })
    .catch(() => {})
    .finally(() => setTimeout(pintarAhora, 3000));
}
