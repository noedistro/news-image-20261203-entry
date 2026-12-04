#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v11).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v11 (4 Dec 2026): big-change rebuild executing PLAN v11 as locked by
Session B, answering the duel loss of v10 (0-5, margin 3 on all ten
proxy calls) whose complaints all pointed at readability and craft:
cramped cluttered panels, rudimentary icons, weak hierarchy, poor
small-size legibility. The data keeps v10's 31 stories and 10
regions with verified fact corrections (Kyiv third straight day,
"(Fastiv)" dropped, Delhi quota eyed for 2029, Nepal 19 countries,
Horn of Africa region fix, Sindarov named, IOM Wednesday wording,
Kremlin confrontational, Nigeria chip REPORTED). The visual
language is rebuilt: a 492px Kyiv hero with a 476x158 scene, two
compact horizontal-chart leads with restored WHY lines, a
THURSDAY IN NUMBERS strip of five sourced statistics, eight medium
cards with richer five-element scenes, a 256px pin map beside
wider ALSO columns, and a four-tier type hierarchy whose top tier
(date, strip numbers, hero headline, scene silhouettes) stays
legible at 300px. Every printed number is allowlisted in
NUMBER_SOURCES; text that does not fit its measured budget raises
instead of being silently truncated (wrap_strict).
"""

import math
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

# Flat palette (PLAN v11 section 4.4): the v10 set plus four depth
# tones for scenes. No gradients, so the quantized PNG stays small
# without dithering the text.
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

# Type sizes (PLAN v11 section 4.3 locked floors; tests assert these).
SIZE_DATE = 48
SIZE_BADGE = 14
SIZE_NUM = 25
SIZE_STRIP_TITLE = 12
SIZE_STAT_LABEL = 11
SIZE_STAT_SRC = 10.5
SIZE_HERO_HEAD = 31
SIZE_STACK_HEAD = 24
SIZE_PANEL_HEAD = 21
SIZE_FACT_HERO = 16
SIZE_FACT_STACK = 14
SIZE_FACT = 13.5
SIZE_WHY_HERO = 15
SIZE_WHY = 14
SIZE_PANEL_STRIP = 12
SIZE_ALSO = 13
SIZE_TIMELINE = 12.5
SIZE_REGION_LINE = 12
SIZE_DATECHECK = 13
SIZE_FOOTER = 12
SIZE_ALSO_TAIL = 11
SIZE_PANEL_FOOTER = 11.5
SIZE_PIN = 11
SIZE_MAP_TITLE = 12
SIZE_MAP_NOTE = 11.5
SIZE_CHART_LABEL = 11
SIZE_CHART_VALUE = 20


def load_font(path, size):
    return ImageFont.truetype(path, size)


# Layout (PLAN v11 section 4.1, Session B locked pixel budget:
# masthead 62 + strip 70 + gap 6 + lead 272 + gap 6 + medium 172 +
# gap 6 + medium 172 + gap 6 + map/ALSO 178 + gap 6 + DATE CHECK
# 36 + footer 32 = 1024). Content x=16..1008 (992px), card padding
# PAD=8, so text widths are hero/stack 476 and medium 226.
MARGIN = 16
PAD = 8
MASTHEAD_H = 62
STRIP_Y = 62
STRIP_H = 70
GAP_H = 6
LEAD_Y = 138
LEAD_H = 272
HERO_X = 16
HERO_W = 492
STACK_X = 516
STACK_W = 492
STACK_H = 132
STACK_GAP = 8
HERO_TEXT_W = 476
STACK_TEXT_W = 476
HERO_SCENE_H = 158
STACK_CHART_H = 36
ROW2_Y = 416
ROW3_Y = 594
PANEL_H = 172
COL_W = 242
COL_X = [16, 266, 516, 766]
PANEL_TEXT_W = 226
MED_SCENE_H = 58
MAP_Y = 772
MAP_H = 178
MAP_W = 256
MAP_INNER_W = 228
MAP_INNER_H = 112
PIN_R = 10
ALSO_X = 280
ALSO_COL1_W = 344
ALSO_COL2_X = 632
ALSO_COL2_W = 376
DATECHECK_Y0 = 956
DATECHECK_Y1 = 992
DATECHECK_H = 36
FOOTER_Y0 = 992
FOOTER_Y1 = 1024
FOOTER_H = 32

# Card-internal geometry (PLAN v11 section 4.1; each row sums to its
# card height and the sums are asserted in the tests).
HERO_STRIP_H = 20
HERO_GAP1 = 4
HERO_HEAD_STEP = 35
HERO_GAP2 = 2
HERO_FACT_STEP = 18
HERO_WHY_STEP = 17
HERO_FOOTER_H = 14
HERO_PAD_B = 4
STACK_STRIP_H = 20
STACK_GAP1 = 2
STACK_HEAD_STEP = 26
STACK_GAP2 = 3
STACK_FACT_STEP = 16
STACK_WHY_STEP = 16
STACK_FOOTER_H = 13
MED_STRIP_H = 20
MED_GAP1 = 3
MED_HEAD_STEP = 24
MED_GAP2 = 1
MED_FACT_STEP = 15
MED_FOOTER_H = 12
PANEL_FOOTER_DY = 13

# Locked ink offsets measured by Session B (draw offset -> ink box).
BADGE_X0 = 818
BADGE_X1 = 1008
BADGE_Y0 = 12
BADGE_Y1 = 50
NUM_DY = 10
LABEL_DY = 9
SRC_DY = 23
TIMELINE_DY = 41
REGION_DY = 55
DATECHECK_DYS = (2, 18)
FOOTER_DYS = (0, 16)
ALSO_ROW_DY0 = 16
ALSO_PITCH = 16

# File-size discipline (PLAN v11 section 4.4): 64-colour MEDIANCUT
# without dither; the constant drops to 48 only if the 64-colour
# render exceeds the target, and the build fails past the self-fail
# line instead of shrinking type.
QUANT_COLORS = 64
SIZE_TARGET = 110000
SIZE_SELF_FAIL = 180000

TITLE = ("31 stories · 10 regions · 11 scenes · Kyiv 5 · "
         "Nov +2.05°C · Delhi 177–65 · date-checked Thu 3 Dec 2026")

# Panel stories 1-11 (PLAN v11 section 3.1). peg: TODAY = happened /
# first reported Thu 3 Dec 2026; UPDATE = older story with a named
# Thu development. chip: CONFIRMED / REPORTED / CLAIM. why: the
# three leads only, one line each.
PANELS = [
    dict(n=1, region="EUROPE", place="KYIV", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="kyiv-hero",
         head="Kyiv strikes kill 5 Thu; 36 hurt",
         facts="City: Oasis mall, Obolon hit Thu. "
               "Region: 1 dead, 13 hurt.",
         why="Third straight day of strikes on the capital."),
    dict(n=2, region="GLOBAL", place="CLIMATE", peg="UPDATE",
         chip="REPORTED", src="AP", scene="climate-gauge",
         head="Nov first past +2°C (Wed data)",
         facts="Preliminary: +2.05°C vs 1850–1900. "
               "Bulletin pending.",
         why="One hot month is not the Paris limit."),
    dict(n=3, region="S.ASIA", place="DELHI", peg="TODAY",
         chip="CONFIRMED", src="Hindu BusinessLine", scene="delhi-bars",
         head="Delhi parliament 177–65 Thu",
         facts="Rajya Sabha Thu. Needs 14+ state ratifications.",
         why="33% women's seats eyed for 2029 election."),
    dict(n=4, region="E.ASIA", place="TIANJIN", peg="UPDATE",
         chip="CONFIRMED", src="Reuters", scene="kim-train",
         head="Kim's China visit ends Thu",
         facts="Mao Ning Thu: 'the visit is over'. "
               "Left Tianjin Thu.",
         why=""),
    dict(n=5, region="S.ASIA", place="NEPAL", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="nepal-flood",
         head="Nepal declares 3,915 Aug dead Thu",
         facts="Aug floods declared Thu: 3,292 Nepalis, "
               "623 from 19 countries.",
         why=""),
    dict(n=6, region="LATAM", place="HAITI", peg="UPDATE",
         chip="REPORTED", src="Reuters", scene="haiti-ship",
         head="Bukele Thu: Haiti sites secured",
         facts="Bukele: power plant, coast HQ secured. "
               "Launched Wed by sea.",
         why=""),
    dict(n=7, region="M.EAST", place="RIYADH", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="riyadh-tower",
         head="Houthi debris hits tower Thu, 4 hurt",
         facts="Debris 01:59 Thu (22:59 GMT Wed). "
               "Injuries light–moderate.",
         why=""),
    dict(n=8, region="N.AMERICA", place="WASHINGTON", peg="TODAY",
         chip="CONFIRMED", src="AP", scene="huang-chip",
         head="Huang Thu: chip computers smuggled",
         facts="Senate Thu: denies diversion. "
               "Records since 2023 kept.",
         why=""),
    dict(n=9, region="GLOBAL", place="SPACE", peg="TODAY",
         chip="CONFIRMED", src="NASA", scene="clipper-earth",
         head="Clipper past Earth Thu 20:14 UTC",
         facts="Closest ~3,200 km W of Africa. "
               "Jupiter arrival Apr 2030.",
         why=""),
    dict(n=10, region="M.EAST", place="GAZA", peg="UPDATE",
         chip="CONFIRMED", src="BBC", scene="gaza-tents",
         head="Boy, 5, buried Thu as tents flood",
         facts="Drowned Wed. Thu: 20,000+ tents, "
               "67 sites flooded.",
         why=""),
    dict(n=11, region="E.ASIA", place="EAST CHINA SEA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters", scene="eastchina-patrol",
         head="Wed patrols; Tokyo on alert Thu",
         facts="H-6 + 2 Y-9 tracked Wed. "
               "Tokyo Thu: still on alert.",
         why=""),
]

# ALSO stories 12-31 (PLAN v11 section 3.2): block TODAY 12-21,
# then dated UPDATE 22-31. A row without a status word is CONFIRMED
# (defined in the footer).
ALSO = [
    dict(n=12, place="SEOUL", region="E.ASIA", peg="TODAY",
         chip="CONFIRMED", src="Reuters",
         head="Ex-first lady 5 yrs upheld Thu"),
    dict(n=13, place="TEHRAN", region="M.EAST", peg="TODAY",
         chip="CLAIM", src="Reuters",
         head="Iran says tanker mined Thu"),
    dict(n=14, place="NEW YORK", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="Motley Fool",
         head="Dow 7-day streak ends Thu"),
    dict(n=15, place="WASHINGTON", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Trump signs energy law Thu"),
    dict(n=16, place="WASHINGTON", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Trump signs 63 pardons Thu"),
    dict(n=17, place="LOS ANGELES", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="NPR",
         head="Newsom: storm emergency Thu"),
    dict(n=18, place="BANJUL", region="AFRICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Campaign ends Thu; vote Sat"),
    dict(n=19, place="MUMBAI", region="S.ASIA", peg="TODAY",
         chip="CONFIRMED", src="BusinessLine",
         head="Sensex falls 3rd day Thu"),
    dict(n=20, place="KUALA LUMPUR", region="SE.ASIA", peg="TODAY",
         chip="CONFIRMED", src="Reuters",
         head="Muhyiddin acquitted Thu"),
    dict(n=21, place="GLOBAL", region="GLOBAL", peg="TODAY",
         chip="CONFIRMED", src="Chess.com",
         head="Game 8 draw Thu; Sindarov 5-3"),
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
BADGE_TEXT = "31 STORIES · 10 REGIONS"
STRIP_TITLE_LINES = ("THURSDAY", "IN NUMBERS")
STRIP_TITLE_X = 16
STRIP_TITLE_W = 90

# The five Thursday-in-Numbers statistics (PLAN v11 section 3.2),
# each from NUMBER_SOURCES, in locked cells (x, width).
STATS = [
    dict(num="5", label="KYIV DEAD THU", src="REUTERS", x=116, w=104),
    dict(num="+2.05°C", label="NOVEMBER, PRELIM", src="AP", x=240, w=206),
    dict(num="177–65", label="DELHI VOTE", src="BUSINESSLINE",
         x=466, w=164),
    dict(num="3,915", label="NEPAL DECLARED", src="REUTERS",
         x=650, w=165),
    dict(num="20:14 UTC", label="CLIPPER", src="NASA", x=835, w=171),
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

FOOTER1 = ("No mark = CONFIRMED (2+ outlets) · REPORTED = attributed · "
           "CLAIM = unverified · TODAY = Thu 3 Dec 2026 · "
           "UPDATE = older story, Thu step named.")
FOOTER2 = ("Sources per story (Reuters · AP · BBC · NASA · IOM · "
           "UN News · ABS + others). Pins 1–11 = panels. "
           "Scenes drawn, not photos.")

MAP_TITLE = "WHERE IT HAPPENED"
MAP_NOTE1 = "Pins 1–11 = panels · 9 = Clipper flyby"
MAP_BADGE_TEXT = "GLOBAL = November record"
ALSO_HEADER = "ALSO ON THURSDAY, 3 DECEMBER 2026"
ALSO_NOTE = "12–21 TODAY · 22–31 UPDATE"

# Every number printed on the page, mapped to its source (PLAN v11
# section 3.3). The test suite fails on any printed number missing
# from this map. Story ordinals 1-31 are structural and verified
# against the story numbers separately. "850" is verified but
# deliberately not printed (correction K-16).
NUMBER_SOURCES = {
    "0": "climate gauge axis zero (scale definition 0-2.5)",
    "1": "freshness #2 Kyiv region 1 dead; #29 raids 1-2 Dec; "
         "pins 1-11; region count",
    "2": "freshness #8 +2C threshold; #17 two Y-9; region counts; "
         "Wed 2 Dec; 2+ outlets; pin 2 global badge",
    "2.00": "freshness #8 +2C threshold, gauge tick label",
    "2.5": "climate gauge axis end (scale definition, not a claim)",
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3",
    "4": "freshness #15 Riyadh 4 hurt; region count",
    "5": "freshness #1 Kyiv 5 dead; #7 boy aged 5; #14 Seoul 5 years; "
         "#21 score 5-3",
    "6": "freshness #17 H-6 bomber; #23 six break ranks",
    "7": "freshness #19 Dow 7-day streak; region count",
    "8": "freshness #13 Game 8; #37 RBA 8 Dec",
    "9": "freshness #17 Y-9 aircraft; #13 Game 9; pin 9 Clipper flyby",
    "10": "freshness #3 Wed 10 in Kyiv; 10 regions",
    "11": "pins 1-11 are the panels",
    "12": "structural: ALSO block range 12-21 (story ordinals)",
    "13": "freshness #2 Kyiv region 13 hurt",
    "14": "freshness #10 needs 14+ state ratifications",
    "19": "AP + Reuters 3 Dec: 623 foreigners from 19 countries "
          "(Nepal declaration)",
    "21": "structural: ALSO block range 12-21 (story ordinals)",
    "22": "structural: ALSO block range 22-31 (story ordinals)",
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
           "850 (verified, not printed in v11, K-16)",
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

# Map pins: (x fraction, y fraction, kind) on the 228x112 inner
# area, following the panel numbering. Pin 2 (the November record)
# is a GLOBAL badge; pin 9 is the Clipper flyby west of Africa.
# Pin 1 Kyiv y=0.15 and pin 3 Delhi y=0.60 carry the Session B
# shifts; geographic centres stay at least 21px apart at radius 10
# (measured minimum 21.58px).
PINS = {
    1: (0.555, 0.15, "geo"),    # Kyiv
    2: (0.0, 0.0, "badge"),     # November: global record
    3: (0.685, 0.60, "geo"),    # Delhi
    4: (0.805, 0.24, "geo"),    # Tianjin
    5: (0.74, 0.38, "geo"),     # Nepal
    6: (0.255, 0.50, "geo"),    # Haiti
    7: (0.60, 0.515, "geo"),    # Riyadh
    8: (0.225, 0.30, "geo"),    # Washington
    9: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    10: (0.535, 0.345, "geo"),  # Gaza
    11: (0.85, 0.47, "geo"),    # East China Sea
}

# Honest horizontal charts (PLAN v11 sections 5.2-5.3, 5.5):
# geometry lives in data constants so the tests can verify
# proportionality without reading pixels. Zero-baseline linear
# scales only; every chart number is in NUMBER_SOURCES.
CLIMATE_GAUGE = dict(scale_max=2.5, threshold=2.00, value=2.05,
                     plot_w=330, value_label="+2.05°C",
                     threshold_label="2.00 threshold",
                     baseline_label="°C vs 1850–1900",
                     zero_label="0", max_label="2.5")
DELHI_CHART = dict(values=(177, 65), plot_w=270,
                   labels=("177", "65"))
NEPAL_BAR = dict(parts=(3292, 623), total=3915, plot_w=214,
                 labels=("3,292", "623"))

# Every text string drawn inside a scene or chart, for the number
# allowlist.
CHART_TEXTS = [CLIMATE_GAUGE["value_label"],
               CLIMATE_GAUGE["threshold_label"],
               CLIMATE_GAUGE["baseline_label"],
               CLIMATE_GAUGE["zero_label"], CLIMATE_GAUGE["max_label"],
               DELHI_CHART["labels"][0], DELHI_CHART["labels"][1],
               NEPAL_BAR["labels"][0], NEPAL_BAR["labels"][1],
               "OASIS MALL · OBOLON"]

# Scene element spec (PLAN v11 section 5): each scene lists at
# least five semantic elements as ("shape", w, h) or ("stroke",
# thickness, length). Shapes are at least 14x12px; strokes at
# least 3px thick and 24px long. Thin chart rails and bars are
# listed as strokes by their true thickness and length.
# Background decoration below the floor (stars, single windows
# beyond the counted grid entry) is drawn but never counted.
SCENE_SPECS = {
    "kyiv-hero": [("shape", 476, 50), ("shape", 300, 92),
                  ("shape", 14, 12), ("shape", 60, 60),
                  ("shape", 72, 34), ("shape", 34, 14),
                  ("stroke", 3, 24)],
    "climate-gauge": [("stroke", 10, 330), ("stroke", 8, 270),
                      ("stroke", 3, 24), ("shape", 80, 16),
                      ("shape", 85, 12), ("shape", 20, 20),
                      ("stroke", 3, 32)],
    "delhi-bars": [("shape", 90, 16), ("shape", 56, 12),
                   ("stroke", 6, 110), ("stroke", 9, 270),
                   ("stroke", 9, 99), ("stroke", 3, 30)],
    "kim-train": [("shape", 226, 14), ("shape", 120, 30),
                  ("shape", 42, 22), ("shape", 14, 14),
                  ("shape", 18, 12), ("stroke", 3, 24)],
    "nepal-flood": [("shape", 226, 30), ("shape", 16, 12),
                    ("stroke", 3, 24), ("shape", 34, 20),
                    ("shape", 34, 16)],
    "haiti-ship": [("shape", 14, 14), ("shape", 226, 16),
                   ("shape", 110, 16), ("stroke", 3, 24),
                   ("shape", 64, 22)],
    "riyadh-tower": [("shape", 226, 58), ("shape", 48, 52),
                     ("shape", 40, 40), ("shape", 14, 14),
                     ("shape", 226, 12)],
    "huang-chip": [("shape", 96, 14), ("shape", 14, 30),
                   ("shape", 40, 24), ("stroke", 3, 24),
                   ("stroke", 3, 24), ("shape", 40, 14)],
    "clipper-earth": [("shape", 226, 58), ("shape", 48, 48),
                      ("stroke", 3, 24), ("shape", 30, 14),
                      ("shape", 18, 18)],
    "gaza-tents": [("shape", 226, 30), ("shape", 56, 30),
                   ("stroke", 3, 28), ("shape", 226, 14),
                   ("shape", 60, 20)],
    "eastchina-patrol": [("shape", 226, 28), ("shape", 226, 16),
                         ("shape", 100, 16), ("shape", 54, 26),
                         ("stroke", 3, 24)],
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


def draw_burst(draw, cx, cy, r):
    """Eight-point explosion star: one orange star, one gold core."""
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=ORANGE)
    draw.ellipse([cx - r * 0.32, cy - r * 0.32, cx + r * 0.32,
                  cy + r * 0.32], fill=GOLD_LT)


def draw_scene(draw, key, x, y, w, h):
    """One semantic scene per panel (PLAN v11 section 5): the
    picture names its story without text. At least five layered
    elements per scene (SCENE_SPECS), shapes at least 14x12px,
    strokes at least 3px thick and 24px long. Drawn only with
    rectangles, polygons, ellipses, pieslices, arcs and lines.
    """
    if key == "kyiv-hero":
        # Struck mall at dawn: three flat sky bands, a lit
        # trapezoid facade, roof burst, stacked smoke, road with
        # cars, lamps, a metro roundel and the place label.
        scene_box(draw, x, y, w, h, SHADE)
        draw.rectangle([x, y, x + w, y + 50], fill=SHADE)
        draw.rectangle([x, y + 50, x + w, y + 95], fill=SKY_DAWN)
        draw.rectangle([x, y + 95, x + w, y + 130], fill=SKY)
        draw.polygon([(x + 40, y + 55), (x + 330, y + 55),
                      (x + 350, y + 130), (x + 20, y + 130)],
                     fill=SHADE)
        draw.rectangle([x + 34, y + 48, x + 336, y + 56], fill=DARK)
        dark_windows = {(1, 0), (5, 1), (3, 2)}
        for r in range(3):
            for c in range(8):
                wx = x + 60 + c * 30
                wy = y + 65 + r * 20
                fill = DARK if (c, r) in dark_windows else GOLD_LT
                draw.rectangle([wx, wy, wx + 14, wy + 12], fill=fill)
        draw_burst(draw, x + 360, y + 48, 30)
        for sx, sy, sw, sh, fill in (
                (372, 6, 60, 26, SMOKE_LT), (398, 24, 66, 30, GREY),
                (384, 44, 54, 26, SMOKE_LT)):
            draw.ellipse([x + sx, y + sy, x + sx + sw, y + sy + sh],
                         fill=fill)
        draw.rectangle([x, y + 130, x + w, y + h], fill=DARK)
        for cx in (110, 392):
            draw.rectangle([x + cx, y + 142, x + cx + 34, y + 154],
                           fill=GREY)
            draw.rectangle([x + cx + 7, y + 136, x + cx + 27, y + 142],
                           fill=GREY)
        for lx in (200, 452):
            draw.line([x + lx, y + 134, x + lx, y + 158],
                      fill=GREY, width=3)
            draw.ellipse([x + lx - 6, y + 132, x + lx + 6, y + 144],
                         fill=GOLD_LT)
        draw.ellipse([x + 66, y + 136, x + 84, y + 154], fill=RED)
        f_m = load_font(SANS_B, 11)
        draw.text((x + 75 - text_w(draw, "M", f_m) / 2, y + 139), "M",
                  font=f_m, fill=WHITE)
        f_lab = load_font(SANS_B, 12)
        draw.text((x + 230, y + 139), "OASIS MALL · OBOLON",
                  font=f_lab, fill=WHITE)
    elif key == "climate-gauge":
        # Compact horizontal gauge: zero-baseline rail, red fill
        # to 2.05, threshold tick at 2.00, big value, axis labels,
        # sun. The 2.05-2.00 gap is small because the fact is
        # small; the label carries the number, not distortion.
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
        draw.line([tick_x, y + 10, tick_x, y + 34], fill=DARK, width=3)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        tick_lab = g["threshold_label"]
        draw.text((x + 318 - text_w(draw, tick_lab, f_lab), y + 0),
                  tick_lab, font=f_lab, fill=DARK)
        f_val = load_font(SANS_B, SIZE_CHART_VALUE)
        draw.text((x + 348, y + 8), g["value_label"], font=f_val,
                  fill=RED)
        draw.text((plot_x, y + 27), g["zero_label"], font=f_lab,
                  fill=DARK)
        max_lab = g["max_label"]
        draw.text((plot_x + plot_w - text_w(draw, max_lab, f_lab),
                   y + 27), max_lab, font=f_lab, fill=DARK)
        base_lab = g["baseline_label"]
        draw.text((plot_x + plot_w / 2 - text_w(draw, base_lab, f_lab) / 2,
                   y + 27), base_lab, font=f_lab, fill=MUTED)
        scx, scy = x + 452, y + 18
        for x0, y0, x1, y1 in ((16, 0, -16, 0), (0, 16, 0, -16),
                               (11, 11, -11, -11), (11, -11, -11, 11)):
            draw.line([scx + x0, scy + y0, scx + x1, scy + y1],
                      fill=GOLD, width=3)
        draw.ellipse([scx - 10, scy - 10, scx + 10, scy + 10], fill=GOLD)
    elif key == "delhi-bars":
        # Parliament dome (left) + honest zero-baseline horizontal
        # vote bars 177 vs 65 (right), values labelled on the bars.
        scene_box(draw, x, y, w, h, MAPBG)
        chart = DELHI_CHART
        validate_chart_labels(list(chart["labels"]))
        draw.pieslice([x + 15, y + 0, x + 105, y + 32], 180, 360,
                      fill=BROWN)
        draw.rectangle([x + 15, y + 16, x + 105, y + 30], fill=CREAM)
        for i in range(5):
            px = x + 22 + i * 17
            draw.rectangle([px, y + 18, px + 8, y + 30], fill=BROWN)
        draw.rectangle([x + 5, y + 30, x + 115, y + 36], fill=BROWN)
        plot_x = x + 130
        plot_w = chart["plot_w"]
        draw.line([plot_x, y + 2, plot_x, y + 32], fill=DARK, width=3)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        bw177 = bar_w(177, 177, plot_w)
        draw.rectangle([plot_x + 1, y + 4, plot_x + bw177, y + 13],
                       fill=NAVY)
        lab177 = chart["labels"][0]
        draw.text((plot_x + bw177 - 4 - text_w(draw, lab177, f_lab),
                   y + 3), lab177, font=f_lab, fill=WHITE)
        bw65 = bar_w(65, 177, plot_w)
        draw.rectangle([plot_x + 1, y + 20, plot_x + bw65, y + 29],
                       fill=GOLD)
        draw.text((plot_x + bw65 + 4, y + 19), chart["labels"][1],
                  font=f_lab, fill=INK)
    elif key == "kim-train":
        # Station canopy, side-view locomotive with two smaller
        # wagons behind it, platform flags, motion lines: a
        # leader's train departure.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x, y + 4, x + w, y + 14], fill=SHADE)
        for px in (30, 190):
            draw.line([x + px, y + 14, x + px, y + 38], fill=SHADE,
                      width=3)
        for mx in (2,):
            for my in (20, 28, 36):
                draw.line([x + mx, y + my, x + mx + 24, y + my],
                          fill=WHITE, width=3)
        draw.rectangle([x + 28, y + 24, x + 148, y + 44], fill=GREEN)
        draw.rectangle([x + 124, y + 14, x + 148, y + 24], fill=GREEN)
        draw.rectangle([x + 38, y + 28, x + 118, y + 38], fill=GOLD_LT)
        draw.rectangle([x + 154, y + 30, x + 196, y + 44], fill=TEAL)
        draw.rectangle([x + 200, y + 34, x + 222, y + 44], fill=TEAL)
        for fx, fill in ((170, RED), (205, NAVY)):
            draw.line([x + fx, y + 6, x + fx, y + 30], fill=DARK, width=3)
            draw.rectangle([x + fx, y + 6, x + fx + 18, y + 18],
                           fill=fill)
        for wx in (36, 70, 104, 132, 164, 200):
            draw.ellipse([x + wx, y + 42, x + wx + 14, y + 56],
                         fill=DARK)
        draw.line([x, y + 56, x + w, y + 56], fill=DARK, width=3)
    elif key == "nepal-flood":
        # Layered ridges with snowcaps over a flooded valley and a
        # half-submerged house (42px), then the honest composition
        # bar 3,292 + 623 = 3,915 (16px).
        scene_box(draw, x, y, w, h, SKY)
        draw.polygon([(x + 4, y + 34), (x + 56, y + 4), (x + 104, y + 22),
                      (x + 146, y + 6), (x + w - 4, y + 34)], fill=SHADE)
        draw.polygon([(x + 4, y + 38), (x + 70, y + 14), (x + 128, y + 28),
                      (x + 172, y + 16), (x + w - 4, y + 38)],
                     fill=SKY_DAWN)
        draw.polygon([(x + 48, y + 12), (x + 56, y + 4), (x + 64, y + 12),
                      (x + 60, y + 16), (x + 52, y + 16)], fill=WHITE)
        draw.polygon([(x + 138, y + 14), (x + 146, y + 6), (x + 154, y + 14),
                      (x + 150, y + 18), (x + 142, y + 18)], fill=WHITE)
        draw.rectangle([x, y + 32, x + w, y + 42], fill=SEA)
        for ax in (20, 70, 120):
            draw.arc([x + ax, y + 34, x + ax + 24, y + 42], 180, 360,
                     fill=SEA_LT, width=3)
        hx = x + 160
        draw.rectangle([hx, y + 22, hx + 34, y + 40], fill=CREAM)
        draw.polygon([(hx - 4, y + 22), (hx + 17, y + 12),
                      (hx + 38, y + 22)], fill=BROWN)
        draw.line([hx, y + 32, hx + 34, y + 32], fill=SEA_LT, width=3)
        bar = NEPAL_BAR
        validate_chart_labels(list(bar["labels"]))
        widths = segment_widths(bar["parts"], bar["plot_w"])
        bx = x + 6
        f_seg = load_font(SANS_B, SIZE_CHART_LABEL)
        for seg_w, label, fill in zip(widths, bar["labels"],
                                      (NAVY, GOLD)):
            draw.rectangle([bx, y + 42, bx + seg_w, y + 58], fill=fill)
            draw.text((bx + seg_w / 2 - text_w(draw, label, f_seg) / 2,
                       y + 44), label, font=f_seg, fill=WHITE)
            bx += seg_w
        draw.rectangle([x + 6, y + 42, x + 6 + bar["plot_w"], y + 58],
                       outline=DARK, width=1)
    elif key == "haiti-ship":
        # Patrol ship arriving by sea with a wake, coast HQ with
        # its own flag, small sun: forces landed from the sea.
        scene_box(draw, x, y, w, h, SKY)
        draw.ellipse([x + 200, y + 4, x + 214, y + 18], fill=GOLD)
        draw.rectangle([x, y + 40, x + w, y + h], fill=SEA)
        for ax in (130, 170, 205):
            draw.arc([x + ax, y + 46, x + ax + 20, y + 54], 180, 360,
                     fill=SEA_LT, width=3)
        draw.polygon([(x + 10, y + 40), (x + 120, y + 40),
                      (x + 106, y + 56), (x + 24, y + 56)], fill=DARK)
        draw.rectangle([x + 34, y + 24, x + 84, y + 40], fill=WHITE)
        draw.rectangle([x + 44, y + 28, x + 74, y + 36], fill=NAVY)
        draw.line([x + 100, y + 12, x + 100, y + 40], fill=DARK, width=3)
        draw.rectangle([x + 100, y + 12, x + 124, y + 24], fill=RED)
        draw.line([x + 4, y + 54, x + 28, y + 50], fill=WHITE, width=3)
        draw.line([x + 8, y + 58, x + 32, y + 54], fill=WHITE, width=3)
        draw.rectangle([x + 152, y + 22, x + 216, y + 40], fill=CREAM)
        draw.rectangle([x + 146, y + 14, x + 222, y + 22], fill=BROWN)
        draw.line([x + 184, y + 2, x + 184, y + 22], fill=DARK, width=3)
        draw.rectangle([x + 184, y + 2, x + 206, y + 14], fill=NAVY)
    elif key == "riyadh-tower":
        # Tapered lit tower at night, burst beside it, debris
        # squares falling on dashed trajectories, street glow.
        scene_box(draw, x, y, w, h, SHADE)
        for sx, sy in ((18, 8), (60, 14), (110, 6), (205, 10), (30, 26)):
            draw.rectangle([x + sx, y + sy, x + sx + 2, y + sy + 2],
                           fill=WHITE)
        draw.polygon([(x + 146, y + 58), (x + 154, y + 12),
                      (x + 186, y + 12), (x + 194, y + 58)],
                     fill=SKY_DAWN)
        draw.ellipse([x + 160, y + 0, x + 176, y + 16], fill=GOLD_LT)
        for r in range(3):
            for c in range(2):
                wx = x + 158 + c * 16
                wy = y + 18 + r * 14
                draw.rectangle([wx, wy, wx + 14, wy + 12], fill=GOLD_LT)
        draw_burst(draw, x + 52, y + 22, 20)
        for dx, dy in ((96, 26), (112, 38), (100, 46)):
            draw.rectangle([x + dx, y + dy, x + dx + 14, y + dy + 14],
                           fill=GOLD_LT)
        for x0, y0, x1, y1 in ((76, 18, 100, 30), (80, 30, 104, 42)):
            draw.line([x0 + x, y0 + y, x0 + x + 8, y0 + y + 4],
                      fill=WHITE, width=3)
            draw.line([x1 + x - 8, y1 + y - 4, x1 + x, y1 + y],
                      fill=WHITE, width=3)
        draw.rectangle([x, y + 52, x + w, y + h], fill=DARK)
        draw.ellipse([x + 30, y + 50, x + 62, y + 58], fill=GOLD_LT)
    elif key == "huang-chip":
        # Senate pediment and columns (left), one big pinned chip
        # with circuit traces and a records stack (right).
        scene_box(draw, x, y, w, h, WHITE)
        draw.polygon([(x + 8, y + 16), (x + 56, y + 4), (x + 104, y + 16)],
                     fill=GREY)
        for i in range(3):
            bx = x + 16 + i * 32
            draw.rectangle([bx, y + 18, bx + 14, y + 48], fill=SKY_DAWN)
        draw.rectangle([x + 8, y + 48, x + 104, y + 54], fill=GREY)
        cx, cy = x + 168, y + 26
        for py in (cy - 8, cy, cy + 8):
            draw.line([cx - 20, py, cx - 44, py], fill=GOLD, width=3)
            draw.line([cx + 20, py, cx + 44, py], fill=GOLD, width=3)
        for px in (cx - 12, cx, cx + 12):
            draw.line([px, cy - 12, px, cy - 24], fill=GOLD, width=3)
            draw.line([px, cy + 12, px, cy + 24], fill=GOLD, width=3)
        draw.rectangle([cx - 20, cy - 12, cx + 20, cy + 12],
                       fill=GREEN, outline=DARK, width=2)
        draw.rectangle([cx - 10, cy - 7, cx + 10, cy + 7], fill=CREAM)
        draw.line([cx - 44, cy + 20, cx - 20, cy + 20], fill=GOLD_LT,
                  width=3)
        draw.line([cx + 20, cy + 20, cx + 44, cy + 20], fill=GOLD_LT,
                  width=3)
        draw.rectangle([cx - 22, y + 44, cx + 18, y + 56], fill=CREAM,
                       outline=GREY, width=1)
        draw.rectangle([cx - 18, y + 42, cx + 22, y + 54], fill=WHITE,
                       outline=GREY, width=1)
        draw.line([cx - 14, y + 47, cx + 16, y + 47], fill=GREY, width=3)
    elif key == "clipper-earth":
        # Earth disc with continents and an atmosphere ring, orbit
        # arc, spacecraft with dish and solar wings, distant
        # banded Jupiter.
        scene_box(draw, x, y, w, h, DARK)
        for sx, sy in ((16, 10), (110, 6), (200, 12), (90, 48)):
            draw.rectangle([x + sx, y + sy, x + sx + 2, y + sy + 2],
                           fill=WHITE)
        cx, cy, r = x + 62, y + 29, 24
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SEA)
        draw.ellipse([cx - 16, cy - 12, cx + 2, cy + 2], fill=GREEN)
        draw.ellipse([cx + 2, cy + 6, cx + 18, cy + 20], fill=GREEN)
        draw.arc([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3],
                 0, 360, fill=SKY, width=2)
        draw.arc([x + 6, y + 2, x + w - 6, y + h - 2], 300, 70,
                 fill=GOLD_LT, width=3)
        sx, sy = x + 150, y + 12
        draw.rectangle([sx, sy + 6, sx + 30, sy + 20], fill=CREAM)
        draw.polygon([(sx + 30, sy), (sx + 46, sy + 13), (sx + 30, sy + 26)],
                     fill=CREAM)
        draw.rectangle([sx - 26, sy + 8, sx - 2, sy + 20], fill=NAVY)
        draw.rectangle([sx + 4, sy + 22, sx + 28, sy + 34], fill=NAVY)
        jx, jy = x + 204, y + 42
        draw.ellipse([jx - 9, jy - 9, jx + 9, jy + 9], fill=SAND)
        draw.line([jx - 9, jy - 2, jx + 9, jy - 2], fill=BROWN, width=3)
        draw.line([jx - 9, jy + 3, jx + 9, jy + 3], fill=BROWN, width=3)
    elif key == "gaza-tents":
        # Three tents of varied size in heavy rain over a flood
        # band with ripples, far block silhouettes behind.
        scene_box(draw, x, y, w, h, SMOKE_LT)
        draw.rectangle([x + 156, y + 10, x + 216, y + 36], fill=SHADE)
        draw.rectangle([x + 8, y + 18, x + 44, y + 36], fill=SHADE)
        for tx, tw, th in ((16, 56, 30), (84, 48, 24), (142, 60, 34)):
            draw.polygon([(x + tx, y + 44), (x + tx + tw // 2, y + 44 - th),
                          (x + tx + tw, y + 44)], fill=CREAM)
            mx = x + tx + tw // 2
            draw.polygon([(mx - 6, y + 44), (mx, y + 44 - th // 2),
                          (mx + 6, y + 44)], fill=BROWN)
        draw.rectangle([x, y + 44, x + w, y + h], fill=SEA)
        for ax in (30, 100, 170):
            draw.ellipse([x + ax, y + 48, x + ax + 24, y + 54],
                         outline=SEA_LT, width=3)
        for i in range(5):
            rx = x + 34 + i * 44
            draw.line([rx, y + 4, rx - 10, y + 32], fill=WHITE, width=3)
    elif key == "eastchina-patrol":
        # Patrol ship on a sea band, large delta jet with a
        # contrail above it, radar arcs from the coast block.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x, y + 40, x + w, y + h], fill=SEA)
        for ax in (120, 160):
            draw.arc([x + ax, y + 46, x + ax + 20, y + 54], 180, 360,
                     fill=SEA_LT, width=3)
        draw.polygon([(x + 12, y + 40), (x + 112, y + 40),
                      (x + 100, y + 56), (x + 24, y + 56)], fill=DARK)
        draw.rectangle([x + 40, y + 28, x + 72, y + 40], fill=WHITE)
        draw.line([x + 2, y + 52, x + 26, y + 50], fill=WHITE, width=3)
        jx, jy = x + 138, y + 6
        draw.polygon([(jx, jy + 26), (jx + 27, jy), (jx + 54, jy + 26),
                      (jx + 32, jy + 18), (jx + 20, jy + 30)], fill=NAVY)
        draw.line([jx - 34, jy + 24, jx, jy + 24], fill=WHITE, width=3)
        draw.rectangle([x + 204, y + 30, x + w, y + h], fill=SHADE)
        draw.arc([x + 176, y + 22, x + 224, y + 62], 180, 270,
                 fill=SEA_LT, width=3)
        draw.arc([x + 188, y + 30, x + 220, y + 58], 180, 270,
                 fill=SEA_LT, width=3)
    else:
        scene_box(draw, x, y, w, h, GREY)


CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_card(draw, p, x, y, kind):
    """One story card (PLAN v11 section 4.1): navy strip 20px
    (number, region-place, peg), semantic scene, headline, facts,
    WHY on the three leads, source-status footer. Hero geometry
    (492x272): scene 476x158, headline 31px one line, facts 16px,
    WHY 15px. Stack geometry (492x132): chart 476x36, headline
    24px, facts and WHY 14px. Medium geometry (242x172): scene
    226x58, headline 21px two lines, facts 13.5px two lines.
    Missing data keys raise KeyError: a half-rendered card is a
    build failure, never a quiet blank."""
    if kind == "hero":
        w, h = HERO_W, LEAD_H
        text_w_max = HERO_TEXT_W
        head_size, head_step, head_lines = SIZE_HERO_HEAD, HERO_HEAD_STEP, 1
        fact_size, fact_step, fact_lines = SIZE_FACT_HERO, HERO_FACT_STEP, 1
        why_size, why_step = SIZE_WHY_HERO, HERO_WHY_STEP
        scene_y = y + HERO_STRIP_H
        scene_h = HERO_SCENE_H
        head_y = scene_y + scene_h + HERO_GAP1
        fact_y = head_y + head_step + HERO_GAP2
        why_y = fact_y + fact_step
    elif kind == "stack":
        w, h = STACK_W, STACK_H
        text_w_max = STACK_TEXT_W
        head_size, head_step, head_lines = SIZE_STACK_HEAD, STACK_HEAD_STEP, 1
        fact_size, fact_step, fact_lines = SIZE_FACT_STACK, STACK_FACT_STEP, 1
        why_size, why_step = SIZE_WHY, STACK_WHY_STEP
        scene_y = y + STACK_STRIP_H
        scene_h = STACK_CHART_H
        head_y = scene_y + scene_h + STACK_GAP1
        fact_y = head_y + head_step + STACK_GAP2
        why_y = fact_y + fact_step
    else:
        w, h = COL_W, PANEL_H
        text_w_max = PANEL_TEXT_W
        head_size, head_step, head_lines = SIZE_PANEL_HEAD, MED_HEAD_STEP, 2
        fact_size, fact_step, fact_lines = SIZE_FACT, MED_FACT_STEP, 2
        why_size, why_step = SIZE_WHY, STACK_WHY_STEP
        scene_y = y + MED_STRIP_H
        scene_h = MED_SCENE_H
        head_y = scene_y + scene_h + MED_GAP1
        fact_y = head_y + 2 * head_step + MED_GAP2
        why_y = fact_y
    draw.rectangle([x, y, x + w, y + h], fill=WHITE, outline=RULE, width=1)
    draw.rectangle([x, y, x + w, y + 20], fill=NAVY)
    f_strip = load_font(SANS_B, SIZE_PANEL_STRIP)
    left = f"{p['n']} {p['region']}·{p['place']}"
    draw.text((x + PAD, y + 4), left, font=f_strip, fill=WHITE)
    peg_w = text_w(draw, p["peg"], f_strip)
    draw.text((x + w - PAD - peg_w, y + 4), p["peg"], font=f_strip,
              fill=GOLD_LT)
    draw_scene(draw, p["scene"], x + PAD, scene_y, text_w_max, scene_h)
    f_head = load_font(SERIF_B, head_size)
    ty = head_y
    for line in wrap_strict(draw, p["head"], f_head, text_w_max,
                            head_lines):
        draw.text((x + PAD, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, fact_size)
    fy = fact_y
    for line in wrap_strict(draw, p["facts"], f_fact, text_w_max,
                            fact_lines):
        draw.text((x + PAD, fy), line, font=f_fact, fill=INK)
        fy += fact_step
    if p["why"]:
        f_why = load_font(SANS_SB, why_size)
        for line in wrap_strict(draw, p["why"], f_why, text_w_max, 1):
            draw.text((x + PAD, why_y), line, font=f_why, fill=NAVY)
    foot_y = y + h - PANEL_FOOTER_DY
    draw.rectangle([x + PAD, foot_y + 1, x + PAD + 10, foot_y + 11],
                   fill=CHIP_SQUARE[p["chip"]])
    f_src = load_font(SANS_SB, SIZE_PANEL_FOOTER)
    f_chip = load_font(SANS_B, SIZE_PANEL_FOOTER)
    src_text = p["src"] + " · "
    draw.text((x + PAD + 14, foot_y), src_text, font=f_src, fill=MUTED)
    chip_x = x + PAD + 14 + text_w(draw, src_text, f_src)
    draw.text((chip_x, foot_y), p["chip"], font=f_chip, fill=INK)


def draw_masthead(draw):
    draw.rectangle([0, 0, W, MASTHEAD_H], fill=NAVY)
    f_date = load_font(SERIF_B, SIZE_DATE)
    draw.text((MARGIN, 0), DATE_TEXT, font=f_date, fill=WHITE)
    draw.rectangle([0, MASTHEAD_H - 2, W, MASTHEAD_H], fill=RED)
    f_badge = load_font(SANS_B, SIZE_BADGE)
    if text_w(draw, BADGE_TEXT, f_badge) > BADGE_X1 - BADGE_X0:
        raise ValueError("badge text wider than its pill")
    draw.rounded_rectangle([BADGE_X0, BADGE_Y0, BADGE_X1, BADGE_Y1],
                           19, fill=WHITE)
    draw.text(((BADGE_X0 + BADGE_X1) / 2, (BADGE_Y0 + BADGE_Y1) / 2),
              BADGE_TEXT, font=f_badge, fill=NAVY, anchor="mm")


def draw_strip(draw):
    f_title = load_font(SANS_B, SIZE_STRIP_TITLE)
    draw.text((STRIP_TITLE_X, STRIP_Y + 7), STRIP_TITLE_LINES[0],
              font=f_title, fill=NAVY)
    draw.text((STRIP_TITLE_X, STRIP_Y + 21), STRIP_TITLE_LINES[1],
              font=f_title, fill=NAVY)
    f_num = load_font(SANS_B, SIZE_NUM)
    f_lab = load_font(SANS_B, SIZE_STAT_LABEL)
    f_src = load_font(SANS_SB, SIZE_STAT_SRC)
    for s in STATS:
        num_w = text_w(draw, s["num"], f_num)
        need = num_w + 6 + max(text_w(draw, s["label"], f_lab),
                               text_w(draw, s["src"], f_src))
        if need > s["w"]:
            raise ValueError(f"stat {s['num']} needs {need:.0f}px "
                             f"> cell {s['w']}px")
        draw.text((s["x"], STRIP_Y + NUM_DY), s["num"], font=f_num,
                  fill=NAVY)
        lab_x = s["x"] + num_w + 6
        draw.text((lab_x, STRIP_Y + LABEL_DY), s["label"], font=f_lab,
                  fill=INK)
        draw.text((lab_x, STRIP_Y + SRC_DY), s["src"], font=f_src,
                  fill=MUTED)
    f_tl = load_font(SANS_SB, SIZE_TIMELINE)
    draw.text((MARGIN, STRIP_Y + TIMELINE_DY), TIMELINE, font=f_tl,
              fill=INK)
    f_rg = load_font(SANS_B, SIZE_REGION_LINE)
    draw.text((MARGIN, STRIP_Y + REGION_DY), REGION_LINE, font=f_rg,
              fill=NAVY)
    draw.line([MARGIN, STRIP_Y + STRIP_H - 1, W - MARGIN,
               STRIP_Y + STRIP_H - 1], fill=RULE, width=1)


def draw_map(draw):
    x, y = MARGIN, MAP_Y
    draw.rectangle([x, y, x + MAP_W, y + MAP_H], fill=MAPBG,
                   outline=RULE, width=1)
    f_title = load_font(SANS_B, SIZE_MAP_TITLE)
    draw.text((x + 14, y + 2), MAP_TITLE, font=f_title, fill=INK)
    mx, my = x + 14, y + 20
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
    draw.text((x + 14, y + 136), MAP_NOTE1, font=f_note, fill=INK)
    badge_n = str([n for n, p in PINS.items() if p[2] == "badge"][0])
    draw.ellipse([x + 14, y + 156, x + 14 + 2 * PIN_R,
                  y + 156 + 2 * PIN_R], fill=RED, outline=WHITE, width=2)
    draw.text((x + 14 + PIN_R, y + 156 + PIN_R), badge_n, font=f_pin,
              fill=WHITE, anchor="mm")
    draw.text((x + 40, y + 160), MAP_BADGE_TEXT, font=f_note, fill=INK)


def draw_also_row(draw, row, x, y, col_w):
    f_bold = load_font(SANS_B, SIZE_ALSO)
    f_head = load_font(SANS_SB, SIZE_ALSO)
    f_tail = load_font(SANS_SB, SIZE_ALSO_TAIL)
    f_tail_b = load_font(SANS_B, SIZE_ALSO_TAIL)
    cx = x
    lead = f"{row['n']} {row['place']} "
    draw.text((cx, y), lead, font=f_bold, fill=INK)
    cx += text_w(draw, lead, f_bold)
    draw.text((cx, y), row["head"], font=f_head, fill=INK)
    cx += text_w(draw, row["head"], f_head)
    tail = f" · {row['src']}"
    draw.text((cx, y + 2), tail, font=f_tail, fill=MUTED)
    cx += text_w(draw, tail, f_tail)
    if row["chip"] != "CONFIRMED":
        draw.text((cx, y + 2), f" {row['chip']}", font=f_tail_b, fill=INK)
        cx += text_w(draw, f" {row['chip']}", f_tail_b)
    if cx - x > col_w:
        raise ValueError(f"ALSO {row['n']} row overflows: "
                         f"{cx - x:.0f}px > {col_w}px")


def draw_also(draw):
    f_head = load_font(SANS_B, SIZE_ALSO)
    draw.text((ALSO_X, MAP_Y), ALSO_HEADER, font=f_head, fill=NAVY)
    f_note = load_font(SANS_B, SIZE_ALSO_TAIL)
    draw.text((W - MARGIN - text_w(draw, ALSO_NOTE, f_note), MAP_Y + 2),
              ALSO_NOTE, font=f_note, fill=INK)
    for i, row in enumerate(ALSO):
        if i < 10:
            x, col_w, r = ALSO_X, ALSO_COL1_W, i
        else:
            x, col_w, r = ALSO_COL2_X, ALSO_COL2_W, i - 10
        y = MAP_Y + ALSO_ROW_DY0 + r * ALSO_PITCH
        draw_also_row(draw, row, x, y, col_w)


def draw_date_check(draw):
    draw.rectangle([MARGIN, DATECHECK_Y0, W - MARGIN, DATECHECK_Y1],
                   fill=WHITE, outline=RULE, width=1)
    draw.rectangle([MARGIN, DATECHECK_Y0, MARGIN + 4, DATECHECK_Y1],
                   fill=RED)
    f = load_font(SANS_SB, SIZE_DATECHECK)
    lines = wrap_strict(draw, DATE_CHECK, f, 976, 2)
    for i, line in enumerate(lines):
        draw.text((MARGIN + 12, DATECHECK_Y0 + DATECHECK_DYS[i]), line,
                  font=f, fill=INK)


def draw_footer(draw):
    f = load_font(SANS_R, SIZE_FOOTER)
    draw.text((MARGIN, FOOTER_Y0 + FOOTER_DYS[0]), FOOTER1, font=f,
              fill=INK)
    draw.text((MARGIN, FOOTER_Y0 + FOOTER_DYS[1]), FOOTER2, font=f,
              fill=INK)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_strip(d)
    # Lead row: Kyiv hero left; Climate and Delhi chart cards
    # stacked right.
    draw_card(d, PANELS[0], HERO_X, LEAD_Y, "hero")
    draw_card(d, PANELS[1], STACK_X, LEAD_Y, "stack")
    draw_card(d, PANELS[2], STACK_X, LEAD_Y + STACK_H + STACK_GAP,
              "stack")
    # Medium panels: Kim, Nepal, Haiti, Riyadh / Huang, Clipper,
    # Gaza, East China Sea.
    for i, p in enumerate(PANELS[3:7]):
        draw_card(d, p, COL_X[i], ROW2_Y, "medium")
    for i, p in enumerate(PANELS[7:11]):
        draw_card(d, p, COL_X[i], ROW3_Y, "medium")
    draw_map(d)
    draw_also(d)
    draw_date_check(d)
    draw_footer(d)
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
