"""FILO · modela y renderiza las tres herramientas de la barbería.

blender.exe -b -t 5 --python blender/herramientas.py -- PIEZA COLOR ALTO MUESTRAS SALIDA [datos]
  PIEZA: maquina | patillera | navaja      COLOR: rojo | crema | azul
Con «datos» saca además SALIDA_datos.png: R,G = hacia dónde mira la superficie
(normales) y B = profundidad. La página los usa para iluminar y dar relieve.
Ejes: X ancho, Z alto, el frente mira a -Y. 1 unidad = 10 cm aprox.
"""
import bpy, math, sys, os
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]
PIEZA, COLOR, ALTO, MUESTRAS, SALIDA = A[0], A[1], int(A[2]), int(A[3]), os.path.abspath(A[4])
R = math.radians
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
raiz = bpy.data.objects.new("raiz", None); esc.collection.objects.link(raiz)

def mat(n, c, metal=0, rug=.4, **e):
    m = bpy.data.materials.new(n); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*c, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rug
    for k, v in e.items(): p.inputs[k.replace("_", " ")].default_value = (*v, 1) if isinstance(v, tuple) else v
    return m

COL = {"rojo": (.50, .012, .014), "crema": (.74, .64, .47), "azul": (.012, .045, .20)}
laca = mat("laca", COL[COLOR], 0, .36, Coat_Weight=1.0, Coat_Roughness=.07)
cromo = mat("cromo", (.78, .78, .80), 1, .13)
acero = mat("acero", (.40, .405, .42), 1, .27)
acero_osc = mat("acero_osc", (.07, .072, .08), 1, .32)
pulido = mat("pulido", (.60, .605, .62), 1, .17)
def rayar(m, rug, eje, fuerza):
    """Rayado fino del rectificado: ruido estirado que cambia el pulido y el relieve."""
    n, l = m.node_tree.nodes, m.node_tree.links; p = n["Principled BSDF"]
    co, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = eje
    ru = n.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 1; ru.inputs["Detail"].default_value = 6
    ra = n.new("ShaderNodeMapRange"); ra.inputs[1].default_value = .3; ra.inputs[2].default_value = .7
    ra.inputs[3].default_value, ra.inputs[4].default_value = rug
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = fuerza; bu.inputs["Distance"].default_value = .002
    l.new(co.outputs["Object"], mp.inputs[0]); l.new(mp.outputs[0], ru.inputs["Vector"]); l.new(ru.outputs[0], ra.inputs[0])
    l.new(ra.outputs[0], p.inputs["Roughness"]); l.new(ru.outputs[0], bu.inputs["Height"]); l.new(bu.outputs[0], p.inputs["Normal"])
rayar(acero, (.24, .33), (900, 900, 7), .025)
rayar(pulido, (.13, .20), (40, 40, 14), .01)
negro = mat("negro", (.012, .012, .014), 0, .42)
marca = mat("marca", (.92, .88, .78) if COLOR != "crema" else (.03, .03, .035), 0, .35)

# Poste de barbero: franjas diagonales blanco / rojo / blanco / azul
poste = mat("poste", (1, 1, 1), 0, .25, Coat_Weight=1.0, Coat_Roughness=.03)
n, l = poste.node_tree.nodes, poste.node_tree.links
geo = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
l.new(geo.outputs["Object"], sep.inputs[0])
def op(o, a, b):
    k = n.new("ShaderNodeMath"); k.operation = o
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): k.inputs[i].default_value = v
        else: l.new(v, k.inputs[i])
    return k.outputs[0]
