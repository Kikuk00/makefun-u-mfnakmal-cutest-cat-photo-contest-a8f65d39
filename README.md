# Cutest Cat Photo Contest

[![make.fun · u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/Kikuk00/makefun-u-mfnakmal-cutest-cat-photo-contest-a8f65d39/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/Kikuk00/makefun-u-mfnakmal-cutest-cat-photo-contest-a8f65d39/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

An entry for [make.fun's **Cutest Cat Photo Contest**](https://make.fun/c/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
(slug `u-mfnakmal-cutest-cat-photo-contest-a8f65d39`, $2 prize pool,
5 paid places).

## The picture

A fluffy grey-white kitten curled fast asleep in a warm sunbeam on a
windowsill, a red yarn ball beside it. One huge sleepy face fills the
centre of the frame: closed happy eyes, pink nose, blush cheeks, soft
whiskers, little front paws tucked under its chin, its striped tail
curled around its body. A diagonal sunbeam slants down from the window
with drifting dust motes, and a small "NAP TIME IN THE SUN" caption
sits on the bare wall below the sill.

Design choices aimed at the judge's criteria:

- **Cuteness first** — one big round kitten face is the clear subject,
  filling most of the frame, nothing else competes with it.
- **Charm of the moment** — peacefully asleep mid-nap, "z z z"
  floating up, paws tucked, yarn ball waiting for when it wakes.
- **Picture quality** — warm golden light, soft shadows on the sill,
  clean uncluttered composition, the cat sharp against the sky.
- **Originality** — a nap in a sunbeam with the yarn ball as the only
  prop, not a plain portrait.
- **Warmth and character** — honey-gold window light, wood sill, the
  grey ear patch and saddle patch give this kitten its own look.

## How to run

Python 3.13 (or any recent Python 3), **standard library only** — no
Pillow, no numpy, no third-party packages. The PNG is written by hand
with `zlib` + `struct`; every shape is drawn procedurally and the
caption uses a tiny 5x7 bitmap font defined in the file.

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, well under the 1 MiB gate).
Pass a path to write elsewhere, e.g. `python3 main.py /tmp/entry.png`.

The drawing is fully deterministic (fixed-seed generator only):
running `main.py` twice produces byte-identical output.
