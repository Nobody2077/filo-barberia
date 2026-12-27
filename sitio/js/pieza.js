// Una «pieza» es una foto con relieve: un plano muy subdividido que usa
// dos imágenes hechas en Blender:
//   · color: el render, con fondo transparente
//   · datos: R,G = hacia dónde mira cada punto (normal), B = qué tan cerca está
import * as THREE from 'three';

const rot = new THREE.Matrix4();
const cargador = new THREE.TextureLoader();
export function textura(url, esColor) {
  return cargador.loadAsync(url).then(t => {
    t.colorSpace = esColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.anisotropy = 8;
    return t;
  });
}

const vertice = /* glsl */`
  uniform sampler2D datos;
  uniform float relieve;
  varying vec2 vUv;
  varying vec3 vPos;
  void main(){
    vUv = uv;
    vec3 p = position;
    // Empuja cada punto hacia la cámara según su profundidad real.
    p.z += (texture2D(datos, uv).b - .5) * relieve;
    vec4 m = modelMatrix * vec4(p, 1.);
    vPos = m.xyz;
    gl_Position = projectionMatrix * viewMatrix * m;
  }`;

const fragmento = /* glsl */`
  uniform sampler2D colorA, colorB, datos, detalle;
  uniform float nivel, mezcla, fuerza, opacidad, sombra;
  uniform vec3 luz;      // posición de la luz que sigue al puntero
  uniform mat3 giro;     // para que las normales giren con la pieza
  varying vec2 vUv;
  varying vec3 vPos;
  void main(){
    // El cambio de color entra como una pasada de abajo hacia arriba.
    float corte = smoothstep(0., .12, mezcla * 1.24 - vUv.y - .06);
    vec4 c = mix(texture2D(colorA, vUv), texture2D(colorB, vUv), corte);
    // Primer plano: mitad de arriba al doble de resolución, solo al acercarse.
    // Se une con la foto normal en una franja suave para que no se note.
    float usa = nivel * smoothstep(.505, .56, vUv.y);
    if (usa > 0.) c = mix(c, texture2D(detalle, vec2(vUv.x, (vUv.y - .5) * 2.)), usa);
    if (c.a < .01) discard;
    vec2 n2 = texture2D(datos, vUv).rg * 2. - 1.;
    vec3 n = normalize(giro * vec3(n2, sqrt(max(.02, 1. - dot(n2, n2)))));
    vec3 l = normalize(luz - vPos);
    vec3 h = normalize(l + normalize(cameraPosition - vPos));
    float difusa = max(dot(n, l), 0.);
    float brillo = pow(max(dot(n, h), 0.), 60.);
    c.rgb *= sombra * (1. - .18 * fuerza + .45 * fuerza * difusa);
    c.rgb += vec3(1., .95, .88) * brillo * .5 * fuerza;
    c.rgb += vec3(1.) * corte * (1. - corte) * 1.6 * step(.001, mezcla) * step(mezcla, .999);
    gl_FragColor = vec4(c.rgb, c.a * opacidad);
    #include <colorspace_fragment>
  }`;

export function crearPieza(color, datos) {
  const u = {
    colorA: { value: color }, colorB: { value: color }, datos: { value: datos },
    detalle: { value: color }, nivel: { value: 0 },
    mezcla: { value: 0 }, relieve: { value: .34 }, fuerza: { value: 1 }, opacidad: { value: 1 }, sombra: { value: 1 },
    luz: { value: new THREE.Vector3(0, 0, 1.4) }, giro: { value: new THREE.Matrix3() }
  };
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(2 / 3, 1, 160, 240),
    new THREE.ShaderMaterial({ uniforms: u, vertexShader: vertice, fragmentShader: fragmento, transparent: true, depthWrite: false })
  );
  m.onBeforeRender = () => u.giro.value.setFromMatrix4(rot.extractRotation(m.matrixWorld));
  m.u = u;
  return m;
}
