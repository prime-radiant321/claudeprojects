"""Turn frames into a chain.  python seal.py FRAMES BUILD [--until SECOND] [--bits 28]
Each second of picture is encoded, hashed together with the previous second's seal, and mined until the
double SHA-256 starts with enough zeros. That seal is then drawn into the NEXT second before it is encoded,
so every second physically contains the fingerprint of the one before."""
import argparse, hashlib, json, os, subprocess, sys, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
import post
from timeline import TOTAL
FPS = 24


def vcl(h264):
    """Coded-picture NAL units of an Annex-B stream, length-prefixed: exactly what verify.py hashes."""
    out, i, n = [], h264.find(b'\0\0\1'), len(h264)
    while 0 <= i < n:
        j = h264.find(b'\0\0\1', i + 3); e = j if j >= 0 else n
        nal = h264[i + 3:e].rstrip(b'\0') if j >= 0 else h264[i + 3:e]
        if nal and nal[0] & 31 in (1, 5): out.append(len(nal).to_bytes(4, 'big') + nal)
        i = j
    return b''.join(out)


def second(a):
    frames, k = a
    return np.stack([post.frame(frames, k * FPS + i) for i in range(FPS)])


def stamp(fr, k, prev, fonts={}):
    f = fonts.setdefault('f', post.F('Mono', 18))
    im = Image.new('RGB', (1920, 70)); d = ImageDraw.Draw(im); x = 1800 - d.textlength(prev, font=f)
    z = len(prev) - len(prev.lstrip('0')) if k else 0
    lab = f'SECOND {k:03d} OF {TOTAL}'; to = 'SEALED TO SECOND %03d' % (k - 1) if k else 'SEALED TO THE SOUNDTRACK'
    d.text((x, 4), to, font=f, fill=(122, 117, 109)); d.text((120, 32), lab, font=f, fill=(122, 117, 109))
    d.text((x, 32), prev[:z], font=f, fill=(226, 160, 70)); d.text((x + d.textlength(prev[:z], font=f), 32), prev[z:], font=f, fill=(160, 153, 141))
    fr[:, 975:1045] = np.asarray(im); return fr


def encode(fr, path, crf):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-bf', '0',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-x264-params', 'keyint=24:min-keyint=24:scenecut=0:open-gop=0:aq-mode=3', '-f', 'h264', path], input=fr.tobytes(), check=True)
    return open(path, 'rb').read()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('frames'); ap.add_argument('build'); ap.add_argument('--until', type=int, default=TOTAL)
    ap.add_argument('--bits', type=int, default=28); ap.add_argument('--crf', type=float, default=20); ap.add_argument('--miner', default='./miner'); ap.add_argument('--procs', type=int, default=3)
    a = ap.parse_args(); os.makedirs(a.build + '/seg', exist_ok=True); cj = a.build + '/chain.json'
    # the soundtrack comes first: its hash is what second 0 is sealed to
    aac = a.build + '/audio.m4a'
    if not os.path.exists(aac): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.build + '/score.wav', '-c:a', 'aac', '-b:a', '192k', '-t', str(TOTAL), aac], check=True)
    import verify
    ah = hashlib.sha256(verify.Mp4(open(aac, 'rb').read()).audio()).hexdigest()
    chain = json.load(open(cj)) if os.path.exists(cj) else {'audio': ah, 'bits': a.bits, 'blocks': []}
    assert chain['audio'] == ah and chain['bits'] == a.bits, 'soundtrack or difficulty changed: start a new build folder'
    k0 = len(chain['blocks'])
    with Pool(a.procs) as pool:
        for k, fr in zip(range(k0, a.until), pool.imap(second, [(a.frames, k) for k in range(k0, a.until)])):
            t = time.time(); prev = chain['blocks'][-1]['seal'] if k else ah
            fr = stamp(fr, k, prev); data = encode(fr, f'{a.build}/seg/{k:03d}.h264', a.crf)
            pic = hashlib.sha256(vcl(data)).hexdigest()
            head = bytes.fromhex(prev) + bytes.fromhex(pic) + k.to_bytes(4, 'big')
            nonce, seal, tries = subprocess.run([a.miner, head.hex(), str(a.bits)], capture_output=True, text=True, check=True).stdout.split()
            assert hashlib.sha256(hashlib.sha256(head + int(nonce).to_bytes(8, 'big')).digest()).hexdigest() == seal
            chain['blocks'].append({'picture': pic, 'nonce': int(nonce), 'seal': seal, 'tries': int(tries)})
            Image.fromarray(fr[12][138:942]).resize((640, 268), Image.LANCZOS).save(f'{a.build}/seg/{k:03d}.png')
            json.dump(chain, open(cj, 'w'))
            print(f'second {k:3d}  {seal[:20]}  {int(tries):>12,} guesses  {len(data)//1024:4d} KB  {time.time()-t:.1f}s', flush=True)
    if len(chain['blocks']) >= 93 and a.until < TOTAL: atlas(a.build, chain)
    if len(chain['blocks']) == TOTAL: mux(a.build, chain)


def atlas(build, chain):
    """One still per second with its own seal underneath, for the finale."""
    A = Image.new('RGB', (640 * 8, 320 * 12)); f = post.F('Mono', 27); g = post.F('Mono', 27)
    for k in range(93):
        c = Image.new('RGB', (640, 320), (10, 10, 11)); c.paste(Image.open(f'{build}/seg/{k:03d}.png'), (0, 0)); d = ImageDraw.Draw(c)
        s = chain['blocks'][k]['seal']; z = len(s) - len(s.lstrip('0')); x = 16
        d.text((x, 278), s[:z], font=f, fill=(255, 176, 74)); d.text((x + d.textlength(s[:z], font=f), 278), s[z:27], font=f, fill=(190, 182, 168))
        d.text((572, 278), f'{k:03d}', font=g, fill=(120, 112, 100)); A.paste(c, (k % 8 * 640, k // 8 * 320))
    A.save(build + '/atlas.png')


def mux(build, chain):
    with open(build + '/all.h264', 'wb') as o:
        for k in range(TOTAL): o.write(open(f'{build}/seg/{k:03d}.h264', 'rb').read())
    note = json.dumps({'sealed-film': 1, 'bits': chain['bits'], 'nonces': [b['nonce'] for b in chain['blocks']], 'tip': chain['blocks'][-1]['seal']}, separators=(',', ':'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-f', 'h264', '-i', build + '/all.h264', '-i', build + '/audio.m4a', '-map', '0:v', '-map', '1:a', '-c', 'copy',
        '-metadata', 'title=The Heaviest Memory', '-metadata', 'comment=' + note, '-movflags', '+faststart', build + '/the-heaviest-memory.mp4'], check=True)


if __name__ == '__main__': main()
