#!/usr/bin/env python3
"""python verify.py the-heaviest-memory.mp4 [--tamper SECOND]
Checks the film's chain from the file alone. Standard library only; trusts nothing but SHA-256.
--tamper flips one bit inside that second (in memory) so you can watch everything after it break."""
import hashlib, json, sys


class Mp4:
    def __init__(self, d):
        self.d = d; self.tracks = {}
        for mv in self.boxes(0, len(d), b'moov'):
            for tr in self.boxes(*mv, b'trak'):
                md = self.path(tr, b'mdia'); kind = d[self.path(md, b'hdlr')[0] + 8:][:4]
                self.tracks[kind] = self.path(self.path(md, b'minf'), b'stbl')

    def boxes(self, a, b, want):
        while a + 8 <= b:
            n = int.from_bytes(self.d[a:a + 4], 'big'); h = 8
            if n == 1: n = int.from_bytes(self.d[a + 8:a + 16], 'big'); h = 16
            if n == 0: n = b - a
            if self.d[a + 4:a + 8] == want: yield a + h, a + n
            a += n

    def path(self, r, *names):
        for x in names: r = next(self.boxes(*r, x))
        return r

    def u32(self, a, n=1): return [int.from_bytes(self.d[a + 4 * i:a + 4 * i + 4], 'big') for i in range(n)]

    def samples(self, kind):
        """(offset, size) of every sample in a track."""
        st = self.tracks[kind]; z = self.path(st, b'stsz')[0]; fixed, n = self.u32(z + 4, 2)
        size = [fixed] * n if fixed else self.u32(z + 12, n)
        c = next(self.boxes(*st, b'stco'), None)
        if c: off = self.u32(c[0] + 8, self.u32(c[0] + 4)[0])
        else:
            c = self.path(st, b'co64')[0]; off = [int.from_bytes(self.d[c + 8 + 8 * i:c + 16 + 8 * i], 'big') for i in range(self.u32(c + 4)[0])]
        s = self.path(st, b'stsc')[0]; e = [self.u32(s + 8 + 12 * i, 2) for i in range(self.u32(s + 4)[0])] + [[len(off) + 1, 0]]
        out, k = [], 0
        for (first, per), (nxt, _) in zip(e, e[1:]):
            for ch in range(first - 1, nxt - 1):
                p = off[ch]
                for _ in range(per): out.append((p, size[k])); p += size[k]; k += 1
        return out

    def audio(self): return b''.join(self.d[p:p + n] for p, n in self.samples(b'soun'))

    def seconds(self):
        """Coded picture data grouped by keyframe: one group per second of film."""
        out = []
        for p, n in self.samples(b'vide'):
            e, key, units = p + n, False, []
            while p < e:
                m = self.u32(p)[0]; t = self.d[p + 4] & 31; key |= t == 5
                if t in (1, 5): units.append(self.d[p:p + 4 + m])
                p += 4 + m
            if key: out.append([])
            out[-1] += units
        return [b''.join(u) for u in out]

    def note(self):
        i = self.d.find(b'{"sealed-film"'); return json.JSONDecoder().raw_decode(self.d[i:i + 100000].decode('latin1'))[0]


def check(seconds, audio, note):
    prev = hashlib.sha256(audio).digest(); rows = []
    for k, (pic, nonce) in enumerate(zip(seconds, note['nonces'])):
        head = prev + hashlib.sha256(pic).digest() + k.to_bytes(4, 'big') + nonce.to_bytes(8, 'big')
        prev = hashlib.sha256(hashlib.sha256(head).digest()).digest()
        rows.append((int.from_bytes(prev, 'big') >> (256 - note['bits']) == 0, prev.hex()))
    return rows


if __name__ == '__main__':
    film = Mp4(open(sys.argv[1], 'rb').read()); note = film.note(); sec = film.seconds()
    if '--tamper' in sys.argv:
        k = int(sys.argv[sys.argv.index('--tamper') + 1]); b = bytearray(sec[k]); b[len(b) // 2] ^= 1; sec[k] = bytes(b)
    rows = check(sec, film.audio(), note)
    for k, (ok, seal) in enumerate(rows): print(f"second {k:3d}  {'sealed' if ok else 'BROKEN'}  {seal}")
    good = all(ok for ok, _ in rows) and rows[-1][1] == note['tip'] and len(sec) == len(note['nonces'])
    print(f"\n{sum(ok for ok, _ in rows)} of {len(sec)} seconds sealed. " + ('The film is exactly as it was made.' if good else 'This film has been altered.'))
    sys.exit(not good)
