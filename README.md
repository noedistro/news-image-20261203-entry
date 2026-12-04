# Thursday 3 December 2026 — the world in one day

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/c/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/noedistro/news-image-20261203-entry/rank.svg)](https://make.fun/c/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/noedistro/news-image-20261203-entry/reward.svg)](https://make.fun/c/news-image-20261203)

An entry for the [make.fun](https://make.fun) competition
[news-image-20261203](https://make.fun/c/news-image-20261203): sum up
Thursday 3 December 2026's world news in one image.

The entry is a one-page newspaper front page, 1024×1024: 31 stories
across 10 regions — 13 pictured story cards plus 18 numbered ALSO
entries, arranged in three labelled tiers. LEAD STORIES: three
heroes side by side — Kyiv's struck Oasis mall, the November
temperature record as a zero-baseline horizontal gauge, and
Delhi's 177–65 parliament vote as honest horizontal bars — each
with a one-line WHY. MORE TOP STORIES: eight medium cards in two
rows of four, each with one wide scene silhouette. ALSO
PICTURED: two wide banners for the day's sea stories. Every card
carries a full-bleed scene, a unit-labelled badge ("5 DEAD",
"3,915 DECLARED", "20,000+ TENTS") that names its story, and a
numbered region circle tying it to the pin map; ten region
colours run consistently through the card kickers, the numeral
circles, one accent element in each scene, and the ALSO lead
numbers. Above the cards a Thursday-in-Numbers strip carries
five sourced statistics and the day's UTC timeline. Every story
carries its source outlet and a status chip (CONFIRMED, REPORTED
or CLAIM), plus a date tag — TODAY for events that happened or
were first reported on 3 December 2026, UPDATE for 3 December
developments whose earlier origin date is named on the panel. A
numbered pin map locates the 13 panels, and a DATE CHECK bar
lists well-known stories that are *not* 3 December news and why
they appear only as background. The type hierarchy is tiered so
the date, the strip numbers, the hero and medium headlines, the
badges and the scene silhouettes stay legible at about 300
pixels wide.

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
standard library, and the story data (31 stories: 13 panels
numbered 1-13 in three tiers with source, chip, date tag and
unit-labelled badge; 18 one-line ALSO entries numbered 14-31;
10 regions, none over 30%), the verified fact corrections
(Kyiv's third straight day, Nepal's 19 countries and "Aug"
declaration wording, the Horn of Africa region fix, Haiti's
Wednesday landing kept in its headline), the honest charts
(temperature gauge, vote bars, composition bar) verified from
their locked geometry constants, a number allowlist covering
every printed text (the verified 850 ceiling is sourced but
never printed), measured text fits and ink stacks that fail
hard instead of truncating, full-bleed scene layers with a
pixel ring test that catches any overflow past a scene box,
badge pill and numeral circle zones kept free of scene ink, a
single border per tier, region-colour contrast, the bright
Kyiv car and filled Delhi right third, pin spacing, the locked
1024-pixel layout budget, and edge cases that must fail loudly
instead of crashing.

## License

MIT — see [LICENSE](LICENSE).
