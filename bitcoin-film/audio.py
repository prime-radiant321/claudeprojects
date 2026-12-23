"""Score and sound design. Instruments are the sampled players of MuseScore General (MIT);
effects are CC0 field recordings from the sonic-pi-samples package; water adds filtered noise."""
import glob, math, os, subprocess, sys
import numpy as np, mido
from scipy.signal import fftconvolve, butter, sosfilt
from timeline import START, TOTAL
SR = 48000; L = int((TOTAL + .0) * SR)
OUT = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'; TMP = os.path.dirname(os.path.abspath(OUT))
SF = '/usr/share/sounds/sf3/MuseScore_General_Full.sf3'
rng = np.random.default_rng(1)
dry, wet = np.zeros((L + SR * 8, 2)), np.zeros((L + SR * 8, 2))


def load(n):
    f = f'/usr/share/sonic-pi/samples/{n}.flac'
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    return a.reshape(-1, 2).astype(float)


CACHE = {}
def fx(n, t, g=1.0, rate=1.0, pan=0.0, send=.3, dur=None, fin=0, fout=0, lp=None, hp=None, rev=False):
    a = CACHE.setdefault(n, load(n))
    if rate != 1: a = np.stack([np.interp(np.arange(0, len(a) - 1, rate), np.arange(len(a)), a[:, c]) for c in (0, 1)], 1)
    if rev: a = a[::-1]
    if dur:
        k = int(dur * SR)
        while len(a) < k:                                    # loop with crossfade
            x = min(len(a) // 3, SR); r = np.linspace(0, 1, x)[:, None]
            a = np.concatenate([a[:-x], a[-x:] * (1 - r) + a[:x] * r, a[x:]])
        a = a[:k]
    a = a.copy()
    if lp: a = sosfilt(butter(2, lp, 'low', fs=SR, output='sos'), a, 0)
    if hp: a = sosfilt(butter(2, hp, 'high', fs=SR, output='sos'), a, 0)
    if fin: k = int(fin * SR); a[:k] *= np.linspace(0, 1, k)[:len(a), None] ** 2
    if fout: k = min(len(a), int(fout * SR)); a[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    add(a * g, t, pan, send)


def add(a, t, pan=0, send=.3):
    i = int(t * SR)
    if i < 0: a = a[-i:]; i = 0
    a = a[:len(dry) - i] * np.array([math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)]) * 1.414
    dry[i:i + len(a)] += a; wet[i:i + len(a)] += a * send


def noise_bed(t0, t1, lo, hi, env, g, send=.2):
    n = int((t1 - t0) * SR); a = rng.standard_normal((n, 2))
    a = sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), a, 0)
    add(a * np.interp(np.arange(n) / SR + t0, *zip(*env))[:, None] * g, t0, 0, send)