f = op("FRACT", op("MULTIPLY", op("ADD", sep.outputs["Z"], op("MULTIPLY", sep.outputs["X"], 1.1)), 3.1), 0)
ra = n.new("ShaderNodeValToRGB"); ra.color_ramp.interpolation = "CONSTANT"
cr = ra.color_ramp.elements
cr[0].position = 0; cr[0].color = (.9, .87, .8, 1); cr[1].position = .25; cr[1].color = (.55, .01, .012, 1)
for pos, c in ((.5, (.9, .87, .8, 1)), (.75, (.012, .045, .24, 1))): cr.new(pos).color = c
l.new(f, ra.inputs[0]); pp = n["Principled BSDF"]
l.new(ra.outputs[0], pp.inputs["Base Color"]); l.new(ra.outputs[0], pp.inputs["Emission Color"])
pp.inputs["Emission Strength"].default_value = .22

def poner(o, m, suave=35):
    o.parent = raiz
    if m: o.data.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    if suave: bpy.ops.object.shade_smooth_by_angle(angle=R(suave))
    return o
def malla(nom, v, c, m, suave=35):
    me = bpy.data.meshes.new(nom); me.from_pydata(v, [], c); me.validate(); me.update()
    o = bpy.data.objects.new(nom, me); esc.collection.objects.link(o); return poner(o, m, suave)
def caja(d, p, m, b=.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=rot); o = bpy.context.active_object
    o.scale = d; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    k = o.modifiers.new("b", "BEVEL"); k.width = b; k.segments = 4; return poner(o, m)
def cil(r, h, p, m, rot=(0, 0, 0), b=.008, lados=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=p, rotation=rot, vertices=lados)
    o = bpy.context.active_object; k = o.modifiers.new("b", "BEVEL"); k.width = b; k.segments = 3
    k.limit_method = "ANGLE"; return poner(o, m)
