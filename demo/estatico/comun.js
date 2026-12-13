// Lo común de las pantallas: teclas 1, 2, 3 y 4 para pasar de una a otra en el proyector,
// la navegación, los avisos y la chuleta de atajos (tecla ?).
const PANTALLAS = { "1": "/vision-network/demo/", "2": "/vision-network/demo/movil.html?p=R066&marco=1", "3": "/vision-network/demo/organizador.html" };
addEventListener("keydown", (e) => {
  if (e.target.closest("input, textarea") || e.metaKey || e.ctrlKey || e.altKey) return;
  if (PANTALLAS[e.key]) location.href = PANTALLAS[e.key];
});
function navegacion(actual) {
  const n = document.querySelector("nav.pantallas");
  if (!n) return;
  n.setAttribute("aria-label", "Pantallas de la demo");
  n.innerHTML = [["1", "Inicio"], ["2", "Al salir"], ["3", "Organizador"]]
    .map(([k, t]) => `<a href="${PANTALLAS[k]}"${k === actual ? ' aria-current="page"' : ""}><kbd>${k}</kbd>${t}</a>`)
    .join("");
}
const hora = (t) => new Date(t * 1000).toLocaleTimeString("es-ES", { timeZone: "Europe/Madrid", hour: "2-digit", minute: "2-digit" });
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const guardado = {
  leer(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  poner(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
};

// Un aviso breve abajo, en el centro.
function aviso(texto) {
  let caja = document.getElementById("avisos");
  if (!caja) { caja = Object.assign(document.createElement("div"), { id: "avisos" }); caja.setAttribute("role", "status"); document.body.append(caja); }
  const d = document.createElement("div");
  d.textContent = texto; caja.append(d);
  setTimeout(() => d.remove(), 3300);
}

// La chuleta: cada pantalla pasa sus atajos como [[tecla, qué hace], ...].
function atajos(lista) {
  const todas = [...lista, ["1 2 3", "Inicio de la demo, Al salir y Organizador"], ["?", "Esta chuleta"], ["Esc", "Cerrar"]];
  let capa = null;
  const cerrar = () => { capa?.remove(); capa = null; };
  const abrir = () => {
    capa = document.createElement("div");
    capa.id = "chuleta";
    capa.innerHTML = `<div role="dialog" aria-modal="true" aria-label="Atajos de teclado"><h2>Atajos</h2><dl>${todas
      .map(([k, t]) => `<dt>${k.split(" ").map((x) => `<kbd>${esc(x)}</kbd>`).join(" ")}</dt><dd>${esc(t)}</dd>`).join("")}</dl>
      <p>Pensados para el proyector: se maneja todo sin ratón.</p></div>`;
    capa.addEventListener("click", (e) => { if (e.target === capa) cerrar(); });
    document.body.append(capa);
  };
  addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea")) return;
    if (e.key === "?") { e.preventDefault(); capa ? cerrar() : abrir(); }
    else if (e.key === "Escape" && capa) cerrar();
  });
  document.querySelectorAll("[data-chuleta]").forEach((b) => b.addEventListener("click", () => (capa ? cerrar() : abrir())));
}
