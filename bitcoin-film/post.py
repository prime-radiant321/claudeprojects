"""Grade, bloom, grain and typography: turns raw renders into 1920x1080 frames (without the seal line)."""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
from timeline import SCENES, START, WORDS, TOTAL
cv2.setNumThreads(1)                     # frames are already composed in parallel processes
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24
W, H, PH, Y0 = 1920, 1080, 804, 138
SHARP = .14
F = lambda n, s: ImageFont.truetype(f'{HERE}/assets/{n}.ttf', s)
_rng = np.random.default_rng(9)
_grain = [gaussian_filter(_rng.standard_normal((PH + 64, W + 64)), .62).astype(np.float32) * .4 for _ in range(4)]
yy, xx = np.mgrid[0:PH, 0:W].astype(np.float32)
_vig = 1 - .30 * np.clip((((xx / W - .5) / .62) ** 2 + ((yy / PH - .5) / .72) ** 2), 0, 1.6)[..., None] ** 1.4
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))


def raw(frames, scene, f):
    im = Image.fromarray((np.asarray(_open16(f'{frames}/{scene}/{f:04d}.png'))))
    return im


def _open16(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a is None: raise FileNotFoundError(p)
    a = a[..., ::-1].astype(np.float32) / (65535 if a.dtype == np.uint16 else 255)
    return a


def picture(frames, scene, f):
    a = _open16(f'{frames}/{scene}/{f:04d}.png')
    a = np.clip(cv2.resize(a, (W, PH), interpolation=cv2.INTER_LANCZOS4), 0, 1)
    a = np.clip(a + SHARP * (a - cv2.GaussianBlur(a, (0, 0), 1.6)), 0, 1)
    s = cv2.resize(a, (W // 4, PH // 4), interpolation=cv2.INTER_AREA)
    lum = s.max(-1, keepdims=True); hi = s * np.clip((lum - .62) / .3, 0, 1)
    b = .5 * cv2.GaussianBlur(hi, (0, 0), 4) + .5 * cv2.GaussianBlur(hi, (0, 0), 16) + .35 * cv2.GaussianBlur(hi, (0, 0), 42)
    b = cv2.resize(b, (W, PH), interpolation=cv2.INTER_LINEAR) * np.array((1.0, .74, .46), np.float32)
    k = {'s1': .25, 's3': .15, 's2': .9, 's6': .5}.get(scene, .75)
    a = 1 - (1 - a) * (1 - np.clip(b * k, 0, 1))
    return a * _vig


FADES = {'s1': (1.4, .45), 's2': (.45, .4), 's3': (.4, .35), 's4': (.35, .25), 's5': (.3, .5), 's6': (.4, .45), 's7': (.5, 0), 's8': (.7, 0)}
_tc = {}


def words(text, style):
    """Render a caption once: (rgba float layer, soft shadow)."""
    if (text, style) in _tc: return _tc[text, style]
    font, size, lead, track = {'title': ('Spectral-Light', 190, 200, 2), 'tag': ('Mono', 21, 30, 3), 'mid': ('Spectral-Light', 66, 84, .5), 'sideL': ('Spectral-Light', 46, 62, .4), 'sideR': ('Spectral-Light', 46, 62, .4)}.get(style, ('Spectral-Light', 56, 72, .4))
    f = F(font, size); L = Image.new('L', (W, PH), 0); d = ImageDraw.Draw(L); lines = text.split('\n')
    ln = lambda t: sum(d.textlength(c, font=f) + track for c in t) - track
    def width(t):                                # kerning-aware width plus tracking
        return d.textlength(t, font=f) + track * (len(t) - 1)
    n = len(lines); hgt = n * lead
    x = {'left': 120, 'lowleft': 120, 'right': 1014, 'sideL': 72, 'sideR': 1480}.get(style); y = {'left': PH * .36 - hgt / 2, 'top': 74, 'low': PH - 56 - hgt, 'lowleft': PH - 64 - hgt, 'right': 74,
         'title': PH / 2 - 128, 'mid': PH / 2 - hgt / 2 - 8, 'sideL': PH * .43 - hgt / 2, 'sideR': PH * .43 - hgt / 2, 'tag': 60}[style]
    for i, t in enumerate(lines):
        cx = x if x is not None else (W - width(t)) / 2; px = cx
        for j, c in enumerate(t):
            d.text((cx + d.textlength(t[:j], font=f) + track * j, y + i * lead), c, font=f, fill=255)
    a = np.asarray(L, np.float32) / 255
    sh = np.clip(gaussian_filter(a, 3) * 1.1 + gaussian_filter(a, 22) * 2.6, 0, .72)
    _tc[text, style] = a, sh
    return a, sh


def put(img, a, sh, alpha, col=(.965, .94, .885), dy=0):
    if alpha <= 0: return img
    if dy: a = np.roll(a, dy, 0); sh = np.roll(sh, dy, 0)
    img = img * (1 - sh[..., None] * alpha * .8)
    k = a[..., None] * alpha
    return img * (1 - k) + np.array(col, np.float32) * k


def counter(img, t):
    z = max(0, t - 1.6) / 1.15 * ss(1.0, 3.2, t)
    n = 21e6 * (1 - 2 ** -(z + 1)); al = ss(4.4, 5.0, t) * (1 - ss(10.5, 10.9, t))
    if al <= 0: return img
    L = Image.new('L', (W, PH), 0); d = ImageDraw.Draw(L)
    d.text((1016, 232), f'{n:,.0f}'.rjust(10), font=F('Mono', 30), fill=255); d.text((1214, 241), 'COINS ISSUED', font=F('Mono', 18), fill=170)
    a = np.asarray(L, np.float32) / 255
    return put(img, a, np.clip(gaussian_filter(a, 8) * 2, 0, .6), al, (.96, .70, .33))


def frame(frames, n):
    """Full frame n as uint8, letterboxed, everything but the seal."""
    t = n / FPS
    for scene, d in SCENES:
        if START[scene] <= t < START[scene] + d: break
    f = n - START[scene] * FPS; u = f / FPS
    if scene == 'title':
        g = np.exp(-u * 2.1); r = np.sqrt(((xx - W / 2) / 1100) ** 2 + ((yy - PH / 2) / 700) ** 2)[..., None]
        img = np.array((1.0, .62, .22), np.float32) * np.clip(g * 1.5 * np.exp(-r ** 2 * (1 + u * 1.8)), 0, 1) + np.array((.10, .05, .015), np.float32) * np.exp(-r ** 2 * 1.5)
    else:
        img = picture(frames, scene, f)
        if scene == 's6':                        # hide the lamp's noisy reflection in the corner
            img = img * (1 - .92 * np.clip((xx / W - .84) / .12, 0, 1) * np.clip((yy / PH - .5) / .25, 0, 1))[..., None]
        if scene == 's5':                        # open up the night after the collapse
            k = ss(7.0, 9.0, u); img = img ** (1 - .24 * k) * (1 + .06 * k)
        a, b = FADES[scene]
        k = ss(0, a, u) * (ss(d, d - b, u) if b else 1) if b else ss(0, a, u)
        img = img * k
        if scene == 's7': g = ss(7.6, 9.0, u); img = img * (1 - g) + np.array((1.0, .70, .32), np.float32) * g
        if scene == 's8':                        # soft dark ground under the words, so they never fight the seals
            m = (ss(1.25, 1.8, u) * ss(12.0, 11.4, u) * np.clip((yy / PH - .56) / .20, 0, 1) ** 1.3)[..., None]
            img = img * (1 - m) + cv2.GaussianBlur(img, (0, 0), 16) * .16 * m
            img = img * (1 - ss(16.0, 16.9, u) * .97)
    if scene == 's6': img = counter(img, u)
    for sc, a, b, text, style in WORDS:
        if sc != scene or not a <= u <= b: continue
        al = ss(a, a + .55, u) * ss(b, b - .4, u); lay = words(text, style)
        col = (.96, .70, .33) if style == 'tag' else (.965, .94, .885)
        if scene == 'title': al = ss(a, a + .5, u) * ss(b + .2, b - .35, u)
        img = put(img, *lay, al, col, dy=int(round(10 * (1 - ss(a, a + .9, u)))) if style != 'title' else 0)
    g = _grain[n % 4]; o = (n * 7919) % 60, (n * 104729) % 60
    lum = img.mean(-1, keepdims=True)
    img = img * 255 + g[o[0]:o[0] + PH, o[1]:o[1] + W, None] * (.35 + 1.1 * np.clip(1 - np.abs(lum - .35) * 1.6, 0, 1))
    out = np.zeros((H, W, 3), np.uint8); out[Y0:Y0 + PH] = np.clip(img + .5, 0, 255)
    return out
