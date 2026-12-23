"""python render.py SHOT [--start a --end b --step n --scale 1.0 --spp n --out dir --stride k/n]
Renders any missing frames of a shot, so an interrupted run just resumes."""
import argparse, importlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib
ap = argparse.ArgumentParser()
ap.add_argument('shot'); ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int)
ap.add_argument('--step', type=int, default=1); ap.add_argument('--frames', default='')
ap.add_argument('--scale', type=float, default=1); ap.add_argument('--spp', type=int)
ap.add_argument('--out', default='frames'); ap.add_argument('--threads', type=int, default=0)
a = ap.parse_args()
m = importlib.import_module('shots.' + a.shot)
s = m.build() or bpy.context.scene
s.render.resolution_percentage = round(100 * a.scale)
if a.spp: s.cycles.samples = a.spp
if a.threads: s.render.threads_mode = 'FIXED'; s.render.threads = a.threads
out = os.path.join(a.out, a.shot); os.makedirs(out, exist_ok=True)
fr = [int(x) for x in a.frames.split(',')] if a.frames else range(a.start, min(a.end or m.N, m.N), a.step)
for f in fr:
    p = os.path.abspath(f'{out}/{f:04d}.png')
    if os.path.exists(p) and not a.frames: continue
    t = time.time()
    s.frame_set(f)
    s.cycles.seed = f
    m.update(f / lib.FPS)
    s.render.filepath = p[:-4] + '.tmp.png'
    bpy.ops.render.render(write_still=True)
    os.replace(p[:-4] + '.tmp.png', p)
    print(f'FRAME {a.shot} {f} {time.time()-t:.2f}s', flush=True)
