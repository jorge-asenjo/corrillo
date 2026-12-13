// Vision Network, la web. El plano de la Nova House con la noche simulada de verdad (noche.js),
// dibujado en canvas: en la portada se reproduce sola y en «Una hora en la Nova House» la mueve el scroll.
(function () {
  'use strict';

  function safe(fn, nombre) { try { fn(); } catch (e) { console.warn('[' + nombre + ']', e); } }

  var COL = { linea: '#EEF4FB', tenue: '#8DAED3', rojo: '#FF7A6B', fondo: '#153C6B' };
  var VB = { x: -0.6, y: -0.6, w: 12.4, h: 8.6 };   // metros del plano que se ven
  var CORRILLO = 0.9;                                 // metros: más cerca que esto, mismo corrillo

  var D = window.VNPlano && window.VNPlano.datos;
  var N = window.VN_NOCHE;

  // Hora de la noche para un instante (cada fotograma son N.paso segundos desde las 19:00)
  function hora(f) {
    var s = Math.max(0, Math.round(f * (N ? N.paso : 20)));
    var m = Math.min(60, Math.floor(s / 60));
    return (m >= 60 ? '20:00' : '19:' + (m < 10 ? '0' : '') + m);
  }

  // --- La noche: posiciones, corrillos y conversaciones ---

  function posicion(i, k) {
    if (!N || k < 0 || k >= N.frames) return null;
    var j = (k * N.n + i) * 2, x = N.xy[j];
    if (x < 0) return null;
    return [10.5 - x / 100, 1.2 + N.xy[j + 1] / 100];   // del sistema del evento al del plano
  }
  function enInstante(f) {
    var k = Math.floor(f), t = f - k, pts = [];
    for (var i = 0; i < N.n; i++) {
      var a = posicion(i, k), b = posicion(i, Math.min(k + 1, N.frames - 1));
      if (a && b) pts.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
      else pts.push(a || null);
    }
    return pts;
  }
  var ultima = [];   // última posición conocida de cada uno, para quien ya se ha ido
  function ultimaPosicion(i, k) {
    for (var q = Math.min(k, N.frames - 1); q >= 0; q--) { var p = posicion(i, q); if (p) return p; }
    return null;
  }
  function corrillos(pts) {
    var padre = pts.map(function (_, i) { return i; });
    function raiz(i) { while (padre[i] !== i) i = padre[i] = padre[padre[i]]; return i; }
    for (var i = 0; i < pts.length; i++) if (pts[i])
      for (var j = i + 1; j < pts.length; j++) if (pts[j]) {
        var dx = pts[i][0] - pts[j][0], dy = pts[i][1] - pts[j][1];
        if (dx * dx + dy * dy < CORRILLO * CORRILLO) padre[raiz(i)] = raiz(j);
      }
    var g = {};
    pts.forEach(function (p, i) { if (p) (g[raiz(i)] = g[raiz(i)] || []).push(i); });
    return Object.keys(g).map(function (k) { return g[k]; }).filter(function (m) { return m.length > 1; });
  }

  // --- Dibujo ---

  function Lamina(canvas) {
    this.c = canvas; this.x = canvas.getContext('2d'); this.s = 1; this.medir();
  }
  Lamina.prototype.medir = function () {
    var r = this.c.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (!r.width) return;
    this.c.width = Math.round(r.width * dpr); this.c.height = Math.round(r.height * dpr);
    this.s = (r.width * dpr) / VB.w;
  };
  Lamina.prototype.X = function (x) { return (x - VB.x) * this.s; };
  Lamina.prototype.Y = function (y) { return (y - VB.y) * this.s; };

  // El plano, que se dibuja solo la primera vez (p de 0 a 1)
  Lamina.prototype.base = function (p) {
    var x = this.x, s = this.s, self = this;
    x.clearRect(0, 0, this.c.width, this.c.height);
    x.save();
    x.beginPath(); x.rect(0, 0, this.c.width, this.c.height); x.clip();
    // rejilla de un metro
    x.strokeStyle = 'rgba(238,244,251,.08)'; x.lineWidth = Math.max(1, s * 0.01);
    x.beginPath();
    for (var gx = 0; gx <= 12; gx++) { x.moveTo(this.X(gx), 0); x.lineTo(this.X(gx), this.c.height); }
    for (var gy = 0; gy <= 8; gy++) { x.moveTo(0, this.Y(gy)); x.lineTo(this.c.width, this.Y(gy)); }
    x.stroke();
    if (!D) { x.restore(); return; }
    var pm = Math.min(1, Math.max(0, (p - 0.25) / 0.6));   // muebles
    x.strokeStyle = 'rgba(238,244,251,.42)'; x.lineWidth = s * 0.02;
    D.mue.forEach(function (r, k) {
      var q = Math.min(1, Math.max(0, pm * 1.6 - k / D.mue.length * 0.6));
      if (q <= 0) return;
      x.globalAlpha = q;
      x.strokeRect(self.X(r[0]), self.Y(r[1]), (r[2] - r[0]) * s, (r[3] - r[1]) * s);
    });
    x.globalAlpha = 1;
    // muros, trazados uno detrás de otro
    var pw = Math.min(1, p / 0.7), total = D.muros.length;
    x.strokeStyle = COL.linea; x.lineWidth = s * 0.09; x.lineCap = 'square';
    D.muros.forEach(function (m, k) {
      var q = Math.min(1, Math.max(0, pw * total - k));
      if (q <= 0) return;
      x.beginPath(); x.moveTo(self.X(m[0][0]), self.Y(m[0][1]));
      x.lineTo(self.X(m[0][0] + (m[1][0] - m[0][0]) * q), self.Y(m[0][1] + (m[1][1] - m[0][1]) * q));
      x.stroke();
    });
    // pilares
    if (p > 0.75) {
      x.globalAlpha = Math.min(1, (p - 0.75) / 0.2); x.fillStyle = COL.linea;
      D.pil.forEach(function (q) { x.fillRect(self.X(q[0] - q[2] / 2), self.Y(q[1] - q[3] / 2), q[2] * s, q[3] * s); });
      x.globalAlpha = 1;
    }
    // cota de la fachada
    if (p > 0.85) {
      x.globalAlpha = Math.min(1, (p - 0.85) / 0.15);
      x.strokeStyle = COL.tenue; x.lineWidth = Math.max(1, s * 0.015);
      x.beginPath(); x.moveTo(this.X(0), this.Y(-0.35)); x.lineTo(this.X(11.5), this.Y(-0.35));
      x.moveTo(this.X(0), this.Y(-0.5)); x.lineTo(this.X(0), this.Y(-0.2));
      x.moveTo(this.X(11.5), this.Y(-0.5)); x.lineTo(this.X(11.5), this.Y(-0.2)); x.stroke();
      x.fillStyle = COL.tenue; x.font = 'italic 500 ' + (s * 0.24) + 'px Archivo, sans-serif'; x.textAlign = 'center';
      x.fillText('11,50 m', this.X(5.75), this.Y(-0.43));
      x.globalAlpha = 1;
    }
    x.restore();
  };

  Lamina.prototype.recuadro = function (m, pts, alfa) {
    var x = this.x, s = this.s, cx = 0, cy = 0;
    m.forEach(function (i) { cx += pts[i][0]; cy += pts[i][1]; });
    cx /= m.length; cy /= m.length;
    var r = 0;
    m.forEach(function (i) { r = Math.max(r, Math.hypot(pts[i][0] - cx, pts[i][1] - cy)); });
    if (r > 1.8) return;   // una cadena larga de gente no es un corrillo
    r += 0.38;
    var x0 = this.X(cx - r), y0 = this.Y(cy - r), x1 = this.X(cx + r), y1 = this.Y(cy + r), L = r * 0.5 * s;
    x.strokeStyle = 'rgba(238,244,251,' + alfa + ')'; x.lineWidth = s * 0.035; x.lineCap = 'square';
    x.beginPath();
    x.moveTo(x0, y0 + L); x.lineTo(x0, y0); x.lineTo(x0 + L, y0);
    x.moveTo(x1 - L, y0); x.lineTo(x1, y0); x.lineTo(x1, y0 + L);
    x.moveTo(x1, y1 - L); x.lineTo(x1, y1); x.lineTo(x1 - L, y1);
    x.moveTo(x0 + L, y1); x.lineTo(x0, y1); x.lineTo(x0, y1 - L);
    x.stroke();
  };

  // Una noche en el instante f. o: { lineas, rojo (0-1), alfa de la gente }
  Lamina.prototype.noche = function (f, o) {
    if (!N) return;
    var x = this.x, s = this.s, self = this, pts = enInstante(f), k = Math.floor(f);
    corrillos(pts).forEach(function (m) {
      if (m.length > 2) return self.recuadro(m, pts, 0.85 * o.alfa);
      var A = pts[m[0]], B = pts[m[1]];   // una pareja: solo una raya entre los dos
      x.strokeStyle = 'rgba(141,174,211,' + (0.55 * o.alfa) + ')'; x.lineWidth = s * 0.025;
      x.beginPath(); x.moveTo(self.X(A[0]), self.Y(A[1])); x.lineTo(self.X(B[0]), self.Y(B[1])); x.stroke();
    });
    var marcados = {};
    if (o.lineas) {
      N.pares.forEach(function (pr) {
        if (pr[2] < 0 || pr[2] > f) return;
        var A = pts[pr[0]] || ultimaPosicion(pr[0], k), B = pts[pr[1]] || ultimaPosicion(pr[1], k);
        if (!A || !B) return;
        var edad = f - pr[2], fresca = Math.max(0, 1 - edad / 6);
        x.strokeStyle = 'rgba(255,255,255,' + (0.3 + 0.7 * fresca) + ')';
        x.lineWidth = s * (0.018 + 0.045 * fresca); x.lineCap = 'round';
        x.beginPath(); x.moveTo(self.X(A[0]), self.Y(A[1])); x.lineTo(self.X(B[0]), self.Y(B[1])); x.stroke();
        if (fresca > 0) {
          x.strokeStyle = 'rgba(255,255,255,' + fresca + ')'; x.lineWidth = s * 0.025;
          [A, B].forEach(function (P) { x.beginPath(); x.arc(self.X(P[0]), self.Y(P[1]), s * (0.2 + 0.5 * (1 - fresca)), 0, 6.283); x.stroke(); });
        }
      });
    }
    if (o.rojo > 0) {
      x.setLineDash([s * 0.16, s * 0.12]);
      x.strokeStyle = COL.rojo; x.lineWidth = s * 0.03; x.globalAlpha = o.rojo;
      N.pares.forEach(function (pr) {
        if (pr[2] >= 0) return;
        var A = pts[pr[0]] || ultima[pr[0]], B = pts[pr[1]] || ultima[pr[1]];
        if (!A || !B) return;
        marcados[pr[0]] = A; marcados[pr[1]] = B;
        x.beginPath(); x.moveTo(self.X(A[0]), self.Y(A[1])); x.lineTo(self.X(B[0]), self.Y(B[1])); x.stroke();
      });
      x.setLineDash([]);
      x.lineWidth = s * 0.035;
      Object.keys(marcados).forEach(function (i) {
        var P = marcados[i]; x.beginPath(); x.arc(self.X(P[0]), self.Y(P[1]), s * 0.3, 0, 6.283); x.stroke();
      });
      x.globalAlpha = 1;
    }
    x.fillStyle = COL.linea; x.globalAlpha = o.alfa;
    pts.forEach(function (p) { if (p) { x.beginPath(); x.arc(self.X(p[0]), self.Y(p[1]), s * 0.13, 0, 6.283); x.fill(); } });
    x.globalAlpha = 1;
  };

  // --- Portada: la noche se reproduce sola ---

  var portada = null;
  function initPortada() {
    var c = document.getElementById('plano-hero');
    if (!c || !N || !D) return;
    var L = new Lamina(c), reloj = document.getElementById('reloj-hero');
    portada = { L: L, t0: performance.now(), visible: true, reloj: reloj };
    new IntersectionObserver(function (e) { portada.visible = e[0].isIntersecting; }, { threshold: 0 }).observe(c);
  }
  function pintarPortada(ahora) {
    var P = portada, L = P.L, t = (ahora - P.t0) / 1000;
    var dibujo = Math.min(1, t / 2.4);
    L.base(dibujo);
    if (t < 1.6) return;
    var DUR = 48, inicio = 9, fin = N.frames - 2;
    var vuelta = ((t - 1.6) % DUR) / DUR, f = inicio + vuelta * (fin - inicio);
    var alfa = Math.min(1, (t - 1.6) / 0.8);
    if (vuelta > 0.96) alfa *= (1 - vuelta) / 0.04;
    if (vuelta < 0.03 && t > DUR) alfa *= vuelta / 0.03;
    L.noche(f, { lineas: false, rojo: 0, alfa: alfa });
    P.reloj.textContent = hora(f);
  }

  // --- Una hora en la Nova House: la mueve el scroll ---

  var escena = null;
  function initNoche() {
    var sec = document.getElementById('noche'), c = document.getElementById('plano-noche');
    if (!sec || !c || !N || !D) return;
    for (var i = 0; i < N.n; i++) ultima[i] = ultimaPosicion(i, N.frames - 1);
    escena = {
      sec: sec, L: new Lamina(c), p: -1, visible: false,
      reloj: document.getElementById('reloj-noche'), cuenta: document.getElementById('cuenta'),
      avance: document.getElementById('avance'), faltan: document.getElementById('faltan'), pista: document.getElementById('pista'),
      momentos: [].slice.call(document.querySelectorAll('#momentos li'))
    };
    new IntersectionObserver(function (e) { escena.visible = e[0].isIntersecting; escena.p = -1; }, { threshold: 0 }).observe(sec);
  }
  function progresoNoche() {
    var r = escena.sec.getBoundingClientRect(), recorrido = r.height - window.innerHeight;
    return Math.min(1, Math.max(0, -r.top / Math.max(1, recorrido)));
  }
  function pintarNoche() {
    var E = escena, p = progresoNoche(), ahora = performance.now();
    var f = 2 + Math.min(1, p / 0.86) * (N.frames - 3);
    var rojo = Math.min(1, Math.max(0, (p - 0.86) / 0.08));
    // con el scroll quieto, solo se repinta mientras queda alguna línea recién hecha
    var vivas = N.pares.some(function (pr) { return pr[2] >= 0 && pr[2] <= f && f - pr[2] < 6; });
    if (p === E.p && !vivas) return;
    E.p = p;
    E.L.base(1);
    E.L.noche(f, { lineas: true, rojo: rojo, alfa: 1 });
    E.reloj.textContent = rojo > 0.5 ? '20:00' : hora(f);
    E.faltan.classList.toggle('activo', rojo > 0.5);
    var n = 0; N.pares.forEach(function (pr) { if (pr[2] >= 0 && pr[2] <= f) n++; });
    E.cuenta.textContent = n;
    E.avance.style.width = (Math.min(1, p / 0.86) * 100).toFixed(1) + '%';
    E.pista.style.opacity = p > 0.04 ? 0 : 1;
    var m = p < 0.12 ? 0 : p < 0.32 ? 1 : p < 0.6 ? 2 : p < 0.86 ? 3 : 4;
    E.momentos.forEach(function (li, i) { li.classList.toggle('activo', i === m); });
  }

  // --- Un solo bucle para los dos planos ---

  function bucle(ahora) {
    if (portada && portada.visible) safe(function () { pintarPortada(ahora); }, 'portada');
    if (escena && escena.visible) safe(pintarNoche, 'noche');
    requestAnimationFrame(bucle);
  }

  function alCambiarTamano() {
    var t;
    window.addEventListener('resize', function () {
      clearTimeout(t);
      t = setTimeout(function () {
        if (portada) portada.L.medir();
        if (escena) { escena.L.medir(); escena.p = -1; }
      }, 120);
    });
  }

  // --- Lo demás: apariciones, cuadros de la cifra ---

  function initCuadros() {
    var c = document.getElementById('cuadros');
    if (!c || c.children.length) return;
    var html = '';
    for (var i = 0; i < 65; i++) html += '<i class="' + (i < 22 ? 'si' : '') + '" style="transition-delay:' + (i * 14) + 'ms"></i>';
    c.innerHTML = html;
  }

  function initCifra(el) {
    var hasta = +el.getAttribute('data-hasta'), t0 = null;
    el.textContent = '0';
    function paso(t) {
      if (t0 === null) t0 = t;
      var q = Math.min(1, (t - t0) / 1400), e = 1 - Math.pow(1 - q, 3);
      el.textContent = Math.round(hasta * e);
      if (q < 1) requestAnimationFrame(paso);
    }
    requestAnimationFrame(paso);
  }

  function initRevela() {
    var els = [].slice.call(document.querySelectorAll('.revela'));
    function mostrar(el) {
      if (el.classList.contains('visto')) return;
      el.classList.add('visto');
      var cuadros = el.querySelector('.cuadros'); if (cuadros) cuadros.classList.add('visto');
      var cifra = el.querySelector('[data-hasta]'); if (cifra) initCifra(cifra);
    }
    if (!('IntersectionObserver' in window)) { els.forEach(mostrar); return; }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { mostrar(e.target); io.unobserve(e.target); } });
    }, { threshold: 0.05, rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (el) { io.observe(el); });
    // Red de seguridad: lo que esté ya en pantalla y no haya salido, sale
    setTimeout(function () {
      els.forEach(function (el) { if (el.getBoundingClientRect().top < window.innerHeight) mostrar(el); });
    }, 6000);
  }

  function arrancar() {
    safe(initCuadros, 'cuadros');
    safe(initRevela, 'revela');
    safe(initPortada, 'portada');
    safe(initNoche, 'noche');
    safe(alCambiarTamano, 'tamaño');
    if (portada || escena) requestAnimationFrame(bucle);
    // La letra del plano es Archivo: cuando llega, se vuelve a medir y pintar
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { if (escena) escena.p = -1; });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', arrancar);
  else arrancar();
})();
