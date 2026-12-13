// Personas en 3D para los vídeos (sala?vista=camara&grabar=1&cuerpos=1): en vez de las figuras de líneas,
// un cuerpo con esqueleto (Universal Base Characters de Quaternius, CC0) animado con la Universal Animation
// Library (CC0): quieto, andando, sentándose, sentado y levantándose, según la pista y su postura. Se pinta con
// three.js en un lienzo encima de la sala, con la misma cámara que la Imou (calibracion.json). Los modelos no
// están en el repo: quien graba (app/vision/video_digital.py) los sirve en /modelos/.
import * as THREE from "https://esm.sh/three@0.170.0";
import { GLTFLoader } from "https://esm.sh/three@0.170.0/examples/jsm/loaders/GLTFLoader.js";
import * as SkeletonUtils from "https://esm.sh/three@0.170.0/examples/jsm/utils/SkeletonUtils.js";

const ANDAR = 1.15;                    // m/s a los que Walk_Loop pisa sin patinar (a ojo)
// Por asiento (la postura de grabadora.js: 1 silla, 2 suelo, 3 puf, 4 sofá, 5 suelo con las piernas estiradas):
// altura de la cadera (null: la de la animación), cuánto se estiran las piernas, cuánto suben las rodillas
// (grados: los muslos giran hacia arriba y los pies quedan en el suelo) y si lleva silla (el sofá y el puf ya
// están en la sala).
const ASIENTOS = { 1: { cadera: null, estira: 0, rodillas: 0, silla: true }, 2: { cadera: 0.14, estira: 0, rodillas: 37, silla: false },
  3: { cadera: 0.3, estira: 0, rodillas: 22, silla: false }, 4: { cadera: null, estira: 0, rodillas: 0, silla: false },
  5: { cadera: 0.14, estira: 1, rodillas: 0, silla: false } };
const CLIPS = { quieto: "Idle_Loop", anda: "Walk_Loop", sentado: "Sitting_Idle_Loop", sienta: "Sitting_Enter", levanta: "Sitting_Exit" };

const lienzo = document.createElement("canvas");
lienzo.id = "cuerpos";
lienzo.style.cssText = "position:absolute;inset:0;width:100%;height:100%;pointer-events:none";
document.getElementById("lienzo").after(lienzo);

