"""Memory can be rewritten: a wave edits a debt written in sand."""
from lib import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
N = 12 * FPS
G = {}
SX, SY, Y0 = 7.2, 5.4, -2.1             # metres of beach covered by the detailed grid
NX, NY = 760, 570


def writing(lines, seed):
    """Finger-drawn text as a height map: grooves with a raised lip."""
    k = 3
    im = Image.new('L', (NX * k, NY * k), 0); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(HERE + '/assets/Hand.ttf', 116 * k)
    for i, l in enumerate(lines):
        gap = 10 * k; w = sum(d.textlength(c, font=f) + gap for c in l) - gap; x = NX * k / 2 - w / 2
        for c in l:
            d.text((x, (NY - 444 + 50 + i * 122) * k), c, font=f, fill=255, stroke_width=1, stroke_fill=255); x += d.textlength(c, font=f) + gap
    rng = np.random.default_rng(seed)
    # wobble the strokes so they look dragged by a finger
    a = np.asarray(im, np.float32) / 255
    wx = (spec_noise(1024, 1.6, seed) - .5); wy = (spec_noise(1024, 1.6, seed + 1) - .5)
    yy, xx = np.mgrid[0:NY * k, 0:NX * k]
    u = (xx + 18 * k * wx[yy // 3 % 1024, xx // 3 % 1024]).astype(int).clip(0, NX * k - 1)
    v = (yy + 18 * k * wy[yy // 3 % 1024, xx // 3 % 1024]).astype(int).clip(0, NY * k - 1)
    im = Image.fromarray((a[v, u] * 255).astype(np.uint8))
    g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(2.1 * k)).resize((NX, NY), Image.BOX), np.float32) / 255
    g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(5.5 * k)).resize((NX, NY), Image.BOX), np.float32) / 255
    rough = spec_noise(1024, .6, seed + 5, lo=30)[:NY, :NX]
    h = -.074 * g1 + .06 * (g2 - g1).clip(0) * (.5 + rough)
    return h[::-1].astype(np.float32)


def front(t):
    """Mean y of the water's edge: rushes up the beach, hesitates, drains back."""
    if t < 4.2: return -4.4 - .15 * math.cos(t * 1.4)
    if t < 6.9: return lerp(-4.4, 2.5, 1 - (1 - smooth(4.2, 6.9, t) * .45 - (t - 4.2) / 2.7 * .55) ** 2.0)
    return lerp(2.5, -5.0, smooth(6.9, 11.2, t) ** 1.15)