def tubo(pts, r, m, cerrado=False):
    c = bpy.data.curves.new("tubo", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6
    s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = cerrado
    for q, co in zip(s.points, pts): q.co = (*co, 1)
    o = bpy.data.objects.new("tubo", c); esc.collection.objects.link(o); o.parent = raiz; c.materials.append(m); return o
def texto(t, tam, p, m, ext=.02, rot=(R(90), 0, 0)):
    c = bpy.data.curves.new(t, "FONT"); c.body = t; c.size = tam; c.extrude = ext; c.align_x = c.align_y = "CENTER"
    c.font = bpy.data.fonts.load("C:/Windows/Fonts/ariblk.ttf"); c.space_character = 1.08
    o = bpy.data.objects.new(t, c); esc.collection.objects.link(o); o.location = p; o.rotation_euler = rot
    o.parent = raiz; c.materials.append(m)

def cuerpo(perfil, m, exp=2.7, estrias=None, N=192, M=220):
    """Une anillos (superelipses) de abajo hacia arriba. perfil: (z, medio ancho, medio fondo)."""
    z, w, d = map(np.array, zip(*perfil)); zz = np.linspace(z[0], z[-1], M)
    def suav(v):
        e = np.pad(np.interp(zz, z, v), 14, mode="edge"); k = np.hanning(29); return np.convolve(e, k / k.sum(), "valid")
    ww, dd = suav(w), suav(d)
    rb = .10                                             # punta de abajo redondeada
    t = np.clip((zz - z[0]) / rb, 0, 1); red = .62 + .38 * np.sqrt(1 - (1 - t) ** 2); ww, dd = ww * red, dd * red
    v, c = [], []
    for i in range(M):
        for j in range(N):
            a = 2 * math.pi * j / N; ca, sa = math.cos(a), math.sin(a); g = 1
            if estrias:                                  # surcos horizontales de agarre, solo en los lados
                z0, z1, paso, amp = estrias
                if z0 < zz[i] < z1:
                    vent = math.sin(math.pi * (zz[i] - z0) / (z1 - z0)) ** .4
                    g -= amp * vent * (abs(ca) ** 3) * (.5 - .5 * math.cos(2 * math.pi * (zz[i] - z0) / paso))
            v.append((g * ww[i] * math.copysign(abs(ca) ** (2 / exp), ca), g * dd[i] * math.copysign(abs(sa) ** (2 / exp), sa), zz[i]))
    for i in range(M - 1):
        for j in range(N): c.append((i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j))
    c.append(tuple(range(N))[::-1]); c.append(tuple((M - 1) * N + j for j in range(N)))
    malla("cuerpo", v, c, m, 50)
    return lambda q: float(np.interp(q, zz, dd))
def peine(ancho, z0, z1, y, dientes, m, fino=.27, fondo=.026, inclina=.012, N=20, M=44):
    """Dientes de cuchilla con forma de verdad: sección redondeada, base que se
    abre en U para unirse con el vecino, y punta roma (no una estaca)."""
    v, c = [], []; paso = ancho / dientes
    for i in range(dientes):
        x = -ancho / 2 + paso * (i + .5); k0 = len(v)
        for q in range(M + 1):
            t = q / M; t = 1 - (1 - t) ** 1.5               # más anillos cerca de la punta
            a = paso * (fino * (1 - .45 * t) + (.52 - fino) * max(0, 1 - t / .16) ** 2.2)
            g = fondo * (1 - .55 * t)
            if t > .955: r = math.sqrt(max(0, 1 - ((t - .955) / .045) ** 2)); a *= r; g *= r
            for h in range(N):
                an = 2 * math.pi * h / N
                v.append((x + a * math.cos(an), y + inclina * t + g * math.sin(an), z0 + (z1 - z0) * t))
        for q in range(M):
            for h in range(N): c.append((k0 + q * N + h, k0 + q * N + (h + 1) % N, k0 + (q + 1) * N + (h + 1) % N, k0 + (q + 1) * N + h))
    return malla("dientes", v, c, m, 60)
def perfil_x(ancho, pts, m, b=.006):
    """Estira un perfil (y, z) a lo ancho: sirve para la placa con su rampa rebajada."""
    n_ = len(pts); v = [(x, *q) for x in (-ancho / 2, ancho / 2) for q in pts]
    c = [tuple(range(n_)), tuple(range(2 * n_ - 1, n_ - 1, -1))] + [(k, k + n_, (k + 1) % n_ + n_, (k + 1) % n_) for k in range(n_)]
    o = malla("placa", v, c, m, 25); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")
    k = o.modifiers.new("b", "BEVEL"); k.width = b; k.segments = 4; k.limit_method = "ANGLE"; k.angle_limit = R(15); return o
def cuchilla(ancho, z, alto, y, dientes, esquina, soporte):
    """Cuchilla completa. z = base de los dientes; alto = largo de los dientes."""
    perfil_x(ancho - esquina, [(y + .034, z - .19), (y - .004, z - .19), (y - .004, z - .045), (y + .012, z + .008), (y + .034, z + .008)], acero)
    dentro = ancho - 2 * esquina
    peine(dentro, z - .012, z + alto, y + .012, dientes, pulido)
    for lado in (-1, 1):                                    # dientes anchos que protegen la piel
        o = perfil_x(esquina, [(y + .036, z - .194), (y - .008, z - .194), (y - .008, z + alto * .45), (y + .006, z + alto * .90), (y + .014, z + alto * .95), (y + .036, z + alto * .95)], acero, .010)
        o.location.x = lado * (ancho - esquina) / 2
    # cuchilla móvil: más atrás, oscura, con dientes más cortos
    caja((dentro * .96, .026, .15), (0, y + .078, z - .055), acero_osc, .006)
    peine(dentro * .96, z + .012, z + alto * .70, y + .078, dientes + 3, acero_osc, .27, .013, 0)
    # soporte negro satinado
    caja((soporte, .05, .135), (0, y - .012, z - .125), negro, .014)
def incl(fd, z):
    """Inclina el logo igual que la superficie donde se apoya."""
    return (R(90) + math.atan((fd(z + .05) - fd(z - .05)) / .1), 0, 0)
def ventana(z0, z1, r, y):
    """Ventana en forma de cápsula con el poste girando adentro."""
    def borde(rr, yy):
        return [(rr * math.cos(a), yy, z1 + rr * math.sin(a)) for a in np.linspace(0, math.pi, 32)] + \
               [(rr * math.cos(a), yy, z0 + rr * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 32)]
    b = borde(r, y + .03); malla("fondo", b, [tuple(range(len(b)))], negro, 0)
    tubo(borde(r, y), .022, cromo, True)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=48); o = bpy.context.active_object
    rr = r * .80
    for q in o.data.vertices:
        s = z1 - z0 if q.co.z > 0 else 0
        q.co = Vector((q.co.x * rr, q.co.y * rr * .75, q.co.z * rr + s - (z1 - z0) / 2))
    o.location = (0, y + .035, (z0 + z1) / 2); poner(o, poste, 60)

