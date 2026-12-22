[![make.fun · u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/Masque999/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/Masque999/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

# One Image: A Cat Working the Night Shift at a Convenience Store

A make.fun bounty entry: one square 1024x1024 picture of Miso the cat,
half-asleep in a tiny uniform and cap at 3 a.m., one paw parked on the
checkout scanner of a convenience store — shelves of snacks, a drinks
fridge, a till showing a fish, and a neon OPEN sign in the night window.

`main.py` renders the picture from scratch with the Python standard
library only (hand-written raster shapes on a supersampled canvas, PNG
encoded via `zlib`/`struct`; no Pillow) and writes `entry.png` to
`MAKEFUN_OUTPUT_DIR` (fallback `/output`). The output is deterministic.
