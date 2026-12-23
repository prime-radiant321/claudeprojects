"""Return to the stone. The hole fills with gold and we pass through it."""
from lib import *
from shots import s1
N = 9 * FPS


def build():
    s = s1.build(bright=.8)
    rot = Vector((math.sin(math.radians(-24)), -math.cos(math.radians(-24)), 0))
    m, nt = new_mat('core')
    p = nt.xyz(nt.obj())
    r = nt.math('SQRT', nt.math('ADD', nt.math('POWER', nt.math('ABSOLUTE', p[0]), 2.0), nt.math('POWER', nt.math('ABSOLUTE', p[2]), 2.0)))
    e = nt.math('MULTIPLY', nt.math('POWER', nt.ss(1.0, 0.0, r), 1.6), nt.value('strength', 0))
    finish(nt, nt.add('ShaderNodeAddShader', {0: nt.emission((1, .47, .09, 1), e), 1: nt.add('ShaderNodeBsdfTransparent')}).outputs[0])
    st = bpy.data.objects['rai']
    d = mesh_obj('core', [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m, shade=False)
    d.parent = st; d.scale = (.62, 1, .62); d.location = (0, .1, 0); d.visible_shadow = False
    l = light('POINT', (0, 0, 0), (0, 0, 1), 0, (1, .6, .2), .12, 'gold'); l.parent = st; l.location = (0, -.55, 0)
    s1.G['core'] = m; s1.G['gold'] = l
    return s


def update(t):
    s1.common(t + 30)
    g = smooth(1.2, 5.5, t) + 6 * smooth(6.8, 9, t)
    setval(s1.G['core'], 'strength', 2.6 * g); s1.G['gold'].data.energy = 45 * g
    mw = bpy.data.objects['rai'].matrix_world
    c = mw @ Vector((0, 0, 0)); ax = (mw.to_3x3() @ Vector((0, -1, 0))).normalized()
    k = smooth(0, 7.4, t) * .55 + smooth(5.6, 9, t) ** 1.6 * .45
    dist = 6.2 * (1 - k) ** 1.15 + .15
    side = Vector((-1.1, -.6, -.12)) * (1 - k) ** 1.3
    loc = c + ax * dist + side
    aim(s1.G['cam'], loc, c - ax * 2 * k + Vector((-.9, 0, .15)) * (1 - k) ** 2, focus=max(.3, dist))
