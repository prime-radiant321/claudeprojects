"""The seal: a stone combination lock with twelve rings of hex digits. Nobody can work out
the answer, only try. It stops on the real seal of Bitcoin's first page, 000000000019d668..."""
from lib import *
import random
N = 15 * FPS
SEAL = '000000000019'                 # first 12 digits of the genesis block hash
R0, DR = 1.15, .40
G = {}
STOP = 9.0                            # the moment a guess finally fits


def build():
    s = reset(spp=6, exposure=.25, bounces=2)
    world_color((.012, .016, .022), 1)
    ntg = {}
    def gold_edge(nt):
        return None
    mats = [rock_mat('ring%d' % i, (.30, .285, .265), (.10, .097, .095), scale=1.15, seed=11 + i, rough=.8, bump=.55) for i in range(2)]
    # digits: gold inlay which lights up only inside the reading slot (world angle ~ 0)
    gm, nt = new_mat('gold')
    p = nt.xyz(nt.pos())
    near = nt.math('MULTIPLY', nt.ss(.27, .24, nt.math('ABSOLUTE', p[1])), nt.ss(0, .2, p[0]))
    e = nt.math('MULTIPLY', near, nt.value('slot', .8))
    fire = nt.math('MULTIPLY', near, nt.value('fire', 0))
    col = nt.mix(near, (.50, .33, .13, 1), (.95, .62, .22, 1))
    finish(nt, nt.bsdf(color=col, rough=.34, metal=.9, emit=(1, .60, .20, 1), estr=nt.math('ADD', e, fire)))
    G['gold'] = gm
    font = bpy.data.fonts.load(HERE + '/assets/Cinzel.ttf')
    glyph = {}
    for ch in '0123456789ABCDEF':
        cu = bpy.data.curves.new('g' + ch, 'FONT'); cu.body = ch; cu.font = font; cu.size = .36; cu.extrude = .006
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 3
        o = bpy.data.objects.new('g' + ch, cu); bpy.context.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        co[:, 0] -= (co[:, 0].max() + co[:, 0].min()) / 2; co[:, 1] -= (co[:, 1].max() + co[:, 1].min()) / 2
        me.vertices.foreach_set('co', co.ravel()); me.materials.clear(); me.materials.append(gm)
        bpy.data.objects.remove(o); glyph[ch] = me
    G['rings'] = []
    seg, prof = 360, 22
    for i in range(len(SEAL)):
        r1, r2 = R0 + i * DR + .012, R0 + (i + 1) * DR - .012
        e = bpy.data.objects.new('ring%d' % i, None); bpy.context.collection.objects.link(e)
        t = np.linspace(0, 2 * np.pi, prof, endpoint=False)
        pr = (r1 + r2) / 2 + (r2 - r1) / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .22
        pz = .16 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .22
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        v = np.stack([np.outer(pr, np.cos(a)), np.outer(pr, np.sin(a)), np.repeat(pz[:, None], seg, 1)], -1).reshape(-1, 3)
        n = fbm(v, 2.2, 3, i)
        v[:, 2] += n * .018 - .16
        o = mesh_obj('r', v, grid_faces(seg, prof, wrap=True), mats[i % 2]); o.parent = e
        random.seed(i); order = '0123456789ABCDEF'
        for k, ch in enumerate(order):
            g = bpy.data.objects.new('d', glyph[ch]); bpy.context.collection.objects.link(g)
            an = 2 * math.pi * k / 16; rr = (r1 + r2) / 2
            g.location = (rr * math.cos(an), rr * math.sin(an), .012); g.rotation_euler = (0, 0, an)
            sc = min(1.0, .62 + .06 * i); g.scale = (sc, sc, 1); g.parent = e
        G['rings'].append(e)
    # outer body, slot frame, centre well with light
    body = rock_mat('body', (.24, .225, .21), (.07, .068, .066), scale=.8, seed=31)
    Rb = R0 + len(SEAL) * DR
    t = np.linspace(0, 2 * np.pi, 24, endpoint=False); a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    pr = Rb + .55 + .54 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .3; pz = .26 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .3
    v = np.stack([np.outer(pr, np.cos(a)), np.outer(pr, np.sin(a)), np.repeat(pz[:, None], 400, 1)], -1).reshape(-1, 3)
    v[:, 2] += fbm(v, .9, 5, 3) * .06 - .1
    mesh_obj('body', v, grid_faces(400, 24, wrap=True), body)
    mesh_obj('floor', [(-60, -60, -2.4), (60, -60, -2.4), (60, 60, -2.4), (-60, 60, -2.4)], [(0, 1, 2, 3)], body)
    for sy in (-1, 1):
        x0, x1 = R0 + .02, Rb + .12
        bar = mesh_obj('bar', [(x0, sy * .245 - .011, .03), (x1, sy * .245 - .011, .03), (x1, sy * .245 + .011, .03), (x0, sy * .245 + .011, .03)], [(0, 1, 2, 3)], gm)
    well, wn = new_mat('well'); G['well'] = well
    q = wn.xyz(wn.pos()); rr = wn.math('SQRT', wn.math('ADD', wn.math('MULTIPLY', q[0], q[0]), wn.math('MULTIPLY', q[1], q[1])))
    fl = wn.math('ADD', wn.math('POWER', wn.ss(1.5, 0, rr), 2.2), .04)
    finish(wn, wn.emission(wn.mix(wn.ss(0, 1.2, rr), (1, .42, .07, 1), (.9, .16, .01, 1)), wn.math('MULTIPLY', fl, wn.value('strength', .4))))
    tube = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    mesh_obj('tube', np.concatenate([np.stack([1.14 * np.cos(tube), 1.14 * np.sin(tube), 0 * tube + zz], -1) for zz in (-2.2, -.1)]), grid_faces(96, 2)[:, ::-1], body)
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    vv = np.concatenate([[[0, 0, -1.9]], np.stack([1.13 * np.cos(a), 1.13 * np.sin(a), 0 * a - 1.9], -1)])
    ff = np.stack([np.zeros(96, int), np.arange(96) + 1, np.roll(np.arange(96) + 1, -1)], -1)
    mesh_obj('well', vv, ff, well)
    G['core'] = light('POINT', (0, 0, -.7), (0, 0, 0), 10, (1, .5, .14), .3)
    light('AREA', (-7, 8, 4.2), (1.5, 0, 0), 900, (.55, .75, 1), 3)
    light('AREA', (9, 7, 3), (3, 0, 0), 420, (1, .70, .42), 2)
    G['sweep'] = light('AREA', (3, -7, 3), (3, 0, 0), 160, (.6, .75, 1), 3)
    G['cam'] = camera(40, 2.8)
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = .4
    # keyframe ring angles so motion blur sees them
    for i, e in enumerate(G['rings']):
        for f in range(-1, N + 2):
            e.rotation_euler = (0, 0, angle(i, f / FPS)); e.keyframe_insert('rotation_euler', index=2, frame=f)
        act = e.animation_data.action
    return s


