import * as THREE from 'three';
import { crearPieza, textura } from './pieza.js';

const { gsap, ScrollTrigger, Lenis } = window;
gsap.registerPlugin(ScrollTrigger);
const $ = s => document.querySelector(s);
const WHATSAPP = '59168093701';
const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
const movil = matchMedia('(max-width:820px)');

// ------------------------------------------------------------- datos
const SERVICIOS = {
  corte: { nombre: 'Corte', precio: 50, min: 40, util: 'Máquina', incluye: 'Lavado y peinado', texto: 'Degradado, clásico o a tijera. Conversamos primero, cortamos después.' },
  perfilado: { nombre: 'Perfilado', precio: 25, min: 20, util: 'Patillera', incluye: 'Patillas, nuca y cejas', texto: 'Contornos definidos en barba, patillas y nuca. Ideal entre un corte y el siguiente.' },
  afeitado: { nombre: 'Afeitado', precio: 40, min: 30, util: 'Navaja', incluye: 'Toalla caliente y bálsamo', texto: 'Espuma tibia, toalla caliente y navaja con hoja nueva para cada cliente.' },
  completo: { nombre: 'Corte y afeitado', precio: 80, min: 65 },
  nino: { nombre: 'Corte de niño', precio: 35, min: 30 }
};
const elegido = { serv: 'corte', dia: null, hora: null };

// ------------------------------------------------------ scroll suave
let lenis;
if (!quieto) {
  lenis = new Lenis({ anchors: true });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.add(t => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
}
let previo = 0;
addEventListener('scroll', () => {
  const y = scrollY;
  if (Math.abs(y - previo) > 6) { $('.barra').classList.toggle('oculta', y > previo && y > 200); previo = y; }
}, { passive: true });

// --------------------------------------------------------- formulario
const ficha = (grupo, valor, texto, marcado) => `<label><input type="radio" name="${grupo}" value="${valor}" ${marcado ? 'checked' : ''}><span>${texto}</span></label>`;
$('#f-serv').innerHTML = Object.entries(SERVICIOS).map(([k, s]) => ficha('serv', k, s.nombre, k === 'corte')).join('');
$('#carta').innerHTML = Object.entries(SERVICIOS).map(([k, s]) => `<li><a href="#reserva" data-serv="${k}">${s.nombre}<small>${s.min} min</small><b>${s.precio} Bs</b></a></li>`).join('');

const dias = [];
for (let d = new Date(), i = 0; dias.length < 6; i++) {
  const f = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i);
  if (f.getDay() === 0 || (i === 0 && d.getHours() >= 19)) continue;       // domingo cerrado
  const t = f.toLocaleDateString('es', { weekday: 'long', day: 'numeric', month: 'long' }).replace(',', '');
  dias.push({ t, corto: i === 0 ? 'Hoy' : i === 1 ? 'Mañana' : f.toLocaleDateString('es', { weekday: 'short', day: 'numeric' }).replace(',', ''), hoy: i === 0 });
}
$('#f-dia').innerHTML = dias.map((d, i) => ficha('dia', i, d.corto, i === 0)).join('');
elegido.dia = 0;
function horas() {
  const desde = dias[elegido.dia].hoy ? new Date().getHours() + 1 : 10;
  const lista = []; for (let h = Math.max(10, desde); h < 20; h++) lista.push(`${h}:00`);
  if (!lista.includes(elegido.hora)) elegido.hora = lista[0];
  $('#f-hora').innerHTML = lista.map(h => ficha('hora', h, h, h === elegido.hora)).join('');
}
function resumen() {
  const s = SERVICIOS[elegido.serv];
  $('#resumen').textContent = `${s.nombre}, ${dias[elegido.dia].t} a las ${elegido.hora}. ${s.precio} Bs`;
}
function pedir(serv) { elegido.serv = serv; $(`#f-serv [value=${serv}]`).checked = true; resumen(); }
horas(); resumen();
$('#form').addEventListener('change', e => {
  elegido[e.target.name] = e.target.name === 'dia' ? +e.target.value : e.target.value;
  if (e.target.name === 'dia') horas();
  resumen();
});
$('#form').addEventListener('submit', e => {
  e.preventDefault();
  const s = SERVICIOS[elegido.serv];
  const msj = `Hola, quiero reservar: ${s.nombre} (${s.precio} Bs), ${dias[elegido.dia].t} a las ${elegido.hora}.`;
  open(`https://wa.me/${WHATSAPP}?text=${encodeURIComponent(msj)}`, '_blank', 'noopener');
});
$('#carta').addEventListener('click', e => { const a = e.target.closest('[data-serv]'); if (a) pedir(a.dataset.serv); });
new IntersectionObserver(([e]) => $('.poste').classList.toggle('gira', e.isIntersecting)).observe($('.poste'));