const renderer = new THREE.WebGLRenderer({ canvas: lienzo, alpha: true, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
const escena = new THREE.Scene();
const camara = new THREE.PerspectiveCamera(40, 16 / 9, 0.1, 80);
camara.matrixAutoUpdate = false;

// Luz de sala: cielo frío desde arriba, el suelo devuelve poco, y una luz de lado para que se lean los volúmenes.
const cielo = new THREE.HemisphereLight(0xe8eef3, 0x2a2d31, 2.2);
cielo.position.set(0, 0, 1);
escena.add(cielo);
const sol = new THREE.DirectionalLight(0xfff4e6, 2.4);
sol.position.set(-3, 2, 6);
escena.add(sol);
const contra = new THREE.DirectionalLight(0xaaf0e1, 1.1);           // un filo de luz turquesa, el color de la sala
contra.position.set(8, 9, 3);
escena.add(contra);

// Sombra de contacto: un círculo difuminado en el suelo bajo cada uno.
const sombraTex = (() => {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const g = c.getContext("2d"), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "rgba(0,0,0,0.55)"); r.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
})();
const sombraGeo = new THREE.PlaneGeometry(0.9, 0.9);

let modelos = [], clips = {}, listo = false;
const gente = new Map();
const hash = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
const entre = (v, a, b) => Math.min(b, Math.max(a, v));
const suave = (a, b, v) => { const t = entre((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// La cámara de la Imou: los mismos ejes que vistaCamara() de escena.js, en el lienzo de la página.
function ponerCamara(cal, w, h) {
  const p = cal.parametros, GR = Math.PI / 180, r = p.rumbo * GR, pi = p.picado * GR, g = p.giro * GR;
  const fw = new THREE.Vector3(Math.cos(pi) * Math.cos(r), Math.cos(pi) * Math.sin(r), -Math.sin(pi));
  const der0 = new THREE.Vector3(fw.y, -fw.x, 0).normalize();
  const aba0 = new THREE.Vector3().crossVectors(fw, der0);
  const der = der0.clone().multiplyScalar(Math.cos(g)).addScaledVector(aba0, Math.sin(g));
  const aba = der0.clone().multiplyScalar(-Math.sin(g)).addScaledVector(aba0, Math.cos(g));
  const k = Math.max(w / cal.ancho, h / cal.alto) * p.f;
  camara.fov = (2 * Math.atan(h / 2 / k) * 180) / Math.PI;
  camara.aspect = w / h;
  camara.updateProjectionMatrix();
  camara.matrixWorld.makeBasis(der, aba.clone().negate(), fw.clone().negate()).setPosition(p.x, p.y, p.z);
  camara.matrixWorldInverse.copy(camara.matrixWorld).invert();
}

async function cargar() {
  const ld = new GLTFLoader();
  const [cal, anim, ...cuerpos] = await Promise.all([
    fetch("/api/calibracion").then((r) => r.json()),
    ld.loadAsync("/modelos/anim.glb"),
    ld.loadAsync("/modelos/Superhero_Male_FullBody.gltf"),
    ld.loadAsync("/modelos/Superhero_Female_FullBody.gltf"),
  ]);
  for (const c of anim.animations) clips[c.name] = c;
  modelos = cuerpos.map((g) => g.scene);
  const { w, h } = medidas();
  renderer.setSize(w, h, false);
  ponerCamara(cal, w, h);
  listo = true;
}

// Ropa de diciembre: cada vértice se pinta según el hueso que más lo mueve (camiseta o jersey, pantalón,
// zapatos, piel y pelo). No hay ropa modelada: es el mismo cuerpo con colores, para que no salgan desnudos.
const ARRIBA = ["#1f2a3a", "#2b2f33", "#e6e3dc", "#3c4a3a", "#6b2f2f", "#8a8f94", "#141516", "#c9b79c", "#2e4a6b", "#56606b"];
const ABAJO = ["#2c3e57", "#1b1c1e", "#3a4c66", "#c8b896", "#4a4d52", "#23314a"];
const PIES = ["#f0eeea", "#1a1a1a", "#e8e4dc", "#2a2a2c"];
const PIEL = ["#e9c6a8", "#d9ae8c", "#c08f6c", "#f1d3bb", "#a87552"];
const PELO = ["#2a1d15", "#15110e", "#5a3e26", "#8a6a3f", "#3a2a1e"];
function zona(hueso, y, z) {
  if (/^(Head|neck)/.test(hueso)) return y > 1.74 || (y > 1.56 && z < 0.0) ? "pelo" : "piel";
  if (/^(hand|index|middle|pinky|ring|thumb)/.test(hueso)) return "piel";
  if (/^(foot|ball)/.test(hueso)) return "pies";
  if (/^(pelvis|thigh|calf)/.test(hueso)) return "abajo";
  return "arriba";
}
function vestir(malla, h, ropa) {
  const g = malla.geometry.clone(), pos = g.attributes.position, si = g.attributes.skinIndex, sw = g.attributes.skinWeight;
  const huesos = malla.skeleton.bones.map((b) => b.name), col = new Float32Array(pos.count * 3);
  const pal = { arriba: ARRIBA[h % ARRIBA.length], abajo: ABAJO[(h >>> 4) % ABAJO.length], pies: PIES[(h >>> 8) % PIES.length],
    piel: PIEL[(h >>> 12) % PIEL.length], pelo: PELO[(h >>> 16) % PELO.length] };
  if (ropa) { pal.arriba = ropa[0]; pal.abajo = ropa[1]; }
  const c = {};
  for (const k in pal) c[k] = new THREE.Color(pal[k]);
  for (let i = 0; i < pos.count; i++) {
    let m = 0, b = 0;
    for (let j = 0; j < 4; j++) { const w = sw.getComponent(i, j); if (w > m) { m = w; b = si.getComponent(i, j); } }
    const k = c[zona(huesos[b], pos.getY(i), pos.getZ(i))];
    col[i * 3] = k.r; col[i * 3 + 1] = k.g; col[i * 3 + 2] = k.b;
  }
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  malla.geometry = g;
}

// Una silla de oficina sencilla, para quien se sienta en una silla (en el suelo, nada).
const sillaMat = new THREE.MeshStandardMaterial({ color: 0x1d1f22, roughness: 0.7, transparent: true });
function silla() {
  const s = new THREE.Group(), caja = (w, d, h, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, h), sillaMat); m.position.set(x, y, z); s.add(m); };
  caja(0.46, 0.44, 0.07, 0, 0, 0.45); caja(0.44, 0.06, 0.48, 0, 0.24, 0.74); caja(0.05, 0.05, 0.38, 0, 0, 0.24);
  for (let i = 0; i < 5; i++) { const an = (i / 5) * Math.PI * 2, m = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.04, 0.03), sillaMat); m.position.set(Math.cos(an) * 0.15, Math.sin(an) * 0.15, 0.05); m.rotation.z = an; s.add(m); }
  return s;
}

