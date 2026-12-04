#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v12).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v12 (4 Dec 2026): radical anti-density redesign executing PLAN v12
as locked by Session B, answering the duel loss of v11 (0-5, margin
3 on every answered proxy call) whose complaints all pointed at
readability and craft: cluttered text blocks, tighter spacing,
denser presentation. The story data keeps v11's 31 stories and 10
regions with every verified fact correction K-1..K-18 intact and
no new facts; two Wednesday-core UPDATE panels (Haiti, East China
Sea) move to ALSO, leaving 9 wide panels (3 heroes + 6 mediums,
324px cards, 300px text) with text kickers instead of navy bars,
bright one-silhouette scenes with unit-labelled badges, a one-row
48px statistics strip, a 266px map + two-line ALSO zone, and a
combined 78px bottom strip (timeline, DATE CHECK, legend). Every
printed number is allowlisted in NUMBER_SOURCES; text that does
not fit its measured budget raises instead of being silently
truncated (wrap_strict).
"""

import math
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

# Flat palette (PLAN v11 section 4.4, kept in v12): no gradients,
# so the quantized PNG stays small without dithering the text.
PAPER = (250, 246, 236)
WHITE = (255, 255, 255)
INK = (20, 20, 24)
MUTED = (70, 66, 60)
RULE = (20, 20, 24)
NAVY = (11, 42, 74)
RED = (176, 0, 32)
GOLD = (190, 130, 20)
GOLD_LT = (232, 196, 110)
GREEN = (20, 110, 60)
SKY = (170, 205, 235)
SEA = (40, 95, 150)
SAND = (230, 212, 168)
GREY = (120, 124, 130)
DARK = (30, 34, 48)
ORANGE = (215, 110, 30)
BROWN = (120, 80, 45)
CREAM = (244, 236, 214)
TEAL = (14, 105, 105)
MAPBG = (214, 230, 240)
LAND = (198, 188, 158)
LAND_LINE = (140, 130, 102)
LIGHT_LINE = (222, 214, 196)
SKY_DAWN = (88, 110, 150)
SMOKE_LT = (168, 174, 186)
SEA_LT = (96, 150, 195)
SHADE = (52, 58, 78)

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_SB = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

# Type sizes (PLAN v12 section C locked floors; tests assert these).
SIZE_DATE = 50
SIZE_SUBLINE = 13.5
SIZE_MASTHEAD_BADGE = 13
SIZE_NUM = 25
SIZE_STRIP_TITLE = 12
SIZE_STAT_LABEL = 11
SIZE_STAT_SRC = 10.5
SIZE_KICKER = 12
SIZE_HERO_HEAD = 27
SIZE_PANEL_HEAD = 22
SIZE_FACT_HERO = 15
SIZE_FACT = 14.5
SIZE_WHY = 14
SIZE_BADGE = 20
SIZE_PANEL_FOOTER = 11.5
SIZE_ALSO_LEAD = 13
SIZE_ALSO_HEAD = 13.5
SIZE_ALSO_TAIL = 11.5
SIZE_TIMELINE = 13
SIZE_DATECHECK = 13.5
SIZE_LEGEND = 12.5
SIZE_REGION_LINE = 11
SIZE_PIN = 11.5
SIZE_MAP_TITLE = 12.5
SIZE_MAP_NOTE = 11
SIZE_CHART_LABEL = 11


def load_font(path, size):
    return ImageFont.truetype(path, size)


# Layout (PLAN v12 section B, Session B locked pixel budget:
# zones 70+48+196+160+160+266+78 = 978 plus gaps 46 = 1024).
# Content x=16..1008 (992px); three 324px cards, PAD=12, so the
# panel text width is 300px and text-to-text spacing is 34px.
MARGIN = 16
PAD = 12
CARD_W = 324
CARD_X = [16, 350, 684]
TEXT_W = 300
GUTTER_X = 10
GUTTER_Y = 10
GUTTER_BOTTOM = 6
MASTHEAD_H = 70
STRIP_Y = 70
STRIP_H = 48
HERO_Y = 128
HERO_H = 196
MED1_Y = 334
MED2_Y = 504
MED_H = 160
MAP_Y = 674
MAP_H = 266
MAP_W = 248
MAP_INNER_W = 220
MAP_INNER_H = 176
MAP_INNER_DX = 14
MAP_INNER_DY = 20
PIN_R = 11
ALSO_X = 276
ALSO_W = 712
ALSO_COL_X = [276, 524, 771]
ALSO_COL_W = [238, 237, 237]
BOTTOM_Y = 946
BOTTOM_H = 78
BOTTOM_TEXT_X = 28
BOTTOM_TEXT_W = 968

# Card-internal geometry (PLAN v12 section B; offsets are draw
# offsets whose ink boxes Session B measured with Pillow).
HERO_SCENE_DY = 4
HERO_SCENE_H = 40
HERO_KICKER_DY = 44
HERO_HEAD_DY = 56
HERO_HEAD_STEP = 31
HERO_FACT_DY = 120
HERO_FACT_STEP = 18
HERO_WHY_DY = 156
HERO_PIL_Y = 176
HERO_PIL_TEXT_DY = 178
MED_SCENE_DY = 6
MED_SCENE_H = 35
MED_KICKER_DY = 41
MED_HEAD_DY = 53
MED_HEAD_STEP = 25
MED_FACT_DY = 105
MED_FACT_STEP = 17
MED_PIL_Y = 142
MED_PIL_TEXT_DY = 144
HEAD_1LINE_OFFSET = 12
FACT_1LINE_OFFSET = 8
BADGE_PILL_H = 23
BADGE_PILL_MAX_W = 190

# Locked ink offsets measured by Session B (draw offset -> ink).
DATE_DY = -13
SUBLINE_DY = 48
BADGE_X0 = 818
BADGE_X1 = 1008
BADGE_Y0 = 10
BADGE_Y1 = 54
BADGE_LINE1_Y = 27
BADGE_LINE2_Y = 42
MASTHEAD_RULE_Y = 68
STRIP_TITLE_DYS = (8, 22)
STAT_NUM_DY = -6
STAT_LABEL_DY = 20
STAT_SRC_DY = 31
MAP_TITLE_DY = 0
MAP_NOTE_DY = 202
MAP_BADGE_CY_DY = 232
MAP_BADGE_TEXT_DY = 226
ALSO_HEADER_DY = -2
ALSO_REGION_DY = 11
ALSO_ENTRY_DY0 = 24
ALSO_HEAD_DY = 14
ALSO_PITCH_COL1 = 30
ALSO_PITCH_COL23 = 35
TIMELINE_DY = -3
# Bottom-strip offsets shifted from the Session B draft (0,
# 16/31, 47/62): measured descender-inclusive ink heights are
# 13-14px, so uniform >=3px gaps would need 83px in a 78px
# zone; these offsets give every gap >=2px (cap-to-cap gaps
# are wider) with the last ink ending exactly at the zone edge.
DATECHECK_DYS = (13, 30)
LEGEND_DYS = (46, 61)

# File-size discipline (PLAN v11 section 4.4, kept): 64-colour
# MEDIANCUT without dither; self-fail past the line instead of
# shrinking type.
QUANT_COLORS = 64
SIZE_TARGET = 110000
SIZE_SELF_FAIL = 180000

TITLE = ("31 stories · 10 regions · 9 panels · Kyiv 5 Thu · "
         "Nov +2.05°C · Delhi 177–65 · date-checked 3 Dec 2026")

# Panel stories 1-9 (PLAN v12 section D). peg: TODAY = happened /
# first reported Thu 3 Dec 2026; UPDATE = older story with a named
# Thu development. chip: CONFIRMED / REPORTED / CLAIM. why: the
# three heroes only. badge: unit-labelled scene badge (a bare
# number badge is forbidden: it could be misread as a score).
PANELS = [
    dict(n=1, region="EUROPE", place="KYIV", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="kyiv-hero",
         badge="5 DEAD",
         head="Kyiv strikes kill 5 Thu; 36 hurt",
         facts="City: Oasis mall, Obolon hit Thu. "
               "Region: 1 dead, 13 hurt.",
         why="Third straight day of strikes on the capital."),
    dict(n=2, region="GLOBAL", place="CLIMATE", peg="UPDATE",
         chip="REPORTED", src="AP", scene="climate-gauge",
         badge="+2.05°",
         head="Nov first past +2°C (Wed data)",
         facts="Preliminary: +2.05°C vs 1850–1900. "
               "Bulletin pending.",
         why="One hot month is not the Paris limit."),
    dict(n=3, region="S.ASIA", place="DELHI", peg="TODAY",
         chip="CONFIRMED", src="Hindu BusinessLine", scene="delhi-bars",
         badge="177–65",
         head="Delhi parliament 177–65 Thu",
         facts="Rajya Sabha Thu. Needs 14+ state ratifications.",
         why="33% women's seats eyed for 2029 election."),
    dict(n=4, region="E.ASIA", place="TIANJIN", peg="UPDATE",
         chip="CONFIRMED", src="Reuters", scene="kim-train",
         badge="VISIT ENDS",
         head="Kim's China visit ends Thu",
         facts="Mao Ning Thu: 'the visit is over'. "
               "Left Tianjin Thu.",
         why=""),
    dict(n=5, region="S.ASIA", place="NEPAL", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="nepal-flood",
         badge="3,915 DECLARED",
         head="Nepal declares 3,915 Aug dead Thu",
         facts="Aug floods: 3,292 Nepalis, 623 from 19 countries.",
         why=""),
    dict(n=6, region="M.EAST", place="RIYADH", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="riyadh-tower",
         badge="4 HURT",
         head="Houthi debris hits tower Thu",
         facts="Debris 01:59 Thu. Injuries light–moderate.",
         why=""),
    dict(n=7, region="N.AMERICA", place="WASHINGTON", peg="TODAY",
         chip="CONFIRMED", src="AP", scene="huang-chip",
         badge="CHIPS",
         head="Huang Thu: chip computers smuggled",
         facts="Senate Thu: denies diversion. Records since 2023.",
         why=""),
    dict(n=8, region="GLOBAL", place="SPACE", peg="TODAY",
         chip="CONFIRMED", src="NASA", scene="clipper-earth",
         badge="20:14 UTC",
         head="Clipper past Earth Thu 20:14 UTC",
         facts="Closest ~3,200 km W of Africa. "
               "Jupiter arrival Apr 2030.",
         why=""),
    dict(n=9, region="M.EAST", place="GAZA", peg="UPDATE",
         chip="CONFIRMED", src="BBC", scene="gaza-tents",
         badge="20,000+ TENTS",
         head="Boy, 5, buried Thu; tents flood",
         facts="Drowned Wed. Thu: 20,000+ tents, "
               "67 sites flooded.",
         why=""),
]

# ALSO stories 10-31 (PLAN v12 section D): TODAY block 10-19,
# UPDATE block 20-31. Haiti (20) and East China Sea (21) moved
# down from v11 panels: both are UPDATE stories whose core event
# is Wednesday, so their Thursday peg is the weakest. A row
# without a status word is CONFIRMED (defined in the legend).
ALSO = [
    dict(n=10, place="SEOUL", region="E.ASIA", peg="TODAY",
         chip="CONFIRMED", src="Reuters",
         head="Ex-first lady 5 yrs upheld Thu"),
    dict(n=11, place="TEHRAN", region="M.EAST", peg="TODAY",
         chip="CLAIM", src="Reuters",
         head="Iran says tanker mined Thu"),
    dict(n=12, place="NEW YORK", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="Motley Fool",
         head="Dow 7-day streak ends Thu"),
    dict(n=13, place="WASHINGTON", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Trump signs energy law Thu"),
    dict(n=14, place="WASHINGTON", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Trump signs 63 pardons Thu"),
    dict(n=15, place="LOS ANGELES", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="NPR",
         head="Newsom: storm emergency Thu"),
    dict(n=16, place="BANJUL", region="AFRICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Campaign ends Thu; vote Sat"),
    dict(n=17, place="MUMBAI", region="S.ASIA", peg="TODAY",
         chip="CONFIRMED", src="BusinessLine",
         head="Sensex falls 3rd day Thu"),
    dict(n=18, place="KUALA LUMPUR", region="SE.ASIA", peg="TODAY",
         chip="CONFIRMED", src="Reuters",
         head="Muhyiddin acquitted Thu"),
    dict(n=19, place="GLOBAL", region="GLOBAL", peg="TODAY",
         chip="CONFIRMED", src="Chess.com",
         head="Game 8 draw Thu; Sindarov 5-3"),
    dict(n=20, place="HAITI", region="LATAM", peg="UPDATE",
         chip="REPORTED", src="Reuters",
         head="Wed landing; Bukele: sites held Thu"),
    dict(n=21, place="EAST CHINA SEA", region="E.ASIA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="Wed patrols; Tokyo alert Thu"),
    dict(n=22, place="MAURITANIA", region="AFRICA", peg="UPDATE",
         chip="REPORTED", src="IOM",
         head="Wed: 100+ feared, 28 Nov"),
    dict(n=23, place="JERUSALEM", region="M.EAST", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="6 break ranks Thu; Eisenkot up"),
    dict(n=24, place="WASHINGTON", region="N.AMERICA", peg="UPDATE",
         chip="CONFIRMED", src="AP",
         head="Hasan execution Sat; appeal Thu"),
    dict(n=25, place="HORN OF AFRICA", region="AFRICA", peg="UPDATE",
         chip="CONFIRMED", src="UN News",
         head="UN Wed: famine flashing red"),
    dict(n=26, place="WASHINGTON", region="N.AMERICA", peg="UPDATE",
         chip="CONFIRMED", src="NPR",
         head="Epstein bill to Trump Wed"),
    dict(n=27, place="BUKA (PNG)", region="OCEANIA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="Toroama vows on; Wed 81-25"),
    dict(n=28, place="WARSAW", region="EUROPE", peg="UPDATE",
         chip="REPORTED", src="Reuters",
         head="Kremlin Thu confrontational"),
    dict(n=29, place="ABUJA", region="AFRICA", peg="UPDATE",
         chip="REPORTED", src="Reuters",
         head="Nigeria raids 1-2 Dec; toll?"),
    dict(n=30, place="BANGKOK", region="SE.ASIA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="Wed: Thaksin acquittal stands"),
    dict(n=31, place="SYDNEY", region="OCEANIA", peg="UPDATE",
         chip="CONFIRMED", src="ABS",
         head="Wed GDP +1.9%; yields up Thu"),
]

DATE_TEXT = "THURSDAY, 3 DECEMBER 2026"
SUBLINE = ("Kyiv 5 dead Thu · November past +2°C · "
           "Delhi 177–65 · Clipper 20:14 UTC")
MASTHEAD_BADGE_LINES = ("31 STORIES · 10 REGIONS", "DATE-CHECKED")
STRIP_TITLE_LINES = ("THURSDAY", "IN NUMBERS")
STRIP_TITLE_X = 16

# The five Thursday-in-Numbers statistics (v11 section 3.2, kept),
# each from NUMBER_SOURCES, in locked stacked cells (x, width).
STATS = [
    dict(num="5", label="KYIV DEAD THU", src="REUTERS", x=150, w=84),
    dict(num="+2.05°C", label="NOVEMBER, PRELIM", src="AP",
         x=319, w=109),
    dict(num="177–65", label="DELHI VOTE", src="BUSINESSLINE",
         x=513, w=84),
    dict(num="3,915", label="NEPAL DECLARED", src="REUTERS",
         x=682, w=95),
    dict(num="20:14 UTC", label="CLIPPER", src="NASA", x=862, w=120),
]

TIMELINE = ("22:59 GMT Wed Riyadh 01:59 Thu · Thu Kyiv · "
            "Thu Delhi vote · Thu Huang · Thu Kim leaves Tianjin · "
            "20:14 UTC Clipper")

REGION_LINE = ("EUROPE 2 · E.ASIA 3 · S.ASIA 3 · LATAM 1 · M.EAST 4 · "
               "N.AMERICA 7 · GLOBAL 3 · AFRICA 4 · SE.ASIA 2 · "
               "OCEANIA 2")

DATE_CHECK = (
    "DATE CHECK — Wed 2 Dec: Ukraine toll 25 (10 in Kyiv) · "
    "Pope condemns settler attacks · Cape Town 122-bodies briefing · "
    "Paraguay charges ex-first lady · Tue 1 Dec: UN Lebanon report · "
    "Ahead: RBI + Game 9 Fri · Gambia vote + Hasan Sat · "
    "Eisenkot Sun · RBA Tue 8 Dec."
)

LEGEND1 = ("No mark = CONFIRMED (2+ outlets) · REPORTED = attributed · "
           "CLAIM = unverified · TODAY = Thu 3 Dec 2026 · "
           "UPDATE = older story, Thu step named.")
LEGEND2 = ("Sources per story (Reuters · AP · BBC · NASA · IOM · "
           "UN News · ABS + others) · Pins 1–9 = panels · "
           "Scenes drawn, not photos.")
FOOTER1 = LEGEND1
FOOTER2 = LEGEND2

MAP_TITLE = "WHERE IT HAPPENED"
MAP_NOTE1 = "Pins 1–9 = panels · 8 = Clipper flyby"
MAP_BADGE_TEXT = "GLOBAL badge = November record"
ALSO_HEADER = "ALSO ON THURSDAY, 3 DECEMBER 2026"
ALSO_NOTE = "10–19 TODAY · 20–31 UPDATE"

# Every number printed on the page, mapped to its source (PLAN
# v12 section D). Story ordinals 1-31 are structural and verified
# against the story numbers separately. "850" is verified but
# deliberately not printed (correction K-16). v12 structural
# range keys are 10/19/20; the v11 keys 12/21/22 are gone, and
# the notes for 2/6/9/11 no longer cite the dropped H-6/Y-9
# detail or the old 1-11 pin range.
NUMBER_SOURCES = {
    "0": "climate gauge axis zero (scale definition 0-2.5)",
    "1": "freshness #2 Kyiv region 1 dead; #29 raids 1-2 Dec; "
         "Pins 1-9; region count",
    "2": "freshness #8 +2C threshold; region counts; Wed 2 Dec; "
         "2+ outlets; pin 2 global badge",
    "2.00": "freshness #8 +2C threshold, gauge tick label",
    "2.5": "climate gauge axis end (scale definition, not a claim)",
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3",
    "4": "freshness #15 Riyadh 4 hurt (badge 4 HURT); region count",
    "5": "freshness #1 Kyiv 5 dead; #7 boy aged 5; #14 Seoul 5 years; "
         "#21 score 5-3",
    "6": "freshness #23 six break ranks",
    "7": "freshness #19 Dow 7-day streak; region count",
    "8": "freshness #13 Game 8; #37 RBA 8 Dec; pin 8 Clipper flyby",
    "9": "freshness #13 Game 9 (DATE CHECK); Pins 1-9 range",
    "10": "freshness #3 Wed 10 in Kyiv; 10 regions; "
          "structural: ALSO block range 10-19 (story ordinals)",
    "11": "structural: story ordinal 11 (Tehran)",
    "13": "freshness #2 Kyiv region 13 hurt",
    "14": "freshness #10 needs 14+ state ratifications",
    "19": "AP + Reuters 3 Dec: 623 foreigners from 19 countries "
          "(Nepal declaration); structural: ALSO block range 10-19",
    "20": "structural: ALSO block range 20-31 (story ordinals)",
    "25": "freshness #3 Wednesday toll 25; #5 vote 81-25",
    "28": "freshness #4 boat arrived 28 Nov",
    "31": "31 stories on the page",
    "33": "freshness #10 33% women's quota",
    "36": "freshness #1 Kyiv 36 hurt",
    "63": "freshness #22 63 pardons",
    "65": "freshness #10 Delhi vote 177-65",
    "67": "freshness #7 67 flooded sites",
    "81": "freshness #5 Bougainville vote 81-25",
    "100": "freshness #4 IOM 100+ feared dead",
    "122": "freshness #30 Cape Town 122 bodies",
    "177": "freshness #10 Delhi vote 177-65",
    "623": "freshness #20 623 foreigners declared dead",
    "850": "TBS News + Hindu BusinessLine 3 Dec: Lok Sabha ceiling "
           "850 (verified, not printed in v12, K-16)",
    "1850": "freshness #8 baseline 1850-1900",
    "1900": "freshness #8 baseline 1850-1900",
    "2023": "freshness #11 records kept since 2023",
    "2026": "news day year 2026",
    "2029": "Hindu BusinessLine 3 Dec: women's quota rollout "
            "targeted for the 2029 general election",
    "2030": "freshness #12 Jupiter arrival Apr 2030",
    "3200": "freshness #12 flyby ~3,200 km from Earth",
    "3292": "freshness #20 3,292 Nepalis declared dead",
    "3915": "freshness #20 3,915 declared dead",
    "20000": "freshness #7 20,000+ tents flooded",
    "2.05": "freshness #8 November +2.05C preliminary",
    "1.9": "freshness #37 Australia GDP +1.9% year",
    "01:59": "freshness #15 Riyadh 01:59 Thu local",
    "22:59": "freshness #15 Riyadh 22:59 GMT Wed",
    "20:14": "freshness #12 Clipper closest approach 20:14 UTC",
}

# Map pins: (x fraction, y fraction, kind) on the 220x176 inner
# area, following the v12 panel numbering. Pin 2 (the November
# record) is a GLOBAL badge; pin 8 is the Clipper flyby west of
# Africa. Pin 3 Delhi fy=0.63 carries the Session B shift;
# geographic centres stay at least 24px apart at radius 11
# (measured minimum 27.6px, pins 3-6).
PINS = {
    1: (0.555, 0.15, "geo"),    # Kyiv
    2: (0.0, 0.0, "badge"),     # November: global record
    3: (0.685, 0.63, "geo"),    # Delhi
    4: (0.805, 0.24, "geo"),    # Tianjin
    5: (0.74, 0.38, "geo"),     # Nepal
    6: (0.60, 0.515, "geo"),    # Riyadh
    7: (0.225, 0.30, "geo"),    # Washington
    8: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    9: (0.535, 0.345, "geo"),   # Gaza
}

# Honest charts (PLAN v12 section E): geometry lives in data
# constants so the tests can verify proportionality without
# reading pixels. Zero-baseline linear scales only; every chart
# number is in NUMBER_SOURCES.
CLIMATE_GAUGE = dict(scale_max=2.5, threshold=2.00, value=2.05,
                     plot_w=200, value_label="+2.05°C",
                     threshold_label="2.00 threshold",
                     baseline_label="°C vs 1850–1900",
                     zero_label="0", max_label="2.5")
DELHI_CHART = dict(values=(177, 65), plot_w=190,
                   labels=("177", "65"))
NEPAL_BAR = dict(parts=(3292, 623), total=3915, plot_w=284,
                 labels=("3,292", "623"))

# Every text string drawn inside a scene or chart, for the number
# allowlist. Scene badges are audited from the panel data.
CHART_TEXTS = [CLIMATE_GAUGE["value_label"],
               CLIMATE_GAUGE["threshold_label"],
               CLIMATE_GAUGE["baseline_label"],
               CLIMATE_GAUGE["zero_label"], CLIMATE_GAUGE["max_label"],
               DELHI_CHART["labels"][0], DELHI_CHART["labels"][1],
               NEPAL_BAR["labels"][0], NEPAL_BAR["labels"][1]]

# Scene element spec (PLAN v12 section E): each scene lists 3-5
# semantic elements as ("shape", w, h) or ("stroke", thickness,
# length). Shapes are at least 36x18px; strokes at least 4px
# thick and 24px long; the widest element (the silhouette) is at
# least 180px wide. The badge pill is never counted as an
# element. Background decoration below the floor (stars, single
# windows, rain ticks) is drawn but never counted.
SCENE_SPECS = {
    "kyiv-hero": [("shape", 240, 28), ("shape", 64, 28),
                  ("stroke", 4, 80), ("shape", 200, 18)],
    "climate-gauge": [("stroke", 10, 200), ("stroke", 8, 164),
                      ("stroke", 4, 24)],
    "delhi-bars": [("shape", 84, 28), ("shape", 70, 18),
                   ("stroke", 9, 190), ("stroke", 9, 70),
                   ("stroke", 4, 30)],
    "kim-train": [("shape", 260, 24), ("stroke", 4, 300),
                  ("shape", 36, 18)],
    "nepal-flood": [("shape", 180, 18), ("shape", 56, 20),
                    ("stroke", 12, 300), ("stroke", 12, 284)],
    "riyadh-tower": [("shape", 44, 32), ("shape", 48, 24),
                     ("shape", 36, 18), ("shape", 36, 18),
                     ("shape", 300, 18)],
    "huang-chip": [("shape", 110, 28), ("shape", 90, 18),
                   ("shape", 52, 24), ("stroke", 4, 220)],
    "clipper-earth": [("shape", 300, 20), ("shape", 56, 24),
                      ("shape", 44, 18), ("stroke", 4, 160)],
    "gaza-tents": [("shape", 220, 24), ("stroke", 8, 300),
                   ("stroke", 4, 48)],
}

# Simplified world outline for the pin map (own rough polygons).
CONTINENTS = [
    [(0.01, 0.32), (0.04, 0.16), (0.09, 0.07), (0.16, 0.05), (0.23, 0.07),
     (0.28, 0.05), (0.305, 0.11), (0.29, 0.17), (0.30, 0.23), (0.27, 0.29),
     (0.275, 0.35), (0.25, 0.39), (0.24, 0.44), (0.255, 0.47), (0.225, 0.47),
     (0.19, 0.44), (0.165, 0.50), (0.145, 0.53), (0.13, 0.49), (0.09, 0.42),
     (0.04, 0.39), (0.015, 0.36)],
    [(0.195, 0.55), (0.24, 0.52), (0.295, 0.54), (0.325, 0.62), (0.31, 0.72),
     (0.29, 0.84), (0.27, 0.95), (0.25, 0.96), (0.235, 0.84), (0.215, 0.70),
     (0.20, 0.61)],
    [(0.41, 0.32), (0.415, 0.25), (0.445, 0.22), (0.455, 0.15), (0.495, 0.08),
     (0.54, 0.09), (0.545, 0.16), (0.575, 0.17), (0.575, 0.24), (0.55, 0.29),
     (0.52, 0.27), (0.50, 0.31), (0.475, 0.30), (0.46, 0.35), (0.44, 0.35),
     (0.42, 0.35)],
    [(0.42, 0.16), (0.44, 0.13), (0.445, 0.20), (0.425, 0.22)],
    [(0.425, 0.42), (0.46, 0.38), (0.53, 0.38), (0.57, 0.41), (0.60, 0.47),
     (0.585, 0.54), (0.56, 0.62), (0.545, 0.74), (0.52, 0.82), (0.495, 0.80),
     (0.47, 0.67), (0.445, 0.55), (0.43, 0.49)],
    [(0.565, 0.65), (0.585, 0.66), (0.575, 0.77), (0.56, 0.75)],
    [(0.575, 0.22), (0.61, 0.09), (0.71, 0.04), (0.83, 0.05), (0.92, 0.11),
     (0.905, 0.20), (0.855, 0.25), (0.835, 0.34), (0.795, 0.38), (0.775, 0.47),
     (0.755, 0.56), (0.735, 0.49), (0.715, 0.42), (0.69, 0.50), (0.672, 0.62),
     (0.655, 0.55), (0.64, 0.44), (0.62, 0.42), (0.605, 0.36), (0.59, 0.44),
     (0.575, 0.32)],
    [(0.845, 0.30), (0.868, 0.25), (0.885, 0.20), (0.872, 0.31), (0.85, 0.35)],
    [(0.715, 0.63), (0.76, 0.63), (0.78, 0.66), (0.725, 0.67)],
    [(0.80, 0.60), (0.845, 0.61), (0.835, 0.65), (0.80, 0.64)],
    [(0.775, 0.70), (0.82, 0.64), (0.885, 0.64), (0.915, 0.70), (0.90, 0.80),
     (0.85, 0.85), (0.795, 0.84), (0.77, 0.78)],
    [(0.93, 0.83), (0.952, 0.87), (0.94, 0.92), (0.922, 0.88)],
]


def also_column(n):
    """ALSO column index for a story number: 10-17, 18-24, 25-31."""
    if n <= 17:
        return 0
    if n <= 24:
        return 1
    return 2


def text_w(draw, text, f):
    box = draw.textbbox((0, 0), text, font=f)
    return box[2] - box[0]


def wrap_strict(draw, text, f, max_w, max_lines):
    """Wrap text into at most max_lines lines of at most max_w pixels.

    Raises ValueError when the text cannot fit: overflow is a build
    failure, never a silent truncation. Two-line wraps are balanced
    (the split minimising the wider line wins) so headlines do not
    end in a one-word widow line.
    """
    words = text.split()
    if not words:
        raise ValueError("wrap_strict: empty text")
    for word in words:
        if text_w(draw, word, f) > max_w:
            raise ValueError(f"wrap_strict: word {word!r} wider than "
                             f"{max_w}px in {text!r}")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        raise ValueError(f"wrap_strict: {text!r} needs {len(lines)} "
                         f"lines, budget is {max_lines}")
    if len(lines) == 2:
        best = None
        for i in range(1, len(words)):
            first = " ".join(words[:i])
            second = " ".join(words[i:])
            wf = text_w(draw, first, f)
            ws = text_w(draw, second, f)
            if wf <= max_w and ws <= max_w:
                score = (max(wf, ws), abs(wf - ws))
                if best is None or score < best[0]:
                    best = (score, [first, second])
        if best is not None:
            return best[1]
    return lines


def gauge_x(value, plot_w, scale_max):
    """X offset from the zero end of a horizontal gauge on a
    0..scale_max scale. Raises outside the scale: a gauge that
    cannot show its value honestly must fail, not clip."""
    if value < 0 or value > scale_max:
        raise ValueError(f"gauge_x: {value} outside 0..{scale_max}")
    return plot_w * value / scale_max


def bar_w(value, max_value, plot_w):
    """Zero-baseline horizontal bar width proportional to value.
    Negative values raise instead of drawing a misleading bar."""
    if value < 0 or max_value <= 0:
        raise ValueError(f"bar_w: bad value {value} / max {max_value}")
    return round(plot_w * value / max_value)


def segment_widths(parts, total_w):
    """Proportional widths for a stacked composition bar."""
    if any(p < 0 for p in parts) or sum(parts) <= 0:
        raise ValueError(f"segment_widths: bad parts {parts}")
    total = sum(parts)
    return [round(total_w * p / total) for p in parts]


def validate_chart_labels(labels):
    for label in labels:
        if not label or not label.strip():
            raise ValueError("validate_chart_labels: missing label")
    return True


def scene_box(draw, x, y, w, h, bg):
    draw.rectangle([x, y, x + w, y + h], fill=bg, outline=RULE, width=1)


def draw_burst_wide(draw, cx, cy, rx, ry):
    """Wide explosion star for the panorama scenes: one orange
    star, one gold core, wider than it is tall."""
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        scale = 1.0 if i % 2 == 0 else 0.45
        pts.append((cx + rx * scale * math.cos(ang),
                    cy + ry * scale * math.sin(ang)))
    draw.polygon(pts, fill=ORANGE)
    draw.ellipse([cx - rx * 0.3, cy - ry * 0.3, cx + rx * 0.3,
                  cy + ry * 0.3], fill=GOLD_LT)


def draw_scene(draw, key, x, y, w, h):
    """One bright silhouette scene per panel (PLAN v12 section E):
    one large silhouette at least 180px wide plus at most two
    supporting elements, drawn only with rectangles, polygons,
    ellipses, pieslices, arcs and lines. The unit-labelled badge
    pill is drawn by draw_card over the scene's top-right corner.
    Chart scenes keep zero-baseline linear geometry from the data
    constants. An unknown key draws a plain grey box (T24)."""
    if key == "kyiv-hero":
        # Struck mall in daylight: cream facade with a lit window
        # band, a wide burst on the roof, smoke drifting off it.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x + 10, y + 12, x + 250, y + 40], fill=CREAM,
                       outline=DARK, width=1)
        draw.rectangle([x + 10, y + 12, x + 250, y + 17], fill=DARK)
        for i in range(9):
            wx = x + 20 + i * 24
            fill = DARK if i in (2, 6) else GOLD_LT
            draw.rectangle([wx, y + 24, wx + 14, y + 36], fill=fill)
        draw.rectangle([x + 10, y + 37, x + 250, y + 40], fill=DARK)
        draw_burst_wide(draw, x + 140, y + 22, 32, 14)
        draw.ellipse([x + 84, y + 2, x + 144, y + 14], fill=SMOKE_LT)
        draw.line([x + 104, y + 8, x + 130, y + 16], fill=GREY, width=4)
    elif key == "climate-gauge":
        # Honest horizontal gauge: zero-baseline rail, red fill to
        # 2.05, threshold tick at 2.00, axis labels below. The
        # value itself is the badge pill at the right.
        scene_box(draw, x, y, w, h, CREAM)
        g = CLIMATE_GAUGE
        validate_chart_labels([g["value_label"], g["threshold_label"],
                               g["baseline_label"], g["zero_label"],
                               g["max_label"]])
        plot_x = x + 8
        plot_w = g["plot_w"]
        draw.rectangle([plot_x, y + 16, plot_x + plot_w, y + 26],
                       fill=WHITE, outline=DARK, width=1)
        fill_end = plot_x + gauge_x(g["value"], plot_w, g["scale_max"])
        draw.rectangle([plot_x + 1, y + 17, fill_end, y + 25], fill=RED)
        tick_x = plot_x + gauge_x(g["threshold"], plot_w, g["scale_max"])
        draw.line([tick_x, y + 10, tick_x, y + 34], fill=DARK, width=4)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        tick_lab = g["threshold_label"]
        draw.text((plot_x + plot_w - 8 - text_w(draw, tick_lab, f_lab),
                   y + 0), tick_lab, font=f_lab, fill=DARK)
        draw.text((plot_x, y + 27), g["zero_label"], font=f_lab,
                  fill=DARK)
        max_lab = g["max_label"]
        draw.text((plot_x + plot_w - text_w(draw, max_lab, f_lab),
                   y + 27), max_lab, font=f_lab, fill=DARK)
        base_lab = g["baseline_label"]
        draw.text((plot_x + plot_w / 2
                   - text_w(draw, base_lab, f_lab) / 2, y + 27),
                  base_lab, font=f_lab, fill=MUTED)
    elif key == "delhi-bars":
        # Parliament dome (left) + honest zero-baseline horizontal
        # vote bars 177 vs 65 (right). The navy bar stays visible
        # below the badge pill, so its full length still reads.
        scene_box(draw, x, y, w, h, MAPBG)
        chart = DELHI_CHART
        validate_chart_labels(list(chart["labels"]))
        draw.pieslice([x + 8, y + 2, x + 92, y + 30], 180, 360,
                      fill=BROWN)
        draw.rectangle([x + 8, y + 16, x + 92, y + 30], fill=CREAM)
        for i in range(5):
            px = x + 15 + i * 15
            draw.rectangle([px, y + 18, px + 8, y + 30], fill=BROWN)
        draw.rectangle([x + 4, y + 30, x + 96, y + 34], fill=BROWN)
        plot_x = x + 96
        plot_w = chart["plot_w"]
        draw.line([plot_x, y + 10, plot_x, y + 40], fill=DARK, width=4)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        bw177 = bar_w(177, 177, plot_w)
        draw.rectangle([plot_x + 1, y + 20, plot_x + bw177, y + 29],
                       fill=NAVY)
        draw.text((plot_x + 4, y + 19), chart["labels"][0],
                  font=f_lab, fill=WHITE)
        bw65 = bar_w(65, 177, plot_w)
        draw.rectangle([plot_x + 1, y + 31, plot_x + bw65, y + 40],
                       fill=GOLD)
        draw.text((plot_x + bw65 + 4, y + 29), chart["labels"][1],
                  font=f_lab, fill=INK)
    elif key == "kim-train":
        # Departing train: tall cab at the left, wagons stepping
        # down to the right, station flag, one rail line.
        scene_box(draw, x, y, w, h, SKY)
        draw.line([x + 100, y + 2, x + 100, y + 18], fill=DARK, width=4)
        draw.rectangle([x + 100, y + 2, x + 136, y + 14], fill=RED)
        draw.rectangle([x + 16, y + 18, x + 284, y + 32], fill=GREEN,
                       outline=DARK, width=1)
        draw.rectangle([x + 28, y + 22, x + 276, y + 28], fill=GOLD_LT)
        draw.rectangle([x + 16, y + 10, x + 96, y + 32], fill=GREEN,
                       outline=DARK, width=1)
        draw.rectangle([x + 28, y + 15, x + 84, y + 23], fill=GOLD_LT)
        draw.rectangle([x + 22, y + 3, x + 34, y + 10], fill=DARK)
        draw.line([x + 196, y + 18, x + 196, y + 32], fill=DARK, width=4)
        for wx in (28, 64, 116, 152, 216, 252):
            draw.ellipse([x + wx, y + 27, x + wx + 12, y + 35],
                         fill=DARK)
        draw.line([x, y + 33, x + w, y + 33], fill=DARK, width=4)
    elif key == "nepal-flood":
        # Flooded valley: mountain ridge, a half-submerged house,
        # a water band, then the honest composition bar below.
        scene_box(draw, x, y, w, h, SKY)
        draw.polygon([(x + 90, y + 20), (x + 140, y + 2),
                      (x + 190, y + 14), (x + 230, y + 4),
                      (x + 270, y + 20)], fill=SKY_DAWN)
        draw.polygon([(x + 132, y + 8), (x + 140, y + 2),
                      (x + 148, y + 8), (x + 144, y + 11),
                      (x + 136, y + 11)], fill=WHITE)
        draw.rectangle([x + 24, y + 13, x + 94, y + 26], fill=CREAM,
                       outline=DARK, width=1)
        draw.polygon([(x + 20, y + 13), (x + 59, y + 4),
                      (x + 98, y + 13)], fill=BROWN)
        draw.rectangle([x + 48, y + 17, x + 66, y + 26], fill=BROWN)
        draw.rectangle([x, y + 16, x + w, y + 23], fill=SEA)
        draw.line([x + 24, y + 20, x + 94, y + 20], fill=SEA_LT,
                  width=4)
        bar = NEPAL_BAR
        validate_chart_labels(list(bar["labels"]))
        widths = segment_widths(bar["parts"], bar["plot_w"])
        bx = x + 8
        f_seg = load_font(SANS_B, SIZE_CHART_LABEL)
        for seg_w, label, fill in zip(widths, bar["labels"],
                                      (NAVY, GOLD)):
            draw.rectangle([bx, y + 23, bx + seg_w, y + 35], fill=fill)
            draw.text((bx + seg_w / 2 - text_w(draw, label, f_seg) / 2,
                       y + 24), label, font=f_seg, fill=WHITE)
            bx += seg_w
        draw.rectangle([x + 8, y + 23, x + 8 + bar["plot_w"], y + 35],
                       outline=DARK, width=1)
    elif key == "riyadh-tower":
        # Lit tower at night over a skyline band, burst and debris
        # to its left, oval moon. The one night scene (bright
        # tower keeps the contrast high).
        scene_box(draw, x, y, w, h, SKY_DAWN)
        draw.ellipse([x + 20, y + 4, x + 56, y + 22], fill=GOLD_LT)
        draw.rectangle([x, y + 24, x + w, y + h], fill=SHADE)
        draw.polygon([(x + 150, y + 35), (x + 158, y + 3),
                      (x + 186, y + 3), (x + 194, y + 35)], fill=CREAM)
        for wy in (10, 20):
            draw.rectangle([x + 162, y + wy, x + 182, y + wy + 7],
                           fill=GOLD_LT)
        draw_burst_wide(draw, x + 98, y + 16, 24, 12)
        for dx, dy in ((124, 10), (132, 20), (126, 26)):
            draw.rectangle([x + dx, y + dy, x + dx + 12, y + dy + 9],
                           fill=GOLD_LT)
    elif key == "huang-chip":
        # Senate pediment and columns (left), one big pinned chip
        # (right) on a gold circuit trace.
        scene_box(draw, x, y, w, h, CREAM)
        draw.polygon([(x + 10, y + 16), (x + 65, y + 4),
                      (x + 120, y + 16)], fill=GREY)
        for i in range(5):
            bx = x + 18 + i * 20
            draw.rectangle([bx, y + 17, bx + 10, y + 30],
                           fill=SKY_DAWN)
        draw.rectangle([x + 10, y + 30, x + 120, y + 34], fill=GREY)
        cx, cy = x + 186, y + 22
        for py in (cy - 8, cy, cy + 8):
            draw.line([cx - 26, py, cx - 46, py], fill=GOLD, width=4)
            draw.line([cx + 26, py, cx + 46, py], fill=GOLD, width=4)
        draw.rectangle([cx - 26, cy - 12, cx + 26, cy + 12],
                       fill=GREEN, outline=DARK, width=2)
        draw.rectangle([cx - 14, cy - 7, cx + 14, cy + 7], fill=CREAM)
        draw.line([x + 130, y + 32, x + 232, y + 32], fill=GOLD,
                  width=4)
    elif key == "clipper-earth":
        # Spacecraft with solar wings above a big Earth limb:
        # a flyby, drawn bright so the silhouette reads small.
        scene_box(draw, x, y, w, h, SKY)
        earth_pts = [(x, y + 35), (x, y + 27)]
        for i in range(13):
            ang = math.pi * (1 - i / 12)
            earth_pts.append((x + 150 + 190 * math.cos(ang),
                              y + 27 - 10 * math.sin(ang)))
        earth_pts += [(x + w, y + 35)]
        draw.polygon(earth_pts, fill=SEA)
        draw.ellipse([x + 60, y + 24, x + 120, y + 34], fill=GREEN)
        draw.ellipse([x + 190, y + 25, x + 240, y + 34], fill=GREEN)
        draw.arc([x + 40, y + 4, x + 260, y + 34], 200, 340,
                 fill=GOLD_LT, width=4)
        draw.rectangle([x + 74, y + 10, x + 118, y + 28], fill=NAVY)
        draw.rectangle([x + 158, y + 10, x + 202, y + 28], fill=NAVY)
        draw.rectangle([x + 118, y + 8, x + 142, y + 24], fill=CREAM,
                       outline=DARK, width=1)
        draw.polygon([(x + 142, y + 6), (x + 158, y + 16),
                      (x + 142, y + 26)], fill=CREAM)
    elif key == "gaza-tents":
        # Three tents in rain over a flood band at their feet.
        scene_box(draw, x, y, w, h, SKY)
        for tx in (2, 76, 150):
            draw.polygon([(x + tx, y + 32), (x + tx + 36, y + 8),
                          (x + tx + 72, y + 32)], fill=CREAM,
                         outline=BROWN, width=2)
            mx = x + tx + 36
            draw.polygon([(mx - 7, y + 32), (mx, y + 20),
                          (mx + 7, y + 32)], fill=BROWN)
        draw.rectangle([x, y + 27, x + w, y + 35], fill=SEA)
        for i in range(6):
            rx = x + 24 + i * 48
            draw.line([rx, y + 3, rx - 12, y + 20], fill=WHITE,
                      width=4)
    else:
        scene_box(draw, x, y, w, h, GREY)


CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_badge_pill(draw, p, x, y, scene_dy):
    """Unit-labelled badge pill at the scene's top-right corner:
    opaque white pill, 20px bold text, at most 190px wide. A bare
    number badge is forbidden by the plan, so the badge text is
    taken from the panel data exactly as locked."""
    f_badge = load_font(SANS_B, SIZE_BADGE)
    pill_w = text_w(draw, p["badge"], f_badge) + 20
    if pill_w > BADGE_PILL_MAX_W:
        raise ValueError(f"badge {p['badge']!r} pill {pill_w:.0f}px "
                         f"> {BADGE_PILL_MAX_W}px")
    pill_x = x + PAD + TEXT_W - pill_w - 4
    pill_y = y + scene_dy + 2
    draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w,
                            pill_y + BADGE_PILL_H], 6,
                           fill=WHITE, outline=NAVY, width=2)
    draw.text((pill_x + pill_w / 2, pill_y + BADGE_PILL_H / 2),
              p["badge"], font=f_badge, fill=NAVY, anchor="mm")


def draw_source_pil(draw, p, x, pil_y, pil_text_dy):
    """Source + status pill at the card foot: chip square, source
    outlet and status word inside a cream pill. The status is a
    printed word, never colour alone."""
    f_src = load_font(SANS_SB, SIZE_PANEL_FOOTER)
    f_chip = load_font(SANS_B, SIZE_PANEL_FOOTER)
    src_text = p["src"] + " · "
    text_total = (text_w(draw, src_text, f_src)
                  + text_w(draw, p["chip"], f_chip))
    pill_w = 8 + 10 + 4 + text_total + 8
    if pill_w > TEXT_W:
        raise ValueError(f"panel {p['n']} source pil {pill_w:.0f}px "
                         f"> {TEXT_W}px")
    pill_x = x + PAD
    draw.rounded_rectangle([pill_x, pil_y, pill_x + pill_w,
                            pil_y + 16], 8, fill=CREAM,
                           outline=LAND_LINE, width=1)
    draw.rectangle([pill_x + 8, pil_y + 3, pill_x + 18, pil_y + 13],
                   fill=CHIP_SQUARE[p["chip"]])
    draw.text((pill_x + 22, pil_text_dy), src_text, font=f_src,
              fill=MUTED)
    chip_x = pill_x + 22 + text_w(draw, src_text, f_src)
    draw.text((chip_x, pil_text_dy), p["chip"], font=f_chip, fill=INK)


def draw_card(draw, p, x, y, kind):
    """One story card (PLAN v12 section B): bright silhouette
    scene with a unit-labelled badge, text kicker (number,
    region-place, peg word), headline, facts, WHY on the three
    heroes, source pill at the foot. Hero geometry 324x196,
    medium 324x160, both with 300px text. One-line headlines and
    facts are centred in their two-line zones so no zone looks
    like a missing line. Missing data keys raise KeyError: a
    half-rendered card is a build failure, never a quiet blank."""
    if kind == "hero":
        w, h = CARD_W, HERO_H
        scene_dy, scene_h = HERO_SCENE_DY, HERO_SCENE_H
        kicker_dy = HERO_KICKER_DY
        head_dy, head_step = HERO_HEAD_DY, HERO_HEAD_STEP
        head_size = SIZE_HERO_HEAD
        fact_dy, fact_step = HERO_FACT_DY, HERO_FACT_STEP
        fact_size = SIZE_FACT_HERO
        pil_y, pil_text_dy = HERO_PIL_Y, HERO_PIL_TEXT_DY
    else:
        w, h = CARD_W, MED_H
        scene_dy, scene_h = MED_SCENE_DY, MED_SCENE_H
        kicker_dy = MED_KICKER_DY
        head_dy, head_step = MED_HEAD_DY, MED_HEAD_STEP
        head_size = SIZE_PANEL_HEAD
        fact_dy, fact_step = MED_FACT_DY, MED_FACT_STEP
        fact_size = SIZE_FACT
        pil_y, pil_text_dy = MED_PIL_Y, MED_PIL_TEXT_DY
    draw.rectangle([x, y, x + w, y + h], fill=WHITE,
                   outline=LIGHT_LINE, width=1)
    draw_scene(draw, p["scene"], x + PAD, y + scene_dy, TEXT_W, scene_h)
    draw_badge_pill(draw, p, x, y, scene_dy)
    f_kicker = load_font(SANS_B, SIZE_KICKER)
    left = f"{p['n']} {p['region']}·{p['place']}"
    draw.text((x + PAD, y + kicker_dy), left, font=f_kicker, fill=NAVY)
    peg_w = text_w(draw, p["peg"], f_kicker)
    draw.text((x + PAD + TEXT_W - peg_w, y + kicker_dy), p["peg"],
              font=f_kicker, fill=RED if p["peg"] == "TODAY" else NAVY)
    f_head = load_font(SERIF_B, head_size)
    head_lines = wrap_strict(draw, p["head"], f_head, TEXT_W, 2)
    ty = y + head_dy + (HEAD_1LINE_OFFSET if len(head_lines) == 1 else 0)
    for line in head_lines:
        draw.text((x + PAD, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, fact_size)
    fact_lines = wrap_strict(draw, p["facts"], f_fact, TEXT_W, 2)
    fy = y + fact_dy + (FACT_1LINE_OFFSET if len(fact_lines) == 1 else 0)
    for line in fact_lines:
        draw.text((x + PAD, fy), line, font=f_fact, fill=INK)
        fy += fact_step
    if p["why"]:
        f_why = load_font(SANS_SB, SIZE_WHY)
        for line in wrap_strict(draw, p["why"], f_why, TEXT_W, 1):
            draw.text((x + PAD, y + HERO_WHY_DY), line, font=f_why,
                      fill=NAVY)
    draw_source_pil(draw, p, x + 0, y + pil_y, y + pil_text_dy)


def draw_masthead(draw):
    draw.rectangle([0, 0, W, MASTHEAD_H], fill=NAVY)
    f_date = load_font(SERIF_B, SIZE_DATE)
    if text_w(draw, DATE_TEXT, f_date) >= BADGE_X0 - MARGIN:
        raise ValueError("masthead date reaches the badge pill")
    draw.text((MARGIN, DATE_DY), DATE_TEXT, font=f_date, fill=WHITE)
    f_sub = load_font(SANS_SB, SIZE_SUBLINE)
    draw.text((MARGIN, SUBLINE_DY), SUBLINE, font=f_sub, fill=GOLD_LT)
    draw.rectangle([0, MASTHEAD_RULE_Y, W, MASTHEAD_H], fill=RED)
    draw.rounded_rectangle([BADGE_X0, BADGE_Y0, BADGE_X1, BADGE_Y1],
                           10, fill=WHITE)
    f_badge = load_font(SANS_B, SIZE_MASTHEAD_BADGE)
    for line, cy in zip(MASTHEAD_BADGE_LINES,
                        (BADGE_LINE1_Y, BADGE_LINE2_Y)):
        if text_w(draw, line, f_badge) > BADGE_X1 - BADGE_X0 - 8:
            raise ValueError(f"masthead badge line {line!r} too wide")
        draw.text(((BADGE_X0 + BADGE_X1) / 2, cy), line, font=f_badge,
                  fill=NAVY, anchor="mm")


def draw_strip(draw):
    """One-row statistics strip (48px): five sourced statistics in
    stacked cells (number, label, source). The timeline and the
    region counts live in the bottom strip and the ALSO header."""
    f_title = load_font(SANS_B, SIZE_STRIP_TITLE)
    for line, dy in zip(STRIP_TITLE_LINES, STRIP_TITLE_DYS):
        draw.text((STRIP_TITLE_X, STRIP_Y + dy), line, font=f_title,
                  fill=NAVY)
    f_num = load_font(SANS_B, SIZE_NUM)
    f_lab = load_font(SANS_B, SIZE_STAT_LABEL)
    f_src = load_font(SANS_SB, SIZE_STAT_SRC)
    for s in STATS:
        need = max(text_w(draw, s["num"], f_num),
                   text_w(draw, s["label"], f_lab),
                   text_w(draw, s["src"], f_src))
        if need > s["w"]:
            raise ValueError(f"stat {s['num']} needs {need:.0f}px "
                             f"> cell {s['w']}px")
        draw.text((s["x"], STRIP_Y + STAT_NUM_DY), s["num"], font=f_num,
                  fill=NAVY)
        draw.text((s["x"], STRIP_Y + STAT_LABEL_DY), s["label"],
                  font=f_lab, fill=INK)
        draw.text((s["x"], STRIP_Y + STAT_SRC_DY), s["src"], font=f_src,
                  fill=MUTED)
    draw.line([MARGIN, STRIP_Y + STRIP_H - 1, W - MARGIN,
               STRIP_Y + STRIP_H - 1], fill=RULE, width=1)


def draw_map(draw):
    x, y = MARGIN, MAP_Y
    draw.rectangle([x, y, x + MAP_W, y + MAP_H], fill=MAPBG,
                   outline=RULE, width=1)
    f_title = load_font(SANS_B, SIZE_MAP_TITLE)
    draw.text((x + 14, y + MAP_TITLE_DY), MAP_TITLE, font=f_title,
              fill=INK)
    mx, my = x + MAP_INNER_DX, y + MAP_INNER_DY
    for poly in CONTINENTS:
        pts = [(mx + px * MAP_INNER_W, my + py * MAP_INNER_H)
               for px, py in poly]
        draw.polygon(pts, fill=LAND, outline=LAND_LINE)
    f_pin = load_font(SANS_B, SIZE_PIN)
    for n, (fx, fy, kind) in PINS.items():
        if kind != "geo":
            continue
        cx, cy = mx + fx * MAP_INNER_W, my + fy * MAP_INNER_H
        draw.ellipse([cx - PIN_R, cy - PIN_R, cx + PIN_R, cy + PIN_R],
                     fill=RED, outline=WHITE, width=2)
        draw.text((cx, cy), str(n), font=f_pin, fill=WHITE, anchor="mm")
    f_note = load_font(SANS_SB, SIZE_MAP_NOTE)
    if text_w(draw, MAP_NOTE1, f_note) > MAP_INNER_W:
        raise ValueError("map note wider than the map")
    draw.text((x + 14, y + MAP_NOTE_DY), MAP_NOTE1, font=f_note,
              fill=INK)
    badge_n = str([n for n, p in PINS.items() if p[2] == "badge"][0])
    bcx, bcy = x + 26, y + MAP_BADGE_CY_DY
    draw.ellipse([bcx - 12, bcy - 12, bcx + 12, bcy + 12], fill=RED,
                 outline=WHITE, width=2)
    draw.text((bcx, bcy), badge_n, font=f_pin, fill=WHITE, anchor="mm")
    if text_w(draw, MAP_BADGE_TEXT, f_note) > 202:
        raise ValueError("map badge text wider than its slot")
    draw.text((x + 44, y + MAP_BADGE_TEXT_DY), MAP_BADGE_TEXT,
              font=f_note, fill=INK)


def draw_also_entry(draw, row, x, y, col_w):
    """One two-line ALSO entry: a lead line (number + place bold,
    source and status right-aligned) over a one-line headline.
    Overflow in either line is a build failure."""
    f_lead = load_font(SANS_B, SIZE_ALSO_LEAD)
    f_head = load_font(SANS_SB, SIZE_ALSO_HEAD)
    f_tail = load_font(SANS_SB, SIZE_ALSO_TAIL)
    f_tail_b = load_font(SANS_B, SIZE_ALSO_TAIL)
    lead = f"{row['n']} {row['place']}"
    lead_w = text_w(draw, lead, f_lead)
    tail_w = text_w(draw, row["src"], f_tail)
    if row["chip"] != "CONFIRMED":
        tail_w += text_w(draw, " " + row["chip"], f_tail_b)
    if lead_w + 8 + tail_w > col_w:
        raise ValueError(f"ALSO {row['n']} lead+tail overflows: "
                         f"{lead_w + 8 + tail_w:.0f}px > {col_w}px")
    draw.text((x, y), lead, font=f_lead, fill=INK)
    tx = x + col_w - tail_w
    draw.text((tx, y + 1), row["src"], font=f_tail, fill=MUTED)
    if row["chip"] != "CONFIRMED":
        draw.text((tx + text_w(draw, row["src"], f_tail), y + 1),
                  " " + row["chip"], font=f_tail_b, fill=INK)
    for line in wrap_strict(draw, row["head"], f_head, col_w, 1):
        draw.text((x, y + ALSO_HEAD_DY), line, font=f_head, fill=INK)


def draw_also(draw):
    f_head = load_font(SANS_B, 13)
    draw.text((ALSO_X, MAP_Y + ALSO_HEADER_DY), ALSO_HEADER,
              font=f_head, fill=NAVY)
    f_note = load_font(SANS_B, SIZE_ALSO_TAIL)
    draw.text((W - MARGIN - text_w(draw, ALSO_NOTE, f_note),
               MAP_Y + ALSO_HEADER_DY), ALSO_NOTE, font=f_note,
              fill=INK)
    f_region = load_font(SANS_B, SIZE_REGION_LINE)
    if text_w(draw, REGION_LINE, f_region) > ALSO_W:
        raise ValueError("region line wider than the ALSO header")
    draw.text((ALSO_X, MAP_Y + ALSO_REGION_DY), REGION_LINE,
              font=f_region, fill=NAVY)
    counters = [0, 0, 0]
    for row in ALSO:
        col = also_column(row["n"])
        pitch = ALSO_PITCH_COL1 if col == 0 else ALSO_PITCH_COL23
        x = ALSO_COL_X[col]
        y = MAP_Y + ALSO_ENTRY_DY0 + counters[col] * pitch
        draw_also_entry(draw, row, x, y, ALSO_COL_W[col])
        counters[col] += 1


def draw_bottom(draw):
    """Combined bottom strip (78px): UTC timeline, DATE CHECK,
    legend. DATE CHECK keeps the v11 text word for word, so the
    Wednesday Kyiv toll stays isolated here."""
    draw.rectangle([MARGIN, BOTTOM_Y, W - MARGIN, BOTTOM_Y + BOTTOM_H],
                   fill=WHITE, outline=RULE, width=1)
    draw.rectangle([MARGIN, BOTTOM_Y, MARGIN + 4, BOTTOM_Y + BOTTOM_H],
                   fill=RED)
    f_tl = load_font(SANS_SB, SIZE_TIMELINE)
    if text_w(draw, TIMELINE, f_tl) > BOTTOM_TEXT_W:
        raise ValueError("timeline wider than the bottom strip")
    draw.text((BOTTOM_TEXT_X, BOTTOM_Y + TIMELINE_DY), TIMELINE,
              font=f_tl, fill=INK)
    f_dc = load_font(SANS_SB, SIZE_DATECHECK)
    lines = wrap_strict(draw, DATE_CHECK, f_dc, BOTTOM_TEXT_W, 2)
    for line, dy in zip(lines, DATECHECK_DYS):
        draw.text((BOTTOM_TEXT_X, BOTTOM_Y + dy), line, font=f_dc,
                  fill=INK)
    f_leg = load_font(SANS_R, SIZE_LEGEND)
    for line, dy in zip((LEGEND1, LEGEND2), LEGEND_DYS):
        if text_w(draw, line, f_leg) > BOTTOM_TEXT_W:
            raise ValueError("legend line wider than the bottom strip")
        draw.text((BOTTOM_TEXT_X, BOTTOM_Y + dy), line, font=f_leg,
                  fill=INK)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_strip(d)
    # Three heroes side by side: Kyiv, Climate, Delhi.
    for i, p in enumerate(PANELS[0:3]):
        draw_card(d, p, CARD_X[i], HERO_Y, "hero")
    # Medium rows: Kim, Nepal, Riyadh / Huang, Clipper, Gaza.
    for i, p in enumerate(PANELS[3:6]):
        draw_card(d, p, CARD_X[i], MED1_Y, "medium")
    for i, p in enumerate(PANELS[6:9]):
        draw_card(d, p, CARD_X[i], MED2_Y, "medium")
    draw_map(d)
    draw_also(d)
    draw_bottom(d)
    return img


def save(img, path):
    pal = img.quantize(colors=QUANT_COLORS,
                       method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    pal.save(path, format="PNG", optimize=True)
    return pal


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    image = render()
    save(image, out)
    import os
    size = os.path.getsize(out)
    print(f"wrote {out}: {size} bytes "
          f"(target <= {SIZE_TARGET}, self-fail > {SIZE_SELF_FAIL})")
    if size > SIZE_SELF_FAIL:
        raise SystemExit(f"entry.png {size} bytes over self-fail "
                         f"{SIZE_SELF_FAIL}: cut palette/scenes, "
                         f"not fonts")