def guess(i, n):
    """Which digit ring i shows on guess n. Real guesses are all-or-nothing: every digit is new each time."""
    return random.Random(n * 131 + i * 7 + 5).randrange(16)


def angle(i, t):
    """Slow, then faster and faster, then dead still on the seal."""
    if t >= STOP:
        u = (t - STOP) / .5
        ov = math.exp(-u * 7) * math.sin(u * 17) * .05 if u < 2 else 0
        return -int(SEAL[i], 16) * math.pi / 8 + ov
    # number of guesses made by time t
    f = lambda x: .8 * x + .125 * x ** 2 + .0155 * x ** 3 + .0004 * x ** 4
    g, end = f(t), f(STOP)                        # tops out near 7 guesses a second, so digits still flash by
    n, fr = int(g), g % 1
    tr = lerp(.8, .5, smooth(2, 7, t))            # portion of each guess spent turning
    def tot(k):                                   # accumulated angle, always turning the same way
        d = -1 if i % 2 else 1
        a = CACHE.setdefault((i, -1), [guess(i, 0)])
        while len(a) <= k:
            j = len(a); want = guess(i, j) if j < int(end) + 1 else int(SEAL[i], 16)
            step_ = (want - a[-1]) * d % 16 or 16
            if step_ > 10: step_ -= 16
            a.append(a[-1] + d * step_)
        return a[k]
    return -lerp(tot(n), tot(n + 1), smooth(0, 1, min(1, fr / tr))) * math.pi / 8


CACHE = {}


def update(t):
    hit = 1 - smooth(STOP, STOP + .12, t); after = smooth(STOP - .05, STOP + .1, t)
    fl = after * (1 + 2.5 * math.exp(-max(0, t - STOP) * 2.4))
    setval(G['gold'], 'slot', .55); setval(G['gold'], 'fire', 1.1 * fl)
    setval(G['well'], 'strength', .8 + 1.2 * smooth(3, 9, t) + 4 * fl); G['core'].data.energy = 30 + 60 * smooth(3, 9, t) + 260 * fl
    k = smooth(0, STOP, t) * .8 + .2 * t / 15; q = smooth(STOP - .3, STOP + 2.6, t)
    loc = vlerp(vlerp((-1.0, -8.2, 5.4), (2.0, -6.0, 5.2), k), (3.45, -3.3, 6.6), q)
    tgt = vlerp(vlerp((.8, .5, 0), (2.3, .2, 0), k), (3.45, -.18, 0), q)
    sh = .02 * math.exp(-max(0, t - STOP) * 6) * (t >= STOP)
    aim(G['cam'], (loc[0] + sh * math.sin(t * 90), loc[1] + sh * math.cos(t * 77), loc[2]), tgt, focus=(Vector((lerp(2.4, 3.4, q), 0, 0)) - Vector(loc)).length)
