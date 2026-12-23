"""The chain: stones threaded on one line of light. Edit an old one and everything after it falls;
everyone else's copy of the same row is still standing."""
from lib import *
N = 17 * FPS
G = {}
R, TH, GAP, NS, EDIT = 1.0, .30, 1.12, 20, 7
CUT = 6.2                                  # when the edit happens
FOG = (.020, (.0035, .006, .011), (.006, .012, .024))
ROWS = range(0, 38)
COLS = (-26.5, 0, 26.5)


def build():
    s = reset(spp=6, exposure=.5, bounces=2)
    nt, bg, out = world_color((.005, .009, .017))
    m = rock_mat('rock', (.40, .37, .32), (.13, .12, .11), FOG, scale=1.3, seed=5)
    hi = rai('hi', R, .2, TH, seg=260, prof=72, rough=.045, seed=2, mat=m, link=False)
    hi2 = rai('hi2', R, .2, TH, seg=260, prof=72, rough=.05, seed=6, mat=m, link=False)
    lo = rai('lo', R, .2, TH, seg=64, prof=20, rough=.04, seed=2, mat=m, link=False)
    for o in (hi, hi2, lo):                # turn the axis from Y to X, move pivot to the lower leading edge
        n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        v = np.stack([v[:, 1] - TH / 2, -v[:, 0], v[:, 2] + R * .985], -1); o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    G['st'] = []
    for i in range(NS):
        o = bpy.data.objects.new('s%d' % i, (hi, hi2)[i % 2].data); bpy.context.collection.objects.link(o)
        o.location = (i * GAP + TH / 2, 0, 0); G['st'].append(o)
    for r in ROWS:
        for cx in COLS:
            if r == 0 and cx == 0: continue
            for i in range(NS):
                o = bpy.data.objects.new('l', lo.data); bpy.context.collection.objects.link(o); o.location = (cx + i * GAP + TH / 2, r * 3.6, 0)
    g, gn = new_mat('ground')
    p = gn.pos()
    c, h, big = rock_arrays((.085, .08, .075), (.028, .028, .03), 9)
    ht = tex(gn, image('gH', h), p, box=False, scale=.22)
    finish(gn, gn.bsdf(color=tex(gn, image('gC', c ** (1 / 2.2), True), p, box=False, scale=.22), rough=gn.math('ADD', .22, gn.math('MULTIPLY', ht, .5)), normal=gn.bump(ht, .5, .08)), FOG)
    mesh_obj('ground', [(-250, -250, 0), (250, -250, 0), (250, 250, 0), (-250, 250, 0)], [(0, 1, 2, 3)], g)
    # threads: one glowing cylinder per row, clipped by world x in the shader
    def thread(name, y, x0, x1, rad):
        t, tn = new_mat(name)
        x = tn.xyz(tn.pos())[0]
        on = tn.math('LESS_THAN', x, tn.value('end', x1))
        red = tn.value('red', 0)
        em = tn.emission(tn.mix(red, (1, .50, .13, 1), (1, .03, .015, 1)), tn.value('strength', 1))
        finish(tn, tn.add('ShaderNodeMixShader', {0: on, 1: tn.add('ShaderNodeBsdfTransparent'), 2: em}).outputs[0])
        a = np.linspace(0, 2 * np.pi, 10, endpoint=False); xs = np.linspace(x0, x1, 2)
        v = np.concatenate([np.stack([0 * a + q, y + rad * np.cos(a), .985 * R + rad * np.sin(a)], -1) for q in xs])
        i = np.arange(20).reshape(2, 10)
        f = np.stack([i[0], np.roll(i[0], -1), np.roll(i[1], -1), i[1]], -1)
        o = mesh_obj(name, v, f, t); o.visible_shadow = False
        return t
    G['main'] = thread('t0', 0, -40, NS * GAP + .2, .026)
    G['rows'] = [(r + abs(cx) * .25, cx, thread('t%d' % r, r * 3.6, cx - .9, cx + NS * GAP + .2, .034)) for r in ROWS for cx in COLS if r or cx]
    G['pt'] = [light('POINT', (i * GAP + GAP / 2, 0, .985), (0, 0, 0), 0, (1, .52, .16), .08, 'pt') for i in range(NS)]
    G['red'] = light('POINT', (EDIT * GAP - .55, -.5, 1.1), (0, 0, 0), 0, (1, .04, .02), .15, 'red')
    G['sun'] = light('SUN', (-6, 9, 6), (0, 0, 0), .55, (.5, .68, 1), .03)
    G['key'] = light('AREA', (4, -9, 7), (9, 0, 0), 520, (.55, .72, 1), 4)
    G['cam'] = camera(34, 2.8)
    return s


def fall(i, t):
    """Domino angle for stone i. Stones before the edit never move."""
    if i < EDIT: return 0
    t0 = CUT + .5 + (i - EDIT) * .30 - .004 * (i - EDIT) ** 2
    u = (t - t0) / .74
    if u <= 0: return 0
    end = math.acos(min(1, TH / GAP * 1.12)) if i < NS - 1 else math.pi / 2
    a = u ** 2.3
    if a < 1: return end * a
    v = u - 1
    return end * (1 - .05 * math.exp(-v * 5) * abs(math.sin(v * 11)))


def update(t):
    head = lerp(-1.2, NS * GAP + .3, smooth(.2, 5.2, t))          # the thread running through the row
    if t > CUT: head = EDIT * GAP - .35
    setval(G['main'], 'end', head)
    setval(G['main'], 'strength', 2.6); setval(G['main'], 'red', 0)
    for i, o in enumerate(G['st']): o.rotation_euler = (0, fall(i, t), 0)
    for i, l in enumerate(G['pt']):
        x = i * GAP + GAP / 2
        l.data.energy = 7 * smooth(x - .3, x + .8, head + .5) * (1 if x < head + .5 else 0)
    r = smooth(CUT - .9, CUT - .1, t) * (1 - smooth(CUT + 1.4, CUT + 4, t))
    G['red'].data.energy = 260 * r * (.8 + .2 * math.sin(t * 31) * math.sin(t * 17))
    up = smooth(10.4, 16.6, t)
    for r, cx, m in G['rows']:
        w = smooth(10.5 + abs(r) * .085, 11.6 + abs(r) * .085, t)
        setval(m, 'strength', 2.6 * w + .0001); setval(m, 'end', cx + NS * GAP + .2 if w > 0 else -999)
    G['sun'].data.energy = .55 + 1.9 * up
    G['key'].data.energy = 520 * (1 - .5 * up)
    # camera: glide with the thread, hold on the edit, ride the collapse, then crane up
    p = [(0, (-3.2, -3.6, 1.45), (2.2, 0, .95)), (4.8, (5.6, -4.3, 1.5), (9.0, 0, .85)), (6.2, (5.3, -4.0, 1.3), (8.2, 0, .9)),
         (10.2, (10.5, -7.2, 2.6), (14.5, 0, .5)), (16.8, (-3.5, -25, 17.0), (11.6, 9.0, 0))]
    aim_path(G['cam'], p, t)


def aim_path(cam, p, t):
    for (t0, a, b), (t1, c, d) in zip(p, p[1:]):
        if t <= t1 or t1 == p[-1][0]:
            k = smooth(t0, t1, t); break
    l, g = vlerp(a, c, k), vlerp(b, d, k)
    aim(cam, l, g)