if PIEZA == "maquina":
    fd = cuerpo([(0, .30, .20), (.15, .325, .24), (.45, .325, .25), (.75, .315, .245), (1.0, .35, .26), (1.25, .435, .26), (1.46, .455, .21)],
                laca, estrias=(.30, .92, .062, .045))
    ventana(.52, .93, .115, -fd(.72) - .002)
    texto("FILO", .125, (0, -fd(1.215) + .008, 1.215), marca, .02, incl(fd, 1.215))
    cil(.082, .06, (0, -fd(.27) - .01, .265), cromo, (R(90), 0, 0), .012)
    for i in range(28):
        a = i * 2 * math.pi / 28; caja((.008, .05, .008), (.083 * math.cos(a), -fd(.27) - .012, .265 + .083 * math.sin(a)), cromo, .002)
    cil(.05, .02, (0, -fd(.27) - .042, .265), negro, (R(90), 0, 0), .006); caja((.008, .01, .035), (0, -fd(.27) - .054, .285), marca, .002)
    caja((.93, .30, .07), (0, 0, 1.485), cromo, .02); caja((.86, .22, .13), (0, .03, 1.565), negro, .02)
    cuchilla(.97, 1.688, .155, -.140, 25, .062, .80)
    for x in (-.30, .30):
        cil(.030, .02, (x, -.180, 1.563), cromo, (R(90), 0, 0), .006); caja((.038, .008, .007), (x, -.191, 1.563), negro, .001, (0, R(35), 0))
    texto("FILO  N.1", .046, (0, -.177, 1.563), marca, .002)
    cil(.085, .13, (-.475, -.03, 1.30), cromo, (0, R(90), 0), .014); cil(.045, .03, (-.55, -.03, 1.30), negro, (0, R(90), 0), .006)
    caja((.055, .115, .44), (-.515, -.05, 1.09), negro, .025, (R(-6), R(5), 0)); caja((.075, .13, .10), (-.532, -.075, .89), cromo, .025, (R(-6), R(5), 0))
    CENTRO, ALT, GIRO = .91, 2.02, 24; raiz.scale = (.86, .92, 1)
elif PIEZA == "patillera":
    fd = cuerpo([(0, .19, .15), (.2, .215, .18), (.7, .20, .175), (1.1, .215, .18), (1.4, .25, .16), (1.52, .25, .14)], laca, 2.4,
                estrias=(.22, .62, .062, .06))
    ventana(.76, 1.02, .078, -fd(.9) - .002); texto("FILO", .085, (0, -fd(1.25) + .008, 1.25), marca, .02, incl(fd, 1.25))
    cil(.058, .05, (0, -fd(.58) - .008, .58), cromo, (R(90), 0, 0), .01); cil(.034, .02, (0, -fd(.58) - .034, .58), negro, (R(90), 0, 0), .005)
    caja((.50, .24, .05), (0, 0, 1.54), cromo, .015); caja((.36, .16, .14), (0, 0, 1.61), negro, .02)
    cuchilla(.74, 1.765, .105, -.100, 31, .034, .50)
    for x in (-.13, .13): cil(.026, .02, (x, -.140, 1.64), cromo, (R(90), 0, 0), .005)
    CENTRO, ALT, GIRO = .93, 2.08, 22
