"""Night on Yap: every lamp is a person, and what joins them is the memory."""
from lib import *
import random
N = 10 * FPS
G = {}


def hill(x, y):
    r = np.hypot(x / 1.7, y)
    b = np.clip(1 - (r / 34) ** 2, -.4, 1)
    return b


def build():
    s = reset(spp=6, exposure=.9, bounces=1)
    nt, bg, out = world_color((0, 0, 0))
    dirv = nt.add('ShaderNodeTexCoord').outputs['Generated']; z = nt.xyz(dirv)[2]
    sky = nt.mix(nt.ss(.0, .17, z), (.155, .070, .040, 1), (.030, .050, .085, 1))
    sky = nt.mix(nt.ss(.08, .5, z), sky, (.006, .012, .032, 1))
    v = nt.add('ShaderNodeTexVoronoi', {'Vector': dirv, 'Scale': 150}); wn = nt.add('ShaderNodeSeparateColor', {0: v.outputs['Color']})
    st = nt.math('MULTIPLY', nt.ss(.085, .0, v.outputs[0]), nt.math('POWER', wn.outputs[0], 7.0))
    st = nt.math('MULTIPLY', nt.math('MULTIPLY', st, 5), nt.ss(.05, .3, z))
    add = nt.add('ShaderNodeVectorMath', {0: sky, 1: nt.add('ShaderNodeCombineXYZ', {0: st, 1: st, 2: st}).outputs[0]}).outputs[0]
    nt.set(bg, 0, add)
    FOG = (.0022, (.155, .070, .040), (.155, .070, .040))
    # island
    n = 300; x = np.linspace(-75, 75, n); X, Y = np.meshgrid(x, x)
    P = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], -1)
    f = fbm(P, .045, 5, 3)
    b = hill(P[:, 0] + f * 9, P[:, 1] + f * 9)
    Z = np.where(b > 0, 1.1 * np.minimum(1, b * 4) + 13 * np.clip(b - .22, 0, 1) ** 1.4 * (1 + 1.1 * f), b * 6); P[:, 2] = Z
    hm = Z.reshape(n, n)
    gz = lambda px, py: float(hm[int((py + 75) / 150 * (n - 1)), int((px + 75) / 150 * (n - 1))])
    im, sn = new_mat('isle')
    zz = sn.xyz(sn.pos())[2]
    ht = tex(sn, image('iH', spec_noise(1024, .9, 3)), sn.pos(), box=False, scale=.06)
    col = sn.mix(sn.ss(1.0, 1.9, sn.math('ADD', zz, ht)), (.34, .27, .19, 1), (.022, .035, .016, 1))
    finish(sn, sn.bsdf(color=col, rough=.9, normal=sn.bump(ht, .8, .8)), FOG)
    mesh_obj('isle', P, grid_faces(n, n), im)
    # water
    w, wn = new_mat('sea')
    p = wn.xyz(wn.pos()); t = wn.value('ct')
    def layer(sc, vx, vy, seed, beta):
        v = wn.add('ShaderNodeCombineXYZ', {0: wn.math('ADD', p[0], wn.math('MULTIPLY', t, vx)), 1: wn.math('ADD', p[1], wn.math('MULTIPLY', t, vy))}).outputs[0]
        return tex(wn, image('w%d' % seed, spec_noise(512, beta, seed, lo=2)), v, box=False, scale=sc)
    h = wn.math('ADD', wn.math('ADD', layer(.045, .9, 1.1, 61, 1.7), layer(.06, -1.0, .6, 62, 1.7)), wn.math('MULTIPLY', layer(.21, .5, -.7, 63, 1.5), .3))
    finish(wn, wn.bsdf(color=(.004, .012, .018, 1), rough=.07, spec=.55, normal=wn.bump(h, .9, .55)), FOG); G['sea'] = w
    mesh_obj('sea', [(-2500, -2500, 0), (2500, -2500, 0), (2500, 2500, 0), (-2500, 2500, 0)], [(0, 1, 2, 3)], w)
    # palms
    pm, pn = new_mat('palm'); finish(pn, pn.bsdf(color=(.022, .045, .015, 1), rough=.55), FOG)
    tm, tn = new_mat('trunk'); finish(tn, tn.bsdf(color=(.09, .065, .045, 1), rough=.9), FOG)
    random.seed(7); palms = []
    for k in range(4):
        H = random.uniform(5.5, 8); bend = random.uniform(.8, 2.4); V, F = [], []
        for i in range(9):
            u = i / 8; r = .17 - .08 * u
            for j in range(6): V.append((bend * u ** 2 + r * math.cos(j * 1.047), r * math.sin(j * 1.047), H * u))
        for i in range(8):
            for j in range(6): F.append((i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j))
        nt_ = len(F)
        for q in range(17):
            a = q * 2.4 + random.uniform(-.2, .2); L = random.uniform(2.4, 3.3); lift = random.uniform(.0, 1.1); droop = random.uniform(1.4, 2.6)
            d = np.array((math.cos(a), math.sin(a))); nrm = np.array((-d[1], d[0]))
            pts = [np.array((bend + d[0] * L * u, d[1] * L * u, H + lift * u * 1.6 - droop * u ** 2.2)) for u in np.linspace(0, 1, 13)]
            for i in range(12):
                u = i / 12; ll = .75 * math.sin(math.pi * min(1, .12 + u * .9)) ** .7
                for sd in (-1, 1):
                    b0 = len(V); a0, a1 = pts[i], pts[i] + (pts[i + 1] - pts[i]) * .62
                    tip = np.array((*(nrm * sd * ll + d * ll * .45), -.32 * ll))
                    V += [tuple(a0), tuple(a1), tuple(a1 + tip), tuple(a0 + tip * .97)]; F.append((b0, b0 + 1, b0 + 2, b0 + 3))
        o = mesh_obj('palm', V, F, pm, shade=False); o.data.materials.append(tm)
        mi = np.zeros(len(F), np.int32); mi[:nt_] = 1; o.data.polygons.foreach_set('material_index', mi); o.location = (0, 0, -90); palms.append(o)
    # huts and lamps
    hm_, hn = new_mat('thatch'); finish(hn, hn.bsdf(color=(.075, .05, .028, 1), rough=.95), FOG)
    V = [(-1.5, -1, 0), (1.5, -1, 0), (1.5, 1, 0), (-1.5, 1, 0), (-1.5, -1, 1.1), (1.5, -1, 1.1), (1.5, 1, 1.1), (-1.5, 1, 1.1),
         (-1.9, -1.5, .9), (1.9, -1.5, .9), (1.9, 1.5, .9), (-1.9, 1.5, .9), (-2.4, 0, 3.0), (2.4, 0, 3.0)]
    F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (8, 9, 13, 12), (10, 11, 12, 13), (8, 12, 11, 8), (9, 10, 13, 9)]
    hut = mesh_obj('hut', V, F[:6], hm_, shade=False); hut.location = (0, 0, -90)
    lm = G['lm'] = []
    lamp = None; L = []
    tries = 0
    while len(L) < 46 and tries < 9000:
        tries += 1
        a = random.uniform(math.pi * 1.02, math.pi * 1.98); r = random.uniform(.42, .96) * 33
        px, py = 1.66 * r * math.cos(a), r * math.sin(a); z0 = gz(px, py)
        if not .7 < z0 < 7 or any(math.hypot(px - q[0], py - q[1]) < 3.6 for q in L): continue
        L.append((px, py, z0))
    for k, (px, py, z0) in enumerate(L):
        if k % 3 == 0: instance(hut, (px + .4, py + 2.2, z0 - .1), (0, 0, random.uniform(-.4, .4)), random.uniform(.8, 1.05))
        m = emissive('lamp%d' % k, (1, .50, .14), 0, None)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.24, location=(px, py, z0 + 1.35)); o = bpy.context.object; o.data.materials.append(m); o.visible_shadow = False
        l = light('POINT', (px, py - .2, z0 + 1.5), (0, 0, 0), 0, (1, .50, .17), .15)
        lm.append((o, m, l, 1.6 + 2.6 * random.random(), random.uniform(0, 6)))
    for k in range(400):
        a = random.uniform(0, 6.283); r = 33 * math.sqrt(random.uniform(.02, 1)); px, py = 1.62 * r * math.cos(a), r * math.sin(a); z0 = gz(px, py)
        if z0 < .8 or any(math.hypot(px - q[0], (py - q[1]) * .5) < 3.4 for q in L): continue
        if py < -.45 * 33 * math.sqrt(max(0, 1 - (px / 56) ** 2)) and random.random() < .8: continue
        instance(random.choice(palms), (px, py, z0 - .15), (0, 0, random.uniform(0, 6.28)), random.uniform(.7, 1.15))
    # arcs of memory joining each lamp to its neighbours and some far ones
    E = set(); A = np.array(L)
    for i in range(len(L)):
        d = np.hypot(*(A[:, :2] - A[i, :2]).T)
        for j in list(np.argsort(d)[1:3]) + ([random.randrange(len(L))] if i % 3 == 0 else []):
            if i != j: E.add((min(i, j), max(i, j)))
    V, F, U = [], [], []
    for i, j in sorted(E):
        a, b = A[i] + (0, 0, 1.4), A[j] + (0, 0, 1.4); dist = np.linalg.norm(a - b); hgt = .8 + dist * .30
        st0 = random.uniform(0, .55); b0 = len(V); K = 26
        for q in range(K + 1):
            u = q / K; c = a + (b - a) * u + np.array((0, 0, hgt * 4 * u * (1 - u)))
            for w3 in range(3):
                an = w3 * 2.094; V.append((c[0] + (.05) * math.cos(an), c[1], c[2] + (.05) * math.sin(an))); U.append(st0 + .45 * u)
        for q in range(K):
            for w3 in range(3): F.append((b0 + q * 3 + w3, b0 + q * 3 + (w3 + 1) % 3, b0 + q * 3 + 3 + (w3 + 1) % 3, b0 + q * 3 + 3 + w3))
    am, an_ = new_mat('arc'); u = an_.add('ShaderNodeAttribute', attribute_name='u').outputs['Fac']; g = an_.value('grow', 0)
    on = an_.math('LESS_THAN', u, g); tipg = an_.ss(.10, 0, an_.math('SUBTRACT', g, u))
    finish(an_, an_.add('ShaderNodeMixShader', {0: on, 1: an_.add('ShaderNodeBsdfTransparent'), 2: an_.emission((1, .55, .18, 1), an_.math('ADD', .75, an_.math('MULTIPLY', tipg, 5)))}).outputs[0])
    o = mesh_obj('arcs', V, F, am); o.data.attributes.new('u', 'FLOAT', 'POINT').data.foreach_set('value', np.array(U, np.float32)); o.visible_shadow = o.visible_diffuse = False
    G['arc'] = am
    light('SUN', (-60, 25, 45), (0, 0, 0), 1.0, (.45, .62, 1), .02)
    G['cam'] = camera(40)
    return s


def update(t):
    for o, m, l, t0, ph in G['lm']:
        k = smooth(t0 - 1.6, t0 - .9, t) * (.86 + .14 * math.sin(t * 7 + ph) * math.sin(t * 11 + ph * 2))
        o.hide_render = l.hide_render = k < .01; setval(m, 'strength', 5 * k); l.data.energy = 420 * k
    setval(G['arc'], 'grow', -.01 + 1.05 * smooth(3.6, 8.6, t)); setval(G['sea'], 'ct', t)
    k = smooth(-1, 10, t)
    aim(G['cam'], vlerp((-14, -128, 1.6), (6, -104, 19), k), vlerp((-2, 0, 11.0), (1, 0, 9.5), k))
