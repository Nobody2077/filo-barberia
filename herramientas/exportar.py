"""Pasa los renders PNG a WebP para la web.  py herramientas/exportar.py [carpeta]
En las imágenes de datos rellena los bordes hacia afuera: si el fondo quedara en
negro, el relieve estiraría la silueta."""
import sys, pathlib, numpy as np
from PIL import Image
def suavizar(v, sigma=30):
    x = np.arange(-3 * sigma, 3 * sigma + 1); k = np.exp(-x * x / (2 * sigma * sigma)); k /= k.sum()
    for eje in (0, 1): v = np.apply_along_axis(np.convolve, eje, v, k, "same")
    return v
base = pathlib.Path(__file__).parent.parent
org = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else base / "blender/render"
sal = base / "sitio/img"
for p in sorted(org.glob("*.png")):
    if p.stem == "hoja": continue
    im = Image.open(p).convert("RGBA")
    if p.stem.endswith("_datos"):
        a = np.asarray(im.resize((800, 1200), Image.LANCZOS)).astype(np.float32)
        rgb, ok = a[..., :3].copy(), a[..., 3] > 250
        for _ in range(60):
            s, n = np.zeros_like(rgb), np.zeros(ok.shape, np.float32)
            for eje, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
                m = np.roll(ok, d, eje); s += np.roll(rgb, d, eje) * m[..., None]; n += m
            nuevo = ~ok & (n > 0); rgb[nuevo] = (s[nuevo].T / n[nuevo]).T; ok |= nuevo
        rgb[~ok] = 128
        # La profundidad va muy suavizada y sin contar el fondo (suma con pesos):
        # un salto brusco, por ejemplo entre dientes, ondula los bordes en el zoom.
        peso = (a[..., 3] > 250).astype(np.float32)
        rgb[..., 2] = (suavizar(a[..., 2] * peso) + 1e-4 * 128) / (suavizar(peso) + 1e-4)
        Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).save(sal / (p.stem.split("-")[0].replace("_datos", "") + "-datos.webp"), lossless=True, method=6)  # sin pérdida: son datos, no una foto
    else:
        im.save(sal / (p.stem + ".webp"), quality=86, method=6)
for f in sorted(sal.glob("*.webp")): print(f.name, f.stat().st_size // 1024, "KB")