def build():
    s = reset(spp=7, exposure=.35, bounces=2)
    nt, bg, out = world_color((0, 0, 0))
    d = nt.xyz(nt.add('ShaderNodeTexCoord').outputs['Generated'])
    sky = nt.mix(nt.ss(0, .45, d[2]), (.62, .27, .12, 1), (.07, .10, .19, 1))
    nt.set(bg, 0, sky); nt.set(bg, 1, .75)
    x = np.linspace(-SX / 2, SX / 2, NX); y = np.linspace(Y0, Y0 + SY, NY)
    X, Y = np.meshgrid(x, y)
    G['XY'] = X, Y
    n = spec_noise(1024, 1.7, 5)[:NY, :NX]; f = spec_noise(1024, .7, 6, lo=20)[:NY, :NX]
    base = (n - .5) * .09 + (f - .5) * .014
    edge = np.minimum(1, np.minimum((SX / 2 - np.abs(X)), np.minimum(Y - Y0, Y0 + SY - Y)) / .9)
    G['base'] = base * edge + Y * .03
    G['smooth'] = (n - .5) * .05 * edge + Y * .03
    G['A'] = writing(['ANA OWES', 'BEN 10'], 40); G['B'] = writing(['BEN OWES', 'ANA 10'], 60)
    m, sn = new_mat('sand')
    p = sn.pos()
    a, g = spec_noise(1024, 1.2, 21), spec_noise(1024, .25, 22, lo=50)
    im = np.array((.30, .215, .14)) + a[..., None] * np.array((.16, .12, .08)) + (step(.8, .95, g) * .25)[..., None] - (step(.8, .9, 1 - g) * .18)[..., None]
    col = tex(sn, image('sC', np.clip(im, .01, 1) ** (1 / 2.2), True), p, box=False, scale=.55)
    ht = tex(sn, image('sH', g), p, box=False, scale=.55)
    wet = sn.add('ShaderNodeAttribute', attribute_name='wet').outputs['Fac']
    c2 = sn.add('ShaderNodeVectorMath', {0: col, 1: (.36, .33, .31)}, operation='MULTIPLY').outputs[0]
    b = sn.n.new('ShaderNodeMath'); b.operation = 'MULTIPLY_ADD'
    sn.set(b, 0, wet); b.inputs[1].default_value = -.68; b.inputs[2].default_value = .95
    finish(sn, sn.bsdf(color=sn.mix(wet, col, c2), rough=b.outputs[0], normal=sn.bump(ht, .55, .012)))
    P = np.stack([X, Y, G['base']], -1).reshape(-1, 3)
    o = G['sand'] = mesh_obj('beach', P, grid_faces(NX, NY), m)
    o.data.attributes.new('wet', 'FLOAT', 'POINT')
    big = mesh_obj('far', [(-60, -40, -1.4), (60, -40, -1.4), (60, 60, 1.6), (-60, 60, 1.6)], [(0, 1, 2, 3)], m)
    # water sheet
    w, wn = new_mat('water')
    foam = wn.add('ShaderNodeAttribute', attribute_name='foam').outputs['Fac']
    dep = wn.add('ShaderNodeAttribute', attribute_name='dep').outputs['Fac']
    p = wn.pos(); tt = wn.value('ct')
    mv = wn.add('ShaderNodeCombineXYZ', {0: wn.xyz(p)[0], 1: wn.math('SUBTRACT', wn.xyz(p)[1], tt)}).outputs[0]
    bubbles = tex(wn, image('fH', 1 - step(.0, .16, np.abs(spec_noise(1024, 1.15, 31, lo=6, hi=200) - .5)) + .5 * step(.6, .75, spec_noise(1024, .5, 32, lo=30))), mv, box=False, scale=.5)
    rip = tex(wn, image('rH', spec_noise(1024, 1.7, 33, lo=4)), mv, box=False, scale=.4)
    fr = wn.add('ShaderNodeFresnel', {0: 1.33, 1: wn.bump(rip, 1.0, .22)}).outputs[0]
    glass = wn.add('ShaderNodeMixShader', {0: wn.math('MULTIPLY', dep, .62), 1: wn.add('ShaderNodeBsdfTransparent', {0: (.80, .88, .86, 1)}),
                   2: wn.bsdf(color=(.045, .085, .085, 1), rough=.25)}).outputs[0]
    sh = wn.add('ShaderNodeMixShader', {0: wn.math('MINIMUM', wn.math('MULTIPLY', fr, 1.25), 1.0), 1: glass,
                2: wn.add('ShaderNodeBsdfAnisotropic', {0: (1, 1, 1, 1), 1: .08, 'Normal': wn.bump(rip, 1.0, .22)}).outputs[0]}).outputs[0]
    ff = wn.math('MULTIPLY', foam, wn.math('ADD', wn.math('MULTIPLY', bubbles, .85), wn.math('MULTIPLY', foam, .35)), clamp=True)
    sh = wn.add('ShaderNodeMixShader', {0: ff, 1: sh, 2: wn.bsdf(color=(.86, .84, .80, 1), rough=.7)}).outputs[0]
    here = wn.add('ShaderNodeAttribute', attribute_name='on').outputs['Fac']
    sh = wn.add('ShaderNodeMixShader', {0: here, 1: wn.add('ShaderNodeBsdfTransparent'), 2: sh}).outputs[0]
    finish(wn, sh); G['wm'] = w
    wx = np.linspace(-6, 6, 420); wy = np.linspace(-6, 3.4, 420)
    G['W'] = np.meshgrid(wx, wy)
    o = G['water'] = mesh_obj('water', np.stack([*G['W'], G['W'][0] * 0], -1).reshape(-1, 3), grid_faces(420, 420), w)
    o.visible_shadow = False
    for a in ('foam', 'dep', 'on'): o.data.attributes.new(a, 'FLOAT', 'POINT')
    G['wob'] = spec_noise(1024, 1.9, 44), spec_noise(1024, 1.4, 45, lo=3)
    G['wetmax'] = np.full((NY, NX), 0, np.float32); G['state'] = None
    light('SUN', (-6, 5.0, 3.5), (0, 0, 0), 5.2, (1, .60, .33), .012)
    light('AREA', (5, -4, 6), (0, 0, 0), 120, (.45, .6, 1), 6)
    G['cam'] = camera(38, 5.6)
    return s


