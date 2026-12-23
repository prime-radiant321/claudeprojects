"""The sunken stone: a rai on the Pacific floor."""
from lib import *
import random
N = 16 * FPS
FOG = (.07, (.006, .042, .066), (.028, .19, .235))
G = {}


def seabed(size=60, n=420, seed=3, flat=None):
    x = np.linspace(-1, 1, n); x = np.sign(x) * np.abs(x) ** 1.9 * size
    X, Y = np.meshgrid(x, x)
    P = np.stack([X.ravel(), Y.ravel(), np.zeros(n * n)], -1)
    z = fbm(P, .09, 3, seed) * .9 + fbm(P, .5, 3, seed + 1) * .13
    q = X.ravel() * 5.2 + Y.ravel() * 1.6 + fbm(P, .35, 2, seed + 2) * 5
    z += (np.abs(np.sin(q)) ** .7) * .035
    return P, z


def ground_z(P, z, x, y):
    i = np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2)
    return float(z[i])


def build(bright=1.0):
    s = reset(spp=5, exposure=.6, bounces=1)
    nt, bg, out = world_color((0, 0, 0))
    d = nt.xyz(nt.add('ShaderNodeTexCoord').outputs['Generated'])[2]
    up = nt.ss(-.25, .7, d)
    nt.set(bg, 0, nt.mix(up, (*FOG[1], 1), (*FOG[2], 1)))
    P, z = seabed()
    r = np.hypot(P[:, 0], P[:, 1] - .1)
    z = z - .16 * np.exp(-((r - 1.9) / .8) ** 2) + .22 * np.exp(-(r / 1.4) ** 2)   # scour + drift round the stone
    P[:, 2] = z
    sm, sn = new_mat('sand')
    p = sn.pos()
    a, g = spec_noise(1024, 1.2, 21), spec_noise(1024, .35, 22, lo=40)
    im = np.array((.13, .12, .095)) + a[..., None] * np.array((.17, .155, .115)) + (step(.78, .95, g) * .3)[..., None]
    col = tex(sn, image('sandC', np.clip(im, 0, 1) ** (1 / 2.2), True), p, box=False, scale=.3)
    h = tex(sn, image('sandH', a * .4 + g * .6), p, box=False, scale=.3)
    finish(sn, sn.bsdf(color=col, rough=.95, normal=sn.bump(h, .6, .03), emit=caustic_light(sn, col, 1.0), estr=1.0), FOG)
    mesh_obj('sand', P, grid_faces(420, 420), sm)
    rm = rock_mat('stone', (.44, .39, .30), (.13, .12, .10), FOG, moss=(.07, .11, .045), caustic=1.7)
    st = rai('rai', 1.75, .2, .5, seg=520, prof=150, rough=.075, mat=rm)
    st.location = (0, 0, 1.02); st.rotation_euler = (math.radians(-13), math.radians(9), math.radians(-24))
    G['mats'] = [sm, rm]
    # scattered rocks
    random.seed(4)
    rocks = []
    for k in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
        o = bpy.context.object; me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        v *= (1 + .55 * fbm(v, .9, 5, k + 9))[:, None]; v[:, 2] *= .6
        me.vertices.foreach_set('co', v.ravel()); me.materials.append(rm)
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        o.location = (0, 0, -50); rocks.append(o)
    for k in range(70):
        a = random.uniform(0, 6.28); rr = random.uniform(2.6, 26)
        x, y = rr * math.cos(a), rr * math.sin(a)
        if y < -2 and abs(x) < 2.4: continue
        sc = random.uniform(.06, .3) * (1 + rr * .09)
        instance(random.choice(rocks), (x, y, ground_z(P, z, x, y) + sc * .1), (random.uniform(-.3, .3), 0, random.uniform(0, 6)), sc)
    # seagrass: ribbon blades, bent per-frame in clumps
    gm, gn = new_mat('grass')
    hz = gn.xyz(gn.pos())[2]
    gc = gn.mix(gn.ss(-.1, 1.0, hz), (.012, .03, .012, 1), (.13, .23, .06, 1))
    finish(gn, gn.bsdf(color=gc, rough=.5, emit=gc, estr=.12), FOG)
    segs = 9
    clumps = []
    for k in range(320):
        if k < 60: x, y = random.gauss(-3.9, .75), random.gauss(-1.7, 1.0)
        elif k < 105: x, y = random.gauss(3.6, .7), random.gauss(-1.6, .8)
        else:
            a = random.uniform(0, 6.28); rr = random.uniform(2.6, 17); x, y = rr * math.cos(a), rr * math.sin(a) + 2
            if fbm([(x, y, 0)], .3, 2, 5)[0] < -.02: continue
            if y < 1.0 and abs(x + 1) < 3.4: continue
        clumps.append((x, y, ground_z(P, z, x, y)))
    root, hh, ph, az, wd = [], [], [], [], []
    for x, y, zz in clumps:
        for b in range(random.randint(9, 20)):
            root.append((x + random.gauss(0, .13), y + random.gauss(0, .13), zz - .05)); hh.append(random.uniform(.3, .75) * math.exp(random.gauss(.1, .22)))
            ph.append(random.uniform(0, .8)); az.append(random.uniform(0, 6.28)); wd.append(random.uniform(.011, .022))
    G['g'] = tuple(np.array(v, np.float32) for v in (root, hh, ph, az, wd))
    n = len(hh); f = grid_faces(2, segs)
    F = (f[None] + (np.arange(n) * 2 * segs)[:, None, None]).reshape(-1, 4)
    G['grass'] = mesh_obj('grass', grass_v(0, segs), F, gm)
    # fish school
    t = np.linspace(0, 1, 14); prof = np.sin(t ** .75 * np.pi) ** .9 * .13 + .006
    prof[-3:] = (.02, .07, .12)
    ring = np.linspace(0, 6.283, 10, endpoint=False)
    v = np.stack([np.repeat(t - .5, 10), np.outer(prof * np.where(t > .86, .1, .42), np.cos(ring)).ravel(), np.outer(prof, np.sin(ring)).ravel()], -1)
    i = np.arange(140).reshape(14, 10)
    ff = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    fm, fn = new_mat('fish')
    finish(fn, fn.bsdf(color=(.32, .42, .45, 1), rough=.3, metal=.6), FOG)
    base = mesh_obj('fish', v, ff, fm); base.location = (0, 0, -60)
    G['fish'] = []
    for k in range(46):
        o = instance(base, (0, 0, 0), scale=random.uniform(.16, .27))
        G['fish'].append((o, random.gauss(0, 1.3), random.gauss(0, .8), random.gauss(0, .45), random.uniform(0, 6)))
    light('SUN', (1.5, 5, 9), (0, 0, 0), 5.0 * bright, (.70, .97, .95), .05)
    light('AREA', (-4, -5, 5), (0, 0, 1), 130 * bright, (.35, .75, .95), 5)
    # marine snow
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(0, 0, -70)); sb = bpy.context.object
    sb.data.materials.append(emissive('snow', (.45, .8, .8), .55, FOG)); G['snow'] = []
    for k in range(260):
        o = instance(sb, (0, 0, 0), scale=random.uniform(.003, .0085)); o.visible_shadow = False
        G['snow'].append((o, random.uniform(-6, 5), random.uniform(-8, 5), random.uniform(0, 5), random.uniform(0, 6)))
    # shafts: soft additive cones slanting down, one passing through the hole
    G['shaft'] = []
    for k in range(9):
        shaft(k)
    G['cam'] = camera(32, 3.2)
    return s