// Una persona: el cuerpo vestido, con su mezclador de animaciones.
function nueva(a) {
  const h = hash("c" + a.pista), base = modelos[h % modelos.length];
  const cuerpo = SkeletonUtils.clone(base);
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, metalness: 0, transparent: true });
  let pelvis = null;
  cuerpo.traverse((o) => {
    if (o.isMesh) { if (/^Face/.test(o.name) || /Eye/.test(o.name)) o.visible = false; else { vestir(o, h, a.ropa); o.material = mat; } o.frustumCulled = false; }
    if (o.isBone && o.name === "pelvis") pelvis = o;
  });
  const gemelos = ["calf_l", "calf_r", "foot_l", "foot_r"].map((n) => cuerpo.getObjectByName(n)).filter(Boolean);
  const muslos = ["thigh_l", "thigh_r"].map((n) => cuerpo.getObjectByName(n)).filter(Boolean);
  const reposo = gemelos.map((b) => b.quaternion.clone());
  const giro = new THREE.Group(), fuera = new THREE.Group();
  cuerpo.rotation.x = Math.PI / 2;                    // el modelo tiene Y arriba; la sala, Z
  giro.add(cuerpo); fuera.add(giro);
  const sombra = new THREE.Mesh(sombraGeo, new THREE.MeshBasicMaterial({ map: sombraTex, transparent: true, depthWrite: false }));
  sombra.position.z = 0.005;
  const asiento = silla();
  escena.add(fuera, sombra, asiento);
  const mezcla = new THREE.AnimationMixer(cuerpo), acc = {};
  for (const [k, n] of Object.entries(CLIPS)) {
    const x = mezcla.clipAction(clips[n]);
    if (k === "sienta" || k === "levanta") { x.setLoop(THREE.LoopOnce); x.clampWhenFinished = true; }
    x.play(); x.setEffectiveWeight(0); acc[k] = x;
  }
  acc.quieto.time = ((h >>> 5) % 100) / 100 * clips[CLIPS.quieto].duration;      // que no respiren todos a la vez
  acc.sentado.time = ((h >>> 9) % 100) / 100 * clips[CLIPS.sentado].duration;
  const sentado = a.p > 0;
  const c = { cuerpo, giro, fuera, sombra, asiento, mat, mezcla, acc, pelvis, gemelos, muslos, reposo, estado: sentado ? "sentado" : "pie", asiento_: ASIENTOS[a.p] || ASIENTOS[1],
    peso: { quieto: sentado ? 0 : 1, anda: 0, sentado: sentado ? 1 : 0, sienta: 0, levanta: 0 } };
  return c;
}

function quitar(c) { escena.remove(c.fuera, c.sombra, c.asiento); c.mat.dispose(); c.sombra.material.dispose(); }