// ---------------------------------------------------------- pestañas
let activo = 'corte';
const pestanas = [...document.querySelectorAll('[role=tab]')];
function mostrar(k, animar = true) {
  activo = k; const s = SERVICIOS[k];
  pestanas.forEach(t => { const si = t.dataset.s === k; t.setAttribute('aria-selected', si); t.tabIndex = si ? 0 : -1; });
  $('#panel').setAttribute('aria-labelledby', 't-' + k);
  $('#p-texto').textContent = s.texto; $('#p-util').textContent = s.util; $('#p-dura').textContent = s.min + ' min';
  $('#p-incl').textContent = s.incluye; $('#p-precio').textContent = s.precio; $('#p-ir').textContent = 'Reservar ' + s.nombre.toLowerCase();
  if (animar && !quieto) gsap.fromTo('#panel > *', { opacity: 0, y: 8 }, { opacity: 1, y: 0, duration: .28, stagger: .03, ease: 'power3.out', overwrite: true });
}
pestanas.forEach((t, i) => {
  t.addEventListener('click', () => mostrar(t.dataset.s));
  t.addEventListener('keydown', e => {
    const p = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!p) return;
    const n = pestanas[(i + p + 3) % 3]; n.focus(); mostrar(n.dataset.s);
  });
});
$('#p-ir').addEventListener('click', () => pedir(activo));
mostrar('corte', false);

// ------------------------------------------------- animación con scroll
const zoom = { v: 0 };
if (!quieto) {
  gsap.timeline({ scrollTrigger: { trigger: '.pista', start: 'top top', end: 'bottom bottom', scrub: true } })
    .to(zoom, { v: 1, duration: .8, ease: 'power2.inOut' }, 0)
    .to('.respaldo', { x: () => movil.matches ? 0 : innerWidth * .24, y: () => innerHeight * (movil.matches ? .1 : .5), scale: 1.7, rotation: -14, duration: .8, ease: 'power2.inOut' }, 0)   // solo se ve sin 3D
    .to('.frente', { autoAlpha: 0, y: -16, duration: .16 }, 0)
    .to('.palabra', { yPercent: -24, scale: 1.14, opacity: 0, duration: .45 }, 0)
    .to('.resplandor', { xPercent: 16, scale: 1.2, duration: .8 }, 0)
    .fromTo('.macro', { autoAlpha: 0, y: 26 }, { autoAlpha: 1, y: 0, duration: .24, ease: 'power2.out' }, .56)
    .to({}, { duration: .2 });

  // La navaja cruza la pantalla y el panel rojo se abre por la línea del corte.
  const nav = $('.navaja'), corte = { t: 0 }, linea = $('.linea');
  const mover = () => {
    const W = innerWidth, H = innerHeight, w = nav.offsetWidth, h = nav.offsetHeight, t = corte.t;
    // La punta de la hoja (72 % del ancho, 8 % del alto) va sobre la diagonal.
    const x = W * (-.45 + 1.95 * t), y = H * (.72 - .44 * x / W);
    nav.style.transform = `translate(${x - w * .55}px,${y - h * .32}px) rotate(${38 - 14 * t}deg)`;
    const q = Math.max(0, Math.min(100, x / W * 100)), yq = 72 - .44 * q;
    linea.style.clipPath = `polygon(0 71.75%,${q}% ${yq - .25}%,${q}% ${yq + .25}%,0 72.25%)`;
  };
  gsap.timeline({ scrollTrigger: { trigger: '.tajo', start: 'top top', end: 'bottom bottom', scrub: true, onRefresh: mover } })
    .to(corte, { t: 1, duration: .5, ease: 'none', onUpdate: mover }, 0)
    .to('.hoja.a', { yPercent: -82, duration: .38, ease: 'power2.in' }, .4)
    .to('.hoja.b', { yPercent: 82, duration: .38, ease: 'power2.in' }, .4)
    .to(linea, { opacity: 0, duration: .08 }, .42)
    .to({}, { duration: .16 });
  mover();
}