else:
    def hoja():
        X, Z = 160, 40; v, c = [], []; L = 1.08
        for lado in (-1, 1):
            for i in range(X + 1):
                x = L * i / X; u = i / X
                lomo = .135 - .01 * u; filo = -.135 + (.05 * max(0, 1 - u / .10) ** 2)
                if u > .90: q = (u - .90) / .10; lomo -= .15 * (1 - math.sqrt(max(0, 1 - q * q)))
                for j in range(Z + 1):
                    t = j / Z; z = lomo + (filo - lomo) * t
                    g = .030 * (1 - t) ** 2.0 + .0015 + (.007 if t < .10 else 0)   # vaciado cóncavo
                    v.append((x, lado * g, z))
        b = (X + 1) * (Z + 1)
        for s in (0, b):
            for i in range(X):
                for j in range(Z):
                    k = s + i * (Z + 1) + j; q = (k, k + 1, k + Z + 2, k + Z + 1); c.append(q if s else q[::-1])
        return malla("hoja", v, c, acero, 25)
    h = hoja(); h.location = (.20, 0, 0)
    e = caja((.42, .05, .13), (.03, 0, .065), acero, .018); cola = tubo([(-.16 - .22 * t, 0, .065 + .16 * t * t) for t in np.linspace(0, 1, 20)], .030, acero)
    texto("FILO", .10, (.62, -.013, .02), negro, .005)
    grupo = bpy.data.objects.new("g", None); esc.collection.objects.link(grupo); grupo.parent = raiz
    for o in (h, e, cola, bpy.data.objects["FILO"]): o.parent = grupo
    grupo.location = (0, 0, .28); grupo.rotation_euler = (0, R(-74), 0)
    # cachas: dos láminas curvas que abrazan la hoja
    for y in (-.052, .052):
        v, c = [], []; NN = 90; K = 20
        for i in range(NN + 1):
            t = i / NN; cx = .17 * math.sin(math.pi * t); cz = .36 - 1.32 * t; a = .085 + .025 * math.sin(math.pi * t) ; a *= math.sqrt(max(.0, 1 - max(0, (abs(t - .5) - .44) / .06) ** 2)) + .002
            for k in range(K):
                q = 2 * math.pi * k / K; v.append((cx + a * math.cos(q), y + .024 * math.sin(q), cz))
        for i in range(NN):
            for k in range(K): c.append((i * K + k, i * K + (k + 1) % K, (i + 1) * K + (k + 1) % K, (i + 1) * K + k))
        malla("cacha", v, c, laca, 60)
    for t in (.06, .52, .94):
        cil(.032, .17, (.17 * math.sin(math.pi * t), 0, .36 - 1.32 * t), cromo, (R(90), 0, 0), .008)
    CENTRO, ALT, GIRO = .30, 2.80, 14

raiz.rotation_euler = (R(4), 0, R(GIRO))
# ------------------------------------------------ estudio: cajas de luz grandes
def luz(p, t, w, c, tam):
    d = bpy.data.lights.new("l", "AREA"); d.energy = w; d.color = c; d.shape = "RECTANGLE"; d.size, d.size_y = tam
    o = bpy.data.objects.new("l", d); esc.collection.objects.link(o); o.location = p
    o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
