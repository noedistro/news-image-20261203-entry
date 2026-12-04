#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v13).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v13 (4 Dec 2026): big-change iteration executing PLAN v13 as
locked by Session B, answering the duel loss of v12 (0 wins,
4 losses, margin 3 on every answered proxy call) whose
deciding complaints named main-page breadth (the rival's 13
panels against our 9), a messy divider artifact, and weaker
hierarchy. The story data keeps v12's 31 stories and 10
regions with every verified fact correction K-1..K-18 intact
and no new facts; four ALSO stories (Seoul, Haiti, East China
Sea, Mauritania) are promoted to panels, giving 13 pictured
panels (3 heroes + 10 mediums 5x2) covering 8 regions. Scenes
are full-bleed (324x100 hero, 192x72 medium), each drawn on
its own layer and pasted so overflow past the scene box is
impossible by construction (the v12 Clipper polygon smear),
with one card border drawn after the scene, unit-labelled
badges kept out of a measured pill zone, and ten region
colours coordinated across kickers, scene accents and ALSO
lead numbers. Every printed number is allowlisted in
NUMBER_SOURCES; text that does not fit its measured budget
raises instead of being silently truncated (wrap_strict).
"""

import math
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

# Flat palette (PLAN v13 section 3.4): 29 distinct colours, no
# gradients, so the quantized PNG stays small without
# dithering the text. LIGHT_LINE (the v12 card border) is
# gone; the single v13 card border is RULE.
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
SKY_DAWN = (88, 110, 150)
SMOKE_LT = (168, 174, 186)
SEA_LT = (96, 150, 195)
SHADE = (52, 58, 78)
S_ASIA_C = (170, 74, 10)
LATAM_C = (140, 84, 4)
SE_ASIA_C = (95, 70, 150)
OCEANIA_C = (30, 105, 135)

PALETTE = {
    "PAPER": PAPER, "WHITE": WHITE, "INK": INK, "MUTED": MUTED,
    "RULE": RULE, "NAVY": NAVY, "RED": RED, "GOLD": GOLD,
    "GOLD_LT": GOLD_LT, "GREEN": GREEN, "SKY": SKY, "SEA": SEA,
    "SAND": SAND, "GREY": GREY, "DARK": DARK, "ORANGE": ORANGE,
    "BROWN": BROWN, "CREAM": CREAM, "TEAL": TEAL, "MAPBG": MAPBG,
    "LAND": LAND, "LAND_LINE": LAND_LINE, "SKY_DAWN": SKY_DAWN,
    "SMOKE_LT": SMOKE_LT, "SEA_LT": SEA_LT, "SHADE": SHADE,
    "S_ASIA_C": S_ASIA_C, "LATAM_C": LATAM_C,
    "SE_ASIA_C": SE_ASIA_C, "OCEANIA_C": OCEANIA_C,
}

# Region colours (PLAN v13 section 3.4, Session B contrasts
# >= 5.3 against both WHITE and PAPER): used for the kicker
# number+region, one accent element per scene, and the ALSO
# lead number. Map pins stay red for every region.
REGION_COLORS = {
    "EUROPE": NAVY,
    "E.ASIA": RED,
    "S.ASIA": S_ASIA_C,
    "M.EAST": BROWN,
    "N.AMERICA": SEA,
    "GLOBAL": TEAL,
    "AFRICA": GREEN,
    "LATAM": LATAM_C,
    "SE.ASIA": SE_ASIA_C,
    "OCEANIA": OCEANIA_C,
}

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_SB = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

# Type sizes (PLAN v13 section 3.3 locked; tests assert exact).
SIZE_DATE = 46
SIZE_SUBLINE = 12
SIZE_MASTHEAD_BADGE = 13
SIZE_NUM = 25
SIZE_STRIP_TITLE = 12
SIZE_STAT_LABEL = 11
SIZE_STAT_SRC = 10.5
SIZE_KICKER = 12
SIZE_HERO_HEAD = 25
SIZE_PANEL_HEAD = 20
SIZE_FACT_HERO = 14
SIZE_FACT = 13
SIZE_WHY = 14
SIZE_BADGE_HERO = 20
SIZE_BADGE_MED = 15
SIZE_PILL_HERO = 11.5
SIZE_PILL_MED = 10.5
SIZE_ALSO_HEADER = 12.5
SIZE_ALSO_LEAD = 12
SIZE_ALSO_HEAD = 13
SIZE_ALSO_TAIL = 11
SIZE_TIMELINE = 13
SIZE_DATECHECK = 13.5
SIZE_LEGEND = 12.5
SIZE_REGION_LINE = 11
SIZE_PIN = 10.5
SIZE_MAP_TITLE = 12.5
SIZE_MAP_NOTE = 11
SIZE_CHART_LABEL = 11
SIZE_CHART_VALUE = 22
SIZE_SCENE_LABEL = 11


def load_font(path, size):
    return ImageFont.truetype(path, size)


# Layout (PLAN v13 section 3.1, Session B locked pixel budget:
# zones 62+46+250+186+186+186+79 plus gaps 6+6+6+6+5 = 1024).
# Content x=16..1008 (992px). Heroes: three 324px cards, PAD 8,
# text 308px, full-bleed 324px scenes. Mediums: five 192px
# cards, text 176px, full-bleed 192px scenes.
MARGIN = 16
PAD = 8
HERO_CARD_W = 324
HERO_TEXT_W = 308
HERO_X = [16, 350, 684]
MED_CARD_W = 192
MED_TEXT_W = 176
MED_X = [16, 216, 416, 616, 816]
GAPS = (6, 6, 6, 6, 5)
MASTHEAD_H = 62
STRIP_Y = 62
STRIP_H = 46
HERO_Y = 114
HERO_H = 250
MED1_Y = 370
MED2_Y = 562
MED_H = 186
MAP_Y = 754
MAP_H = 186
MAP_W = 248
MAP_INNER_W = 220
MAP_INNER_H = 128
MAP_INNER_DX = 14
MAP_INNER_DY = 18
PIN_R = 9
ALSO_X = 276
ALSO_W = 732
ALSO_COL_X = [276, 522, 768]
ALSO_COL_W = [238, 238, 240]
BOTTOM_Y = 945
BOTTOM_H = 79
BOTTOM_TEXT_X = 28
BOTTOM_TEXT_W = 968

# Card-internal geometry (PLAN v13 section 3.2; offsets are
# draw offsets whose ink boxes Session B measured with Pillow).
HERO_KICKER_DY = 1
HERO_SCENE_DY = 16
HERO_SCENE_H = 100
HERO_HEAD_DY = 117
HERO_HEAD_STEP = 28
HERO_FACT_DY = 178
HERO_FACT_STEP = 16
HERO_WHY_DY = 213
HERO_PIL_Y = 233
MED_KICKER_DY = -1
MED_SCENE_DY = 17
MED_SCENE_H = 72
MED_HEAD_DY = 89
MED_HEAD_STEP = 22
MED_FACT_DY = 136
MED_FACT_STEP = 15
MED_PIL_Y = 170
HEAD_1LINE_OFFSETS = {"hero": HERO_HEAD_STEP // 2,
                      "medium": MED_HEAD_STEP // 2}
FACT_1LINE_OFFSETS = {"hero": HERO_FACT_STEP // 2,
                      "medium": MED_FACT_STEP // 2}
PILL_H = 15
PILL_CHROME = 27
BADGE_PILL_H_HERO = 23
BADGE_PILL_H_MED = 19
BADGE_PILL_INSET = 6

# Locked ink offsets measured by Session B (draw offset -> ink).
DATE_DY = -14
SUBLINE_DY = 42
BADGE_X0 = 818
BADGE_X1 = 1008
BADGE_Y0 = 7
BADGE_Y1 = 51
BADGE_LINE1_CY = 21
BADGE_LINE2_CY = 36
MASTHEAD_RULE_Y = 60
STRIP_TITLE_DYS = (8, 22)
STRIP_RULE_DY = 45
STAT_NUM_DY = -6
STAT_LABEL_DY = 20
STAT_SRC_DY = 31
MAP_TITLE_DY = 0
MAP_NOTE_DY = 147
MAP_BADGE_CY_DY = 173
MAP_BADGE_TEXT_DY = 164
ALSO_HEADER_DY = -3
ALSO_NOTE_DY = -1
ALSO_REGION_DY = 11
ALSO_ENTRY_DY0 = 21
ALSO_HEAD_DY = 13
ALSO_PITCH = 27
TIMELINE_DY = -2
DATECHECK_DYS = (14, 30)
LEGEND_DYS = (46, 61)

# File-size discipline (PLAN v13 section 8.3): MEDIANCUT
# without dither; the colour count is the smallest of
# 64 -> 56 -> 48 that meets the target with clean sheets.
# Measured at build: 64 colours 91,828 bytes, 56 colours
# 90,241, 48 colours 88,835 with clean 768/480/300 sheets
# and the main flat colours intact, so 48 is locked.
# Self-fail past the line instead of shrinking type.
QUANT_COLORS = 48
SIZE_TARGET = 110000
SIZE_SELF_FAIL = 180000

TITLE = ("31 stories · 10 regions · 13 panels · Kyiv 5 Thu · "
         "Nov +2.05°C · Delhi 177–65 · date-checked 3 Dec 2026")

# Panel stories 1-13 (PLAN v13 section 4). peg: TODAY =
# happened / first reported Thu 3 Dec 2026; UPDATE = older
# story with a named Thu development. chip: CONFIRMED /
# REPORTED / CLAIM. why: the three heroes only. badge:
# unit-labelled scene badge (a bare number badge is
# forbidden: it could be misread as a score). place is the
# full place name; kicker_place is the kicker form (only
# panel 12 differs, for the 176px medium kicker width).
PANELS = [
    dict(n=1, region="EUROPE", place="KYIV", kicker_place="KYIV",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="kyiv-hero", badge="5 DEAD",
         head="Kyiv strikes kill 5 Thu; 36 hurt",
         facts="City: Oasis mall, Obolon hit Thu. "
               "Region: 1 dead, 13 hurt.",
         why="Third straight day of strikes on the capital."),
    dict(n=2, region="GLOBAL", place="CLIMATE", kicker_place="CLIMATE",
         peg="UPDATE", chip="REPORTED", src="AP",
         scene="climate-gauge", badge="+2.05°",
         head="Nov first past +2°C (Wed data)",
         facts="Preliminary: +2.05°C vs 1850–1900. "
               "Bulletin pending.",
         why="One hot month is not the Paris limit."),
    dict(n=3, region="S.ASIA", place="DELHI", kicker_place="DELHI",
         peg="TODAY", chip="CONFIRMED", src="Hindu BusinessLine",
         scene="delhi-bars", badge="177–65",
         head="Delhi parliament 177–65 Thu",
         facts="Rajya Sabha Thu. Needs 14+ state ratifications.",
         why="33% women's seats eyed for 2029 election."),
    dict(n=4, region="E.ASIA", place="TIANJIN", kicker_place="TIANJIN",
         peg="UPDATE", chip="CONFIRMED", src="Reuters",
         scene="kim-train", badge="VISIT ENDS",
         head="Kim's China visit ends Thu",
         facts="Mao Ning Thu: 'the visit is over'. "
               "Left Tianjin Thu.",
         why=""),
    dict(n=5, region="S.ASIA", place="NEPAL", kicker_place="NEPAL",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="nepal-flood", badge="3,915 DECLARED",
         head="Declares 3,915 Aug dead Thu",
         facts="Aug floods: 3,292 Nepalis, 623 from 19 countries.",
         why=""),
    dict(n=6, region="M.EAST", place="RIYADH", kicker_place="RIYADH",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="riyadh-tower", badge="4 HURT",
         head="Houthi debris hits tower Thu",
         facts="Debris 01:59 Thu. Injuries light–moderate.",
         why=""),
    dict(n=7, region="N.AMERICA", place="WASHINGTON",
         kicker_place="WASHINGTON",
         peg="TODAY", chip="CONFIRMED", src="AP",
         scene="huang-chip", badge="CHIPS",
         head="Chip computers smuggled Thu",
         facts="Huang denies diversion Thu. Records since 2023.",
         why=""),
    dict(n=8, region="GLOBAL", place="SPACE", kicker_place="SPACE",
         peg="TODAY", chip="CONFIRMED", src="NASA",
         scene="clipper-earth", badge="20:14 UTC",
         head="Clipper flyby Thu 20:14 UTC",
         facts="Closest ~3,200 km off Africa. Jupiter Apr 2030.",
         why=""),
    dict(n=9, region="M.EAST", place="GAZA", kicker_place="GAZA",
         peg="UPDATE", chip="CONFIRMED", src="BBC",
         scene="gaza-tents", badge="20,000+ TENTS",
         head="Boy, 5, buried Thu; tents flood",
         facts="Drowned Wed. 20,000+ tents, 67 sites flooded Thu.",
         why=""),
    dict(n=10, region="E.ASIA", place="SEOUL", kicker_place="SEOUL",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="seoul-court", badge="5 YRS",
         head="Ex-first lady 5 yrs upheld Thu",
         facts="Thu ruling: 5-year term upheld.",
         why=""),
    dict(n=11, region="LATAM", place="HAITI", kicker_place="HAITI",
         peg="UPDATE", chip="REPORTED", src="Reuters",
         scene="haiti-ship", badge="BY SEA",
         head="Bukele Thu: sites held; Wed by sea",
         facts="Bukele: plant, HQ secured Thu. Landed Wed by sea.",
         why=""),
    dict(n=12, region="E.ASIA", place="EAST CHINA SEA",
         kicker_place="E.CHINA SEA",
         peg="UPDATE", chip="CONFIRMED", src="Reuters",
         scene="ecs-patrol", badge="ON ALERT",
         head="Wed patrols; Tokyo alert Thu",
         facts="Patrols tracked Wed. Tokyo Thu: still on alert.",
         why=""),
    dict(n=13, region="AFRICA", place="MAURITANIA",
         kicker_place="MAURITANIA",
         peg="UPDATE", chip="REPORTED", src="IOM",
         scene="mauritania-boat", badge="100+ FEARED",
         head="IOM Wed: 100+ feared dead",
         facts="Boat arrived 28 Nov. Toll unconfirmed.",
         why=""),
]

# ALSO stories 14-31 (PLAN v13 section 4): TODAY block 14-22,
# UPDATE block 23-31. Wording is v12's, renumbered after the
# four promotions. A row without a status word is CONFIRMED
# (defined in the legend).
ALSO = [
    dict(n=14, place="TEHRAN", region="M.EAST", peg="TODAY",
         chip="CLAIM", src="Reuters",
         head="Iran says tanker mined Thu"),
    dict(n=15, place="NEW YORK", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="Motley Fool",
         head="Dow 7-day streak ends Thu"),
    dict(n=16, place="WASHINGTON", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Trump signs energy law Thu"),
    dict(n=17, place="WASHINGTON", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Trump signs 63 pardons Thu"),
    dict(n=18, place="LOS ANGELES", region="N.AMERICA", peg="TODAY",
         chip="CONFIRMED", src="NPR",
         head="Newsom: storm emergency Thu"),
    dict(n=19, place="BANJUL", region="AFRICA", peg="TODAY",
         chip="CONFIRMED", src="AP",
         head="Campaign ends Thu; vote Sat"),
    dict(n=20, place="MUMBAI", region="S.ASIA", peg="TODAY",
         chip="CONFIRMED", src="BusinessLine",
         head="Sensex falls 3rd day Thu"),
    dict(n=21, place="KUALA LUMPUR", region="SE.ASIA", peg="TODAY",
         chip="CONFIRMED", src="Reuters",
         head="Muhyiddin acquitted Thu"),
    dict(n=22, place="GLOBAL", region="GLOBAL", peg="TODAY",
         chip="CONFIRMED", src="Chess.com",
         head="Game 8 draw Thu; Sindarov 5-3"),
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

# The five Thursday-in-Numbers statistics (v11 section 3.2,
# kept through v12), each from NUMBER_SOURCES, in locked
# stacked cells (x, width).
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
           "UN News · ABS + others) · Pins 1–13 = panels · "
           "Scenes drawn, not photos.")

MAP_TITLE = "WHERE IT HAPPENED"
MAP_NOTE1 = "Pins 1–13 = panels · 8 = Clipper flyby"
MAP_BADGE_TEXT = "GLOBAL badge = November record"
ALSO_HEADER = "ALSO ON THURSDAY, 3 DECEMBER 2026"
ALSO_NOTE = "14–22 TODAY · 23–31 UPDATE"

# Every number printed on the page, mapped to its source (PLAN
# v13 section 4). Story ordinals 1-31 are structural and
# verified against the story numbers separately. "850" is
# verified but deliberately not printed (correction K-16),
# the only sourced-but-unprinted key. v13 adds the structural
# keys 22/23 (ALSO block ranges 14-22 and 23-31).
NUMBER_SOURCES = {
    "0": "climate gauge axis zero (scale definition 0-2.5)",
    "1": "freshness #2 Kyiv region 1 dead; #29 raids 1-2 Dec; "
         "Pins 1-13; region count",
    "2": "freshness #8 +2C threshold; region counts; Wed 2 Dec; "
         "2+ outlets; pin 2 global badge",
    "2.00": "freshness #8 +2C threshold, gauge tick label",
    "2.5": "climate gauge axis end (scale definition, not a claim)",
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3; "
         "region count",
    "4": "freshness #15 Riyadh 4 hurt (badge 4 HURT); region count",
    "5": "freshness #1 Kyiv 5 dead; #7 boy aged 5; #14 Seoul 5 years; "
         "#21 score 5-3",
    "6": "freshness #23 six break ranks",
    "7": "freshness #19 Dow 7-day streak; region count",
    "8": "freshness #13 Game 8; #37 RBA 8 Dec; pin 8 Clipper flyby",
    "9": "freshness #13 Game 9 (DATE CHECK); structural: story "
         "ordinal 9 (Gaza)",
    "10": "freshness #3 Wed 10 in Kyiv; 10 regions; "
          "structural: story ordinal 10 (Seoul)",
    "11": "structural: story ordinal 11 (Haiti)",
    "13": "freshness #2 Kyiv region 13 hurt; 13 panels; "
          "Pins 1-13 range",
    "14": "freshness #10 needs 14+ state ratifications; "
          "structural: ALSO block range 14-22",
    "19": "AP + Reuters 3 Dec: 623 foreigners from 19 countries "
          "(Nepal declaration); structural: story ordinal 19 (Banjul)",
    "20": "structural: story ordinal 20 (Mumbai)",
    "22": "structural: ALSO block range 14-22; story ordinal 22 (Chess)",
    "23": "structural: ALSO block range 23-31; story ordinal 23 "
          "(Jerusalem)",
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
           "850 (verified, not printed in v13, K-16)",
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

# Map pins: (x fraction, y fraction, kind) on the 220x128 inner
# area, following the v13 panel numbering. Pin 2 (the November
# record) is a GLOBAL badge; pin 8 is the Clipper flyby west of
# Africa. Pins 3/5/6/12 carry the Session B sub-region shifts;
# geographic centres stay at least 19px apart at radius 9
# (measured minimum 20.4px, pins 4-10).
PINS = {
    1: (0.555, 0.15, "geo"),    # Kyiv
    2: (0.0, 0.0, "badge"),     # November: global record
    3: (0.675, 0.47, "geo"),    # Delhi
    4: (0.795, 0.20, "geo"),    # Tianjin
    5: (0.75, 0.36, "geo"),     # Nepal
    6: (0.585, 0.54, "geo"),    # Riyadh
    7: (0.225, 0.30, "geo"),    # Washington
    8: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    9: (0.535, 0.345, "geo"),   # Gaza
    10: (0.875, 0.28, "geo"),   # Seoul
    11: (0.265, 0.46, "geo"),   # Haiti
    12: (0.83, 0.46, "geo"),    # East China Sea
    13: (0.43, 0.38, "geo"),    # Mauritania
}

# Honest charts (PLAN v13 section 6): geometry lives in data
# constants so the tests can verify proportionality without
# reading pixels. Zero-baseline linear scales only; every chart
# number is in NUMBER_SOURCES. Chart plots stay out of the
# badge pill zone (gauge plot ends x212 < pill x238; Delhi
# bars start y46 > pill bottom 29; Nepal bar y52 > 25).
CLIMATE_GAUGE = dict(scale_max=2.5, threshold=2.00, value=2.05,
                     plot_x=12, plot_w=200,
                     rail=(12, 54, 200, 16), fill=(13, 55, 163, 14),
                     tick=(172, 50, 4, 26),
                     value_label="+2.05°C",
                     threshold_label="2.00 threshold",
                     baseline_label="°C vs 1850–1900",
                     zero_label="0", max_label="2.5")
DELHI_CHART = dict(values=(177, 65), plot_x=118, plot_w=200,
                   axis=(118, 42, 4, 50), bar177_y=46, bar65_y=68,
                   bar_h=16, labels=("177", "65"))
NEPAL_BAR = dict(parts=(3292, 623), total=3915, plot_x=8,
                 plot_w=176, bar_y=52, bar_h=16,
                 labels=("3,292", "623"))

# Every text string drawn inside a scene or chart, for the number
# allowlist. Scene badges are audited from the panel data.
CHART_TEXTS = [CLIMATE_GAUGE["value_label"],
               CLIMATE_GAUGE["threshold_label"],
               CLIMATE_GAUGE["baseline_label"],
               CLIMATE_GAUGE["zero_label"], CLIMATE_GAUGE["max_label"],
               DELHI_CHART["labels"][0], DELHI_CHART["labels"][1],
               NEPAL_BAR["labels"][0], NEPAL_BAR["labels"][1]]

# Scene element spec (PLAN v13 section 5, Session B geometry):
# each scene lists its counted elements as dicts with a bbox
# (dx, dy, w, h) inside the scene box, the element colour, an
# accent flag (region colour), a band flag (terrain reaching
# a scene edge), and the thinnest stroke used (>= 4px). Scene
# texts carry their ink bbox, colour, size and background for
# the contrast audit. bg_colors lists the structural colours
# allowed inside the badge pill rect; pill_rect is the locked
# badge pill (x, y, w, h) from the measured badge width.
# Counted-element geometry in the drawing code is read from
# these specs, not from duplicate literals.
def _el(name, bbox, color, accent=False, band=False, stroke=4):
    return dict(name=name, bbox=bbox, color=color, accent=accent,
                band=band, stroke=stroke)


def _tx(text, bbox, color, size, bg):
    return dict(text=text, bbox=bbox, color=color, size=size, bg=bg)


SCENE_SPECS = {
    "kyiv-hero": dict(
        elements=[
            _el("mall facade + navy roof band", (16, 34, 220, 44),
                NAVY, accent=True),
            _el("roof burst", (188, 28, 56, 32), ORANGE),
            _el("smoke", (140, 6, 68, 18), SMOKE_LT),
            _el("cars on the road", (30, 66, 164, 16), DARK),
        ],
        texts=[_tx("OASIS MALL · OBOLON", (16, 83, 123, 12),
                   WHITE, SIZE_SCENE_LABEL, DARK)],
        bg_colors=[SKY_DAWN, SKY], pill_rect=(227, 6, 91, 23)),
    "climate-gauge": dict(
        elements=[
            _el("value text", (10, 10, 80, 24), RED),
            _el("gauge assembly", (12, 36, 200, 53), RED),
            _el("sun with teal ring", (251, 45, 42, 42), TEAL,
                accent=True),
        ],
        texts=[
            _tx("+2.05°C", (10, 10, 80, 24), RED, SIZE_CHART_VALUE,
                CREAM),
            _tx("2.00 threshold", (133, 36, 78, 12), DARK,
                SIZE_CHART_LABEL, CREAM),
            _tx("0", (12, 74, 8, 12), DARK, SIZE_CHART_LABEL, CREAM),
            _tx("2.5", (194, 74, 18, 12), DARK, SIZE_CHART_LABEL,
                CREAM),
            _tx("°C vs 1850–1900", (70, 74, 85, 12), MUTED,
                SIZE_CHART_LABEL, CREAM),
        ],
        bg_colors=[CREAM], pill_rect=(238, 6, 80, 23)),
    "delhi-bars": dict(
        elements=[
            _el("parliament dome building", (4, 6, 92, 60), BROWN),
            _el("flag", (50, 6, 30, 16), S_ASIA_C, accent=True),
            _el("bar 177", (118, 46, 200, 16), NAVY),
            _el("bar 65", (118, 68, 73, 16), S_ASIA_C, accent=True),
        ],
        texts=[
            _tx("177", (122, 48, 20, 12), WHITE, SIZE_CHART_LABEL,
                NAVY),
            _tx("65", (195, 70, 14, 12), INK, SIZE_CHART_LABEL,
                MAPBG),
        ],
        bg_colors=[MAPBG], pill_rect=(231, 6, 87, 23)),
    "kim-train": dict(
        elements=[
            _el("station canopy", (8, 6, 72, 20), SHADE),
            _el("train with red stripe", (14, 28, 150, 26), RED,
                accent=True),
            _el("wheel row", (22, 50, 134, 16), DARK),
            _el("station sign", (156, 30, 32, 24), SHADE),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(84, 6, 102, 19)),
    "nepal-flood": dict(
        elements=[
            _el("mountain ridge", (56, 28, 128, 16), SKY_DAWN),
            _el("house with region roof", (4, 16, 40, 28), S_ASIA_C,
                accent=True),
            _el("water band", (0, 34, 192, 16), SEA, band=True),
            _el("composition bar", (8, 52, 176, 16), NAVY),
        ],
        texts=[
            _tx("3,292", (68, 54, 28, 12), WHITE, SIZE_CHART_LABEL,
                NAVY),
            _tx("623", (160, 54, 19, 12), INK, SIZE_CHART_LABEL,
                GOLD),
        ],
        bg_colors=[SKY], pill_rect=(46, 6, 140, 19)),
    "riyadh-tower": dict(
        elements=[
            _el("tower", (64, 6, 40, 52), CREAM),
            _el("skyline band", (0, 54, 192, 18), BROWN,
                accent=True, band=True),
            _el("burst", (36, 18, 40, 24), ORANGE),
            _el("debris cluster", (104, 30, 32, 24), GOLD_LT),
            _el("moon", (6, 6, 30, 30), GOLD_LT),
        ],
        texts=[], bg_colors=[SKY_DAWN], pill_rect=(112, 6, 74, 19)),
    "huang-chip": dict(
        elements=[
            _el("senate building", (8, 13, 124, 53), SHADE),
            _el("chip", (140, 29, 38, 27), SEA, accent=True),
            _el("pin field", (122, 33, 66, 23), GOLD),
            _el("circuit trace", (122, 52, 62, 16), GOLD),
        ],
        texts=[_tx("SENATE", (49, 53, 41, 12), WHITE,
                   SIZE_SCENE_LABEL, SHADE)],
        bg_colors=[CREAM], pill_rect=(121, 6, 65, 19)),
    "clipper-earth": dict(
        elements=[
            _el("earth disc", (10, 30, 48, 38), SEA),
            _el("spacecraft", (66, 28, 122, 26), NAVY),
            _el("orbit arc", (8, 18, 84, 44), TEAL, accent=True),
            _el("jupiter", (156, 52, 32, 16), SAND),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(94, 6, 92, 19)),
    "gaza-tents": dict(
        elements=[
            _el("tent row", (8, 28, 172, 30), CREAM),
            _el("tent doors", (24, 41, 140, 17), BROWN, accent=True),
            _el("rain", (8, 6, 168, 36), WHITE),
            _el("water band", (0, 56, 192, 16), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(60, 6, 126, 19)),
    "seoul-court": dict(
        elements=[
            _el("courthouse", (12, 16, 132, 52), SHADE),
            _el("flag", (74, 4, 32, 16), RED, accent=True),
            _el("annex wings", (4, 40, 164, 24), CREAM),
            _el("steps", (20, 52, 120, 16), SHADE),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(126, 6, 60, 19)),
    "haiti-ship": dict(
        elements=[
            _el("ship", (14, 12, 128, 48), DARK),
            _el("shore headquarters", (148, 28, 40, 36), LATAM_C,
                accent=True),
            _el("waves", (10, 52, 130, 16), SEA_LT),
            _el("sun", (16, 8, 30, 30), GOLD),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(115, 6, 71, 19)),
    "ecs-patrol": dict(
        elements=[
            _el("patrol ship", (16, 28, 128, 30), RED, accent=True),
            _el("distant ship", (152, 30, 34, 22), GREY),
            _el("waves and wake", (12, 52, 140, 16), SEA_LT),
            _el("buoy", (36, 52, 32, 16), ORANGE),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(92, 6, 94, 19)),
    "mauritania-boat": dict(
        elements=[
            _el("boat", (8, 28, 124, 34), BROWN),
            _el("sail with green stripe", (68, 30, 36, 19), GREEN,
                accent=True),
            _el("waves", (10, 52, 130, 16), SEA_LT),
            _el("shore", (148, 36, 40, 36), SAND, band=True),
        ],
        texts=[], bg_colors=[SKY_DAWN], pill_rect=(71, 6, 115, 19)),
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
    """ALSO column index for a story number: 14-19, 20-25, 26-31."""
    if n <= 19:
        return 0
    if n <= 25:
        return 1
    return 2


def kicker_segments(p):
    """Kicker as (text, colour) segments: number+region in the
    region colour, place in INK (PLAN v13 section 3.4)."""
    return [(f"{p['n']} {p['region']}", REGION_COLORS[p["region"]]),
            (f"·{p['kicker_place']}", INK)]


def also_lead_segments(r):
    """ALSO lead as (text, colour) segments: number in the
    region colour, place+region in INK."""
    return [(f"{r['n']} ", REGION_COLORS[r["region"]]),
            (f"{r['place']}·{r['region']}", INK)]


def text_w(draw, text, f):
    box = draw.textbbox((0, 0), text, font=f)
    return box[2] - box[0]


def wrap_strict(draw, text, f, max_w, max_lines):
    """Wrap text into at most max_lines lines of at most max_w pixels.

    Raises ValueError when the text cannot fit: overflow is a build
    failure, never a silent truncation. A balanced two-line split
    is searched before failing, so a headline whose greedy wrap
    spills to three lines still fits when a balanced two-line
    split exists (the split minimising the wider line wins).
    """
    words = text.split()
    if not words:
        raise ValueError("wrap_strict: empty text")
    for word in words:
        if text_w(draw, word, f) > max_w:
            raise ValueError(f"wrap_strict: word {word!r} wider than "
                             f"{max_w}px in {text!r}")
    if text_w(draw, text, f) <= max_w:
        return [text]
    if max_lines >= 2:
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


def _bbox(spec, name):
    for el in spec["elements"]:
        if el["name"] == name:
            return el["bbox"]
    raise KeyError(f"scene element {name!r} missing from spec")


def _rect(draw, bbox, **kw):
    dx, dy, w, h = bbox
    draw.rectangle([dx, dy, dx + w - 1, dy + h - 1], **kw)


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


def render_scene_layer(key, w, h):
    """Draw one scene on its own (w, h) layer (PLAN v13
    section 5). Counted-element geometry is read from
    SCENE_SPECS; decorations below the element floor are
    drawn inside the same boxes. The layer is pasted onto
    the page by draw_card, so nothing can overflow the scene
    box. An unknown key draws a plain grey box."""
    spec = SCENE_SPECS.get(key)
    if spec is None:
        layer = Image.new("RGB", (w, h), GREY)
        return layer
    layer = Image.new("RGB", (w, h), spec["bg_colors"][0])
    d = ImageDraw.Draw(layer)
    if key == "kyiv-hero":
        # Struck mall: cream facade with a navy roof band and a
        # lit window grid, a burst on the roof corner, smoke
        # drifting left of the badge pill, cars on the road band.
        d.rectangle([0, 30, w - 1, 77], fill=SKY)
        d.rectangle([0, 78, w - 1, h - 1], fill=DARK)
        fx, fy, fw, fh = _bbox(spec, "mall facade + navy roof band")
        _rect(d, (fx, fy, fw, fh), fill=CREAM, outline=DARK, width=1)
        _rect(d, (fx, fy, fw, 8), fill=NAVY)
        for i in range(8):
            wx = fx + 14 + i * 24
            fill = DARK if i in (2, 6) else GOLD_LT
            d.rectangle([wx, fy + 16, wx + 15, fy + 27], fill=fill)
        bx, by, bw, bh = _bbox(spec, "roof burst")
        draw_burst_wide(d, bx + bw // 2, by + bh // 2, bw // 2, bh // 2)
        sx, sy, sw2, sh2 = _bbox(spec, "smoke")
        d.ellipse([sx, sy + 2, sx + 40, sy + sh2 - 2], fill=SMOKE_LT)
        d.ellipse([sx + 24, sy, sx + sw2 - 1, sy + sh2 - 4],
                  fill=SMOKE_LT)
        cx, cy, cw, ch = _bbox(spec, "cars on the road")
        for car_x in (cx + 6, cx + 90):
            d.rectangle([car_x, cy + 4, car_x + 47, cy + ch - 1],
                        fill=DARK, outline=GREY, width=1)
            d.rectangle([car_x + 12, cy, car_x + 35, cy + 7],
                        fill=DARK, outline=GREY, width=1)
            d.rectangle([car_x + 16, cy + 2, car_x + 31, cy + 6],
                        fill=GOLD_LT)
        f_lab = load_font(SANS_B, SIZE_SCENE_LABEL)
        d.text((16, 83), "OASIS MALL · OBOLON", font=f_lab, fill=WHITE)
    elif key == "climate-gauge":
        # Honest horizontal gauge: zero-baseline rail, red fill
        # to 2.05, threshold tick at 2.00 centred label, axis
        # labels below, value text and sun clear of the pill.
        g = CLIMATE_GAUGE
        validate_chart_labels([g["value_label"], g["threshold_label"],
                               g["baseline_label"], g["zero_label"],
                               g["max_label"]])
        f_val = load_font(SANS_B, SIZE_CHART_VALUE)
        d.text((10, 10), g["value_label"], font=f_val, fill=RED)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        tick_cx = g["plot_x"] + gauge_x(g["threshold"], g["plot_w"],
                                        g["scale_max"])
        tick_lab = g["threshold_label"]
        d.text((tick_cx - text_w(d, tick_lab, f_lab) / 2, 36),
               tick_lab, font=f_lab, fill=DARK)
        _rect(d, g["rail"], fill=WHITE, outline=DARK, width=1)
        _rect(d, g["fill"], fill=RED)
        tx, ty, tw2, th2 = g["tick"]
        d.rectangle([tx - 2, ty, tx + 1, ty + th2 - 1], fill=DARK)
        d.text((g["plot_x"], 74), g["zero_label"], font=f_lab, fill=DARK)
        max_lab = g["max_label"]
        d.text((g["plot_x"] + g["plot_w"] - text_w(d, max_lab, f_lab),
                74), max_lab, font=f_lab, fill=DARK)
        base_lab = g["baseline_label"]
        d.text((112 - text_w(d, base_lab, f_lab) / 2, 74), base_lab,
               font=f_lab, fill=MUTED)
        sun = _bbox(spec, "sun with teal ring")
        d.ellipse([sun[0] + 4, sun[1] + 4, sun[0] + 37, sun[1] + 37],
                  fill=GOLD)
        d.ellipse([sun[0], sun[1], sun[0] + sun[2] - 1,
                   sun[1] + sun[3] - 1], outline=TEAL, width=4)
    elif key == "delhi-bars":
        # Parliament dome (left) + honest zero-baseline vote
        # bars 177 vs 65 (right), both below the badge pill.
        chart = DELHI_CHART
        validate_chart_labels(list(chart["labels"]))
        bx, by, bw, bh = _bbox(spec, "parliament dome building")
        d.pieslice([8, 16, 91, 59], 180, 360, fill=BROWN)
        _rect(d, (8, 38, 84, 20), fill=CREAM)
        for i in range(5):
            px = 14 + i * 16
            d.rectangle([px, 42, px + 7, 57], fill=BROWN)
        _rect(d, (4, 58, 92, 8), fill=BROWN)
        fx, fy, fw, fh = _bbox(spec, "flag")
        d.rectangle([fx, fy, fx + 3, fy + fh - 1], fill=DARK)
        d.rectangle([fx + 4, fy, fx + fw - 1, fy + 11], fill=S_ASIA_C)
        _rect(d, chart["axis"], fill=DARK)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        bw177 = bar_w(177, 177, chart["plot_w"])
        d.rectangle([chart["plot_x"], chart["bar177_y"],
                     chart["plot_x"] + bw177 - 1,
                     chart["bar177_y"] + chart["bar_h"] - 1], fill=NAVY)
        d.text((chart["plot_x"] + 4, chart["bar177_y"] + 2),
               chart["labels"][0], font=f_lab, fill=WHITE)
        bw65 = bar_w(65, 177, chart["plot_w"])
        d.rectangle([chart["plot_x"], chart["bar65_y"],
                     chart["plot_x"] + bw65 - 1,
                     chart["bar65_y"] + chart["bar_h"] - 1],
                    fill=S_ASIA_C)
        d.text((chart["plot_x"] + bw65 + 4, chart["bar65_y"] + 2),
               chart["labels"][1], font=f_lab, fill=INK)
    elif key == "kim-train":
        # Departing train under a station canopy, red stripe,
        # wheels on the rail band, station sign at the right.
        d.rectangle([0, 62, w - 1, h - 1], fill=DARK)
        cx, cy, cw, ch = _bbox(spec, "station canopy")
        _rect(d, (cx, cy, cw, 6), fill=SHADE)
        d.rectangle([cx + 4, cy + 6, cx + 7, cy + ch - 1], fill=SHADE)
        d.rectangle([cx + 64, cy + 6, cx + 67, cy + ch - 1], fill=SHADE)
        tx, ty, tw2, th2 = _bbox(spec, "train with red stripe")
        _rect(d, (tx, ty + 6, tw2, th2 - 6), fill=GREEN, outline=DARK,
              width=1)
        _rect(d, (tx, ty, 44, th2), fill=GREEN, outline=DARK, width=1)
        _rect(d, (tx, ty + 6, tw2, 6), fill=RED)
        d.rectangle([tx + 8, ty + 14, tx + tw2 - 9, ty + 21],
                    fill=GOLD_LT)
        wx, wy, ww, wh = _bbox(spec, "wheel row")
        for i in range(4):
            ex = wx + i * 34
            d.ellipse([ex, wy, ex + 15, wy + 15], fill=DARK)
        sx, sy, sw2, sh2 = _bbox(spec, "station sign")
        _rect(d, (sx, sy, sw2, 14), fill=SHADE)
        d.rectangle([sx + 4, sy + 4, sx + sw2 - 5, sy + 7], fill=GOLD_LT)
        d.rectangle([sx + 14, sy + 14, sx + 17, sy + sh2 - 1],
                    fill=SHADE)
    elif key == "nepal-flood":
        # Flooded valley: mountain ridge, a half-submerged
        # house, water band, then the honest composition bar.
        bar = NEPAL_BAR
        validate_chart_labels(list(bar["labels"]))
        mx, my, mw, mh = _bbox(spec, "mountain ridge")
        d.polygon([(56, 44), (92, 28), (118, 37), (142, 30),
                   (184, 44)], fill=SKY_DAWN)
        d.polygon([(86, 34), (92, 28), (98, 34), (95, 36), (89, 36)],
                  fill=WHITE)
        d.polygon([(137, 35), (142, 30), (147, 35), (145, 37),
                   (139, 37)], fill=WHITE)
        _rect(d, _bbox(spec, "water band"), fill=SEA)
        d.line([20, 40, 56, 40], fill=SEA_LT, width=4)
        d.line([120, 43, 156, 43], fill=SEA_LT, width=4)
        hx, hy, hw, hh = _bbox(spec, "house with region roof")
        _rect(d, (8, 26, 32, 18), fill=CREAM, outline=DARK, width=1)
        d.polygon([(4, 28), (24, 16), (44, 28)], fill=S_ASIA_C,
                  outline=DARK, width=1)
        d.rectangle([20, 34, 27, 43], fill=BROWN)
        d.rectangle([0, 50, w - 1, h - 1], fill=WHITE)
        widths = segment_widths(bar["parts"], bar["plot_w"])
        bx = bar["plot_x"]
        f_seg = load_font(SANS_B, SIZE_CHART_LABEL)
        for seg_w, label, fill, ink in zip(
                widths, bar["labels"], (NAVY, GOLD), (WHITE, INK)):
            d.rectangle([bx, bar["bar_y"], bx + seg_w - 1,
                         bar["bar_y"] + bar["bar_h"] - 1], fill=fill)
            d.text((bx + seg_w / 2 - text_w(d, label, f_seg) / 2,
                    bar["bar_y"] + 2), label, font=f_seg, fill=ink)
            bx += seg_w
        d.rectangle([bar["plot_x"], bar["bar_y"],
                     bar["plot_x"] + bar["plot_w"] - 1,
                     bar["bar_y"] + bar["bar_h"] - 1],
                    outline=DARK, width=1)
    elif key == "riyadh-tower":
        # Lit tower at night over a skyline band, burst and
        # debris at its left, moon. The one night scene.
        _rect(d, _bbox(spec, "skyline band"), fill=BROWN)
        mx, my, mw, mh = _bbox(spec, "moon")
        d.ellipse([mx, my, mx + mw - 1, my + mh - 1], fill=GOLD_LT)
        bx, by, bw, bh = _bbox(spec, "burst")
        draw_burst_wide(d, bx + bw // 2, by + bh // 2, bw // 2, bh // 2)
        tx, ty, tw2, th2 = _bbox(spec, "tower")
        d.polygon([(64, 58), (72, 16), (96, 16), (104, 58)], fill=CREAM)
        d.ellipse([78, 6, 89, 15], fill=GOLD_LT)
        d.rectangle([76, 24, 85, 31], fill=GOLD_LT)
        d.rectangle([82, 36, 91, 43], fill=GOLD_LT)
        dx, dy, dw, dh = _bbox(spec, "debris cluster")
        for ox, oy in ((0, 0), (16, 8), (4, 15)):
            d.rectangle([dx + ox, dy + oy, dx + ox + 11, dy + oy + 8],
                        fill=GOLD_LT)
    elif key == "huang-chip":
        # Senate pediment and columns (left), one big pinned
        # chip (right) on a gold circuit trace.
        cx, cy, cw, ch = _bbox(spec, "circuit trace")
        d.rectangle([cx, cy + 8, cx + cw - 1, cy + 11], fill=GOLD)
        d.rectangle([150, 56, 153, 61], fill=GOLD)
        d.rectangle([168, 56, 171, 61], fill=GOLD)
        px, py, pw, ph = _bbox(spec, "pin field")
        for pin_y in (36, 44, 52):
            d.rectangle([px, pin_y, 139, pin_y + 3], fill=GOLD)
            d.rectangle([178, pin_y, px + pw - 1, pin_y + 3], fill=GOLD)
        chx, chy, chw, chh = _bbox(spec, "chip")
        _rect(d, (chx, chy, chw, chh), fill=SEA, outline=DARK, width=2)
        _rect(d, (148, 36, 22, 13), fill=CREAM)
        d.rectangle([144, 60, 175, 67], fill=CREAM, outline=DARK,
                    width=1)
        d.line([148, 63, 171, 63], fill=BROWN, width=1)
        d.polygon([(8, 31), (70, 13), (132, 31)], fill=GREY)
        for i in range(5):
            col_x = 18 + i * 24
            d.rectangle([col_x, 31, col_x + 9, 51], fill=SKY_DAWN)
        _rect(d, (8, 52, 124, 14), fill=SHADE)
        f_lab = load_font(SANS_B, SIZE_SCENE_LABEL)
        lab = "SENATE"
        d.text((70 - text_w(d, lab, f_lab) / 2, 53), lab, font=f_lab,
               fill=WHITE)
    elif key == "clipper-earth":
        # Spacecraft with solar wings above an Earth disc,
        # orbit arc to the craft, Jupiter at the right.
        ox, oy, ow, oh = _bbox(spec, "orbit arc")
        d.arc([ox, oy, ox + ow - 1, oy + oh - 1], 180, 360, fill=TEAL,
              width=4)
        ex, ey, ew, eh = _bbox(spec, "earth disc")
        d.ellipse([ex, ey, ex + ew - 1, ey + eh - 1], fill=SEA)
        d.ellipse([16, 40, 45, 55], fill=GREEN)
        d.arc([8, 28, 59, 69], 180, 360, fill=SKY_DAWN, width=4)
        d.rectangle([66, 32, 107, 49], fill=NAVY)
        d.rectangle([146, 32, 187, 49], fill=NAVY)
        _rect(d, (108, 28, 38, 26), fill=CREAM, outline=DARK, width=1)
        jx, jy, jw, jh = _bbox(spec, "jupiter")
        d.ellipse([jx, jy, jx + jw - 1, jy + jh - 1], fill=SAND)
        d.rectangle([jx + 2, jy + 6, jx + jw - 3, jy + 9], fill=BROWN)
    elif key == "gaza-tents":
        # Three tents in rain over a flood band at their feet.
        _rect(d, _bbox(spec, "water band"), fill=SEA)
        for tx in (8, 68, 128):
            d.polygon([(tx, 58), (tx + 26, 28), (tx + 52, 58)],
                      fill=CREAM, outline=BROWN, width=2)
            d.polygon([(tx + 16, 58), (tx + 26, 41), (tx + 36, 58)],
                      fill=BROWN)
        for rx, ry in ((14, 8), (30, 6), (46, 8)):
            d.line([rx, ry, rx - 6, ry + 18], fill=WHITE, width=4)
        for rx, ry in ((80, 30), (110, 30), (140, 30), (166, 30)):
            d.line([rx, ry, rx - 6, ry + 12], fill=SEA_LT, width=4)
        d.line([20, 62, 80, 62], fill=SEA_LT, width=4)
    elif key == "seoul-court":
        # Courthouse with pediment, columns, flag and steps.
        _rect(d, (4, 40, 20, 24), fill=CREAM, outline=DARK, width=1)
        _rect(d, (148, 40, 20, 24), fill=CREAM, outline=DARK, width=1)
        d.polygon([(12, 36), (78, 16), (144, 36)], fill=SHADE)
        for i in range(5):
            col_x = 24 + i * 26
            d.rectangle([col_x, 36, col_x + 9, 59], fill=CREAM)
        d.rectangle([68, 40, 87, 53], fill=DARK)
        _rect(d, (12, 58, 132, 10), fill=SHADE)
        fx, fy, fw, fh = _bbox(spec, "flag")
        d.rectangle([fx, fy, fx + 3, fy + fh - 1], fill=DARK)
        d.rectangle([fx + 4, fy, fx + fw - 1, fy + 13], fill=RED)
        _rect(d, (36, 52, 88, 4), fill=SHADE)
        _rect(d, (28, 56, 104, 4), fill=SHADE)
        _rect(d, (20, 60, 120, 8), fill=SHADE)
    elif key == "haiti-ship":
        # Patrol ship arriving by sea, shore headquarters at
        # the right, sun and waves.
        d.rectangle([0, 44, w - 1, h - 1], fill=SEA)
        sx, sy, sw2, sh2 = _bbox(spec, "sun")
        d.ellipse([sx, sy, sx + sw2 - 1, sy + sh2 - 1], fill=GOLD)
        d.polygon([(14, 40), (142, 40), (128, 60), (28, 60)], fill=DARK)
        _rect(d, (76, 28, 36, 16), fill=WHITE, outline=DARK, width=1)
        d.rectangle([82, 32, 89, 37], fill=NAVY)
        d.rectangle([96, 32, 103, 37], fill=NAVY)
        d.rectangle([94, 12, 97, 27], fill=DARK)
        hx, hy, hw, hh = _bbox(spec, "shore headquarters")
        _rect(d, (hx + 6, hy + 10, 28, 20), fill=CREAM, outline=DARK,
              width=1)
        _rect(d, (hx + 2, hy, 36, 10), fill=LATAM_C)
        _rect(d, (hx, hy + 28, hw, 8), fill=SAND)
        d.line([14, 54, 50, 54], fill=WHITE, width=4)
        d.line([70, 60, 106, 60], fill=SEA_LT, width=4)
        d.line([24, 64, 60, 64], fill=WHITE, width=4)
    elif key == "ecs-patrol":
        # Patrol ship with a red stripe and flag, a distant
        # ship, waves and a buoy.
        d.rectangle([0, 40, w - 1, h - 1], fill=SEA)
        d.polygon([(152, 42), (186, 42), (180, 52), (158, 52)],
                  fill=GREY)
        _rect(d, (162, 34, 16, 8), fill=GREY)
        d.rectangle([168, 30, 171, 37], fill=GREY)
        d.polygon([(16, 42), (144, 42), (132, 58), (28, 58)], fill=SHADE)
        _rect(d, (88, 30, 34, 12), fill=WHITE, outline=DARK, width=1)
        d.rectangle([104, 28, 107, 41], fill=DARK)
        d.rectangle([108, 28, 131, 37], fill=RED)
        _rect(d, (20, 48, 120, 6), fill=RED)
        d.line([16, 60, 52, 60], fill=WHITE, width=4)
        d.line([80, 64, 116, 64], fill=SEA_LT, width=4)
        _rect(d, (44, 56, 16, 10), fill=ORANGE)
        d.rectangle([50, 52, 53, 57], fill=DARK)
    elif key == "mauritania-boat":
        # Sailing boat arriving at a shore building, muted
        # dawn sky. No human figures.
        d.rectangle([0, 36, w - 1, h - 1], fill=SEA)
        sx, sy, sw2, sh2 = _bbox(spec, "shore")
        _rect(d, (156, 36, 24, 18), fill=CREAM, outline=DARK, width=1)
        _rect(d, (sx, 52, sw2, 20), fill=SAND)
        d.polygon([(8, 46), (132, 46), (118, 62), (22, 62)], fill=BROWN)
        d.rectangle([64, 28, 67, 47], fill=DARK)
        d.polygon([(68, 30), (68, 49), (104, 49)], fill=WHITE)
        d.line([70, 34, 98, 47], fill=GREEN, width=4)
        d.line([14, 56, 50, 56], fill=SEA_LT, width=4)
        d.line([80, 62, 116, 62], fill=SEA_LT, width=4)
    return layer


def draw_scene(img, draw, key, x, y, w, h):
    """Paste one scene layer onto the page at (x, y). The
    layer is exactly the scene box, so the paste is clipped
    by construction. An unknown key pastes a grey box."""
    layer = render_scene_layer(key, w, h)
    img.paste(layer, (x, y))


CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_badge_pill(draw, p, x, scene_y, hero):
    """Unit-labelled badge pill at the scene's top-right
    corner: opaque white pill inset 6px from the scene's top
    and right edges. The pill width is the measured badge
    text plus 20px and must equal the locked SCENE_SPECS
    pill_rect, so scene ink stays out of the pill zone."""
    size = SIZE_BADGE_HERO if hero else SIZE_BADGE_MED
    pill_h = BADGE_PILL_H_HERO if hero else BADGE_PILL_H_MED
    scene_w = HERO_CARD_W if hero else MED_CARD_W
    f_badge = load_font(SANS_B, size)
    pill_w = round(text_w(draw, p["badge"], f_badge)) + 20
    locked = SCENE_SPECS[p["scene"]]["pill_rect"]
    if (scene_w - BADGE_PILL_INSET - pill_w, BADGE_PILL_INSET,
            pill_w, pill_h) != locked:
        raise ValueError(f"badge {p['badge']!r} pill "
                         f"{(scene_w - BADGE_PILL_INSET - pill_w, pill_w)}"
                         f" != locked {locked}")
    pill_x = x + locked[0]
    pill_y = scene_y + locked[1]
    draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w - 1,
                            pill_y + pill_h - 1], 6,
                           fill=WHITE, outline=NAVY, width=2)
    draw.text((pill_x + pill_w / 2, pill_y + pill_h / 2),
              p["badge"], font=f_badge, fill=NAVY, anchor="mm")


def draw_source_pill(draw, p, x, pil_y, hero):
    """Source + status + peg pill at the card foot: chip
    square, source outlet, status word and the full peg word
    (TODAY red, UPDATE navy). Status and peg are printed
    words, never colour alone."""
    size = SIZE_PILL_HERO if hero else SIZE_PILL_MED
    text_w_card = HERO_TEXT_W if hero else MED_TEXT_W
    f_src = load_font(SANS_SB, size)
    f_b = load_font(SANS_B, size)
    src_w = text_w(draw, p["src"], f_src)
    chip_w = text_w(draw, p["chip"], f_b)
    peg_w = text_w(draw, p["peg"], f_b)
    pill_w = PILL_CHROME + src_w + chip_w + peg_w
    if pill_w > text_w_card:
        raise ValueError(f"panel {p['n']} source pill {pill_w:.0f}px "
                         f"> {text_w_card}px")
    pill_x = x + PAD
    draw.rounded_rectangle([pill_x, pil_y, pill_x + pill_w - 1,
                            pil_y + PILL_H - 1], 7, fill=CREAM,
                           outline=LAND_LINE, width=1)
    draw.rectangle([pill_x + 4, pil_y + 3, pill_x + 11, pil_y + 10],
                   fill=CHIP_SQUARE[p["chip"]])
    tx = pill_x + 15
    draw.text((tx, pil_y), p["src"], font=f_src, fill=MUTED)
    tx += src_w + 4
    draw.text((tx, pil_y), p["chip"], font=f_b, fill=INK)
    tx += chip_w + 4
    draw.text((tx, pil_y), p["peg"], font=f_b,
              fill=RED if p["peg"] == "TODAY" else NAVY)


def draw_card(img, draw, p, x, y, kind):
    """One story card (PLAN v13 section 3.2): kicker, full-
    bleed scene layer with a unit-labelled badge, headline,
    facts, WHY on the three heroes, source pill at the foot.
    Draw order: white card, pasted scene, the single RULE
    border over both, then text. One-line headlines and
    facts are centred in their two-line zones. Missing data
    keys raise KeyError: a half-rendered card is a build
    failure, never a quiet blank."""
    hero = kind == "hero"
    if hero:
        w, h = HERO_CARD_W, HERO_H
        text_w_card = HERO_TEXT_W
        kicker_dy, scene_dy, scene_h = (HERO_KICKER_DY, HERO_SCENE_DY,
                                        HERO_SCENE_H)
        head_dy, head_step = HERO_HEAD_DY, HERO_HEAD_STEP
        head_size = SIZE_HERO_HEAD
        fact_dy, fact_step = HERO_FACT_DY, HERO_FACT_STEP
        fact_size = SIZE_FACT_HERO
        pil_y = HERO_PIL_Y
    else:
        w, h = MED_CARD_W, MED_H
        text_w_card = MED_TEXT_W
        kicker_dy, scene_dy, scene_h = (MED_KICKER_DY, MED_SCENE_DY,
                                        MED_SCENE_H)
        head_dy, head_step = MED_HEAD_DY, MED_HEAD_STEP
        head_size = SIZE_PANEL_HEAD
        fact_dy, fact_step = MED_FACT_DY, MED_FACT_STEP
        fact_size = SIZE_FACT
        pil_y = MED_PIL_Y
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=WHITE)
    draw_scene(img, draw, p["scene"], x, y + scene_dy, w, scene_h)
    draw.rectangle([x, y, x + w - 1, y + h - 1], outline=RULE, width=1)
    draw_badge_pill(draw, p, x, y + scene_dy, hero)
    f_kicker = load_font(SANS_B, SIZE_KICKER)
    tx = x + PAD
    for text, colour in kicker_segments(p):
        draw.text((tx, y + kicker_dy), text, font=f_kicker, fill=colour)
        tx += text_w(draw, text, f_kicker)
    if tx - (x + PAD) > text_w_card:
        raise ValueError(f"panel {p['n']} kicker overflows")
    f_head = load_font(SERIF_B, head_size)
    head_lines = wrap_strict(draw, p["head"], f_head, text_w_card, 2)
    ty = y + head_dy + (HEAD_1LINE_OFFSETS[kind]
                        if len(head_lines) == 1 else 0)
    for line in head_lines:
        draw.text((x + PAD, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, fact_size)
    fact_lines = wrap_strict(draw, p["facts"], f_fact, text_w_card, 2)
    fy = y + fact_dy + (FACT_1LINE_OFFSETS[kind]
                        if len(fact_lines) == 1 else 0)
    for line in fact_lines:
        draw.text((x + PAD, fy), line, font=f_fact, fill=INK)
        fy += fact_step
    if p["why"]:
        f_why = load_font(SANS_SB, SIZE_WHY)
        for line in wrap_strict(draw, p["why"], f_why, text_w_card, 1):
            draw.text((x + PAD, y + HERO_WHY_DY), line, font=f_why,
                      fill=NAVY)
    draw_source_pill(draw, p, x, y + pil_y, hero)


def draw_masthead(draw):
    draw.rectangle([0, 0, W - 1, MASTHEAD_H - 1], fill=NAVY)
    f_date = load_font(SERIF_B, SIZE_DATE)
    if 16 + text_w(draw, DATE_TEXT, f_date) >= BADGE_X0:
        raise ValueError("masthead date reaches the badge pill")
    draw.text((MARGIN, DATE_DY), DATE_TEXT, font=f_date, fill=WHITE)
    f_sub = load_font(SANS_SB, SIZE_SUBLINE)
    if text_w(draw, SUBLINE, f_sub) > BADGE_X0 - 16:
        raise ValueError("masthead subline reaches the badge pill")
    draw.text((MARGIN, SUBLINE_DY), SUBLINE, font=f_sub, fill=GOLD_LT)
    draw.rectangle([0, MASTHEAD_RULE_Y, W - 1, MASTHEAD_H - 1], fill=RED)
    draw.rounded_rectangle([BADGE_X0, BADGE_Y0, BADGE_X1 - 1, BADGE_Y1 - 1],
                           10, fill=WHITE)
    f_badge = load_font(SANS_B, SIZE_MASTHEAD_BADGE)
    for line, cy in zip(MASTHEAD_BADGE_LINES,
                        (BADGE_LINE1_CY, BADGE_LINE2_CY)):
        if text_w(draw, line, f_badge) > 182:
            raise ValueError(f"masthead badge line {line!r} too wide")
        draw.text(((BADGE_X0 + BADGE_X1) / 2, cy), line, font=f_badge,
                  fill=NAVY, anchor="mm")


def draw_strip(draw):
    """One-row statistics strip (46px): five sourced statistics
    in stacked cells (number, label, source). The timeline
    and the region counts live in the bottom strip and the
    ALSO header."""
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
    draw.line([MARGIN, STRIP_Y + STRIP_RULE_DY, W - MARGIN - 1,
               STRIP_Y + STRIP_RULE_DY], fill=RULE, width=1)


def draw_map(draw):
    x, y = MARGIN, MAP_Y
    draw.rectangle([x, y, x + MAP_W - 1, y + MAP_H - 1], fill=MAPBG,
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
    draw.ellipse([bcx - 11, bcy - 11, bcx + 11, bcy + 11], fill=RED,
                 outline=WHITE, width=2)
    draw.text((bcx, bcy), badge_n, font=f_pin, fill=WHITE, anchor="mm")
    if text_w(draw, MAP_BADGE_TEXT, f_note) > 202:
        raise ValueError("map badge text wider than its slot")
    draw.text((x + 44, y + MAP_BADGE_TEXT_DY), MAP_BADGE_TEXT,
              font=f_note, fill=INK)


def draw_also_entry(draw, row, x, y, col_w):
    """One two-line ALSO entry: a lead line (number in the
    region colour, place+region, source and status
    right-aligned) over a one-line headline. Overflow in
    either line is a build failure."""
    f_lead = load_font(SANS_B, SIZE_ALSO_LEAD)
    f_head = load_font(SANS_SB, SIZE_ALSO_HEAD)
    f_tail = load_font(SANS_SB, SIZE_ALSO_TAIL)
    f_tail_b = load_font(SANS_B, SIZE_ALSO_TAIL)
    lead_w = sum(text_w(draw, t, f_lead)
                 for t, _c in also_lead_segments(row))
    tail_w = text_w(draw, row["src"], f_tail)
    if row["chip"] != "CONFIRMED":
        tail_w += text_w(draw, " " + row["chip"], f_tail_b)
    if lead_w + 8 + tail_w > col_w:
        raise ValueError(f"ALSO {row['n']} lead+tail overflows: "
                         f"{lead_w + 8 + tail_w:.0f}px > {col_w}px")
    tx = x
    for text, colour in also_lead_segments(row):
        draw.text((tx, y), text, font=f_lead, fill=colour)
        tx += text_w(draw, text, f_lead)
    tx = x + col_w - tail_w
    draw.text((tx, y + 1), row["src"], font=f_tail, fill=MUTED)
    if row["chip"] != "CONFIRMED":
        draw.text((tx + text_w(draw, row["src"], f_tail), y + 1),
                  " " + row["chip"], font=f_tail_b, fill=INK)
    for line in wrap_strict(draw, row["head"], f_head, col_w, 1):
        draw.text((x, y + ALSO_HEAD_DY), line, font=f_head, fill=INK)


def draw_also(draw):
    f_head = load_font(SANS_B, SIZE_ALSO_HEADER)
    draw.text((ALSO_X, MAP_Y + ALSO_HEADER_DY), ALSO_HEADER,
              font=f_head, fill=NAVY)
    f_note = load_font(SANS_B, SIZE_ALSO_TAIL)
    draw.text((W - MARGIN - text_w(draw, ALSO_NOTE, f_note),
               MAP_Y + ALSO_NOTE_DY), ALSO_NOTE, font=f_note, fill=INK)
    f_region = load_font(SANS_B, SIZE_REGION_LINE)
    if text_w(draw, REGION_LINE, f_region) > ALSO_W:
        raise ValueError("region line wider than the ALSO header")
    draw.text((ALSO_X, MAP_Y + ALSO_REGION_DY), REGION_LINE,
              font=f_region, fill=NAVY)
    counters = [0, 0, 0]
    for row in ALSO:
        col = also_column(row["n"])
        x = ALSO_COL_X[col]
        y = MAP_Y + ALSO_ENTRY_DY0 + counters[col] * ALSO_PITCH
        draw_also_entry(draw, row, x, y, ALSO_COL_W[col])
        counters[col] += 1


def draw_bottom(draw):
    """Combined bottom strip (79px): UTC timeline, DATE CHECK,
    legend. DATE CHECK keeps the v11 text word for word, so
    the Wednesday Kyiv toll stays isolated here."""
    draw.rectangle([MARGIN, BOTTOM_Y, W - MARGIN - 1,
                    BOTTOM_Y + BOTTOM_H - 1], fill=WHITE, outline=RULE,
                   width=1)
    draw.rectangle([MARGIN, BOTTOM_Y, MARGIN + 3,
                    BOTTOM_Y + BOTTOM_H - 1], fill=RED)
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
        draw_card(img, d, p, HERO_X[i], HERO_Y, "hero")
    # Medium rows: Kim, Nepal, Riyadh, Huang, Clipper /
    # Gaza, Seoul, Haiti, East China Sea, Mauritania.
    for i, p in enumerate(PANELS[3:8]):
        draw_card(img, d, p, MED_X[i], MED1_Y, "medium")
    for i, p in enumerate(PANELS[8:13]):
        draw_card(img, d, p, MED_X[i], MED2_Y, "medium")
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
