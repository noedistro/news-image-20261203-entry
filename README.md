# Thursday 3 December 2026 — the world in one day

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/c/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/noedistro/news-image-20261203-entry/rank.svg)](https://make.fun/c/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/noedistro/news-image-20261203-entry/reward.svg)](https://make.fun/c/news-image-20261203)

An entry for the [make.fun](https://make.fun) competition
[news-image-20261203](https://make.fun/c/news-image-20261203): sum up
Thursday 3 December 2026's world news in one image.

The entry is a one-page newspaper front page, 1024×1024: 31 stories
across 10 regions — 11 pictured story cards plus 20 numbered ALSO
rows. Three lead cards (Kyiv strikes, the November temperature
record shown as a threshold gauge, Delhi's 177–65 parliament vote
shown as honest bars) sit above eight medium cards, each with a
drawn scene that names its story. Every story carries its source
outlet and a status chip (CONFIRMED, REPORTED or CLAIM), plus a date
tag — TODAY for events that happened or were first reported on
3 December 2026, UPDATE for 3 December developments whose earlier
origin date is named on the panel. A numbered pin map locates the
11 panels, and a DATE CHECK bar lists well-known stories that are
*not* 3 December news and why they appear only as background.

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
1024×1024, byte limit), byte-identical output across two runs of
`main.ts`, survival on a mounted output directory, that
`main.ts` uses only Node's standard library, and the story data
(31 stories: 11 panels numbered 1-11 with source, chip and date tag;
20 ALSO rows numbered 12-31; 10 regions, none over 30%), the honest
charts (temperature gauge, vote bars, composition bar), the
token-based ban on unsourced numbers, scene element sizes, and
edge cases that must fail loudly instead of crashing.

## License

MIT — see [LICENSE](LICENSE).