// ------------------------------------------------------------- 3D
const puntero = { x: 0, y: 0 }, suave = { x: 0, y: 0 };
addEventListener('pointermove', e => {
  if (e.pointerType === 'touch') return;
  puntero.x = e.clientX / innerWidth * 2 - 1; puntero.y = -(e.clientY / innerHeight * 2 - 1);
}, { passive: true });

function escena3D(lienzo) {
  const r = new THREE.WebGLRenderer({ canvas: lienzo, alpha: true, antialias: true });
  r.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  const e = new THREE.Scene(), c = new THREE.PerspectiveCamera(24, 1, .1, 20);
  c.position.z = 1 / (2 * Math.tan(THREE.MathUtils.degToRad(12)));     // alto visible = 1 unidad
  let visible = true;
  new IntersectionObserver(([x]) => visible = x.isIntersecting).observe(lienzo);
  const medir = () => { const w = lienzo.clientWidth, h = lienzo.clientHeight; r.setSize(w, h, false); c.aspect = w / h; c.updateProjectionMatrix(); };
  new ResizeObserver(medir).observe(lienzo); medir();
  return { r, e, c, get visible() { return visible; } };
}
const mezclar = THREE.MathUtils.lerp;

async function iniciar() {
  const [rojo, dMaq, crema, dPat, azul, dNav] = await Promise.all([
    textura('img/maquina-rojo.webp', true), textura('img/maquina-datos.webp'),
    textura('img/patillera-crema.webp', true), textura('img/patillera-datos.webp'),
    textura('img/navaja-azul.webp', true), textura('img/navaja-datos.webp')
  ]);
  const portada = escena3D($('#lienzo')), maq = crearPieza(rojo, dMaq);
  portada.e.add(maq);

  // Pelitos cortados que caen despacio detrás y delante de la máquina.
  const N = quieto ? 0 : 46, pelos = [], tubo = new THREE.TorusGeometry(.012, .0007, 4, 12, 2.2);
  const nube = new THREE.InstancedMesh(tubo, new THREE.MeshBasicMaterial({ color: 0xd9c3a8, transparent: true, opacity: .5, depthWrite: false }), Math.max(1, N));
  nube.count = N; nube.renderOrder = 1; nube.frustumCulled = false; portada.e.add(nube);
  for (let i = 0; i < N; i++) pelos.push({ x: Math.random() * 2 - 1, y: Math.random() * 1.3 - .65, z: Math.random() * .8 - .5, v: .02 + Math.random() * .035, g: Math.random() * 6, s: .6 + Math.random() });
  const obj = new THREE.Object3D();

  // Cambio de color
  const guardadas = { rojo }, detalles = {}; let pedido = 'rojo', animando;
  // El primer plano se descarga recién cuando empiezas a bajar.
  let detalleDe = null;
  async function cargarDetalle() {
    const k = pedido; if (detalleDe === k) return; detalleDe = k;
    try {
      const t = await (detalles[k] ??= textura(`img/maquina-${k}_detalle.webp`, true));
      if (pedido !== k) return;
      portada.r.initTexture(t); maq.u.detalle.value = t;
      gsap.to(maq.u.nivel, { value: 1, duration: .3, delay: animando ? .7 : 0, overwrite: true });
    } catch { delete detalles[k]; }                                          // sin primer plano queda la foto normal
  }
  document.querySelectorAll('[name=color]').forEach(i => i.addEventListener('change', async () => {
    const k = pedido = i.value; document.body.dataset.color = k;
    gsap.killTweensOf(maq.u.nivel); maq.u.nivel.value = 0; detalleDe = null;
    const t = guardadas[k] ??= await textura(`img/maquina-${k}.webp`, true);
    if (pedido !== k) return;
    if (animando) { animando.kill(); maq.u.colorA.value = maq.u.colorB.value; }
    maq.u.colorB.value = t; maq.u.mezcla.value = 0;
    animando = gsap.to(maq.u.mezcla, { value: 1, duration: quieto ? 0 : .7, ease: 'power2.inOut', onComplete() { maq.u.colorA.value = t; maq.u.mezcla.value = 0; animando = null; } });
  }));

  const vitrina = escena3D($('#trio'));
  const trio = [['perfilado', crearPieza(crema, dPat)], ['corte', crearPieza(rojo, dMaq)], ['afeitado', crearPieza(azul, dNav)]];
  trio.forEach(([k, m]) => { vitrina.e.add(m); m.foco = k === activo ? 1 : 0; });

  const entrada = { v: quieto ? 1 : 0 };
  gsap.to(entrada, { v: 1, duration: 1.1, ease: 'expo.out' });
  document.body.classList.add('listo');

  gsap.ticker.add((t, dt) => {
    const k = quieto ? 1 : 1 - Math.exp(-.008 * dt);
    const auto = matchMedia('(hover:none)').matches && !quieto;             // en el celular la luz pasea sola
    const px = auto ? Math.sin(t * .7) * .7 : puntero.x, py = auto ? Math.cos(t * .5) * .4 : puntero.y;
    suave.x += (px - suave.x) * k; suave.y += (py - suave.y) * k;
    const gx = quieto ? 0 : suave.x, gy = quieto ? 0 : suave.y;

    if (portada.visible) {
      const z = zoom.v, a = portada.c.aspect, m = movil.matches;
      const e0 = m ? .60 : .90, e1 = m ? 1.25 : 2.0;
      maq.scale.setScalar(mezclar(e0, e1, z) * mezclar(.92, 1, entrada.v));
      // El zoom termina con la cuchilla a la derecha (o arriba, en el celular).
      maq.position.set(mezclar(0, m ? .06 : a * .235, z), mezclar(m ? .09 : .0, m ? -.17 : -.64, z) + (quieto ? 0 : Math.sin(t * .9) * .006) - (1 - entrada.v) * .06, 0);
      maq.rotation.set(-gy * .16, gx * .30, mezclar(m ? -.24 : -.30, m ? .08 : .12, z));
      if (z > .03 && !animando) cargarDetalle();
      maq.u.relieve.value = mezclar(.34, .09, z);
      maq.u.luz.value.set(gx * a * .6, gy * .6, .75); maq.u.opacidad.value = entrada.v;
      for (let i = 0; i < N; i++) {
        const p = pelos[i]; let y = (p.y - t * p.v) % 1.3; if (y < -.65) y += 1.3;
        obj.position.set(p.x * a * .55 + Math.sin(t * .5 + p.g) * .02, y, p.z); obj.rotation.set(t * .4 + p.g, t * .3 + p.g * 2, p.g); obj.scale.setScalar(p.s); obj.updateMatrix(); nube.setMatrixAt(i, obj.matrix);
      }
      nube.material.opacity = .5 * (1 - z);
      nube.instanceMatrix.needsUpdate = true;
      portada.r.render(portada.e, portada.c);
    }
    if (vitrina.visible) {
      const paso = Math.min(.31, vitrina.c.aspect * .30);
      trio.forEach(([clave, m], i) => {
        m.foco += ((clave === activo ? 1 : 0) - m.foco) * k;
        const f = m.foco, lado = i - 1;
        m.position.set(lado * paso, -.03 + f * .03 + (quieto ? 0 : Math.sin(t * .8 + i * 2) * .005), f * .22 - Math.abs(lado) * .01);
        m.scale.setScalar(mezclar(.66, .80, f) * Math.min(1, vitrina.c.aspect * 1.05));
        m.rotation.set(-gy * .12, gx * .26, -lado * .13); m.renderOrder = f * 10;
        m.u.sombra.value = mezclar(.42, 1, f); m.u.fuerza.value = mezclar(.35, 1, f);
        m.u.luz.value.set(gx * .8, gy * .6, .85);
      });
      vitrina.r.render(vitrina.e, vitrina.c);
    }
  });
}
// Si el navegador no tiene WebGL, quedan las imágenes normales.
iniciar().catch(e => { console.warn('Sin 3D, se usan las imágenes:', e.message); document.body.classList.remove('listo'); });