// Un paso de dt para una persona: qué animación toca, cuánto pesa cada una y dónde se pone el cuerpo.
function mover(c, a, dt) {
  const quiere = a.p > 0;
  if (a.p > 0) c.asiento_ = ASIENTOS[a.p] || ASIENTOS[1];
  if (c.estado === "pie" && quiere) { c.estado = "sienta"; c.acc.sienta.reset().play(); }
  else if (c.estado === "sentado" && !quiere) { c.estado = "levanta"; c.acc.levanta.reset().play(); }
  else if (c.estado === "sienta" && c.acc.sienta.time >= clips[CLIPS.sienta].duration - 0.05) c.estado = quiere ? "sentado" : "levanta";
  else if (c.estado === "levanta" && c.acc.levanta.time >= clips[CLIPS.levanta].duration - 0.05) c.estado = quiere ? "sienta" : "pie";
  if (c.estado === "levanta" && c.acc.levanta.time === 0 && !c.acc.levanta.isRunning()) c.acc.levanta.reset().play();
  if (c.estado === "sienta" && c.acc.sienta.time === 0 && !c.acc.sienta.isRunning()) c.acc.sienta.reset().play();

  const anda = c.estado === "pie" ? suave(0.12, 0.55, a.vel || 0) : 0;
  const meta = { quieto: c.estado === "pie" ? 1 - anda : 0, anda, sentado: c.estado === "sentado" ? 1 : 0,
    sienta: c.estado === "sienta" ? 1 : 0, levanta: c.estado === "levanta" ? 1 : 0 };
  for (const k in meta) {
    c.peso[k] += entre(meta[k] - c.peso[k], -dt / 0.25, dt / 0.25);
    c.acc[k].setEffectiveWeight(c.peso[k]);
  }
  c.acc.anda.timeScale = entre((a.vel || 0) / ANDAR, 0.4, 1.8);
  c.mezcla.update(dt);

  // Sentado en el suelo: las piernas estiradas hacia delante (sin silla debajo) y la cadera a ras de suelo.
  const bajo = c.peso.sentado + c.peso.sienta * suave(0.3, 0.9, c.acc.sienta.time / clips[CLIPS.sienta].duration)
    + c.peso.levanta * (1 - suave(0.1, 0.7, c.acc.levanta.time / clips[CLIPS.levanta].duration));
  const A_ = c.asiento_, enSuelo = A_.cadera != null ? entre(bajo, 0, 1) : 0;
  if (enSuelo > 0 && A_.estira > 0) c.gemelos.forEach((b, i) => b.quaternion.slerp(c.reposo[i], enSuelo * A_.estira));

  c.giro.rotation.z = a.ang + Math.PI / 2;
  c.fuera.position.set(0, 0, 0);
  c.fuera.updateMatrixWorld(true);
  // Rodillas arriba: cada muslo gira hacia arriba sobre el eje de las caderas (en el mundo), y la pierna con él.
  if (enSuelo > 0 && A_.rodillas) {
    const eje = new THREE.Vector3(Math.sin(a.ang), -Math.cos(a.ang), 0), giroQ = new THREE.Quaternion().setFromAxisAngle(eje, (A_.rodillas * Math.PI / 180) * enSuelo);
    for (const m of c.muslos) {
      const qm = m.getWorldQuaternion(new THREE.Quaternion()), qp = m.parent.getWorldQuaternion(new THREE.Quaternion());
      m.quaternion.copy(qp.invert().multiply(giroQ.clone().multiply(qm)));
    }
    c.fuera.updateMatrixWorld(true);
  }
  const p = c.pelvis.getWorldPosition(new THREE.Vector3());
  const caer = enSuelo * Math.max(0, p.z - (A_.cadera ?? p.z));
  c.fuera.position.set(a.x - p.x, a.y - p.y, -caer);           // la cadera, donde dice la pista
  c.sombra.position.set(a.x, a.y, 0.005);
  // La silla, bajo la cadera mientras está sentado (o sentándose) en una silla, mirando a donde mira él.
  const enSilla = !A_.silla ? 0 : entre(c.peso.sentado + c.peso.sienta + c.peso.levanta, 0, 1);
  c.asiento.visible = enSilla > 0.02;
  if (c.asiento.visible) {
    if (!c.sitioSilla || c.peso.sentado > 0.9) c.sitioSilla = [a.x, a.y, a.ang];
    const [sx, sy, sa] = c.sitioSilla;
    c.asiento.position.set(sx - Math.cos(sa) * 0.05, sy - Math.sin(sa) * 0.05, Math.min(0, p.z - 0.05 - 0.5));
    c.asiento.rotation.z = sa + Math.PI / 2;
  } else c.sitioSilla = null;
  c.mat.opacity = a.alfa; c.sombra.material.opacity = a.alfa;
}

// Lo llama grabadora.js en cada fotograma, después de pintar la sala.
function pintar(lista, dt) {
  if (!listo) return;
  const vistos = new Set();
  for (const a of lista) {
    if (a.alfa <= 0.01) continue;
    vistos.add(a);
    let c = gente.get(a);
    if (!c) { c = nueva(a); gente.set(a, c); }
    mover(c, a, dt);
  }
  for (const [a, c] of gente) if (!vistos.has(a)) { quitar(c); gente.delete(a); }
  renderer.render(escena, camara);
}

window.CUERPOS = { pintar, listo: () => listo };
cargar();
