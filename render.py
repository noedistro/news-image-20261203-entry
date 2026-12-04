#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v16).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v16 (4 Dec 2026): big-change iteration executing PLAN v16
as locked by Session B, answering the duel loss of v15
(margin 3 on readability and craft: cleaner layout,
clearer graphics, better typography, superior visual
hierarchy). The story data keeps v15's 31 stories and 10
regions with every verified fact correction K-1..K-18
intact; the only text change drops "THU" from the strip
label "TENTS FLOODED" (the word stays in panel 9's
headline, fact and the timeline). What changes is rhythm,
type floors and graphic size: the kicker block leaves the
text stack and becomes a region-colour tab band at the
foot of each scene (white 12px "REGION · PLACE"), text
blocks per card drop 5 -> 4 with ink gaps >= 3px, no
text sits below 11.5px (fact 14, source 12, hero headline
28, medium headline 22, date 41, WHY locked at 13 by its
measured width), scenes grow (hero 330x121, medium
245x72, wide 160x60; stroke >= 6; silhouettes >=
220/150/120), chart values rise to 22-30px, the strip
merges label and source into one 11.5px line in locked
unequal cells, ALSO rows gain pitch 15.5 and INK sources,
and the pin map inner grows to 250x100 with pins R9.5.
Scenes stay on separate picture layers pasted into the
card with the tab band drawn at the scene foot, one
border per tier over both, hero badge pills kept out of a
measured zone, and ten region colours coordinated across
tabs, numeral circles, scene accents and ALSO region
words. Every printed number is allowlisted in
NUMBER_SOURCES; text that does not fit its measured
budget raises instead of being silently truncated
(wrap_strict).
"""

import math
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

# Flat palette (PLAN v13 section 3.4, kept): 29 distinct
# colours, no gradients, so the quantized PNG stays small
# without dithering the text. The v14 card borders are NAVY
# (heroes, 2px) and RULE (medium/wide, 1px).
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

# Region colours (PLAN v13 section 3.4, kept; contrasts
# >= 5.27 against both WHITE and PAPER): used for the
# scene tab band, the scene numeral circle, one accent
# element per scene, and the ALSO lead number. Map pins
# stay red for every region.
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

# Type sizes (PLAN v16 section 2.5 locked; tests assert
# exact). Global floor 11.5px: no text below it. WHY stays
# 13px because 13.5px measures 315px against the 310px
# hero text width and the WHY wording is fact-locked.
SIZE_DATE = 41
SIZE_SUBLINE = 13
SIZE_MASTHEAD_BADGE = 12
SIZE_NUM = 28
SIZE_STRIP_TITLE = 11.5
SIZE_STAT_LABEL = 11.5
SIZE_TAB = 12
SIZE_HERO_HEAD = 28
SIZE_PANEL_HEAD = 22
SIZE_WIDE_HEAD = 21
SIZE_FACT = 14
SIZE_WHY = 13
SIZE_BADGE_HERO = 19
SIZE_SRC = 12
SIZE_ALSO_HEADER = 13
SIZE_ALSO = 13
SIZE_ALSO_NOTE = 11.5
SIZE_TIMELINE = 11.5
SIZE_DATECHECK = 12.5
SIZE_LEGEND = 12.5
SIZE_PIN = 11.5
SIZE_MAP_TITLE = 13
SIZE_MAP_NOTE = 11.5
SIZE_CHART_LABEL = 12.5
SIZE_CHART_VALUE_GAUGE = 30
SIZE_CHART_VALUE_BAR = 22
SIZE_SCENE_LABEL = 12.5
SIZE_NUMERAL_HERO = 16
SIZE_NUMERAL_MED = 14


def load_font(path, size):
    return ImageFont.truetype(path, size)


# Layout (PLAN v16 sections 2.2-2.3, Session B locked
# pixel budget: zones 58+58+251+173+173+60+158+62 plus
# gaps 4+4+5+5+5+4+4 = 1024; the hero zone ends at
# y375). Page margin 10 (hero row 9, funding the 310px
# hero text for WHY slack), card PAD 10. Heroes 330 (text
# 310), mediums 245 (text 225) in 4x2, wide cards 497
# side-by-side (scene 160 + text 317). Hero/medium scenes
# are full-bleed at card top; wide scenes hug the card's
# left edge full-height. Each scene is a picture layer
# plus a region tab band at its foot.
MARGIN = 10
PAD = 10
HERO_W_LIST = [330, 330, 330]
HERO_TEXT_W_LIST = [310, 310, 310]
HERO_X = [9, 347, 685]
MED_W_LIST = [245, 245, 245, 245]
MED_TEXT_W_LIST = [225, 225, 225, 225]
MED_X = [10, 263, 516, 769]
WIDE_W = 497
WIDE_TEXT_W = 317
WIDE_X = [10, 517]
MASTHEAD_H = 58
STRIP_Y = 62
STRIP_H = 58
HERO_Y = 124
HERO_H = 251
MED1_Y = 380
MED2_Y = 558
MED_H = 173
WIDE_Y = 736
WIDE_H = 60
MAP_Y = 800
MAP_H = 158
MAP_W = 278
MAP_INNER_W = 250
MAP_INNER_H = 100
MAP_INNER_DX = 14
MAP_INNER_DY = 18
PIN_R = 9.5
ALSO_X = 292
ALSO_COL_X = [292, 641]
ALSO_COL_W = [341, 373]
BOTTOM_Y = 962
BOTTOM_H = 62
BOTTOM_TEXT_X = 22
BOTTOM_TEXT_W = 980

# Card-internal geometry (PLAN v16 section 10.3 locked
# DY chain; offsets are draw offsets whose ink boxes
# Session B measured with Pillow on the real per-panel
# strings; every inter-block ink gap is at least 3px on
# hero/medium cards and 2px on wide cards).
HERO_SCENE_H = 121
HERO_PIC_H = 101
TAB_H = 20
HERO_HEAD_DY = 116
HERO_HEAD_STEP = 32
HERO_FACT_DY = 183
HERO_FACT_STEP = 17
HERO_WHY_DY = 217
HERO_SRC_DY = 234
MED_SCENE_H = 72
MED_PIC_H = 52
MED_HEAD_DY = 68
MED_HEAD_STEP = 25
MED_FACT_DY = 121
MED_FACT_STEP = 17
MED_SRC_DY = 155
WIDE_SCENE_W = 160
WIDE_SCENE_H = 60
WIDE_PIC_H = 42
WIDE_TAB_H = 18
WIDE_TEXT_DX = 170
WIDE_HEAD_DY = -4
WIDE_FACT_DY = 23
WIDE_SRC_DY = 39
FACT_1LINE_OFFSETS = {"hero": 8, "medium": 8, "wide": 0}
TAB_DY_OFFSET = 1
BADGE_PILL_H = 26
BADGE_PILL_INSET = 6
HERO_CIRCLE = (6, 6, 30)
MED_CIRCLE = (6, 6, 26)

# Locked chrome ink offsets (PLAN v16 section 10.3).
DATE_DY = -12
SUBLINE_DY = 40
BADGE_LINE_DYS = (8, 24)
MASTHEAD_RULE_Y = 59
STRIP_TITLE_X = 10
STRIP_TITLE_DYS = (4, 20)
STAT_NUM_DY = -8
STAT_LABEL_DY = 26
TIMELINE_DY = 41
MAP_TITLE_DY = -2
MAP_NOTE_DY = 119
MAP_BADGE_CY_DY = 145
MAP_BADGE_TEXT_DY = 136
ALSO_HEADER_DY = -2
ALSO_NOTE_DY = -2
ALSO_COL_DYS = ([16, 31.5, 47, 62.5, 78, 93.5, 109, 124.5, 140],
                [16, 31.5, 47, 62.5, 78, 93.5, 109, 124.5, 140])
DATECHECK_DYS = (-1, 14)
LEGEND_DYS = (29, 44)

# File-size discipline (PLAN v14 section 6.2): MEDIANCUT
# without dither; the colour count is the smallest of
# 64 -> 56 -> 48 that meets the target with clean sheets.
# Self-fail past the line instead of shrinking type; file
# size is also the exact-tie break (RULES.txt Ranking).
QUANT_COLORS = 48
SIZE_TARGET = 110000
SIZE_SELF_FAIL = 180000

TITLE = ("31 stories · 10 regions · 13 panels · Kyiv 5 Thu · "
         "Nov +2.05°C · Delhi 177–65 · Clipper 20:14 UTC · "
         "3 Dec 2026")

# Panel stories 1-13 (PLAN v16 section 3; headlines and
# facts word-for-word from v15, including panel 6, whose
# sourced "4" sits in its fact line). Tiers: 1-3 heroes,
# 4-11 mediums, 12-13 wide side-by-side cards. peg: TODAY
# = happened / first reported Thu 3 Dec 2026; UPDATE =
# older story with a named Thu development. chip:
# CONFIRMED / REPORTED / CLAIM. why: the three heroes
# only, drawn with a bold "WHY " label. badge:
# unit-labelled scene badge on the three heroes only (a
# bare number badge is forbidden: it could be misread as
# a score); medium and wide badges stay removed because
# their content is already printed in the headline, facts
# or chart. kicker_place feeds the region tab text.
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
         scene="kim-train", badge="",
         head="Kim's China visit ends Thu",
         facts="Mao Ning Thu: 'the visit is over'. "
               "Left Tianjin Thu.",
         why=""),
    dict(n=5, region="S.ASIA", place="NEPAL", kicker_place="NEPAL",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="nepal-flood", badge="",
         head="Declares 3,915 Aug dead Thu",
         facts="Aug floods: 3,292 Nepalis, 623 from 19 countries.",
         why=""),
    dict(n=6, region="M.EAST", place="RIYADH", kicker_place="RIYADH",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="riyadh-tower", badge="",
         head="Houthi debris hits tower Thu",
         facts="Debris 01:59 Thu. Injuries: 4, light–moderate.",
         why=""),
    dict(n=7, region="N.AMERICA", place="WASHINGTON",
         kicker_place="WASHINGTON",
         peg="TODAY", chip="CONFIRMED", src="AP",
         scene="huang-chip", badge="",
         head="Chip computers smuggled Thu",
         facts="Huang denies diversion Thu. Records since 2023.",
         why=""),
    dict(n=8, region="GLOBAL", place="SPACE", kicker_place="SPACE",
         peg="TODAY", chip="CONFIRMED", src="NASA",
         scene="clipper-earth", badge="",
         head="Clipper flyby Thu 20:14 UTC",
         facts="Closest ~3,200 km off Africa. Jupiter Apr 2030.",
         why=""),
    dict(n=9, region="M.EAST", place="GAZA", kicker_place="GAZA",
         peg="UPDATE", chip="CONFIRMED", src="BBC",
         scene="gaza-tents", badge="",
         head="Boy, 5, buried Thu; tents flood",
         facts="Drowned Wed. 20,000+ tents, 67 sites flooded Thu.",
         why=""),
    dict(n=10, region="E.ASIA", place="SEOUL", kicker_place="SEOUL",
         peg="TODAY", chip="CONFIRMED", src="Reuters",
         scene="seoul-court", badge="",
         head="Ex-first lady 5 yrs upheld Thu",
         facts="Thu ruling: 5-year term upheld.",
         why=""),
    dict(n=11, region="LATAM", place="HAITI", kicker_place="HAITI",
         peg="UPDATE", chip="REPORTED", src="Reuters",
         scene="haiti-ship", badge="",
         head="Bukele Thu: sites held; Wed by sea",
         facts="Bukele: plant, HQ secured Thu. Landed Wed by sea.",
         why=""),
    dict(n=12, region="E.ASIA", place="EAST CHINA SEA",
         kicker_place="EAST CHINA SEA",
         peg="UPDATE", chip="CONFIRMED", src="Reuters",
         scene="ecs-patrol", badge="",
         head="Wed patrols; Tokyo alert Thu",
         facts="Patrols tracked Wed. Tokyo Thu: still on alert.",
         why=""),
    dict(n=13, region="AFRICA", place="MAURITANIA",
         kicker_place="MAURITANIA",
         peg="UPDATE", chip="REPORTED", src="IOM",
         scene="mauritania-boat", badge="",
         head="IOM Wed: 100+ feared dead",
         facts="Boat arrived 28 Nov. Toll unconfirmed.",
         why=""),
]

# ALSO stories 14-31 (PLAN v16 section 4): column 1 is
# the TODAY block 14-22 (341px), column 2 the UPDATE block
# 23-31 (373px), each row one line: number + region word
# in the region colour, headline, source in INK
# right-aligned, chip only when REPORTED or CLAIM. Rows
# sit on a 15.5px pitch. Headlines are v15's word for
# word; the place field prints only inside the four
# measured place prefixes. A row without a status word is
# CONFIRMED (legend).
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
         head="Banjul: campaign ends Thu; vote Sat"),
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
         head="UN Wed: Horn famine flashing red"),
    dict(n=26, place="WASHINGTON", region="N.AMERICA", peg="UPDATE",
         chip="CONFIRMED", src="NPR",
         head="Epstein bill to Trump Wed"),
    dict(n=27, place="BUKA (PNG)", region="OCEANIA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="PNG: Toroama vows on; Wed 81-25"),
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
         head="Sydney: Wed GDP +1.9%; yields up Thu"),
]

DATE_TEXT = "THURSDAY, 3 DECEMBER 2026"
SUBLINE = ("Kyiv 5 dead Thu · November past +2°C · "
           "Delhi 177–65 · Clipper 20:14 UTC")
MASTHEAD_BADGE_LINES = ("31 STORIES · 10 REGIONS", "DATE-CHECKED")
STRIP_TITLE_LINES = ("THURSDAY", "IN NUMBERS")

# The six Thursday-in-Numbers statistics (PLAN v16
# section 3.4), each from NUMBER_SOURCES, in locked
# unequal cells sized for NUM 28 over a one-line
# label-and-source at 11.5px (padding exactly 4px). The
# tents label drops its "THU" so the one-line strip fits;
# the word stays in panel 9's headline, fact and the
# timeline, and the figure and source are unchanged.
STATS = [
    dict(num="5", label="KYIV DEAD THU", src="REUTERS", x=104, w=149),
    dict(num="+2.05°C", label="NOVEMBER, PRELIM", src="AP",
         x=259, w=140),
    dict(num="177–65", label="DELHI VOTE", src="BUSINESSLINE",
         x=405, w=160),
    dict(num="3,915", label="NEPAL DECLARED", src="REUTERS",
         x=571, w=160),
    dict(num="20,000+", label="TENTS FLOODED", src="BBC",
         x=737, w=128),
    dict(num="20:14 UTC", label="CLIPPER", src="NASA", x=871, w=138),
]

TIMELINE = ("22:59 GMT Wed Riyadh 01:59 Thu · Thu Kyiv · "
            "Thu Delhi vote · Thu Huang · Thu Kim leaves Tianjin · "
            "20:14 UTC Clipper")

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

# Every number printed on the page, mapped to its source
# (PLAN v14 section 5; carried from v13 unchanged). Story
# ordinals 1-31 are structural and verified against the
# story numbers separately. "850" is verified but
# deliberately not printed (correction K-16), the only
# sourced-but-unprinted key.
NUMBER_SOURCES = {
    "0": "climate gauge axis zero (scale definition 0-2.5)",
    "1": "freshness #2 Kyiv region 1 dead; #29 raids 1-2 Dec; "
         "Pins 1-13; region count",
    "2": "freshness #8 +2C threshold; region counts; Wed 2 Dec; "
         "2+ outlets; pin 2 global badge",
    "2.00": "freshness #8 +2C threshold, gauge tick label",
    "2.5": "climate gauge axis end (scale definition, not a claim)",
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3",
    "4": "freshness #15 Riyadh 4 hurt (printed in the panel 6 fact)",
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
           "850 (verified, not printed in v14, K-16)",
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

# Map pins: (x fraction, y fraction, kind) on the 250x100
# inner area, following the panel numbering. Pin 2 (the
# November record) is a GLOBAL badge; pin 8 is the Clipper
# flyby west of Africa. Pins 4/5/10 carry the v16 Session
# B shifts that keep every pair at least 21px apart at
# radius 9.5 (measured minimum 21.47px, pins 7-11; edge
# minimum 15.0px, pin 1) while keeping the relative
# geography: Nepal north-east of Delhi, Tianjin west of
# Seoul.
PINS = {
    1: (0.555, 0.15, "geo"),    # Kyiv
    2: (0.0, 0.0, "badge"),     # November: global record
    3: (0.675, 0.47, "geo"),    # Delhi
    4: (0.81, 0.18, "geo"),     # Tianjin
    5: (0.75, 0.36, "geo"),     # Nepal
    6: (0.585, 0.54, "geo"),    # Riyadh
    7: (0.225, 0.30, "geo"),    # Washington
    8: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    9: (0.535, 0.365, "geo"),   # Gaza
    10: (0.89, 0.26, "geo"),    # Seoul
    11: (0.265, 0.49, "geo"),   # Haiti
    12: (0.83, 0.46, "geo"),    # East China Sea
    13: (0.42, 0.34, "geo"),    # Mauritania
}

# Honest charts (PLAN v16 section 4): geometry lives in
# data constants so the tests can verify proportionality
# without reading pixels. Zero-baseline linear scales only;
# every chart number is in NUMBER_SOURCES. The gauge plot
# is 272px from x14 (threshold tick centre x231.6, value
# fill ends x237, a measured 5.44px gap); Delhi bars use
# a 220px plot from x108 (65 bar = 81px, bar height 31,
# right-third coverage 30.1% by design); Nepal segments
# are 183/35 on a 218px plot with 22px labels above the
# bar, because the 35px segment cannot hold its label
# inside without changing the proportion.
CLIMATE_GAUGE = dict(scale_max=2.5, threshold=2.00, value=2.05,
                     plot_x=14, plot_w=272,
                     rail=(14, 52, 272, 22), fill=(15, 54, 222, 18),
                     tick=(229, 48, 6, 30),
                     value_label="+2.05°C",
                     threshold_label="2.00 threshold",
                     baseline_label="°C vs 1850–1900",
                     zero_label="0", max_label="2.5")
DELHI_CHART = dict(values=(177, 65), plot_x=108, plot_w=220,
                   bar177_y=34, bar65_y=68,
                   bar_h=31, labels=("177", "65"))
NEPAL_BAR = dict(parts=(3292, 623), total=3915, plot_x=14,
                 plot_w=218, bar_y=38, bar_h=12,
                 labels=("3,292", "623"))

# Every text string drawn inside a scene or chart, for the number
# allowlist. Scene badges are audited from the panel data.
CHART_TEXTS = [CLIMATE_GAUGE["value_label"],
               CLIMATE_GAUGE["threshold_label"],
               CLIMATE_GAUGE["baseline_label"],
               CLIMATE_GAUGE["zero_label"], CLIMATE_GAUGE["max_label"],
               DELHI_CHART["labels"][0], DELHI_CHART["labels"][1],
               NEPAL_BAR["labels"][0], NEPAL_BAR["labels"][1]]

# Scene element spec (PLAN v16 section 10.4 locked
# picture bboxes): each scene lists its counted elements
# as dicts with a bbox (dx, dy, w, h) inside the picture
# box (hero 330x101, medium 245x52, wide 160x42; the tab
# band below the picture is drawn by draw_card, never by
# the picture layer), the element colour, an accent flag
# (region colour), a band flag (terrain reaching a scene
# edge), and the thinnest stroke used (>= 6px). Scene
# texts carry their measured ink bbox, colour, size and
# background for the contrast audit. bg_colors lists the
# structural colours allowed inside the badge pill rect
# and the numeral circle rect (both expanded 2px,
# verified per pixel); pill_rect is the locked hero badge
# pill (x, y, w, h) from the measured 19px badge width,
# present on panels 1-3 only; circle_rect is the numeral
# circle (6,6,30,30) on heroes and (6,6,26,26) on
# medium/wide cards. Element ink clears the circle zone
# by construction: hero elements sit at y>=40 or x>=40,
# medium/wide elements at y>34 or x>=36, and every
# element ends at or above picture_h-2. Counted-element
# geometry in the drawing code is read from these specs,
# not from duplicate literals.
def _el(name, bbox, color, accent=False, band=False, stroke=6):
    return dict(name=name, bbox=bbox, color=color, accent=accent,
                band=band, stroke=stroke)


def _tx(text, bbox, color, size, bg):
    return dict(text=text, bbox=bbox, color=color, size=size, bg=bg)


SCENE_SPECS = {
    "kyiv-hero": dict(
        elements=[
            _el("mall facade + navy roof band", (20, 40, 260, 38),
                NAVY, accent=True),
            _el("roof burst", (168, 34, 64, 36), ORANGE),
            _el("car on the road", (44, 79, 96, 20), CREAM),
            _el("road band", (0, 76, 330, 23), SHADE, band=True),
        ],
        texts=[],
        bg_colors=[SKY_DAWN], pill_rect=(236, 6, 88, 26),
        circle_rect=(6, 6, 30, 30)),
    "climate-gauge": dict(
        elements=[
            _el("value text", (44, 2, 109, 33), RED),
            _el("gauge assembly", (14, 48, 272, 40), RED),
            _el("sun with teal ring", (290, 50, 36, 36), TEAL,
                accent=True),
        ],
        texts=[
            _tx("+2.05°C", (44, 13, 109, 22), RED,
                SIZE_CHART_VALUE_GAUGE, CREAM),
            _tx("2.00 threshold", (188, 36, 89, 10), DARK,
                SIZE_CHART_LABEL, CREAM),
            _tx("0", (14, 78, 7, 9), DARK, SIZE_CHART_LABEL, CREAM),
            _tx("2.5", (268, 78, 18, 9), DARK, SIZE_CHART_LABEL,
                CREAM),
            _tx("°C vs 1850–1900", (101, 77, 98, 10), MUTED,
                SIZE_CHART_LABEL, CREAM),
        ],
        bg_colors=[CREAM], pill_rect=(247, 6, 77, 26),
        circle_rect=(6, 6, 30, 30)),
    "delhi-bars": dict(
        elements=[
            _el("flag", (58, 24, 40, 20), S_ASIA_C, accent=True),
            _el("parliament dome building", (14, 40, 92, 59), BROWN),
            _el("bar 177", (108, 34, 220, 31), NAVY),
            _el("bar 65", (108, 68, 81, 31), S_ASIA_C, accent=True),
        ],
        texts=[
            _tx("177", (116, 42, 38, 15), WHITE,
                SIZE_CHART_VALUE_BAR, NAVY),
            _tx("65", (193, 76, 25, 15), INK, SIZE_CHART_VALUE_BAR,
                MAPBG),
        ],
        bg_colors=[MAPBG], pill_rect=(240, 6, 84, 26),
        circle_rect=(6, 6, 30, 30)),
    "kim-train": dict(
        elements=[
            _el("train with red stripe", (36, 14, 194, 30), RED,
                accent=True),
            _el("rail band", (0, 44, 245, 6), DARK, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "nepal-flood": dict(
        elements=[
            _el("house with region roof", (36, 0, 48, 14), S_ASIA_C,
                accent=True),
            _el("hill", (96, 0, 128, 14), SKY_DAWN),
            _el("composition bar", (14, 38, 218, 12), NAVY),
        ],
        texts=[
            _tx("3,292", (77, 17, 57, 18), INK,
                SIZE_CHART_VALUE_BAR, SKY),
            _tx("623", (195, 17, 39, 15), INK,
                SIZE_CHART_VALUE_BAR, SKY),
        ],
        bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "riyadh-tower": dict(
        elements=[
            _el("skyline band", (0, 26, 245, 24), BROWN,
                accent=True, band=True),
            _el("tower", (100, 8, 52, 32), CREAM),
            _el("burst", (36, 12, 52, 28), ORANGE),
        ],
        texts=[], bg_colors=[SKY_DAWN], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "huang-chip": dict(
        elements=[
            # Senate width 150, not the 144 in PLAN 10.4:
            # the locked medium silhouette floor is >= 150
            # (PLAN sections 1/4), which a 144px widest
            # element cannot meet. dx/dy/h and the chip bbox
            # stay exactly as locked; reported to the
            # coordinator as a 6px deviation.
            _el("senate building", (36, 16, 150, 34), SHADE),
            _el("chip", (192, 14, 44, 36), SEA, accent=True),
        ],
        texts=[_tx("SENATE", (85, 32, 46, 9), WHITE,
                   SIZE_SCENE_LABEL, SHADE)],
        bg_colors=[CREAM], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "clipper-earth": dict(
        elements=[
            _el("orbit arc", (36, 8, 188, 42), TEAL,
                accent=True, stroke=7),
            _el("earth disc", (36, 12, 56, 36), SEA),
            _el("spacecraft", (116, 16, 104, 30), NAVY),
        ],
        texts=[], bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "gaza-tents": dict(
        elements=[
            # Rain height 14, not the 12 in PLAN 10.4: the
            # locked medium non-band floor is h >= 14 (PLAN
            # section 4; only the Nepal bar is excepted).
            # dx/dy/w stay as locked; reported as a 2px
            # deviation.
            _el("rain", (40, 4, 120, 14), SEA_LT),
            _el("tent row with brown doors", (36, 18, 182, 26), BROWN,
                accent=True),
            _el("water band", (0, 44, 245, 6), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "seoul-court": dict(
        elements=[
            _el("flag", (104, 4, 36, 16), RED, accent=True),
            _el("courthouse", (36, 20, 166, 30), SHADE),
        ],
        texts=[], bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "haiti-ship": dict(
        elements=[
            _el("ship", (36, 18, 158, 26), DARK),
            _el("shore headquarters", (200, 14, 40, 30), LATAM_C,
                accent=True),
            _el("wave band", (0, 44, 245, 6), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "ecs-patrol": dict(
        elements=[
            _el("patrol ship", (36, 6, 120, 34), RED, accent=True),
            _el("sea band", (0, 34, 160, 6), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
    "mauritania-boat": dict(
        elements=[
            _el("boat and sail", (36, 4, 120, 36), GREEN,
                accent=True),
            _el("shore", (124, 28, 36, 12), SAND, band=True),
            _el("sea band", (0, 34, 160, 6), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY_DAWN], pill_rect=None,
        circle_rect=(6, 6, 26, 26)),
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


def tier_of(p):
    """Card tier for a panel: heroes 1-3, mediums 4-11, wide 12-13."""
    if p["n"] <= 3:
        return "hero"
    if p["n"] <= 11:
        return "medium"
    return "wide"


def card_w_of(p):
    tier = tier_of(p)
    if tier == "hero":
        return HERO_W_LIST[p["n"] - 1]
    if tier == "medium":
        return MED_W_LIST[(p["n"] - 4) % 4]
    return WIDE_W


def text_w_of(p):
    tier = tier_of(p)
    if tier == "hero":
        return HERO_TEXT_W_LIST[p["n"] - 1]
    if tier == "medium":
        return MED_TEXT_W_LIST[(p["n"] - 4) % 4]
    return WIDE_TEXT_W


def scene_h_of(p):
    return {"hero": HERO_SCENE_H, "medium": MED_SCENE_H,
            "wide": WIDE_SCENE_H}[tier_of(p)]


def pic_h_of(p):
    return {"hero": HERO_PIC_H, "medium": MED_PIC_H,
            "wide": WIDE_PIC_H}[tier_of(p)]


def tab_h_of(p):
    return WIDE_TAB_H if tier_of(p) == "wide" else TAB_H


def also_column(n):
    """ALSO column index for a story number: 14-22, 23-31."""
    return 0 if n <= 22 else 1


def tab_text(p):
    """Region tab text for a panel (PLAN v16 section 3.3):
    "REGION · PLACE" in white on the region-colour band at
    the scene foot. The panel number is not repeated here;
    it lives in the scene circle and the map pin."""
    return f"{p['region']} · {p['kicker_place']}"


def also_segments(r):
    """ALSO row as (lead, head, tail) segments (PLAN v16
    section 4): "N REGION" bold in the region colour, the
    headline in INK, and the right-aligned tail: source in
    INK (raised from MUTED in v16 for contrast) plus the
    status chip when it is not CONFIRMED."""
    lead = (f"{r['n']} {r['region']}", REGION_COLORS[r["region"]])
    head = (r["head"], INK)
    tail = [(r["src"], INK)]
    if r["chip"] != "CONFIRMED":
        tail.append((f" {r['chip']}", INK))
    return lead, head, tail


def source_segments(p):
    """Source row segments (PLAN v16 section 2.4): source,
    status chip and the one-word peg, dot-separated. The peg
    appears exactly once; there is no per-card date tag."""
    peg_colour = RED if p["peg"] == "TODAY" else NAVY
    return [(p["src"], MUTED), (" · ", INK), (p["chip"], INK),
            (" · ", INK), (p["peg"], peg_colour)]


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
    """Draw one scene picture on its own (w, h) layer (PLAN
    v16 section 4): the layer is the picture box only
    (hero 330x101, medium 245x52, wide 160x42); draw_card
    pastes it and draws the region tab band below it.
    Counted-element geometry is read from SCENE_SPECS;
    decorations inside the same boxes keep every stroke
    and detail at least 6px on its smallest axis. The
    badge pill rect and the numeral circle rect (each
    expanded 2px) carry only bg_colors ink. An unknown key
    draws a plain grey box."""
    spec = SCENE_SPECS.get(key)
    if spec is None:
        layer = Image.new("RGB", (w, h), GREY)
        return layer
    layer = Image.new("RGB", (w, h), spec["bg_colors"][0])
    d = ImageDraw.Draw(layer)
    if key == "kyiv-hero":
        # Struck mall at dawn: cream facade with a navy roof
        # band and a lit window grid, a burst on the roof,
        # and one bright CREAM car with a gold roof on a
        # SHADE road (contrast 9.57, kept from v14). The
        # mall name is not lettered on the scene; the fact
        # line already names it.
        _rect(d, _bbox(spec, "road band"), fill=SHADE)
        fx, fy, fw, fh = _bbox(spec, "mall facade + navy roof band")
        _rect(d, (fx, fy, fw, fh), fill=CREAM)
        _rect(d, (fx, fy, fw, 10), fill=NAVY)
        for i in range(8):
            wx = fx + 16 + i * 30
            fill = DARK if i in (2, 6) else GOLD_LT
            d.rectangle([wx, fy + 17, wx + 19, fy + 33], fill=fill)
        bx, by, bw, bh = _bbox(spec, "roof burst")
        draw_burst_wide(d, bx + bw // 2, by + bh // 2, bw // 2, bh // 2)
        cx, cy, cw, ch = _bbox(spec, "car on the road")
        d.rectangle([cx + 18, cy, cx + 73, cy + 7], fill=GOLD_LT)
        d.rectangle([cx, cy + 6, cx + cw - 1, cy + ch - 1], fill=CREAM)
        d.rectangle([cx + 86, cy + 9, cx + 94, cy + 15], fill=GOLD)
    elif key == "climate-gauge":
        # Honest horizontal gauge on a 272px plot from x14:
        # zero-baseline rail, red fill to 2.05 (ends x237),
        # threshold tick at 2.00 (centre x231.6) with its
        # label 2px above the tick, axis labels below, 30px
        # value right of the numeral circle, sun clear of
        # the pill and the rail.
        g = CLIMATE_GAUGE
        validate_chart_labels([g["value_label"], g["threshold_label"],
                               g["baseline_label"], g["zero_label"],
                               g["max_label"]])
        f_val = load_font(SANS_B, SIZE_CHART_VALUE_GAUGE)
        d.text((44, 2), g["value_label"], font=f_val, fill=RED)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        tick_lab = g["threshold_label"]
        d.text((188, 32), tick_lab, font=f_lab, fill=DARK)
        _rect(d, g["rail"], fill=WHITE)
        _rect(d, g["fill"], fill=RED)
        tx, ty, tw2, th2 = g["tick"]
        d.rectangle([tx, ty, tx + tw2 - 1, ty + th2 - 1], fill=DARK)
        d.text((g["plot_x"], 73), g["zero_label"], font=f_lab, fill=DARK)
        max_lab = g["max_label"]
        d.text((286 - text_w(d, max_lab, f_lab), 73), max_lab,
               font=f_lab, fill=DARK)
        base_lab = g["baseline_label"]
        d.text((150 - text_w(d, base_lab, f_lab) / 2, 73), base_lab,
               font=f_lab, fill=MUTED)
        sun = _bbox(spec, "sun with teal ring")
        d.ellipse([sun[0] + 6, sun[1] + 6, sun[0] + 29, sun[1] + 29],
                  fill=GOLD)
        d.ellipse([sun[0], sun[1], sun[0] + sun[2] - 1,
                   sun[1] + sun[3] - 1], outline=TEAL, width=6)
    elif key == "delhi-bars":
        # Parliament dome with its region-colour flag (left)
        # + honest zero-baseline vote bars 177 vs 65 on a
        # 220px plot filling the right third. The 177 bar
        # starts at y34, just below the badge pill zone
        # (which ends at y33). Value labels are 22px: 177
        # inside its bar, 65 beside its bar.
        chart = DELHI_CHART
        validate_chart_labels(list(chart["labels"]))
        dx, dy, dw, dh = _bbox(spec, "parliament dome building")
        d.pieslice([dx + 8, dy + 6, dx + dw - 8, dy + 40], 180, 360,
                   fill=BROWN)
        _rect(d, (dx + 4, dy + 28, dw - 8, 24), fill=CREAM)
        for i in range(5):
            px = dx + 12 + i * 16
            d.rectangle([px, dy + 33, px + 8, dy + 51], fill=BROWN)
        _rect(d, (dx, dy + dh - 6, dw, 6), fill=BROWN)
        fx, fy, fw, fh = _bbox(spec, "flag")
        d.rectangle([fx, fy, fx + 5, fy + fh - 1], fill=DARK)
        d.rectangle([fx + 6, fy, fx + fw - 1, fy + 12], fill=S_ASIA_C)
        f_lab = load_font(SANS_B, SIZE_CHART_VALUE_BAR)
        bw177 = bar_w(177, 177, chart["plot_w"])
        d.rectangle([chart["plot_x"], chart["bar177_y"],
                     chart["plot_x"] + bw177 - 1,
                     chart["bar177_y"] + chart["bar_h"] - 1], fill=NAVY)
        d.text((116, 33), chart["labels"][0], font=f_lab, fill=WHITE)
        bw65 = bar_w(65, 177, chart["plot_w"])
        d.rectangle([chart["plot_x"], chart["bar65_y"],
                     chart["plot_x"] + bw65 - 1,
                     chart["bar65_y"] + chart["bar_h"] - 1],
                    fill=S_ASIA_C)
        d.text((193, 67), chart["labels"][1], font=f_lab, fill=INK)
    elif key == "kim-train":
        # Departing train: one long train with a red stripe
        # and four lit windows on the rail band.
        _rect(d, _bbox(spec, "rail band"), fill=DARK)
        tx, ty, tw2, th2 = _bbox(spec, "train with red stripe")
        _rect(d, (tx, ty, tw2, th2), fill=GREEN)
        _rect(d, (tx, ty + 13, tw2, 6), fill=RED)
        for i in range(4):
            wx = tx + 16 + i * 46
            d.rectangle([wx, ty + 4, wx + 23, ty + 10], fill=GOLD_LT)
        d.rectangle([tx + 8, ty + th2 - 7, tx + 28, ty + th2 - 1],
                    fill=DARK)
        d.rectangle([tx + tw2 - 28, ty + th2 - 7, tx + tw2 - 8,
                     ty + th2 - 1], fill=DARK)
    elif key == "nepal-flood":
        # Flooded valley: house with a region-colour roof, a
        # hill, then the honest composition bar 3,292 / 623
        # (segments 183/35) with 22px value labels above the
        # bar, clear of house, hill and bar by at least 3px.
        bar = NEPAL_BAR
        validate_chart_labels(list(bar["labels"]))
        hx, hy, hw, hh = _bbox(spec, "house with region roof")
        d.polygon([(hx, hy + 7), (hx + 24, hy), (hx + hw - 1, hy + 7)],
                  fill=S_ASIA_C)
        _rect(d, (hx + 6, hy + 7, 36, 7), fill=CREAM)
        d.rectangle([hx + 20, hy + 8, hx + 27, hy + hh - 1], fill=BROWN)
        gx, gy, gw, gh = _bbox(spec, "hill")
        d.polygon([(gx, gy + gh - 1), (gx + 30, gy), (gx + gw - 20, gy),
                   (gx + gw - 1, gy + gh - 1)], fill=SKY_DAWN)
        widths = segment_widths(bar["parts"], bar["plot_w"])
        bx = bar["plot_x"]
        for seg_w, fill in zip(widths, (NAVY, GOLD)):
            d.rectangle([bx, bar["bar_y"], bx + seg_w - 1,
                         bar["bar_y"] + bar["bar_h"] - 1], fill=fill)
            bx += seg_w
        f_seg = load_font(SANS_B, SIZE_CHART_VALUE_BAR)
        d.text((105.5 - text_w(d, bar["labels"][0], f_seg) / 2, 8),
               bar["labels"][0], font=f_seg, fill=INK)
        d.text((214.5 - text_w(d, bar["labels"][1], f_seg) / 2, 8),
               bar["labels"][1], font=f_seg, fill=INK)
    elif key == "riyadh-tower":
        # Lit tower at night over a skyline band, burst at
        # its left. The one night scene. Skyline ink starts
        # at x36 so the numeral circle zone stays clear.
        sx, sy, sw2, sh2 = _bbox(spec, "skyline band")
        _rect(d, (36, sy + 18, sw2 - 36, sh2 - 18), fill=BROWN)
        for bx2, bh2 in ((60, 18), (170, 14), (214, 22)):
            d.rectangle([bx2, sy + sh2 - bh2, bx2 + 16, sy + sh2 - 1],
                        fill=BROWN)
        bx, by, bw, bh = _bbox(spec, "burst")
        draw_burst_wide(d, bx + bw // 2, by + bh // 2, bw // 2, bh // 2)
        tx, ty, tw2, th2 = _bbox(spec, "tower")
        d.polygon([(tx + 4, ty + th2 - 1), (tx + 12, ty),
                   (tx + 40, ty), (tx + 48, ty + th2 - 1)], fill=CREAM)
        d.rectangle([tx + 14, ty + 7, tx + 23, ty + 14], fill=GOLD_LT)
        d.rectangle([tx + 28, ty + 18, tx + 37, ty + 25], fill=GOLD_LT)
    elif key == "huang-chip":
        # Senate block (left) with its name lettered on it,
        # one big pinned chip (right).
        sx, sy, sw2, sh2 = _bbox(spec, "senate building")
        d.polygon([(sx, sy + 10), (sx + sw2 // 2, sy),
                   (sx + sw2 - 1, sy + 10)], fill=GREY)
        _rect(d, (sx, sy + 10, sw2, sh2 - 10), fill=SHADE)
        for i in range(6):
            col_x = sx + 10 + i * 23
            d.rectangle([col_x, sy + 12, col_x + 7, sy + 26], fill=CREAM)
        # Solid patch behind the name so the columns do not
        # stripe through the SENATE text.
        _rect(d, (sx + 40, sy + 13, 64, 14), fill=SHADE)
        f_lab = load_font(SANS_B, SIZE_SCENE_LABEL)
        d.text((85, 27), "SENATE", font=f_lab, fill=WHITE)
        chx, chy, chw, chh = _bbox(spec, "chip")
        for pin_y in (chy + 5, chy + 15, chy + 25):
            d.rectangle([chx - 8, pin_y, chx - 1, pin_y + 5], fill=GOLD)
            d.rectangle([chx + chw, pin_y, chx + chw + 7, pin_y + 5],
                        fill=GOLD)
        _rect(d, (chx, chy, chw, chh), fill=SEA)
        _rect(d, (chx + 10, chy + 11, 24, 14), fill=CREAM)
    elif key == "clipper-earth":
        # Spacecraft with solar wings above an Earth disc,
        # teal orbit arc (stroke 7) sweeping from the disc
        # to the craft, all ink at x>=36.
        d.line([(44, 44), (70, 24), (110, 14), (150, 18), (190, 30),
                (218, 44)], fill=TEAL, width=7, joint="curve")
        ex, ey, ew, eh = _bbox(spec, "earth disc")
        d.ellipse([ex, ey, ex + ew - 1, ey + eh - 1], fill=SEA)
        d.ellipse([ex + 10, ey + 10, ex + 34, ey + 24], fill=GREEN)
        sx, sy, sw2, sh2 = _bbox(spec, "spacecraft")
        d.rectangle([sx, sy + 10, sx + 34, sy + 19], fill=NAVY)
        d.rectangle([sx + 70, sy + 10, sx + sw2 - 1, sy + 19], fill=NAVY)
        _rect(d, (sx + 36, sy, 32, sh2), fill=CREAM)
        d.rectangle([sx + 46, sy + 8, sx + 57, sy + 17], fill=NAVY)
    elif key == "gaza-tents":
        # Three tents in rain over a flood band at their feet.
        _rect(d, _bbox(spec, "water band"), fill=SEA)
        for tx in (36, 98, 160):
            d.polygon([(tx, 44), (tx + 29, 18), (tx + 58, 44)],
                      fill=CREAM)
            d.polygon([(tx + 19, 44), (tx + 29, 30), (tx + 39, 44)],
                      fill=BROWN)
        for rx in (52, 82, 112, 142):
            d.line([rx, 7, rx - 5, 15], fill=SEA_LT, width=6)
    elif key == "seoul-court":
        # Courthouse with pediment, columns, flag and steps,
        # all inside the courthouse bbox.
        fx, fy, fw, fh = _bbox(spec, "flag")
        d.rectangle([fx, fy, fx + 5, fy + fh + 6], fill=DARK)
        d.rectangle([fx + 6, fy, fx + fw - 1, fy + 11], fill=RED)
        cx, cy, cw, ch = _bbox(spec, "courthouse")
        d.polygon([(cx, cy + 10), (cx + cw // 2, cy),
                   (cx + cw - 1, cy + 10)], fill=SHADE)
        for i in range(6):
            col_x = cx + 12 + i * 26
            d.rectangle([col_x, cy + 12, col_x + 9, cy + 22], fill=CREAM)
        _rect(d, (cx, cy + 23, cw, 7), fill=SHADE)
    elif key == "haiti-ship":
        # Patrol ship arriving by sea, shore headquarters at
        # the right, wave band at their feet.
        _rect(d, _bbox(spec, "wave band"), fill=SEA)
        sx, sy, sw2, sh2 = _bbox(spec, "ship")
        d.polygon([(sx, sy + 12), (sx + sw2 - 1, sy + 12),
                   (sx + sw2 - 16, sy + sh2 - 1), (sx + 14, sy + sh2 - 1)],
                  fill=DARK)
        _rect(d, (sx + 56, sy + 3, 44, 9), fill=WHITE)
        d.rectangle([sx + 64, sy + 5, sx + 73, sy + 11], fill=NAVY)
        d.rectangle([sx + 82, sy + 5, sx + 91, sy + 11], fill=NAVY)
        d.rectangle([sx + 76, sy, sx + 81, sy + 6], fill=DARK)
        hx, hy, hw, hh = _bbox(spec, "shore headquarters")
        _rect(d, (hx, hy, hw, 9), fill=LATAM_C)
        _rect(d, (hx + 4, hy + 9, 32, hh - 9), fill=CREAM)
        d.rectangle([hx + 15, hy + 17, hx + 24, hy + hh - 1], fill=BROWN)
    elif key == "ecs-patrol":
        # Wide side scene: patrol ship with a red stripe,
        # mast and flag at x>=90, hull y22..40, sea band
        # below. All ink clears the numeral circle zone.
        _rect(d, _bbox(spec, "sea band"), fill=SEA)
        d.line([44, 37, 84, 37], fill=SEA_LT, width=6)
        sx, sy, sw2, sh2 = _bbox(spec, "patrol ship")
        d.polygon([(sx, sy + 16), (sx + sw2 - 1, sy + 16),
                   (sx + sw2 - 12, sy + sh2 - 1), (sx + 12, sy + sh2 - 1)],
                  fill=SHADE)
        _rect(d, (sx + 8, sy + 22, sw2 - 16, 6), fill=RED)
        _rect(d, (sx + 54, sy + 8, 36, 8), fill=WHITE)
        d.rectangle([sx + 60, sy + 9, sx + 68, sy + 15], fill=NAVY)
        d.rectangle([sx + 76, sy + 9, sx + 84, sy + 15], fill=NAVY)
        d.rectangle([sx + 64, sy, sx + 69, sy + 8], fill=DARK)
        d.rectangle([sx + 70, sy, sx + 80, sy + 6], fill=RED)
    elif key == "mauritania-boat":
        # Wide side scene: sailing boat arriving at a sand
        # shore, muted dawn sky. No human figures.
        _rect(d, _bbox(spec, "sea band"), fill=SEA)
        bx, by, bw, bh = _bbox(spec, "boat and sail")
        d.polygon([(bx, by + 24), (bx + bw - 1, by + 24),
                   (bx + bw - 14, by + bh - 1), (bx + 12, by + bh - 1)],
                  fill=BROWN)
        d.rectangle([bx + 56, by + 2, bx + 61, by + 24], fill=DARK)
        d.polygon([(bx + 62, by + 4), (bx + 62, by + 24),
                   (bx + 84, by + 24)], fill=WHITE)
        d.polygon([(bx + 55, by + 8), (bx + 55, by + 24),
                   (bx + 38, by + 24)], fill=WHITE)
        d.line([bx + 64, by + 12, bx + 80, by + 22], fill=GREEN, width=6)
        sx, sy, sw2, sh2 = _bbox(spec, "shore")
        d.polygon([(sx, sy + 6), (sx + 14, sy), (sx + sw2 - 1, sy + 4),
                   (sx + sw2 - 1, sy + sh2 - 1), (sx, sy + sh2 - 1)],
                  fill=SAND)
    return layer


def draw_scene(img, draw, key, x, y, w, h):
    """Paste one scene picture layer onto the page at
    (x, y). The layer is exactly the picture box, so the
    paste is clipped by construction; draw_card draws the
    region tab band below it. An unknown key pastes a
    grey box."""
    layer = render_scene_layer(key, w, h)
    img.paste(layer, (x, y))

CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_badge_pill(draw, p, x, scene_y):
    """Unit-labelled badge pill at the hero scene's
    top-right corner (panels 1-3 only): opaque white pill
    inset 6px from the scene's top and right edges, height
    26. The pill width is the measured 19px badge text
    plus 20px and must equal the locked SCENE_SPECS
    pill_rect, so scene ink stays out of the pill zone."""
    if not p["badge"]:
        return
    scene_w = card_w_of(p)
    f_badge = load_font(SANS_B, SIZE_BADGE_HERO)
    pill_w = round(text_w(draw, p["badge"], f_badge)) + 20
    locked = SCENE_SPECS[p["scene"]]["pill_rect"]
    if (scene_w - BADGE_PILL_INSET - pill_w, BADGE_PILL_INSET,
            pill_w, BADGE_PILL_H) != locked:
        raise ValueError(f"badge {p['badge']!r} pill "
                         f"{(scene_w - BADGE_PILL_INSET - pill_w, pill_w)}"
                         f" != locked {locked}")
    pill_x = x + locked[0]
    pill_y = scene_y + locked[1]
    draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w - 1,
                            pill_y + BADGE_PILL_H - 1], 6,
                           fill=WHITE, outline=NAVY, width=2)
    draw.text((pill_x + pill_w / 2, pill_y + BADGE_PILL_H / 2),
              p["badge"], font=f_badge, fill=NAVY, anchor="mm")


def draw_numeral_circle(draw, p, x, y):
    """Numbered region circle at the scene's top-left corner
    (PLAN v16 section 4): region-colour disc (diameter 30
    on heroes, 26 elsewhere), white outline, white numeral.
    It ties each panel to its map pin."""
    tier = tier_of(p)
    if tier == "hero":
        cx, cy, r = x + 21, y + 21, 15
        f_num = load_font(SANS_B, SIZE_NUMERAL_HERO)
    else:
        cx, cy, r = x + 19, y + 19, 13
        f_num = load_font(SANS_B, SIZE_NUMERAL_MED)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 fill=REGION_COLORS[p["region"]], outline=WHITE, width=2)
    draw.text((cx, cy), str(p["n"]), font=f_num, fill=WHITE, anchor="mm")


def draw_tab(draw, p, x, y):
    """Region tab band at the foot of the scene picture
    (PLAN v16 section 3.3): a full-width region-colour
    band (20px, 18px on wide cards) with "REGION · PLACE"
    in white Bold 12, left-aligned at x+10. The band
    replaces the v15 kicker text block. Text wider than
    the scene minus 10px is a build failure."""
    tier = tier_of(p)
    scene_w = WIDE_SCENE_W if tier == "wide" else card_w_of(p)
    pic_h = pic_h_of(p)
    tab_h = tab_h_of(p)
    tab_y = y + pic_h
    draw.rectangle([x, tab_y, x + scene_w - 1, tab_y + tab_h - 1],
                   fill=REGION_COLORS[p["region"]])
    f_tab = load_font(SANS_B, SIZE_TAB)
    text = tab_text(p)
    if text_w(draw, text, f_tab) > scene_w - 10:
        raise ValueError(f"panel {p['n']} tab {text!r} wider than "
                         f"{scene_w - 10}px")
    draw.text((x + 10, tab_y + TAB_DY_OFFSET), text, font=f_tab,
              fill=WHITE)


def draw_source_row(draw, p, x, src_y):
    """Plain source row at the card foot (PLAN v16 section
    2.4): an 8px chip square, then source, status chip and
    the one-word peg (TODAY red, UPDATE navy), dot-
    separated at 12px, with no boxed pill around them.
    Status and peg are printed words, never colour alone.
    Overflow is a build failure."""
    text_w_card = text_w_of(p)
    f_src = load_font(SANS_SB, SIZE_SRC)
    f_b = load_font(SANS_B, SIZE_SRC)
    segs = source_segments(p)
    fonts = [f_src, f_b, f_b, f_b, f_b]
    row_w = 8 + 4 + sum(text_w(draw, t, f)
                        for (t, _c), f in zip(segs, fonts))
    if row_w > text_w_card:
        raise ValueError(f"panel {p['n']} source row {row_w:.0f}px "
                         f"> {text_w_card}px")
    draw.rectangle([x, src_y + 4, x + 7, src_y + 11],
                   fill=CHIP_SQUARE[p["chip"]])
    tx = x + 12
    for (text, colour), f in zip(segs, fonts):
        draw.text((tx, src_y), text, font=f, fill=colour)
        tx += text_w(draw, text, f)


def draw_card(img, draw, p, x, y, kind):
    """One story card (PLAN v16 section 2.4): hero/medium
    cards carry a full-bleed scene picture at the card
    top with the region tab band at its foot, wide cards
    a 160x60 scene at the card's left edge with text
    starting at x+170. Each card shows the numbered
    region circle, the region tab, and one plain source
    row (plus a unit badge on the three heroes); the text
    stack below the scene is headline, fact, WHY on
    heroes, source. Draw order: white card, pasted scene
    picture, tab band, the single tier border over both
    (NAVY 2px heroes, RULE 1px medium/wide), badge,
    circle, then text. One-line facts are centred in
    their two-line zones. Missing data keys raise
    KeyError: a half-rendered card is a build failure,
    never a quiet blank."""
    tier = tier_of(p)
    w = card_w_of(p)
    text_w_card = text_w_of(p)
    pic_h = pic_h_of(p)
    if tier == "hero":
        h = HERO_H
        head_dy, head_step, head_size = (HERO_HEAD_DY, HERO_HEAD_STEP,
                                         SIZE_HERO_HEAD)
        fact_dy, fact_step = HERO_FACT_DY, HERO_FACT_STEP
        src_y = HERO_SRC_DY
        text_x = x + PAD
        head_max = fact_max = 2
    elif tier == "medium":
        h = MED_H
        head_dy, head_step, head_size = (MED_HEAD_DY, MED_HEAD_STEP,
                                         SIZE_PANEL_HEAD)
        fact_dy, fact_step = MED_FACT_DY, MED_FACT_STEP
        src_y = MED_SRC_DY
        text_x = x + PAD
        head_max = fact_max = 2
    else:
        h = WIDE_H
        head_dy, head_step, head_size = WIDE_HEAD_DY, 0, SIZE_WIDE_HEAD
        fact_dy, fact_step = WIDE_FACT_DY, 0
        src_y = WIDE_SRC_DY
        text_x = x + WIDE_TEXT_DX
        head_max = fact_max = 1
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=WHITE)
    if tier == "wide":
        draw_scene(img, draw, p["scene"], x, y, WIDE_SCENE_W, pic_h)
    else:
        draw_scene(img, draw, p["scene"], x, y, w, pic_h)
    draw_tab(draw, p, x, y)
    if tier == "hero":
        draw.rectangle([x, y, x + w - 1, y + h - 1], outline=NAVY, width=2)
    else:
        draw.rectangle([x, y, x + w - 1, y + h - 1], outline=RULE, width=1)
    draw_badge_pill(draw, p, x, y)
    draw_numeral_circle(draw, p, x, y)
    f_head = load_font(SERIF_B, head_size)
    head_lines = wrap_strict(draw, p["head"], f_head, text_w_card,
                             head_max)
    ty = y + head_dy
    for line in head_lines:
        draw.text((text_x, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, SIZE_FACT)
    fact_lines = wrap_strict(draw, p["facts"], f_fact, text_w_card,
                             fact_max)
    fy = y + fact_dy + (FACT_1LINE_OFFSETS[tier]
                        if len(fact_lines) == 1 else 0)
    for line in fact_lines:
        draw.text((text_x, fy), line, font=f_fact, fill=INK)
        fy += fact_step
    if p["why"]:
        f_why = load_font(SANS_SB, SIZE_WHY)
        f_why_b = load_font(SANS_B, SIZE_WHY)
        why_w = (text_w(draw, "WHY ", f_why_b)
                 + text_w(draw, p["why"], f_why))
        if why_w > text_w_card:
            raise ValueError(f"panel {p['n']} WHY {why_w:.0f}px "
                             f"> {text_w_card}px")
        draw.text((text_x, y + HERO_WHY_DY), "WHY ", font=f_why_b,
                  fill=NAVY)
        draw.text((text_x + text_w(draw, "WHY ", f_why_b),
                   y + HERO_WHY_DY), p["why"], font=f_why, fill=NAVY)
    draw_source_row(draw, p, text_x, y + src_y)


def draw_masthead(draw):
    """Navy masthead (58px): serif 41px date, subline, and
    the two badge lines as plain right-aligned gold text
    (no boxed pill), red rule in the gap below."""
    draw.rectangle([0, 0, W - 1, MASTHEAD_H - 1], fill=NAVY)
    f_date = load_font(SERIF_B, SIZE_DATE)
    date_end = MARGIN + text_w(draw, DATE_TEXT, f_date)
    if date_end >= 880:
        raise ValueError("masthead date reaches the badge text")
    draw.text((MARGIN, DATE_DY), DATE_TEXT, font=f_date, fill=WHITE)
    f_sub = load_font(SANS_SB, SIZE_SUBLINE)
    if text_w(draw, SUBLINE, f_sub) > 600:
        raise ValueError("masthead subline too wide")
    draw.text((MARGIN, SUBLINE_DY), SUBLINE, font=f_sub, fill=GOLD_LT)
    draw.rectangle([0, MASTHEAD_RULE_Y, W - 1, MASTHEAD_RULE_Y + 1],
                   fill=RED)
    f_badge = load_font(SANS_B, SIZE_MASTHEAD_BADGE)
    for line, dy in zip(MASTHEAD_BADGE_LINES, BADGE_LINE_DYS):
        lw = text_w(draw, line, f_badge)
        if lw > 150:
            raise ValueError(f"masthead badge line {line!r} too wide")
        draw.text((1014 - lw, dy), line, font=f_badge, fill=GOLD_LT)


def draw_strip(draw):
    """Statistics strip (58px): six sourced statistics, each
    a 28px number over a one-line label and source at
    11.5px in its locked cell, then the UTC timeline row
    (PLAN v16 section 3.4)."""
    f_title = load_font(SANS_B, SIZE_STRIP_TITLE)
    for line, dy in zip(STRIP_TITLE_LINES, STRIP_TITLE_DYS):
        draw.text((STRIP_TITLE_X, STRIP_Y + dy), line, font=f_title,
                  fill=NAVY)
    f_num = load_font(SANS_B, SIZE_NUM)
    f_lab = load_font(SANS_SB, SIZE_STAT_LABEL)
    for s in STATS:
        seg_w = (text_w(draw, s["label"], f_lab)
                 + text_w(draw, " · ", f_lab)
                 + text_w(draw, s["src"], f_lab))
        need = max(text_w(draw, s["num"], f_num), seg_w)
        if need > s["w"] - 4:
            raise ValueError(f"stat {s['num']} needs {need:.0f}px "
                             f"> cell {s['w']}px - 4")
        draw.text((s["x"], STRIP_Y + STAT_NUM_DY), s["num"], font=f_num,
                  fill=NAVY)
        tx = s["x"]
        for text, colour in ((s["label"], INK), (" · ", INK),
                             (s["src"], MUTED)):
            draw.text((tx, STRIP_Y + STAT_LABEL_DY), text, font=f_lab,
                      fill=colour)
            tx += text_w(draw, text, f_lab)
    f_tl = load_font(SANS_SB, SIZE_TIMELINE)
    if text_w(draw, TIMELINE, f_tl) > 1004:
        raise ValueError("timeline wider than the strip")
    draw.text((MARGIN, STRIP_Y + TIMELINE_DY), TIMELINE, font=f_tl,
              fill=INK)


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
                     fill=RED, outline=WHITE, width=1)
        draw.text((cx, cy), str(n), font=f_pin, fill=WHITE, anchor="mm")
    f_note = load_font(SANS_SB, SIZE_MAP_NOTE)
    if text_w(draw, MAP_NOTE1, f_note) > MAP_INNER_W:
        raise ValueError("map note wider than the map")
    draw.text((x + 14, y + MAP_NOTE_DY), MAP_NOTE1, font=f_note,
              fill=INK)
    badge_n = str([n for n, p in PINS.items() if p[2] == "badge"][0])
    bcx, bcy = x + 23, y + MAP_BADGE_CY_DY
    draw.ellipse([bcx - 8.5, bcy - 8.5, bcx + 8.5, bcy + 8.5], fill=RED,
                 outline=WHITE, width=1)
    draw.text((bcx, bcy), badge_n, font=f_pin, fill=WHITE, anchor="mm")
    if 40 + text_w(draw, MAP_BADGE_TEXT, f_note) > 264:
        raise ValueError("map badge text wider than its slot")
    draw.text((x + 40, y + MAP_BADGE_TEXT_DY), MAP_BADGE_TEXT,
              font=f_note, fill=INK)


def draw_also_row(draw, row, x, y, col_w):
    """One one-line ALSO row (PLAN v16 section 4): "N
    REGION" bold in the region colour, a 3px gap, the
    headline, then the source in INK (plus the status chip
    when not CONFIRMED) right-aligned with at least 6px
    between headline and source. Every row must keep at
    least 4px of slack in its column; overflow is a build
    failure."""
    f_lead = load_font(SANS_B, SIZE_ALSO)
    f_head = load_font(SANS_R, SIZE_ALSO)
    f_tail = load_font(SANS_R, SIZE_ALSO)
    f_tail_b = load_font(SANS_SB, SIZE_ALSO)
    lead, head, tail = also_segments(row)
    lead_w = text_w(draw, lead[0], f_lead)
    head_w = text_w(draw, head[0], f_head)
    tail_w = text_w(draw, tail[0][0], f_tail)
    if len(tail) > 1:
        tail_w += text_w(draw, tail[1][0], f_tail_b)
    total = lead_w + 3 + head_w + 6 + tail_w
    if total > col_w - 4:
        raise ValueError(f"ALSO {row['n']} row overflows: "
                         f"{total:.0f}px > {col_w - 4}px")
    draw.text((x, y), lead[0], font=f_lead, fill=lead[1])
    draw.text((x + lead_w + 3, y), head[0], font=f_head, fill=INK)
    tx = x + col_w - tail_w
    draw.text((tx, y), tail[0][0], font=f_tail, fill=tail[0][1])
    if len(tail) > 1:
        draw.text((tx + text_w(draw, tail[0][0], f_tail), y),
                  tail[1][0], font=f_tail_b, fill=INK)


def draw_also(draw):
    f_head = load_font(SANS_B, SIZE_ALSO_HEADER)
    draw.text((ALSO_X, MAP_Y + ALSO_HEADER_DY), ALSO_HEADER,
              font=f_head, fill=NAVY)
    f_note = load_font(SANS_B, SIZE_ALSO_NOTE)
    draw.text((1014 - text_w(draw, ALSO_NOTE, f_note),
               MAP_Y + ALSO_NOTE_DY), ALSO_NOTE, font=f_note, fill=INK)
    counters = [0, 0]
    for row in ALSO:
        col = also_column(row["n"])
        x = ALSO_COL_X[col]
        y = MAP_Y + ALSO_COL_DYS[col][counters[col]]
        draw_also_row(draw, row, x, y, ALSO_COL_W[col])
        counters[col] += 1


def draw_bottom(draw):
    """Bottom strip (62px): DATE CHECK two lines over the
    two-line legend at 12.5px (PLAN v16 section 3.4). The
    timeline lives in the numbers strip. DATE CHECK keeps
    its text word for word, so the Wednesday Kyiv toll
    stays isolated here."""
    draw.rectangle([MARGIN, BOTTOM_Y, 1013, BOTTOM_Y + BOTTOM_H - 1],
                   fill=WHITE, outline=RULE, width=1)
    draw.rectangle([MARGIN, BOTTOM_Y, MARGIN + 3,
                    BOTTOM_Y + BOTTOM_H - 1], fill=RED)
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
    # Three heroes side by side: Kyiv, Climate, Delhi. The
    # hierarchy is read from scene and headline size; there
    # are no tier band labels.
    for i, p in enumerate(PANELS[0:3]):
        draw_card(img, d, p, HERO_X[i], HERO_Y, "hero")
    # Medium rows 4x2: Kim, Nepal, Riyadh, Huang /
    # Clipper, Gaza, Seoul, Haiti.
    for i, p in enumerate(PANELS[3:7]):
        draw_card(img, d, p, MED_X[i], MED1_Y, "medium")
    for i, p in enumerate(PANELS[7:11]):
        draw_card(img, d, p, MED_X[i], MED2_Y, "medium")
    # Wide side-by-side cards: East China Sea, Mauritania.
    for i, p in enumerate(PANELS[11:13]):
        draw_card(img, d, p, WIDE_X[i], WIDE_Y, "wide")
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
