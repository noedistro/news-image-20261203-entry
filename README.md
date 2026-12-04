# Thursday 3 December 2026 — the world in one day

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/c/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/noedistro/news-image-20261203-entry/rank.svg)](https://make.fun/c/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/noedistro/news-image-20261203-entry/reward.svg)](https://make.fun/c/news-image-20261203)

An entry for the [make.fun](https://make.fun) competition
[news-image-20261203](https://make.fun/c/news-image-20261203): sum up
Thursday 3 December 2026's world news in one image.

The entry is a one-page newspaper front page, 1024×1024: 31 stories
across 10 regions — 11 pictured story cards plus 20 numbered ALSO
rows. A wide Kyiv hero card (the struck Oasis mall) leads, beside
two compact chart leads — the November temperature record as a
zero-baseline horizontal gauge and Delhi's 177–65 parliament vote
as honest horizontal bars — each with a one-line WHY. Above them a
Thursday-in-Numbers strip carries five sourced statistics and a
UTC timeline. Eight medium cards follow, each with a drawn scene
of at least five semantic elements that names its story. Every
story carries its source outlet and a status chip (CONFIRMED,
REPORTED or CLAIM), plus a date tag — TODAY for events that
happened or were first reported on 3 December 2026, UPDATE for
3 December developments whose earlier origin date is named on the
panel. A numbered pin map locates the 11 panels, and a DATE CHECK
bar lists well-known stories that are *not* 3 December news and
why they appear only as background. The type hierarchy is tiered
so the date, the strip numbers, the hero headline and the scene
silhouettes stay legible at about 300 pixels wide.

## How it runs

The grader runs `main.ts` (Node 22, standard library only). It copies
`entry.png` next to it into `MAKEFUN_OUTPUT_DIR` (or `/output`) and
checks the copy against the competition gate: at most 1 MiB and at
most 1024×1024 pixels.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

## How the image was made

`render.py` is the local build tool that drew `entry.png` with
Pillow. It is not run by the grader; it ships here so the image can
be reviewed against its source. Every headline, number and source
on the page comes from the story data in that file, and the render
is deterministic — rendering twice produces identical bytes.

```sh
python3 render.py entry.png
```

## Tests

```sh
python3 -m unittest test_entry -v
```

The tests check the PNG gate (whole file, valid chunk CRCs,
1024×1024, byte limit and the 110,000-byte size target),
byte-identical output across two runs of `main.ts`, survival on a
mounted output directory, that `main.ts` uses only Node's
standard library, and the story data (31 stories: 11 panels
numbered 1-11 with source, chip and date tag; 20 ALSO rows
numbered 12-31; 10 regions, none over 30%), the verified fact
corrections (Kyiv's third straight day, Nepal's 19 countries, the
Horn of Africa region fix), the honest horizontal charts
(temperature gauge, vote bars, composition bar) verified from
their geometry constants, a number allowlist covering every
printed text (the verified 850 ceiling is sourced but never
printed), measured text fits and ink bounds that fail hard
instead of truncating, five-element scene floors, pin spacing,
the locked 1024-pixel layout budget, and edge cases that must
fail loudly instead of crashing.

## License

MIT — see [LICENSE](LICENSE).
