"""The reveal: every second of the film so far, laid end to end in a spiral, is itself a stone with a hole in it.
Needs build/atlas.png (made by seal.py) holding one still + seal per second."""
from lib import *
N = 20 * FPS
G = {}
NB = 93                                   # seconds of film before this scene
R0, PITCH, PW, PH, ARC = 1.02, .445, .80, .40, .86
HURT = 31                                 # the second we pretend to tamper with (the wave)
ATLAS = os.environ.get('ATLAS', HERE + '/build/atlas.png')
COLS, ROWS = 8, 12


def spiral():
    out, th = [], 0.0
    for i in range(NB):
        r = R0 + PITCH * th / (2 * math.pi)
        out.append((r, math.pi / 2 - th)); th += ARC / (r + .02)
    return out


def build():
    s = reset(spp=8, exposure=.1, bounces=2, look='AgX - Base Contrast')
    s.view_settings.view_transform = 'AgX'
    world_color((.006, .008, .012))
    im = bpy.data.images.load(ATLAS)
    m, nt = new_mat('frames')
    uv = nt.add('ShaderNodeUVMap').outputs[0]
    t = nt.add('ShaderNodeTexImage', {0: uv}, image=im).outputs[0]
    idx = nt.add('ShaderNodeAttribute', attribute_name='idx').outputs['Fac']
    bad = nt.math('MULTIPLY', nt.math('GREATER_THAN', idx, HURT - .5), nt.math('LESS_THAN', idx, nt.value('front', 0)))
    lum = nt.add('ShaderNodeRGBToBW', {0: t}).outputs[0]
    redc = nt.add('ShaderNodeCombineColor', {0: nt.math('ADD', nt.math('MULTIPLY', lum, 1.5), .10), 1: nt.math('MULTIPLY', lum, .10), 2: nt.math('MULTIPLY', lum, .07)}).outputs[0]
    tip = nt.math('MULTIPLY', nt.ss(2.2, 0, nt.math('ABSOLUTE', nt.math('SUBTRACT', idx, nt.value('tip', -99)))), 2.2)
    e = nt.mix(bad, t, redc)
    d = nt.bsdf(color=(.02, .02, .02, 1), rough=.7, spec=.15, emit=e, estr=nt.math('ADD', 1.25, tip))
    finish(nt, d)
    side, sn = new_mat('side'); finish(sn, sn.bsdf(color=(.25, .16, .07, 1), rough=.3, metal=1))
    V, F, UV, I, M = [], [], [], [], []
    for i, (r, a) in enumerate(spiral()):
        c, u, n = np.array((r * math.cos(a), r * math.sin(a))), np.array((math.cos(a), math.sin(a))), np.array((math.sin(a), -math.cos(a)))
        b = len(V); h = .05
        q = [c + n * sx * PW / 2 + u * sy * PH / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        V += [(*x, h) for x in q] + [(*x, -.05) for x in q]; I += [i] * 8
        F += [(b, b + 1, b + 2, b + 3)] + [(b + k, b + 4 + k, b + 4 + (k + 1) % 4, b + (k + 1) % 4) for k in range(4)]; M += [0, 1, 1, 1, 1]
        cx, cy = i % COLS, i // COLS; x0, x1, y1, y0 = cx / COLS, (cx + 1) / COLS, 1 - cy / ROWS, 1 - (cy + 1) / ROWS
        UV += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)] + [(0, 0)] * 16
    o = mesh_obj('panels', V, F, m, shade=False); o.data.materials.append(side)
    o.data.polygons.foreach_set('material_index', np.array(M, np.int32))
    o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(UV, np.float32).ravel())
    o.data.attributes.new('idx', 'FLOAT', 'POINT').data.foreach_set('value', np.array(I, np.float32))
    # the stone they are set into
    rm = rock_mat('rock', (.24, .22, .20), (.07, .066, .062), scale=.9, seed=5)
    ro = max(r for r, a in spiral()) + .42
    st = rai('disc', ro, .66 / ro, .34, seg=420, prof=90, rough=.012, seed=4, mat=rm)
    st.rotation_euler = (math.pi / 2, 0, 0); st.location = (0, 0, -.18)
    # gold thread under the panels, following the spiral
    th = np.linspace(0, 1, 1600); pts = spiral(); rr = np.interp(th * (NB - 1), range(NB), [q[0] for q in pts]); aa = np.interp(th * (NB - 1), range(NB), [q[1] for q in pts])
    vv = np.concatenate([np.stack([(rr + k) * np.cos(aa), (rr + k) * np.sin(aa), 0 * aa + .035], -1) for k in (-.012, .012)])
    g, gn = new_mat('thread'); G['th'] = g
    finish(gn, gn.emission((1, .5, .13, 1), gn.value('strength', 2.2)))
    mesh_obj('thread', vv, grid_faces(1600, 2), g)
    c, cn = new_mat('core'); G['core'] = c
    p = cn.xyz(cn.pos()); q = cn.math('SQRT', cn.math('ADD', cn.math('MULTIPLY', p[0], p[0]), cn.math('MULTIPLY', p[1], p[1])))
    finish(cn, cn.emission((1, .42, .08, 1), cn.math('MULTIPLY', cn.math('POWER', cn.ss(1.0, 0, q), 1.5), cn.value('strength', 0))))
    mesh_obj('core', [(-1.5, -1.5, -.9), (1.5, -1.5, -.9), (1.5, 1.5, -.9), (-1.5, 1.5, -.9)], [(0, 1, 2, 3)], c)
    G['pl'] = light('POINT', (0, 0, -.35), (0, 0, 0), 0, (1, .5, .14), .2)
    light('AREA', (-6, 5, 5), (0, 0, 0), 260, (.6, .75, 1), 3); light('AREA', (6, -3, 4), (0, 0, 0), 130, (1, .72, .45), 3)
    G['cam'] = camera(40, 4.0)
    return s


def update(t):
    pts = spiral()
    k = smooth(.2, 14.5, t); q = 1 - (1 - k) ** 1.0
    # start on the film's first second, ride a little of the chain, then keep pulling back
    ride = 6.5 * smooth(1.2, 7, t); i = int(ride); u = ride - i
    r, a = lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u)
    near = Vector((r * math.cos(a), r * math.sin(a), 0)); w = smooth(3.0, 10.5, t)
    h = math.exp(lerp(math.log(1.15), math.log(20.5), smooth(1.0, 14.0, t)))
    tgt = near.lerp(Vector((0, -.62, 0)), w)
    tilt = .55 * math.sin(math.pi * min(1, smooth(.6, 13, t))) + .10
    loc = tgt + Vector((0, -h * tilt, h * math.sqrt(1 - tilt ** 2)))
    roll = lerp((a - math.pi / 2) * .9, 0, w)
    aim(G['cam'], loc, tgt, roll, focus=h)
    m = bpy.data.materials['frames']
    broke = smooth(8.8, 11.2, t)
    f = HURT - 1 + (NB - HURT + 2) * broke if t > 8.55 else 0
    heal = smooth(11.7, 12.9, t)
    if heal > 0: f = HURT - 1 + (NB - HURT + 2) * (1 - heal)
    setval(m, 'front', f if heal < 1 else 0); setval(m, 'tip', f if 8.55 < t < 11.2 or 0 < heal < 1 else -99)
    glow = smooth(12.0, 14.5, t); dim = 1 - smooth(16.0, 17.0, t)
    setval(G['core'], 'strength', ((.25 + 1.1 * glow))); G['pl'].data.energy = 6 + 34 * glow