# ---------- score: 60 bpm, so beats are seconds ----------
N = {'C': 0, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'Gb': 6, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
def p(s): return N[s[:-1]] + 12 * (int(s[-1]) + 1)
PARTS = {}
def note(inst, t, d, pitch, v):
    PARTS.setdefault(inst, []).append((t, d, p(pitch) if isinstance(pitch, str) else pitch, int(max(1, min(127, v)))))
def chord(inst, t, d, ps, v):
    for q in ps.split(): note(inst, t + rng.uniform(0, .02), d, q, v)
PROG = dict(piano=0, harp=46, strings=48, slow=49, cello=42, bass=43, choir=52, pizz=45, timp=47, bells=14, celesta=8, horn=60)
GAIN = dict(piano=2.6, harp=1.5, strings=.8, slow=.8, cello=1.2, bass=1.0, choir=.55, pizz=.9, timp=.9, bells=.6, celesta=2.2, horn=.6)
SEND = dict(piano=.45, harp=.5, strings=.4, slow=.45, cello=.35, bass=.2, choir=.6, pizz=.35, timp=.4, bells=.7, celesta=.6, horn=.5)
S = START
# s1: the theme, five falling notes over a low D
chord('bass', 0, 8.3, 'D2', 58); chord('bass', 8, 4.2, 'G1', 58); chord('bass', 12, 4.2, 'A1', 60)
chord('slow', .5, 4, 'D3 A3', 40); chord('slow', 4, 4.2, 'D3 Bb3 F4', 44); chord('slow', 8, 4.2, 'D3 Bb3 G4', 46); chord('slow', 12, 4.2, 'E3 A3 D4', 48)
def theme(t, oct=0, v=62, inst='piano'):
    for dt, q in ((0, 'A4'), (1, 'F4'), (1.5, 'E4'), (2, 'D4'), (4, 'Bb4'), (5, 'G4'), (5.5, 'F4'), (6, 'D4')): note(inst, t + dt, 2.6, p(q) + 12 * oct, v)
theme(1.4); theme(9.2, 0, 56); note('piano', 13.5, 3, 'C#5'.replace('C#', 'Db'), 50)
# s2: warmth; the harp gathers as the lamps join
t = S['s2']
for k, (b, c) in enumerate([('F2', 'F3 A3 C4'), ('E2', 'E3 G3 C4'), ('D2', 'D3 F3 A3'), ('Bb1', 'D3 F3 Bb3'), ('C2', 'E3 G3 C4')]):
    chord('bass', t + 2 * k, 2.2, b, 60); chord('strings', t + 2 * k, 2.3, c, 48 + 5 * k)
    if k > 1: chord('choir', t + 2 * k, 2.3, c, 40 + 8 * k)
    st = [1, .5, .25, .25, .25][k]; q = [x for o in (0, 12, 24) for x in [p(z) + o for z in c.split()]]
    for j in range(int(2 / st)): note('harp', t + 2 * k + j * st, 1.5, q[(j * 2 + j // 4) % len(q)] , 50 + 5 * k)
for dt, q in ((1, 'A4'), (2, 'G4'), (3, 'C5'), (4, 'A4'), (5.5, 'F4'), (6, 'D5'), (7.5, 'C5'), (8, 'G4')): note('cello', t + dt, 1.4, q, 66)
# s3: bare, then wrong
t = S['s3']
chord('cello', t, 4.5, 'D3', 48); note('piano', t + .7, 3, 'A4', 54); note('piano', t + 1.7, 3, 'F4', 50); note('piano', t + 2.7, 3, 'D4', 50)
chord('slow', t + 7.2, 4.8, 'D3 Eb3 A3', 50); chord('bass', t + 7.2, 4.8, 'D2', 54)
for dt, q in ((7.6, 'A4'), (8.6, 'Gb4'), (9.6, 'Eb4'), (10.6, 'D4')): note('piano', t + dt, 2.6, q, 52)
# s4: the guessing engine, then the lock opens in D major
t = S['s4']; STOP = 9.0
f = lambda x: .8 * x + .125 * x ** 2 + .0155 * x ** 3 + .0004 * x ** 4
ts = np.linspace(0, STOP, 20000); G = np.array([f(x) for x in ts]); ticks = [float(np.interp(k, G, ts)) for k in range(1, int(f(STOP)) + 1)]
row = 'D3 A3 F3 D4 Bb3 A3 E3 F3'.split()
for k, x in enumerate(ticks):
    u = x / STOP; note('pizz', t + x, .3, p(row[k % 8]) + (12 if k % 5 == 4 else 0), 56 + 40 * u)
    fx('elec_tick', t + x, .10 + .10 * u, .55 + .1 * (k % 3), pan=(-.4, .3, .1)[k % 3], send=.5)
    fx('elec_wood', t + x + .02, .30 + .35 * u, .5 + .06 * (k % 4), pan=(.4, -.3, 0)[k % 3], send=.4)
    fx('perc_impact2', t + x, .05 + .12 * u, .6, send=.3, lp=900)
for k, (c, b) in enumerate([('D3 A3', 'D2'), ('D3 Bb3', 'Bb1'), ('E3 A3 Db4', 'A1')]):
    chord('strings', t + 3 * k, 3.1, c, 42 + 14 * k); chord('bass', t + 3 * k, 3, b, 56 + 12 * k)
fx('ambi_dark_woosh', t + STOP - 1.35, .55, 1.0, send=.4)
h = t + STOP
fx('misc_cineboom', h - 1.67, .6, 1.0, send=.3); fx('perc_impact1', h, .8, .5, send=.6); fx('perc_bell2', h, .8, .5, send=.7)
chord('timp', h, 2, 'D2', 100); chord('bass', h, 5.8, 'D2 D1', 84); chord('strings', h, 5.8, 'D3 A3 D4 F#4', 78); chord('choir', h, 5.8, 'D4 F#4 A4', 78)
for dt, q in ((0, 'D5'), (1.5, 'A5'), (2, 'F#5'), (3, 'E5'), (3.5, 'D5')): note('bells', h + dt, 3, q, 70); note('piano', h + dt, 3, q, 62)
# s5: the thread, the cut, the collapse, the field
t = S['s5']; CUT, EDIT, NS = 6.2, 7, 20
for k in range(int(CUT * 4)):
    c = 'D3 A3 F3 A3 D3 Bb3 G3 Bb3'.split() if k // 8 % 2 == 0 else 'E3 C4 G3 C4 E3 A3 Db4 A3'.split()
    note('cello', t + k / 4, .3, c[k % 8], 56 + k)
chord('bass', t, 2, 'D2', 60); chord('bass', t + 2, 2, 'C2', 62); chord('bass', t + 4, 2.1, 'A1', 66); chord('strings', t + 2, 2, 'E3 G3 C4', 46); chord('strings', t + 4, 2.1, 'E3 A3 Db4', 56)
fx('perc_impact1', t + CUT, .9, .42, send=.9); fx('ambi_dark_woosh', t + CUT + .1, .5, .6, send=.6, lp=900)
for i in range(EDIT, NS):                                   # contact when a stone reaches its neighbour, landing at the end of its fall
    t0 = CUT + .5 + (i - EDIT) * .30 - .004 * (i - EDIT) ** 2; k = i - EDIT
    fx('perc_impact1', t + t0 + .45, .30, .55 + .03 * (k % 4), pan=-.3 + .05 * k, send=.45); fx('drum_tom_lo_hard', t + t0 + .74, .42, .42 + .02 * (k % 3), pan=-.3 + .05 * k, send=.4, lp=1500)
fx('bd_boom', t + CUT + .5 + 12 * .3 + .2, .55, .7, send=.4)
chord('bass', t + CUT, 4.2, 'D1 Eb2', 60)
for k, (d, b, c, ch) in enumerate([(10.4, 'Bb1', 'F3 Bb3 D4', 'Bb3 D4 F4'), (12.4, 'F2', 'F3 A3 C4', 'C4 F4 A4'), (14.4, 'C2', 'G3 C4 E4', 'C4 E4 G4')]):
    chord('bass', t + d, 2.4, b, 66 + 6 * k); chord('strings', t + d, 2.4, c, 58 + 8 * k); chord('choir', t + d, 2.4, ch, 56 + 10 * k); chord('horn', t + d, 2.3, c.split()[0], 50 + 8 * k)
for k in range(26): note('harp', t + 10.6 + k * .24, 1.4, [65, 70, 74, 77, 82, 86, 82, 77][k % 8] if k < 8 else [65, 69, 72, 77, 81, 84, 81, 77][k % 8] if k < 16 else [67, 72, 76, 79, 84, 88, 84, 79][k % 8], 50 + k)
# s6: one note per halving; each climbs and shortens but the phrase never quite arrives
t = S['s6']
for k, (b, c) in enumerate([('D2', 'F3 A3 D4'), ('Bb1', 'F3 Bb3 D4'), ('G1', 'G3 Bb3 D4'), ('A1', 'G3 A3 Db4')]): chord('bass', t + 2.75 * k, 2.9, b, 56); chord('slow', t + 2.75 * k, 2.9, c, 46 + 3 * k)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))
z = lambda x: max(0, x - 1.6) / 1.15 * sm(1.0, 3.2, x)
xs = np.linspace(0, 11, 11000); Z = np.array([z(x) for x in xs]); sc = [62, 65, 69, 72, 74, 77, 81, 84, 86, 89]
for k in range(0, int(Z[-1]) + 1):
    x = float(np.interp(k, Z, xs)) if k else .15
    note('celesta', t + x, 2, sc[k], 78 - 3 * k); note('piano', t + x, 2, sc[k] - 12, 66 - 2 * k); fx('perc_bell', t + x, .30 * .86 ** k, .6 * 1.12 ** k, pan=-.4 + .1 * k, send=.6, fout=2)
# s7: the theme comes home in major
t = S['s7']
for k, (b, c) in enumerate([('D2', 'D3 A3 F#4'), ('B1', 'D3 B3 F#4'), ('G1', 'D3 B3 G4'), ('A1', 'E3 A3 Db4')]):
    chord('bass', t + 2.25 * k, 2.4, b, 58 + 8 * k); chord('strings', t + 2.25 * k, 2.4, c, 46 + 14 * k); chord('choir', t + 2.25 * k, 2.4, c, 30 + 20 * k)
for dt, q in ((.8, 'A4'), (1.8, 'F#4'), (2.3, 'E4'), (2.8, 'D4'), (4.6, 'B4'), (5.6, 'A4'), (6.1, 'F#4'), (6.8, 'E4')): note('piano', t + dt, 2.6, q, 64); note('cello', t + dt, 1.2, p(q) - 12, 60)
fx('perc_bell2', t + 7.0, .5, .5, rev=False, send=.7); fx('drum_cymbal_soft', t + 7.1, .5, .30, send=.6, rev=True)
# title
t = S['title']
fx('misc_cineboom', t - 1.67, .8, 1, send=.35); fx('bd_boom', t, .55, .6, send=.4); chord('timp', t, 3, 'D2', 108)
chord('bass', t, 5.5, 'D1 D2', 92); chord('strings', t, 5, 'D3 A3 D4 F#4 A4', 86); chord('choir', t, 5, 'D4 F#4 A4 D5', 84); chord('horn', t, 4.5, 'D3 A3', 76); chord('bells', t, 5, 'D5 A5', 70)
# s8: small again. The edit turns it sour, the seal puts it right
t = S['s8']
chord('slow', t + 2, 5.8, 'D3 A3', 36); chord('slow', t + 4.2, 4, 'G3 B3', 38)
for dt, q in ((.9, 'A4'), (1.9, 'F#4'), (2.4, 'E4'), (2.9, 'D4'), (4.2, 'B4'), (5.2, 'G4'), (5.7, 'F#4'), (6.2, 'D4')): note('piano', t + dt, 2.8, q, 56)
fx('perc_impact1', t + 8.6, .7, .42, send=.9); chord('slow', t + 8.6, 3.2, 'D3 Eb3 Ab3', 60); chord('bass', t + 8.6, 3.2, 'D2', 66)
for k in range(24): fx('elec_tick', t + 8.8 + k * .11, .10, .5 - .008 * k, pan=-.5 + k * .04, send=.5); fx('elec_wood', t + 8.8 + k * .11, .25, .6 - .01 * k, pan=-.5 + k * .04, send=.4)
for dt, d, b, c in ((11.8, 2.1, 'G1', 'D3 G3 B3'), (13.8, 2.1, 'A1', 'E3 A3 Db4'), (15.8, 4.2, 'D2', 'D3 A3 D4 F#4')):
    chord('bass', t + dt, d + .1, b, 66); chord('strings', t + dt, d + .1, c, 58); chord('choir', t + dt, d + .1, c, 56)
for dt, q in ((12, 'B4'), (13, 'D5'), (13.9, 'Db5'), (14.9, 'E5'), (15.9, 'D5'), (16.9, 'A4'), (17.4, 'F#4'), (17.9, 'D4')): note('piano', t + dt, 2.8, q, 60)
note('bells', t + 17.9, 3, 'D5', 40)

# ---------- places ----------
a, b = 0, S['s2']
def under(a, b, g):                                          # the sea floor: slowed glass and steam, deep noise
    fx('ambi_haunted_hum', a, .35 * g, .35, dur=b - a, fin=1.5, fout=1.5, lp=500, send=.4); fx('ambi_sauna', a, .22 * g, .22, dur=b - a, fin=2, fout=1.2, lp=700, send=.2)
    noise_bed(a, b, 30, 260, [(a, .3), (a + 2, 1), ((a + b) / 2, .65), (b - 1, 1), (b, 0)], .16 * g)
    for q in np.arange(a + 1, b - .5, 2.6): fx('perc_swash', q + rng.uniform(0, 1.5), .06 * g, rng.uniform(.5, .9), pan=rng.uniform(-.7, .7), send=.7, lp=1800)
under(a, b, 1); under(S['s7'], S['title'], .8)
t = S['s2']                                                  # night shore: gentle surf
noise_bed(t, t + 10.5, 250, 5200, [(t + x, .35 + .65 * max(0, math.sin(x * 1.25 - .5)) ** 2 if 0 < x < 10 else 0) for x in np.arange(0, 10.5, .1)], .035)
t = S['s3']                                                  # the wave: distant, rush, hiss, drain
env = [(0, 0), (.5, .16), (3.4, .22), (4.6, .55), (6.2, 1.0), (7.1, .62), (8.5, .42), (10.5, .22), (12, .0)]
noise_bed(t, t + 12, 180, 1600, [(t + x, y) for x, y in env], .17); noise_bed(t, t + 12, 1600, 9000, [(t + x + .25, y ** 1.4) for x, y in env], .075)
fx('ambi_sauna', t + 4.4, .42, .8, dur=6.5, fin=1.5, fout=3.5, send=.2, hp=300)
t = S['s4']; fx('ambi_drone', t, .16, .25, dur=9, fin=2, fout=.2, lp=300, send=.3); fx('ambi_glass_hum', h, .25, .5, dur=5.8, fin=.3, fout=3, send=.5)
t = S['s5']; fx('ambi_glass_rub', t + .1, .10, .5, dur=5.8, fin=1, fout=.4, send=.6, lp=2500); fx('loop_drone_g_97', t + 10, .0, 1, send=0)
t = S['s6']; fx('ambi_glass_hum', t, .22, .75, dur=11, fin=1.5, fout=2, send=.5)
t = S['s8']; fx('ambi_glass_hum', t + 1, .12, .5, dur=18, fin=2, fout=5, send=.5)

for inst, ev in PARTS.items():
    m = mido.MidiFile(ticks_per_beat=1000); tr = mido.MidiTrack(); m.tracks.append(tr)
    tr += [mido.MetaMessage('set_tempo', tempo=1000000), mido.Message('program_change', program=PROG[inst])]
    e = sorted([(t, 1, q, v) for t, d, q, v in ev] + [(t + d, 0, q, 0) for t, d, q, v in ev]); last = 0
    for t, on, q, v in e:
        tick = int(t * 1000); tr.append(mido.Message('note_on' if on else 'note_off', note=q, velocity=v, time=tick - last)); last = tick
    mid = f'{TMP}/{inst}.mid'; wav = f'{TMP}/{inst}.raw'; m.save(mid)
    subprocess.run(['fluidsynth', '-ni', '-g', '.5', '-R', '0', '-C', '0', '-r', str(SR), '-T', 'raw', '-O', 'float', '-F', wav, SF, mid], check=True, capture_output=True)
    a = np.fromfile(wav, np.float32).reshape(-1, 2).astype(float)
    print(f'{inst:8s} notes {len(ev):4d} peak {np.abs(a).max():.2f}'); add(a * GAIN[inst] * 1.6, 0, 0, SEND[inst])
# hall: decorrelated decaying noise, darker as it dies
n = int(3.6 * SR); T = np.arange(n) / SR
ir = sum(sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), rng.standard_normal((n, 2)), 0) * np.exp(-6.9 * T / rt)[:, None] for lo, hi, rt in ((60, 400, 3.4), (400, 2200, 2.7), (2200, 8000, 1.5)))
ir[:int(.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
mix = dry + .55 * np.stack([fftconvolve(wet[:, c], ir[:, c])[:len(wet)] for c in (0, 1)], 1)
mix = sosfilt(butter(2, 26, 'high', fs=SR, output='sos'), mix, 0)[:L]
k = int(1.6 * SR); mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.3; mix[:2400] *= np.linspace(0, 1, 2400)[:, None]
# gentle levelling so the sea floor is audible on a phone and the hits still hit
e = np.sqrt(np.maximum(1e-9, sosfilt(butter(1, 1.2, 'low', fs=SR, output='sos'), (mix ** 2).mean(1)))); ref = np.sort(e)[int(.9 * L)]
mix *= np.clip((np.maximum(e, ref * .06) / ref) ** -.42, .5, 3.2)[:, None]
mix *= .27 / np.sqrt(np.sort((mix ** 2).mean(1))[int(.97 * L)])   # level by loud passages
mix = np.tanh(mix * .9) / .95                                  # soft limiter
print('peak %.3f rms %.3f' % (np.abs(mix).max(), np.sqrt((mix ** 2).mean())))
import wave
w = wave.open(OUT, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -.98, .98) * 32767).astype('<i2').tobytes()); w.close()
from timeline import SCENES
for s, d in SCENES:
    q = mix[int(START[s] * SR):int((START[s] + d) * SR)]; print(s, 'rms/s', ' '.join('%.2f' % np.sqrt((q[i * SR:(i + 1) * SR] ** 2).mean()) for i in range(d)))
