# FILO · Barbería

**[Ver la demo en vivo →](https://nobody2077.github.io/filo-barberia/)**

Página de portafolio para una barbería **inventada**. Las herramientas parecen 3D, giran la luz con el puntero y la pantalla se parte con una navaja para mostrar los precios.

![La página en computadora: portada, primer plano, servicios, tajo, precios y reserva](docs/capturas/pc.jpg)

![La página en celular](docs/capturas/celular.jpg)

## Qué hace
- **Portada** con la máquina en tres colores: rojo, crema y azul.
- **Zoom a la cuchilla** al bajar, con un primer plano al doble de resolución.
- **Servicios** con pestañas: corte, perfilado y afeitado, cada uno con su herramienta.
- **Tajo de navaja** que parte la pantalla y descubre los precios.
- **Reserva por WhatsApp** con servicio, día y hora ya escritos en el mensaje.
- Funciona sin WebGL (quedan las imágenes) y respeta «reducir movimiento».

## Cómo verlo
En Windows, con Python instalado: doble clic en `VER.bat`. En otro sistema: `cd sitio && python3 -m http.server 8750` y abrir http://127.0.0.1:8750.

## Cómo está hecho
HTML, CSS y JavaScript, sin compilar. Three.js, GSAP + ScrollTrigger y Lenis van incluidos en `sitio/js/vendor`.

La página no carga un modelo 3D. Blender saca **dos imágenes por pieza**: el color y los «datos» (hacia dónde mira cada punto y qué tan cerca está). Un shader levanta la foto con esos datos y la ilumina en vivo.

| Archivo | Para qué |
|---|---|
| `blender/herramientas.py` | Modela máquina, patillera y navaja, y saca los renders |
| `herramientas/exportar.py` | Pasa los renders a WebP |
| `herramientas/ver.cjs` | Capturas y pruebas con Playwright (`PLAYWRIGHT` = ruta del paquete, si no está instalado) |
| `sitio/js/pieza.js` | Relieve y luz de cada pieza |
| `sitio/js/main.js` | Scroll, tajo, servicios, precios y reserva |

### La cuchilla, antes y después
![Cuchilla vieja y cuchilla nueva](docs/capturas/cuchilla.jpg)

Un metal parece real por lo que refleja: dientes redondeados, bordes con bisel, acero rayado y franjas de luz angostas que solo tocan el acero.

## Avisos
Marca, precios y horarios son de ejemplo. Letra: Archivo, licencia OFL.