C = CENTRO
luz((-2.6, -2.2, C + 1.6), (0, 0, C), 95, (1, .96, .90), (.9, 3.2))
luz((2.8, -.6, C + .3), (0, 0, C), 120, (1, .97, .94), (.35, 3.4))
luz((-2.4, 1.4, C + .2), (0, 0, C), 110, (.80, .88, 1), (.5, 3.2))
luz((.3, -3.4, C + 3.0), (0, 0, C + .4), 60, (1, 1, 1), (2.6, .7))
luz((.6, -4.2, C - .6), (0, 0, C), 14, (1, .95, .9), (2.5, 2.5))
# Franjas angostas que SOLO iluminan el acero: dan el filo brillante de cada
# diente sin quemar la laca del cuerpo.
aceros = bpy.data.collections.new("aceros")
for o in list(esc.objects):
    if o.type == "MESH" and any(m in (acero, acero_osc, pulido) for m in o.data.materials): aceros.objects.link(o)
if PIEZA != "navaja":
    tz = CENTRO + ALT * .37
    for p_, w_, t_ in (((-1.5, -2.6, tz + .2), 11, (.09, 1.5)), ((1.0, -2.8, tz + .5), 6, (.06, 1.3)), ((0, -1.2, tz + 1.8), 5, (1.6, .10))):
        luz(p_, (0, 0, tz), w_, (1, .98, .95), t_)
        bpy.context.scene.collection.objects[-1].light_linking.receiver_collection = aceros
w = bpy.data.worlds.new("w"); esc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.03, .032, .036, 1)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); esc.collection.objects.link(co); esc.camera = co
cam.lens = 85; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24
D = ALT / 2 / math.tan(cam.angle_y / 2) if False else ALT * 85 / 24
co.location = (0, -D, CENTRO); co.rotation_euler = (R(90), 0, 0)
r = esc.render; r.resolution_y = ALTO; r.resolution_x = int(ALTO * 2 / 3); r.film_transparent = True
r.image_settings.color_mode = "RGBA"; r.engine = "CYCLES"; esc.cycles.device = "CPU"
esc.cycles.samples = MUESTRAS; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 6
esc.view_settings.view_transform = "AgX"; esc.view_settings.look = "AgX - Medium High Contrast"; esc.view_settings.exposure = .25
if "solo_detalle" not in A:
    r.filepath = SALIDA + ".png"; bpy.ops.render.render(write_still=True)
if "detalle" in A or "solo_detalle" in A:                   # mitad de arriba al doble de tamaño, para el zoom
    r.resolution_x *= 2; r.resolution_y *= 2; r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, .5, 1
    r.filepath = SALIDA + "_detalle.png"; bpy.ops.render.render(write_still=True)
    r.use_border = False; r.resolution_x //= 2; r.resolution_y //= 2
if "datos" in A:
    m = bpy.data.materials.new("datos"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    g = t.nodes.new("ShaderNodeNewGeometry"); vt = t.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type = "NORMAL"; vt.convert_from = "WORLD"; vt.convert_to = "CAMERA"; t.links.new(g.outputs["Normal"], vt.inputs[0])
    s = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(vt.outputs[0], s.inputs[0])
    pz = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(g.outputs["Position"], pz.inputs[0])
    def rango(a, lo, hi):
        k = t.nodes.new("ShaderNodeMapRange"); k.inputs[1].default_value = lo; k.inputs[2].default_value = hi; t.links.new(a, k.inputs[0]); return k.outputs[0]
    j = t.nodes.new("ShaderNodeCombineXYZ")
    for i, q in enumerate((rango(s.outputs[0], -1, 1), rango(s.outputs[1], -1, 1), rango(pz.outputs[1], .45, -.45))): t.links.new(q, j.inputs[i])
    em = t.nodes.new("ShaderNodeEmission"); t.links.new(j.outputs[0], em.inputs[0]); ou = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(em.outputs[0], ou.inputs[0])
    bpy.context.view_layer.material_override = m; esc.cycles.samples = 8; esc.cycles.use_denoising = False
    esc.view_settings.view_transform = "Raw"; esc.view_settings.look = "None"; esc.view_settings.exposure = 0
    r.filepath = SALIDA + "_datos.png"; bpy.ops.render.render(write_still=True)
