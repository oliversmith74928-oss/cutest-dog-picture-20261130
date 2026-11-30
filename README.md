[![make.fun](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/oliversmith74928-oss/cutest-dog-picture-20261130/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/oliversmith74928-oss/cutest-dog-picture-20261130/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)

# Cutest Dog Picture Showdown

A make.fun bounty entry: a program that draws one cute dog picture.

## The picture

A golden retriever puppy sitting in a cardboard box on a sunny day,
wearing a tiny red scarf, with big shiny eyes, pink blush cheeks and
its tongue out happily. Floating hearts, a tennis ball and little
flowers on the grass complete the scene.

## How it works

`main.py` is pure Python standard library — no Pillow, no third-party
packages. A small built-in rasterizer (filled ellipses, polygons,
rounded rectangles, thick lines and arcs) paints a 1024x1024 RGB
canvas, and a hand-written PNG encoder (signature, IHDR, zlib IDAT,
IEND) writes the picture to `$MAKEFUN_OUTPUT_DIR/entry.png`.

The program is fully deterministic: two runs produce byte-identical
PNG output. It never writes into the repository directory — only into
`$MAKEFUN_OUTPUT_DIR`.