def shaft(k):
    random.seed(50 + k)
    x, y = [(-.2, 1.6), (2.4, 4), (-3.4, 3.4), (5, 6.5), (-6.5, 7), (.8, 8), (-2, 10), (7.5, 10), (3.6, 1.2)][k]
    m, nt = new_mat('shaft%d' % k)
    uv = nt.xyz(nt.obj())
    e = nt.math('SUBTRACT', 1.0, nt.math('ABSOLUTE', uv[0]), clamp=True)
    e = nt.math('MULTIPLY', nt.math('POWER', nt.ss(0, 1, e), 1.5), nt.ss(0, .5, uv[2]))
    st = nt.value('strength', .1)
    streak = nt.noise(nt.add('ShaderNodeCombineXYZ', {0: uv[0], 1: nt.value('ct'), 2: 0.0}).outputs[0], 2.2, 2)
    e = nt.math('MULTIPLY', nt.math('MULTIPLY', e, st), nt.ss(.3, .7, streak))
    sh = nt.add('ShaderNodeAddShader', {0: nt.emission((.35, .9, .95, 1), e), 1: nt.add('ShaderNodeBsdfTransparent')}).outputs[0]
    finish(nt, sh)
    w = random.uniform(.45, 1.1)
    v = [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)]
    o = mesh_obj('shaft', v, [(0, 1, 2, 3)], m, shade=False)
    o.location = (x, y, -.2); o.scale = (w, 1, 13); o.rotation_euler = (0, math.radians(16), 0)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    G['shaft'].append((m, k))