def edge_y(X, t):
    a, b = G['wob']
    i = ((X / 12 + .5) * 900).astype(int) % 1024
    r = int(t * 14) % 1024; u = t * 14 % 1
    e = (a[r, i] * (1 - u) + a[(r + 1) % 1024, i] * u - .5) * 1.5 + (b[r, i] * (1 - u) + b[(r + 1) % 1024, i] * u - .5) * .3
    return front(t) + e


def update(t):
    X, Y = G['XY']
    # wetness: latest time the sheet covered each point, drying slowly
    wet = step(-.35, .05, edge_y(X, 0) - Y) * 0
    for k in np.arange(4.2, t + .01, .25):
        wet = np.maximum(wet, step(-.10, .05, edge_y(X, k) - Y) * (1 - .05 * (t - k)))
    if t > 4.2: wet = np.maximum(wet, step(-.10, .05, edge_y(X, t) - Y))
    ed = np.zeros_like(X)                       # erase + rewrite happens under the water
    for k in np.arange(4.2, min(t, 7.0) + .01, .1):
        ed = np.maximum(ed, step(.25, .9, edge_y(X, k) - Y))
    s = (ed > 0) * ed
    z = (G['base'] + G['A']) * (1 - s) + (G['smooth'] + G['B'] * smooth(6.6, 7.4, t)) * s
    me = G['sand'].data
    if G['state'] is None or t > 4.1:
        me.vertices.foreach_set('co', np.stack([X, Y, z], -1).astype(np.float32).ravel())
        me.attributes['wet'].data.foreach_set('value', wet.astype(np.float32).ravel()); me.update(); G['state'] = 1
    WX, WY = G['W']
    d = edge_y(WX, t) - WY
    i = ((WX / 12 + .5) * 900).astype(int) % 1024; j = ((WY / 12 + .5) * 900 - t * 50).astype(int) % 1024
    speed = max(0, min(1, (front(t + .05) - front(t - .05)) / .1 / 2.5))
    h = .012 + .075 * (1 - np.exp(-d.clip(0) / .8)) + .05 * speed * np.exp(-((d - .22) / .2) ** 2) + (G['wob'][1][j, i] - .5) * .05 * (1 - np.exp(-d.clip(0) / 1.2))
    zz = WY * .03 + h - .05 * (d < 0)
    w = G['water'].data
    w.vertices.foreach_set('co', np.stack([WX, WY, zz], -1).astype(np.float32).ravel())
    foam = np.exp(-(d.clip(0) / (.16 + .5 * speed))) + .42 * np.exp(-((d - 1.1) / .5) ** 2) * (.3 + .7 * speed) + .10 * speed + .22 * step(.45, .7, G['wob'][1][j, i])
    w.attributes['foam'].data.foreach_set('value', foam.clip(0, 1).astype(np.float32).ravel())
    w.attributes['dep'].data.foreach_set('value', (1 - np.exp(-d.clip(0) / 1.1)).astype(np.float32).ravel())
    w.attributes['on'].data.foreach_set('value', step(0, .03, d).astype(np.float32).ravel()); w.update()
    setval(G['wm'], 'ct', t * .35)
    k = t / 12
    aim(G['cam'], vlerp((.5, -5.1, 3.3), (-.3, -4.6, 3.1), k), (0, -.42 + .1 * k, 0))
