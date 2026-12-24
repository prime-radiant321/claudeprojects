# The Heaviest Memory

A 1 min 53 s film that explains Bitcoin, and is itself a small proof-of-work chain.

A stone coin lies at the bottom of the Pacific and its owners are still rich, because everyone on Yap
remembers whose it was. Money was the memory. Bitcoin is a way for strangers to share one, made too heavy to rewrite.

## Check it

    python verify.py page/the-heaviest-memory.mp4               # recompute every seal from the file alone
    python verify.py page/the-heaviest-memory.mp4 --tamper 31   # flip one bit in second 31 and watch the rest break

`verify.py` needs only Python's standard library. `page/index.html` does the same in a browser (serve the folder: `python -m http.server -d page`).

- One block is one second of film. `seal = SHA256(SHA256(previous seal | SHA256(picture data) | second | nonce))`
  and must start with 28 zero bits.
- The previous seal is drawn into the corner of the picture before that second is encoded.
- Second 0 is sealed to the SHA-256 of the soundtrack. Nonces and the final seal are in the MP4 comment tag.
- Re-encoding the file (most social and messaging apps do) destroys the seals. The film still plays.
- This shows the structure, not the security: one computer sealed it, so one computer could reseal it.

## What is true in it

- The sunken stone: W. H. Furness, *The Island of Stone Money* (1910).
- `000000000019…` on the stone lock is the start of Bitcoin's real first block hash, 3 January 2009.
- "Close to a billion trillion guesses, every second": the network ran at roughly 915 to 985 EH/s in December 2026.
- Halving 50 coins every 210,000 blocks sums to just under 21 million. The on-screen counter is that sum.
- Simplified: an "attempt" on the lock changes every digit at once, as real hashing does, but at a few guesses a second.

## How it was made

No image, video, voice or music generation models. Everything is code.

| | |
|---|---|
| `shots/s1..s8.py`, `lib.py`, `render.py` | Blender (Cycles, CPU) scenes, rendered frame by frame |
| `audio.py` | score and sound design, timed from the same formulas as the picture |
| `timeline.py`, `post.py` | captions, grade, bloom |
| `miner.c`, `seal.py` | proof of work and encoding |
| `finish.sh` | seal, render the finale from the seals, seal that, verify |

Build: `pip install bpy numpy scipy pillow opencv-python-headless mido`, plus `ffmpeg`, `fluidsynth`,
`musescore-general-soundfont` and `sonic-pi-samples`. Then `gcc -O3 -msha -msse4.1 -mssse3 -pthread miner.c -o miner`,
`python audio.py build/score.wav`, `./worker.sh 0 1 4 frames s1 s2 s3 s4 s5 s6 s7`, `./finish.sh frames build ./miner`.
Expect several hours without a GPU.

Credits: MuseScore General soundfont (MIT); Sonic Pi samples (CC0, from freesound.org); water also uses filtered noise.
Fonts: Spectral, Cinzel, JetBrains Mono, Patrick Hand (all OFL). Textures are generated in code.
