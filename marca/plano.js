// Plano de Nova House para Vision Network. Datos de app/web/casa.json y del simulador (minuto 40).
// Uso: VNPlano.dibujar({ ... }) devuelve un <svg>. Ver manual.html, apartado El plano.
(() => {
const PLANO = {"pts":[[3.89,4.61],[5.13,4.69],[8.99,2.85],[2.88,4.33],[2.6,3.64],[6.01,6.13],[4.63,5.85],[9.67,5.37],[6.9,3.16],[1.54,4.03],[6.06,3.75],[5.56,1.85],[2.94,4.96],[6.8,4.4],[7.85,2.6],[3.17,6.74],[8.67,4.07],[2.03,4.88],[0.68,3.35],[6.62,1.44],[5.34,3.1],[2.5,2.64],[9.66,4.02],[8.34,5.22],[9.21,6.77],[3.92,3.65],[7.9,6.08],[2.24,2.6],[9.61,5.91],[7.37,4.77],[1.88,5.79],[4.22,2.32],[6.34,2.48],[1.2,2.56],[3.33,3.08],[3.43,5.6],[1.23,6.86],[4.8,4.79],[5.69,5.09],[7.16,2.21],[0.83,5.94],[8.96,4.57],[7.53,3.48],[4.75,3.83],[6.67,4.97],[4.73,2.09],[3.22,1.43]],"grupos":[[1,37,38],[3,4,12,35],[7,28],[8,14,32,39,42],[11,31,45],[13,29,44],[16,22,23,41],[21,27],[25,34,43]],"solos":[0,2,5,6,9,10,15,17,18,19,20,24,26,30,33,36,40,46],"muros":[[[0,0],[8.1,0]],[[8.1,0],[11.5,2.8]],[[11.5,2.8],[11.5,5.6]],[[11.5,5.6],[11.5,9.4]],[[0,7.4],[0,0]],[[4.4,7.4],[0,7.4]],[[4.4,19.7],[4.4,7.4]],[[11.5,9.4],[9.0,11.2]],[[11.5,9.4],[11.5,13.6]]],"pil":[[3.99,4.76,0.4,0.4],[8.15,4.76,0.4,0.4],[8.6,7.4,0.4,0.4],[4.4,7.4,0.4,0.4],[4.4,0.13,0.5,0.26],[0.13,3.7,0.26,0.5],[0.1,1.85,0.2,0.3]],"mue":[[1.3,1.1,4.2,3.0],[9.2,3.0,10.6,5.0],[1.75,0.08,3.65,0.93],[3.68,0.2,4.28,0.8],[4.8,0.45,5.3999999999999995,1.05],[0.2,0.6000000000000001,0.8,1.2],[0.2,1.25,0.8,1.85],[0.2,1.8,0.8,2.4],[0.08,2.5,0.93,4.6],[0.08,4.9,0.93,6.5],[10.65,3.05,11.42,4.55],[10.649999999999999,4.75,11.25,5.35],[9.1,7.4,9.700000000000001,8.0],[11.0,5.5,11.600000000000001,6.1],[10.75,2.6500000000000004,11.350000000000001,3.25],[10.6,6.2,11.200000000000001,6.8],[5.9,7.35,7.1,8.15],[1.1,6.98,3.9,7.36],[4.75,8.6,7.95,10.2],[9.1,8.2,10.9,9.1]],"puerta":[[8.1,0],[11.5,2.8]]};

// Azar con semilla, para que los trazos a mano no cambien al recargar
function azar(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647; }

// Círculo hecho a rotulador: no cierra en el mismo sitio y tiembla un poco
function aMano(cx, cy, r, semilla, w, color) {
  const a = azar(semilla), p = [];
  const ini = a() * 6.28, vueltas = 1.12 + a() * 0.12, n = 34;
  for (let i = 0; i <= n; i++) {
    const t = ini + (i / n) * vueltas * 6.28;
    const rr = r * (1 + (a() - .5) * 0.10) * (1 + i / n * 0.06);
    p.push([cx + Math.cos(t) * rr * 1.08, cy + Math.sin(t) * rr * 0.94]);
  }
  return `<path d="M${p.map(q => q[0].toFixed(3) + ' ' + q[1].toFixed(3)).join(' L')}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
}

// Grupos y conversaciones que faltaron, calculados una vez
const P = PLANO.pts;
const GR = PLANO.grupos.map(g => {
  const cx = g.reduce((s, i) => s + P[i][0], 0) / g.length, cy = g.reduce((s, i) => s + P[i][1], 0) / g.length;
  const r = Math.max(...g.map(i => Math.hypot(P[i][0] - cx, P[i][1] - cy))) + 0.42;
  return { g, cx, cy, r };
});
const grupoDe = {}; GR.forEach((G, k) => G.g.forEach(i => grupoDe[i] = k));
const FALTAN = [];
PLANO.solos.forEach(s => {
  if (FALTAN.length >= 3) return;
  let mejor = null, d = 1e9;
  GR.forEach(G => G.g.forEach(i => { const dd = Math.hypot(P[i][0] - P[s][0], P[i][1] - P[s][1]); if (dd > 1.6 && dd < 4.5 && dd < d) { d = dd; mejor = i; } }));
  if (mejor !== null && !FALTAN.some(f => f.includes(mejor))) FALTAN.push([s, mejor]);
});

function plano(c) {
  let o = '';
  const vb = '-1 -1.05 13.4 9.5';
  if (c.rejilla) for (let x = 0; x <= 12; x += 1) o += `<line x1="${x}" y1="-0.3" x2="${x}" y2="8.2" stroke="${c.rejilla}" stroke-width="0.012"/>`;
  if (c.rejilla) for (let y = 0; y <= 8; y += 1) o += `<line x1="-0.3" y1="${y}" x2="12.1" y2="${y}" stroke="${c.rejilla}" stroke-width="0.012"/>`;
  PLANO.mue.forEach(r => o += `<rect x="${r[0]}" y="${r[1]}" width="${(r[2] - r[0]).toFixed(2)}" height="${(r[3] - r[1]).toFixed(2)}" fill="${c.mueFill || 'none'}" stroke="${c.mue}" stroke-width="${c.mueW || 0.03}"/>`);
  PLANO.muros.forEach(m => o += `<line x1="${m[0][0]}" y1="${m[0][1]}" x2="${m[1][0]}" y2="${m[1][1]}" stroke="${c.muro}" stroke-width="${c.muroW}" stroke-linecap="square"/>`);
  PLANO.pil.forEach(p => o += `<rect x="${p[0] - p[2] / 2}" y="${p[1] - p[3] / 2}" width="${p[2]}" height="${p[3]}" fill="${c.pilar}"/>`);
  if (c.cotas) {
    const k = c.cotas, t = 'font-family="Archivo" font-style="italic" font-stretch="75%" font-size="0.3"';
    o += `<line x1="0" y1="-0.55" x2="11.5" y2="-0.55" stroke="${k}" stroke-width="0.02"/>
      <line x1="0" y1="-0.75" x2="0" y2="-0.35" stroke="${k}" stroke-width="0.02"/><line x1="11.5" y1="-0.75" x2="11.5" y2="-0.35" stroke="${k}" stroke-width="0.02"/>
      <text x="5.75" y="-0.68" fill="${k}" text-anchor="middle" ${t}>11,50</text>
      <line x1="-0.55" y1="0" x2="-0.55" y2="7.4" stroke="${k}" stroke-width="0.02"/>
      <line x1="-0.75" y1="0" x2="-0.35" y2="0" stroke="${k}" stroke-width="0.02"/><line x1="-0.75" y1="7.4" x2="-0.35" y2="7.4" stroke="${k}" stroke-width="0.02"/>
      <text x="-0.68" y="3.7" fill="${k}" text-anchor="middle" transform="rotate(-90 -0.68 3.7)" ${t}>7,40</text>
      <text x="0.2" y="8.25" fill="${k}" ${t}>Nova House, planta del evento. Escala 1:100. Minuto 40.</text>`;
  }
  // Grupos
  GR.forEach((G, k) => {
    if (c.grupo === 'recuadro') {
      const r = G.r, L = r * 0.55, x0 = G.cx - r, y0 = G.cy - r, x1 = G.cx + r, y1 = G.cy + r, w = c.grupoW || 0.05;
      o += `<path d="M${x0} ${y0 + L} V${y0} H${x0 + L} M${x1 - L} ${y0} H${x1} V${y0 + L} M${x1} ${y1 - L} V${y1} H${x1 - L} M${x0 + L} ${y1} H${x0} V${y1 - L}" fill="none" stroke="${c.grupoC}" stroke-width="${w}"/>`;
    } else if (c.grupo === 'fosforito') {
      const a = azar(31 + k * 7);
      o += `<ellipse cx="${G.cx + (a() - .5) * .1}" cy="${G.cy + (a() - .5) * .1}" rx="${G.r * 1.05}" ry="${G.r * 0.85}" transform="rotate(${(a() - .5) * 40} ${G.cx} ${G.cy})" fill="${c.grupoC}" fill-opacity=".85" style="mix-blend-mode:multiply"/>`;
    } else if (c.grupo === 'zona') {
      o += `<circle cx="${G.cx}" cy="${G.cy}" r="${G.r}" fill="${c.grupoC}"/>`;
    }
  });
  // Conversaciones que faltaron
  FALTAN.forEach(([a, b], k) => {
    const A = P[a], B = P[b];
    if (c.falta === 'rotulador') {
      o += aMano(A[0], A[1], 0.42, 90 + k * 13, 0.07, c.faltaC) + aMano(B[0], B[1], 0.42, 140 + k * 17, 0.07, c.faltaC);
      o += `<path d="M${A[0]} ${A[1]} Q${(A[0] + B[0]) / 2 + 0.4} ${(A[1] + B[1]) / 2 - 0.5} ${B[0]} ${B[1]}" fill="none" stroke="${c.faltaC}" stroke-width="0.055" stroke-dasharray="0.18 0.14" stroke-linecap="round"/>`;
    } else {
      o += `<line x1="${A[0]}" y1="${A[1]}" x2="${B[0]}" y2="${B[1]}" stroke="${c.faltaC}" stroke-width="${c.faltaW || 0.045}" stroke-dasharray="0.16 0.12"/>`;
      o += `<circle cx="${A[0]}" cy="${A[1]}" r="0.34" fill="none" stroke="${c.faltaC}" stroke-width="${c.faltaW || 0.045}"/><circle cx="${B[0]}" cy="${B[1]}" r="0.34" fill="none" stroke="${c.faltaC}" stroke-width="${c.faltaW || 0.045}"/>`;
    }
  });
  P.forEach((p, i) => {
    const solo = grupoDe[i] === undefined;
    o += `<circle cx="${p[0]}" cy="${p[1]}" r="${c.perR || 0.15}" fill="${solo && c.soloC ? c.soloC : c.persona}"/>`;
  });
  return `<svg viewBox="${vb}" role="img" aria-label="Plano de Nova House con los corrillos y las conversaciones que faltaron">${o}</svg>`;
}


window.VNPlano = { dibujar: plano, datos: PLANO };
})();
