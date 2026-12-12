// Teclas 1, 2 y 3 para pasar de una pantalla a otra en el proyector.
const PANTALLAS = { "1": "/", "2": "/movil?p=R066&marco=1", "3": "/organizador" };
addEventListener("keydown", (e) => {
  if (e.target.closest("input, textarea")) return;
  if (PANTALLAS[e.key]) location.href = PANTALLAS[e.key];
});
function navegacion(actual) {
  const n = document.querySelector("nav.pantallas");
  if (!n) return;
  n.innerHTML = [["1", "Sala"], ["2", "Al salir"], ["3", "Organizador"]]
    .map(([k, t]) => `<a href="${PANTALLAS[k]}"${k === actual ? ' aria-current="page"' : ""}><kbd>${k}</kbd>${t}</a>`)
    .join("");
}
const hora = (t) => new Date(t * 1000).toLocaleTimeString("es-ES", { timeZone: "Europe/Madrid", hour: "2-digit", minute: "2-digit" });
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
