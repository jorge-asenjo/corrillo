// La demo pública no tiene servidor. Este archivo se carga antes que nada y contesta las llamadas a
// /api/... con los JSON de datos/, guardados del servidor de la demo con la noche simulada (rehacer.py).
// Lo que el asistente o el organizador hacen (pedir una presentación, valorar, guardar una edición) se
// queda en esta pestaña (sessionStorage) y no sale a ningún sitio. Las preguntas y la sala en directo
// no están: necesitan el servidor de la demo en directo.
(() => {
  const DATOS = new URL("datos/", document.currentScript.src).href;
  const original = window.fetch.bind(window);
  const cache = new Map();
  const leer = (nombre) => {
    if (!cache.has(nombre)) cache.set(nombre, original(DATOS + nombre + ".json").then((r) => (r.ok ? r.json() : null)).catch(() => null));
    return cache.get(nombre).then((x) => (x == null ? null : structuredClone(x)));
  };
  const local = {
    leer(k, d) { try { return JSON.parse(sessionStorage.getItem("demo-" + k)) ?? d; } catch { return d; } },
    poner(k, v) { try { sessionStorage.setItem("demo-" + k, JSON.stringify(v)); } catch {} },
  };
  const json = (x, status = 200) => new Response(JSON.stringify(x), { status, headers: { "content-type": "application/json" } });
  const texto = (t) => new Response(t, { headers: { "content-type": "text/plain; charset=utf-8" } });

  // Presentaciones con doble sí, como en el servidor (app/web/servidor.py), pero en memoria de la pestaña.
  async function presentaciones(pid) {
    const nombres = (await leer("nombres")) || {};
    const persona = (x) => ({ nombre: nombres[x]?.nombre || x, rol: nombres[x]?.rol || "" });
    const ps = local.leer("presentaciones", []);
    return {
      enviadas: ps.filter((p) => p.de === pid).map((p) => ({ para: p.para, ...persona(p.para), estado: p.estado === "aceptada" ? "aceptada" : "pendiente" })),
      recibidas: ps.filter((p) => p.para === pid && p.estado !== "rechazada").map((p) => ({ de: p.de, ...persona(p.de), estado: p.estado })),
    };
  }
  function presentacion({ de, para, accion }) {
    const ps = local.leer("presentaciones", []);
    const ida = ps.find((p) => p.de === de && p.para === para), vuelta = ps.find((p) => p.de === para && p.para === de);
    if (accion === "pedir") {
      if (vuelta && vuelta.estado !== "aceptada") vuelta.estado = "aceptada";
      else if (!ida && !vuelta) ps.push({ de, para, estado: "pedida" });
    } else if (accion === "anular" && ida && ida.estado === "pedida") ps.splice(ps.indexOf(ida), 1);
    else if ((accion === "aceptar" || accion === "rechazar") && vuelta && vuelta.estado === "pedida") vuelta.estado = accion === "aceptar" ? "aceptada" : "rechazada";
    local.poner("presentaciones", ps);
    return presentaciones(de);
  }

  async function ediciones() {
    const base = (await leer("ediciones")) || { actual: {}, ediciones: [] };
    return { actual: base.actual, ediciones: [...base.ediciones, ...local.leer("ediciones", [])] };
  }

  async function responder(ruta, p, metodo, cuerpo) {
    if (metodo === "POST" && ruta === "preguntar")
      return texto("En la demo pública no se pueden hacer preguntas sobre la noche. Están en la demo en directo, con el servidor del equipo.");
    if (metodo === "POST" && ruta === "presentacion") return json(await presentacion(cuerpo));
    if (metodo === "POST" && ruta === "valoracion") {
      const vs = local.leer("valoraciones", {});
      vs[cuerpo.persona] = { nota: cuerpo.nota, comentario: String(cuerpo.comentario || "").slice(0, 400) };
      local.poner("valoraciones", vs);
      return json(vs[cuerpo.persona]);
    }
    if (metodo === "POST" && ruta === "ediciones") {
      const base = await ediciones(), eds = local.leer("ediciones", []);
      eds.push({ id: Math.random().toString(16).slice(2, 10), nombre: String(cuerpo.nombre || "").trim().slice(0, 60) || "Esta noche",
        fecha: new Date().toISOString().slice(0, 16), cifras: base.actual });
      local.poner("ediciones", eds);
      return json(await ediciones());
    }
    if (metodo === "DELETE" && ruta.startsWith("ediciones/")) {
      const id = decodeURIComponent(ruta.slice(10));
      local.poner("ediciones", local.leer("ediciones", []).filter((e) => e.id !== id));
      return json(await ediciones());
    }
    if (metodo !== "GET") return json({ ok: true });

    if (ruta.startsWith("presentaciones/")) return json(await presentaciones(decodeURIComponent(ruta.slice(15))));
    if (ruta === "ediciones") return json(await ediciones());
    if (ruta.startsWith("valoracion/")) {
      const pid = decodeURIComponent(ruta.slice(11)), mia = local.leer("valoraciones", {})[pid];
      return json(mia || (await leer("valoracion-" + pid)) || {});
    }
    const x = await leer(ruta.replace(/\//g, "-") + (p ? "-" + p : ""));
    if (x == null) return json({ error: "no está en la demo pública" }, 404);
    if (ruta === "organizador") {        // lo pedido y valorado en esta pestaña también cuenta aquí
      const ps = local.leer("presentaciones", []), vs = Object.keys(local.leer("valoraciones", {})).length;
      x.presentaciones = { pedidas: (x.presentaciones?.pedidas || 0) + ps.length, aceptadas: (x.presentaciones?.aceptadas || 0) + ps.filter((q) => q.estado === "aceptada").length };
      if ((x.valoraciones?.n || 0) < 5) x.valoraciones = { n: (x.valoraciones?.n || 0) + vs };
    }
    return json(x);
  }

  window.fetch = function (entrada, op = {}) {
    const url = new URL(typeof entrada === "string" || entrada instanceof URL ? entrada : entrada.url, location.href);
    if (url.origin !== location.origin || !url.pathname.startsWith("/api/")) return original(entrada, op);
    const metodo = String(op.method || entrada.method || "GET").toUpperCase();
    let cuerpo = {};
    try { cuerpo = op.body ? JSON.parse(op.body) : {}; } catch {}
    return responder(url.pathname.slice(5), url.searchParams.get("p"), metodo, cuerpo);
  };

  // La sala en directo va por WebSocket con el servidor; aquí no hay, y no se intenta conectar.
  window.WebSocket = class {
    constructor() { this.readyState = 3; }
    send() {} close() {} addEventListener() {} removeEventListener() {}
  };
})();
