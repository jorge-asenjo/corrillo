// La red de la sala en la pantalla del organizador (force-graph de vasturiano, MIT, en vendor/).
// Cada punto es una persona, sin nombre ni id: el servidor manda números barajados (red_anonima).
// Cada línea, una conversación que valía la pena. Al abrir la pantalla todas salen apagadas, se
// encienden en blanco las que pasaron; las que faltaron quedan en rojo discontinuo, como en el plano de la
// marca, y al final se marca con un círculo rojo a los que se fueron sin ninguna.
// Con { vivo: true } (organizador?vivo=1) no hay secuencia: la página pregunta a /api/vivo y llama a
// red.encender() con las líneas que ya han pasado a esa hora de la noche, según las ve el detector.
// No hay etiquetas al pasar el ratón: el organizador solo ve cifras y formas, no personas.

function pintarRed(caja, red, { vivo = false } = {}) {
  const css = getComputedStyle(document.documentElement);
  const BLANCO = css.getPropertyValue("--vn-linea").trim() || "#EEF4FB";
  const ROJO = css.getPropertyValue("--vn-rojo").trim() || "#FF7A6B";
  const FALTA = "rgba(255,122,107,0.55)";   // lápiz rojo discontinuo: lo que faltó
  const TENUE = "#8DAED3";

  const nodos = Array.from({ length: red.puntos }, (_, id) => ({ id, pasaron: 0, luz: 0, solo: false }));
  const lineas = red.lineas.map(([a, b, paso, motivo]) => ({ source: a, target: b, paso, motivo, luz: 0 }));
  // En directo, el tamaño de cada punto sale de lo que ha pasado hasta ahora, no del final de la noche.
  if (!vivo) lineas.forEach((l) => { if (l.paso) { nodos[l.source].pasaron++; nodos[l.target].pasaron++; } });
  const total = lineas.length, buenas = lineas.filter((l) => l.paso);
  const solos = nodos.filter((n) => n.pasaron === 0);

  const nPaso = document.getElementById("n-paso"), nNo = document.getElementById("n-no"), nSolo = document.getElementById("n-solo");
  nPaso.textContent = "0"; nNo.textContent = String(total); nSolo.textContent = "0";

  // Que nadie se escape del cuadro: un tirón suave hacia el centro (también para los que no tienen líneas).
  let todos = [];
  const centro = (alfa) => todos.forEach((n) => { n.vx -= n.x * 0.06 * alfa; n.vy -= n.y * 0.06 * alfa; });
  centro.initialize = (ns) => { todos = ns; };

  let t0 = performance.now();
  const g = ForceGraph()(caja)
    .width(caja.clientWidth).height(caja.clientHeight)
    .backgroundColor("rgba(0,0,0,0)")
    .graphData({ nodes: nodos, links: lineas })
    .nodeLabel(() => "")
    .enableZoomInteraction(false).enablePanInteraction(false)
    .warmupTicks(60).cooldownTicks(160)
    .linkColor((l) => (l.luz ? BLANCO : FALTA))
    .linkWidth((l) => (l.luz ? 1.8 + l.luz : 1))
    .linkLineDash((l) => (l.luz ? null : [3, 4]))
    .linkDirectionalParticles((l) => (l.luz ? 2 : 0))
    .linkDirectionalParticleWidth(2.6)
    .linkDirectionalParticleSpeed(0.005)
    .linkDirectionalParticleColor(() => "#ffffff")
    .nodeCanvasObject((n, ctx, escala) => {
      const r = (3.2 + Math.min(n.pasaron, 5) * 0.9) / Math.sqrt(escala) * 1.6;
      if (n.luz) {
        ctx.beginPath(); ctx.arc(n.x, n.y, r * 2.4, 0, 2 * Math.PI);
        ctx.fillStyle = `rgba(238,244,251,${0.1 * n.luz})`; ctx.fill();
      }
      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, 2 * Math.PI);
      ctx.fillStyle = n.luz ? BLANCO : TENUE; ctx.fill();
      if (n.solo) {
        const latido = 1 + 0.25 * Math.sin((performance.now() - t0) / 260);
        ctx.beginPath(); ctx.arc(n.x, n.y, r * 2 * latido, 0, 2 * Math.PI);
        ctx.strokeStyle = ROJO; ctx.lineWidth = 2.2 / escala * 1.6; ctx.stroke();
      }
    })
    .nodePointerAreaPaint((n, color, ctx) => { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(n.x, n.y, 8, 0, 2 * Math.PI); ctx.fill(); })
    .onNodeDragEnd((n) => { n.fx = n.fy = undefined; });
  g.d3Force("centro", centro);
  g.d3Force("charge").strength(-90);
  g.d3Force("link").distance(58);

  // Encuadre: al poco de empezar y otra vez cuando se asienta, para que la red llene su hueco.
  setTimeout(() => g.zoomToFit(0, 40), 50);
  setTimeout(() => g.zoomToFit(600, 40), 700);
  let ajustado = false;
  g.onEngineStop(() => { if (!ajustado) { ajustado = true; g.zoomToFit(500, 40); } });
  addEventListener("resize", () => g.width(caja.clientWidth).height(caja.clientHeight));

  // La secuencia: 0,9 s quieta, las que pasaron se encienden en ~2,6 s y luego los que se fueron sin ninguna.
  const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
  async function secuencia() {
    t0 = performance.now();
    lineas.forEach((l) => (l.luz = 0)); nodos.forEach((n) => { n.luz = 0; n.solo = false; });
    nPaso.textContent = "0"; nNo.textContent = String(total); nSolo.textContent = "0";
    g.linkDirectionalParticles(g.linkDirectionalParticles());   // que recalcule las partículas
    await esperar(900);
    const orden = [...buenas].sort(() => Math.random() - 0.5);
    const paso = Math.max(30, 2600 / Math.max(orden.length, 1));
    for (let i = 0; i < orden.length; i++) {
      const l = orden[i];
      l.luz = 1; l.source.luz = 1; l.target.luz = 1;
      nPaso.textContent = String(i + 1); nNo.textContent = String(total - i - 1);
      g.linkDirectionalParticles(g.linkDirectionalParticles());
      await esperar(paso);
    }
    await esperar(700);
    for (let i = 0; i < solos.length; i++) { solos[i].solo = true; nSolo.textContent = String(i + 1); await esperar(260); }
  }
  if (vivo) {
    // En directo: enciende las líneas que ya han pasado (pares de números de la red anónima) y apaga
    // las demás, por si la noche ha vuelto atrás. Las recién llegadas brillan un momento.
    const clave = (a, b) => (a < b ? a + "-" + b : b + "-" + a);
    const id = (x) => (typeof x === "object" ? x.id : x);
    g.encender = (pasadas, fin) => {
      const ya = new Set(pasadas.map(([a, b]) => clave(a, b)));
      nodos.forEach((n) => { n.pasaron = 0; n.luz = 0; });
      let n = 0;
      for (const l of lineas) {
        const si = ya.has(clave(id(l.source), id(l.target)));
        if (si && !l.luz) { l.luz = 2; setTimeout(() => { if (l.luz) l.luz = 1; }, 1200); }
        if (!si) l.luz = 0;
        if (si) { n++; nodos[id(l.source)].pasaron++; nodos[id(l.target)].pasaron++; nodos[id(l.source)].luz = nodos[id(l.target)].luz = 1; }
      }
      // Los que se fueron sin ninguna, solo cuando la noche ha terminado.
      if (fin && !nodos.some((x) => x.solo)) t0 = performance.now();
      nodos.forEach((x) => { x.solo = !!fin && x.pasaron === 0; });
      nPaso.textContent = String(n); nNo.textContent = String(total - n);
      nSolo.textContent = String(fin ? nodos.filter((x) => x.solo).length : 0);
      g.linkDirectionalParticles(g.linkDirectionalParticles());
      return n;
    };
    return g;
  }
  secuencia();
  // R vuelve a pasar la secuencia (para el ensayo o si alguien llega tarde a la pantalla).
  addEventListener("keydown", (e) => { if (e.key === "r" || e.key === "R") secuencia(); });
  return g;
}