def grass_v(t, segs=9):
    root, hh, ph, az, wd = G['g']
    u = np.linspace(0, 1, segs, dtype=np.float32)[None]
    phase = root[:, 0] * .55 + root[:, 1] * .35 + ph
    sway = (.30 * np.sin(t * 1.15 - phase) + .10 * np.sin(t * 2.3 - phase * 1.7) + .16)[:, None]
    lean = .22 * np.stack([np.cos(az), np.sin(az)], -1)
    dx = (sway + lean[:, :1]) * u ** 1.8 * hh[:, None]; dy = (sway * .35 + lean[:, 1:]) * u ** 1.8 * hh[:, None]
    zz = u * hh[:, None] * (1 - .18 * (sway * u) ** 2)
    c = np.stack([root[:, :1] + dx, root[:, 1:2] + dy, root[:, 2:] + zz], -1)
    w = (wd[:, None] * (1 - u ** 3 * .9))[..., None] * np.stack([-np.sin(az), np.cos(az), 0 * az], -1)[:, None]
    return np.stack([c - w, c + w], 2).reshape(-1, 3)


def common(t):
    me = G['grass'].data
    me.vertices.foreach_set('co', grass_v(t).astype(np.float32).ravel()); me.update()
    caustic_image(t)
    for m, k in G['shaft']:
        setval(m, 'ct', t * .22 + k * 5)
        setval(m, 'strength', (.34 if k == 0 else .2) * (.75 + .25 * math.sin(t * .5 + k * 2)))
    for o, x, y, z, ph in G['snow']:
        o.location = (x + .1 * t + .12 * math.sin(t * .5 + ph), y + .1 * math.sin(t * .37 + ph * 2), (z - .035 * t + .05 * math.sin(t * .8 + ph)) % 5)
    for o, a, b, c, ph in G['fish']:
        u = t * .42 - 5.2
        x = u + a + .15 * math.sin(t * .8 + ph); y = 3.4 + b + .7 * math.sin(u * .5) + .1 * math.sin(t * 1.1 + ph)
        z = 2.75 + c + .35 * math.sin(u * .6 + 1) + .05 * math.sin(t * 2 + ph)
        o.location = (x, y, z)
        o.rotation_euler = (0, -.12 * math.cos(u * .6 + 1), math.pi + .35 * math.cos(u * .5) + .16 * math.sin(t * 9 + ph * 3))


def update(t):
    common(t)
    k = t / 16
    e = lerp(k, smooth(0, 1, k), .6)
    loc = vlerp((-2.6, -9.2, .62), (-1.2, -4.9, 1.0), e)
    tgt = vlerp((-1.5, 0, 1.75), (-1.0, 0, 1.3), e)
    aim(G['cam'], loc, tgt, focus=(Vector((0, -.2, 1.2)) - Vector(loc)).length)
