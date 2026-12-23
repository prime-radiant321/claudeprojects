"""The halving: each stone is half the size of the last, forever, yet the row has a finite length."""
from lib import *
N = 11 * FPS
G = {}
PER = 1.15                              # seconds per halving
DATES = 34                              # number of halvings until the reward rounds to zero


def X(n):                               # centre of coin n; radius 2^-n; gap .28 of radius; converges to LIM
    return LIM - 2.95 * 2.0 ** -n


LIM = 0.0


def build():
    s = reset(spp=6, exposure=.2, bounces=2)
    nt, bg, out = world_color((.010, .013, .02))
    m, gn = new_mat('gold')
    p = gn.obj()
    c, h, big = rock_arrays((1.0, .60, .20), (.62, .30, .07), 3)
    hc = tex(gn, image('gH', h), p, scale=.5)
    r = gn.xyz(p); rad = gn.math('SQRT', gn.math('ADD', gn.math('MULTIPLY', r[0], r[0]), gn.math('MULTIPLY', r[2], r[2])))
    col = tex(gn, image('gC', np.clip(c, 0, 1) ** (1 / 2.2), True), p, scale=.5)
    finish(gn, gn.bsdf(color=col, rough=gn.math('ADD', .20, gn.math('MULTIPLY', hc, .3)), metal=1.0, normal=gn.bump(hc, .35, .05)))
    src = rai('coin', 1.0, .2, .2, seg=300, prof=72, rough=.018, mat=m, link=False)
    G['coins'] = []
    for n in range(26):
        o = bpy.data.objects.new('c%d' % n, src.data); bpy.context.collection.objects.link(o)
        r = 2.0 ** -n
        o.location = (X(n), 0, r * .985); o.scale = (r, r, r); o.rotation_euler = (0, n * 1.7, 0)
        G['coins'].append(o)
    f, fn = new_mat('floor')
    p = fn.pos()
    # scale-free floor: wet black stone with roughness from log-periodic noise so it looks the same at every zoom
    finish(fn, fn.bsdf(color=(.012, .013, .016, 1), rough=.16, spec=.6))
    mesh_obj('floor', [(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [(0, 1, 2, 3)], f)
    # the limit itself: a thin vertical line of light the row can approach but never touch
    l = G['line'] = mesh_obj('line', [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], emissive('lim', (1, .5, .13), 2.2), shade=False)
    G['rig'] = bpy.data.objects.new('rig', None); bpy.context.collection.objects.link(G['rig'])
    for loc, tgt, e, c, sz in [((-2.6, -5, 5.5), (-1.8, 0, .6), 420, (1, .82, .6), 2.2), ((3.5, 2.5, 3), (-1, 0, .5), 260, (.5, .7, 1), 2.5), ((-5.5, 3, 4.6), (-2.2, 0, .8), 330, (1, .6, .3), 1.5)]:
        G.setdefault('L', []).append((light('AREA', loc, tgt, e, c, sz), loc, e, sz))
    G['cam'] = camera(42)
    return s


def zoom(t):
    """Number of halvings zoomed through at time t."""
    return max(0, (t - 1.6)) / PER * smooth(1.0, 3.2, t)


def update(t):
    z = 2.0 ** -zoom(t)
    loc = Vector((-2.2, -6.6, 1.35)); tgt = Vector((-1.75, 0, .78))
    a = .12 * math.sin(t * .35)
    loc = Vector((loc.x + 6.3 * math.sin(a) * .6, loc.y, loc.z))
    aim(G['cam'], loc * z, tgt * z); G['cam'].data.clip_start = .05 * z; G['cam'].data.clip_end = 400 * z + 50
    for o, l0, e, sz in G['L']:        # the lighting rig shrinks with us: inverse-square keeps exposure constant
        o.location = Vector(l0) * z; o.data.size = sz * z; o.data.energy = e * z * z
    G['line'].scale = (.006 * z, 1, 6 * z)
