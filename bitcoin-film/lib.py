"""Shared Blender helpers: node shorthand, rock/fog/caustic materials, rai stones."""
import bpy, math, os
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24
W, H = 1152, 482            # 2.39:1 render, upscaled to 1920x804 in post


def smooth(a, b, x):
    x = min(1, max(0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def reset(spp=16, exposure=0.0, look='AgX - Medium High Contrast', bounces=3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = spp
    c.use_adaptive_sampling = False
    c.use_denoising = True
    c.denoising_prefilter = 'NONE'
    c.max_bounces = bounces
    c.diffuse_bounces = 2
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.transparent_max_bounces = 6
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 3
    c.sample_clamp_direct = 12
    s.render.use_persistent_data = True
    s.render.fps = FPS
    s.render.resolution_x, s.render.resolution_y = W, H
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.color_depth = '16'
    s.render.image_settings.compression = 15
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.world = bpy.data.worlds.new('w')
    return s


# ---------- nodes ----------
class NT:
    """Tiny wrapper so node graphs read like expressions."""
    def __init__(self, tree):
        self.t = tree
        self.n = tree.nodes
        self.l = tree.links

    def add(self, kind, ins=None, **props):
        nd = self.n.new(kind)
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (ins or {}).items():
            self.set(nd, k, v)
        return nd

    def set(self, nd, k, v):
        sock = nd.inputs[k]
        if isinstance(v, bpy.types.NodeSocket):
            self.l.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.l.new(v.outputs[0], sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        nd = self.add('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op)
        nd.use_clamp = clamp
        return nd.outputs[0]

    def ss(self, a, b, x):
        nd = self.add('ShaderNodeMapRange', {0: x, 1: a, 2: b}, interpolation_type='SMOOTHSTEP')
        return nd.outputs[0]

    def mix(self, f, a, b):
        nd = self.n.new('ShaderNodeMix')
        nd.data_type = 'RGBA'
        self.set(nd, 0, f)
        for i, v in ((6, a), (7, b)):
            self.set(nd, i, v)
        return nd.outputs[2]

    def noise(self, vec, scale, detail=4, rough=.55, dist=0.0, dim='3D', w=None):
        nd = self.add('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail,
                      'Roughness': rough, 'Distortion': dist}, noise_dimensions=dim)
        if w is not None:
            self.set(nd, 'W', w)
        return nd.outputs[0]

    def pos(self):
        return self.add('ShaderNodeNewGeometry').outputs['Position']

    def obj(self):
        return self.add('ShaderNodeTexCoord').outputs['Object']

    def xyz(self, v):
        return self.add('ShaderNodeSeparateXYZ', {0: v}).outputs

    def value(self, name, v=0.0):
        nd = self.n.new('ShaderNodeValue')
        nd.name = nd.label = name
        nd.outputs[0].default_value = v
        return nd.outputs[0]

    def bsdf(self, **k):
        nd = self.n.new('ShaderNodeBsdfPrincipled')
        for a, v in k.items():
            self.set(nd, {'color': 'Base Color', 'rough': 'Roughness', 'metal': 'Metallic', 'normal': 'Normal',
                          'spec': 'Specular IOR Level', 'emit': 'Emission Color', 'estr': 'Emission Strength',
                          'alpha': 'Alpha'}[a], v)
        return nd.outputs[0]

    def bump(self, h, strength=.4, dist=.05):
        return self.add('ShaderNodeBump', {'Height': h, 'Strength': strength, 'Distance': dist}).outputs[0]

    def emission(self, col, s=1.0):
        return self.add('ShaderNodeEmission', {0: col, 1: s}).outputs[0]


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, NT(m.node_tree)


def finish(nt, shader, fog=None):
    """Output node; fog=(density, near_rgb, up_rgb) adds distance fog directly in the shader."""
    if fog:
        dens, col, upcol = fog
        d = nt.add('ShaderNodeCameraData').outputs['View Distance']
        f = nt.math('SUBTRACT', 1.0, nt.math('EXPONENT', nt.math('MULTIPLY', d, -dens)))
        lp = nt.add('ShaderNodeLightPath').outputs['Is Camera Ray']
        f = nt.math('MULTIPLY', f, lp)
        inc = nt.xyz(nt.add('ShaderNodeNewGeometry').outputs['Incoming'])[2]
        up = nt.ss(-.25, .7, nt.math('MULTIPLY', inc, -1))
        shader = nt.add('ShaderNodeMixShader', {0: f, 1: shader,
                        2: nt.emission(nt.mix(up, (*col, 1), (*upcol, 1)))}).outputs[0]
    out = nt.n.new('ShaderNodeOutputMaterial')
    nt.l.new(shader, out.inputs[0])


def emissive(name, col, s, fog=None):
    m, nt = new_mat(name)
    v = nt.value('strength', s)
    finish(nt, nt.emission((*col, 1), v), fog)
    return m


def setval(mat, name, v):
    mat.node_tree.nodes[name].outputs[0].default_value = v


# ---------- geometry ----------
def mesh_obj(name, verts, faces, mat=None, shade=True, link=True):
    me = bpy.data.meshes.new(name)
    v = np.asarray(verts, np.float32)
    f = np.asarray(faces, np.int32)
    k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    if shade:
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    me.validate()
    o = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    if link:
        bpy.context.collection.objects.link(o)
    return o


def grid_faces(nx, ny, wrap=False):
    """Quads over an (ny, nx) vertex grid; wrap closes both directions (torus)."""
    i = np.arange(nx * ny).reshape(ny, nx)
    if wrap:
        a, b, c, d = i, np.roll(i, -1, 1), np.roll(np.roll(i, -1, 1), -1, 0), np.roll(i, -1, 0)
    else:
        a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
    return np.stack([a, b, c, d], -1).reshape(-1, 4)


def fbm(p, scale, octaves=4, seed=0.0):
    out = np.empty(len(p), np.float32)
    off = Vector((seed * 7.1, seed * 3.3, seed * 1.7))
    for i, q in enumerate(p):
        out[i] = noise.fractal(Vector(q) * scale + off, 1.0, 2.0, octaves)
    return out


def rai(name, R=1.6, hole=.24, thick=.4, seg=220, prof=64, rough=.05, seed=1.0, mat=None, link=True):
    """A rai: a thick hand-cut limestone disc with a hole. Axis along Y, centred on the origin."""
    # closed profile in (radius, y), superellipse so faces are flat and rims rounded
    t = np.linspace(0, 2 * np.pi, prof, endpoint=False)
    mid, half = (R + hole * R) / 2, (R - hole * R) / 2
    e = .32
    pr = mid + half * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** e
    k = (pr - hole * R) / (R - hole * R)
    py = thick / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** e * (1.15 - .45 * k ** 2)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    A, Pr = np.meshgrid(a, pr)
    _, Py = np.meshgrid(a, py)
    v = np.stack([Pr * np.cos(A), Py, Pr * np.sin(A)], -1).reshape(-1, 3)
    wob = np.array([noise.noise(Vector((math.cos(x) * 1.1, math.sin(x) * 1.1, seed * 5))) for x in a])
    r = np.hypot(v[:, 0], v[:, 2])
    v[:, [0, 2]] *= (1 + .09 * np.tile(wob, prof) * (r / R))[:, None]
    n = fbm(v, 1.4 / R * 1.6, 5, seed)
    rings = np.sin(r / R * 26 + n * 2) * .012 * R
    side = np.sign(v[:, 1]) * (np.abs(v[:, 1]) > thick * .2)
    v[:, 1] += side * (n * rough * R + rings * .5)
    v[:, [0, 2]] *= (1 + n * rough * .8)[:, None]
    return mesh_obj(name, v, grid_faces(seg, prof, wrap=True)[:, ::-1], mat, link=link)


# ---------- baked textures (procedural shader noise is ~10x slower on a CPU) ----------
def spec_noise(n, beta, seed, lo=1, hi=None):
    """Tileable fractal noise from a shaped random spectrum, normalised to mean .5, sd ~.17."""
    rng = np.random.default_rng(seed)
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    amp = np.where(k >= lo, np.maximum(k, 1) ** -beta, 0)
    if hi: amp = amp * np.exp(-(k / hi) ** 2)
    f = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp).real
    return np.clip(.5 + .17 * (f - f.mean()) / f.std(), 0, 1).astype(np.float32)


def step(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def image(name, arr, color=False):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, float_buffer=not color, is_data=not color)
    put(im, arr)
    im.pack()
    return im


def put(im, arr):
    h, w = arr.shape[:2]
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = arr if arr.ndim == 3 else arr[..., None]
    im.pixels.foreach_set(px.ravel()); im.update()


def rock_arrays(base, dark, seed=1, n=1024):
    a, b = spec_noise(n, 1.5, seed), spec_noise(n, 1.0, seed + 1, lo=12)
    pits = step(.70, .80, spec_noise(n, .6, seed + 2, lo=24, hi=90))
    base, dark = np.array(base), np.array(dark)
    f = step(.28, .72, a)[..., None]
    c = dark * (1 - f) + base * f
    g = step(.55, .85, b)[..., None] * .6
    c = c * (1 - g) + np.minimum(1, base * 1.7) * g
    c *= (1 - .55 * pits)[..., None]
    return c, a * .5 + b * .5 - pits * .22, a


def tex(nt, im, vec, box=True, scale=1.0):
    v = nt.add('ShaderNodeVectorMath', {0: vec, 3: scale}, operation='SCALE').outputs[0]
    nd = nt.add('ShaderNodeTexImage', {0: v}, image=im)
    if box:
        nd.projection = 'BOX'; nd.projection_blend = .3
    return nd.outputs[0]


def rock_mat(name, base=(.42, .38, .31), dark=(.12, .11, .10), fog=None, moss=None, caustic=None,
             scale=1.0, rough=.85, seed=1, bump=.7, emit=None):
    m, nt = new_mat(name)
    p = nt.obj()
    c, h, big = rock_arrays(base, dark, seed)
    col = tex(nt, image(name + 'C', np.clip(c, 0, 1) ** (1 / 2.2), True), p, scale=.42 * scale)
    ht = tex(nt, image(name + 'H', h), p, scale=.42 * scale)
    if moss:
        nz = nt.xyz(nt.add('ShaderNodeNewGeometry').outputs['Normal'])[2]
        mm = nt.math('MULTIPLY', nt.ss(-.1, .8, nt.math('ADD', nz, nt.math('SUBTRACT', ht, .4))), .8)
        col = nt.mix(mm, col, (*moss, 1))
    kw = {}
    if caustic:
        kw = dict(emit=caustic_light(nt, col, caustic), estr=1.0)
    if emit:
        kw = dict(emit=emit(nt), estr=1.0)
    finish(nt, nt.bsdf(color=col, rough=rough, normal=nt.bump(ht, bump, .09 / scale), **kw), fog)
    return m


_C = {}


def caustic_image(t, n=512, waves=26, seed=8):
    """Real caustics: refract a grid of sun rays through a periodic wave surface, count where they land."""
    if 'w' not in _C:
        rng = np.random.default_rng(seed)
        k = rng.integers(-7, 8, (waves, 2)); k = k[(np.abs(k).sum(1) > 1)]
        _C['w'] = k, rng.uniform(0, 6.28, len(k)), 1 / np.hypot(*k.T) ** 1.25
        m = 800
        g = (np.arange(m) + .5) / m
        _C['g'] = np.meshgrid(g, g)
        _C['im'] = bpy.data.images.new('caustic', n, n, float_buffer=True, is_data=True)
    k, ph, am = _C['w']
    X, Y = _C['g']
    ex = [np.exp(2j * np.pi * q * X[0]) for q in range(-7, 8)]
    gx = np.zeros((len(X), len(X)), complex); gy = gx.copy()
    for (kx, ky), p, a in zip(k, ph, am):
        w = np.outer(ex[ky + 7], ex[kx + 7]) * (1j * a * np.exp(1j * (p + 1.5 * t * math.hypot(kx, ky) ** .5)))
        gx += kx * w; gy += ky * w
    d = .0052
    u = ((X + d * gx.real) % 1 * n).astype(int) % n; v = ((Y + d * gy.real) % 1 * n).astype(int) % n
    c = np.bincount((v * n + u).ravel(), minlength=n * n).reshape(n, n).astype(np.float32)
    c /= c.mean()
    for ax in (0, 1):
        c = (np.roll(c, 1, ax) + 2 * c + np.roll(c, -1, ax)) / 4
    # Cycles caches pixel data per image datablock, so hand it a fresh one every frame
    old = _C['im']
    im = _C['im'] = bpy.data.images.new('caustic', n, n, float_buffer=True, is_data=True)
    put(im, np.clip((c - .75) * .8, 0, 4))
    for nd in _C.get('nodes', []): nd.image = im
    bpy.data.images.remove(old)
    return im


def caustic_light(nt, col, strength, size=3.4):
    """Light net projected down the sun direction on to upward-facing surfaces."""
    if 'im' not in _C or _C.get('gen') != id(bpy.context.scene):
        _C.pop('w', None); _C['nodes'] = []; caustic_image(0); _C['gen'] = id(bpy.context.scene)
    g = nt.add('ShaderNodeNewGeometry')
    x, y, z = nt.xyz(g.outputs['Position'])[:3]
    v = nt.add('ShaderNodeCombineXYZ', {0: nt.math('SUBTRACT', x, nt.math('MULTIPLY', z, .3)),
                                        1: nt.math('ADD', y, nt.math('MULTIPLY', z, .55))}).outputs[0]
    c = tex(nt, _C['im'], v, box=False, scale=1 / size)
    _C['nodes'].append(c.node)
    nz = nt.ss(-.15, .8, nt.xyz(g.outputs['Normal'])[2])
    k = nt.math('MULTIPLY', nt.math('MULTIPLY', c, nz), strength)
    tint = nt.add('ShaderNodeVectorMath', {0: col, 1: (.7, 1.25, 1.15)}, operation='MULTIPLY').outputs[0]
    return nt.add('ShaderNodeVectorMath', {0: tint, 3: k}, operation='SCALE').outputs[0]


def camera(lens=35, fstop=None):
    cd = bpy.data.cameras.new('cam')
    cd.lens = lens
    cd.clip_end = 5000
    cd.clip_start = .01
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
    o = bpy.data.objects.new('cam', cd)
    bpy.context.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def aim(cam, loc, target, roll=0.0, focus=None):
    cam.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    e = q.to_matrix().to_4x4()
    from mathutils import Matrix
    cam.matrix_world = Matrix.Translation(loc) @ e @ Matrix.Rotation(roll, 4, 'Z')
    if cam.data.dof.use_dof:
        cam.data.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length


def light(kind, loc, target, energy, col=(1, 1, 1), size=1.0, name='L'):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = col
    if kind == 'AREA':
        d.size = size
    elif kind == 'SUN':
        d.angle = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def world_color(col, s=1.0):
    nt = NT(bpy.context.scene.world.node_tree) if bpy.context.scene.world.node_tree else None
    w = bpy.context.scene.world
    w.use_nodes = True
    nt = NT(w.node_tree)
    nt.n.clear()
    bg = nt.add('ShaderNodeBackground', {0: (*col, 1), 1: s})
    out = nt.n.new('ShaderNodeOutputWorld')
    nt.l.new(bg.outputs[0], out.inputs[0])
    return nt, bg, out


def instance(src, loc, rot=(0, 0, 0), scale=1.0, name='i'):
    o = bpy.data.objects.new(name, src.data)
    o.location = loc
    o.rotation_euler = rot
    o.scale = (scale,) * 3 if not hasattr(scale, '__len__') else scale
    bpy.context.collection.objects.link(o)
    return o
