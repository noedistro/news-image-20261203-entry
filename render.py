#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v14).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v14 (4 Dec 2026): big-change iteration executing PLAN v14 as
locked by Session B, answering the duel loss of v13 (0 wins,
3 losses, margin 3 on every answered proxy call) whose three
verdicts agreed on criteria 3 (reads) and 5 (craft): the
rivals showed a clear three-tier hierarchy, wider-feeling
heroes and better small-scale legibility against our denser,
more cramped grid. The story data keeps v13's 31 stories and
10 regions with every verified fact correction K-1..K-18
intact and no new facts. What changes is geometry and
hierarchy only: three labelled tiers (LEAD STORIES 3 heroes
327/326/327x242 scene 102 headline 28; MORE TOP STORIES 8
mediums 242/243x162 scene 54 headline 22 in 4x2; ALSO
PICTURED 2 wide banners 495x100 scene 40), kickers moved
below the scene, a numbered region circle in every scene,
one wide semantic silhouette per medium/wide scene, 18
one-line ALSO rows in two columns, pins 1-13 at R7.5, the
timeline inside the numbers strip, and two visual fixes
(the Kyiv car is now bright CREAM on a SHADE road, contrast
9.57; the Delhi chart fills the right third, 25.7%).
Scenes stay full-bleed on separate layers pasted into the
card, with one border per tier drawn after the scene,
unit-labelled badges kept out of a measured pill zone, and
ten region colours coordinated across kickers, numeral
circles, scene accents and ALSO lead numbers. Every printed
number is allowlisted in NUMBER_SOURCES; text that does not
fit its measured budget raises instead of being silently
truncated (wrap_strict).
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
# kicker number+region, the scene numeral circle, one
# accent element per scene, and the ALSO lead number. Map
# pins stay red for every region.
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

# Type sizes (PLAN v14 section 2.6 locked; tests assert exact).
SIZE_DATE = 46
SIZE_SUBLINE = 12.5
SIZE_MASTHEAD_BADGE = 13
SIZE_NUM = 27
SIZE_STRIP_TITLE = 12
SIZE_STAT_COMBINED = 10.5
SIZE_KICKER_HERO = 12.5
SIZE_KICKER_MED = 12
SIZE_KICKER_WIDE = 11.5
SIZE_HERO_HEAD = 28
SIZE_PANEL_HEAD = 22
SIZE_WIDE_HEAD = 22
SIZE_FACT_HERO = 14.5
SIZE_FACT = 13.5
SIZE_WIDE_FACT = 14
SIZE_WHY = 14.5
SIZE_BADGE_HERO = 20
SIZE_BADGE_MED = 14
SIZE_BADGE_WIDE = 13
SIZE_PILL_HERO = 11.5
SIZE_PILL_MED = 11
SIZE_PILL_WIDE = 11
SIZE_ALSO_HEADER = 12.5
SIZE_ALSO_LEAD = 11
SIZE_ALSO_HEAD = 10.5
SIZE_ALSO_TAIL = 10
SIZE_TIMELINE = 12.5
SIZE_DATECHECK = 12.5
SIZE_LEGEND = 11.5
SIZE_REGION_LINE = 11
SIZE_PIN = 9.5
SIZE_MAP_TITLE = 12
SIZE_MAP_NOTE = 10.5
SIZE_CHART_LABEL = 11
SIZE_CHART_VALUE = 24
SIZE_SCENE_LABEL = 11
SIZE_TIER_LABEL = 12
SIZE_NUMERAL_HERO = 14
SIZE_NUMERAL_MED = 12


def load_font(path, size):
    return ImageFont.truetype(path, size)


# Layout (PLAN v14 sections 2.3-2.4, Session B locked pixel
# budget: zones 58+50+254+162+162+100+132+58 plus gaps
# 4+2+16+4+14+4+4 = 1024). Content x=12..1012 (1000px),
# column gap 10, card PAD 9. Heroes 327/326/327 (text
# 309/308/309), mediums 242/243 (text 224/225) in 4x2, wide
# banners 495 (text 477). Scenes are full-bleed at card top.
MARGIN = 12
PAD = 9
COL_GAP = 10
HERO_W_LIST = [327, 326, 327]
HERO_TEXT_W_LIST = [309, 308, 309]
HERO_X = [12, 349, 685]
MED_W_LIST = [242, 243, 242, 243]
MED_TEXT_W_LIST = [224, 225, 224, 225]
MED_X = [12, 264, 517, 769]
WIDE_W = 495
WIDE_TEXT_W = 477
WIDE_X = [12, 517]
MASTHEAD_H = 58
STRIP_Y = 62
STRIP_H = 50
HERO_ZONE_Y = 114
HERO_Y = 126
HERO_H = 242
MED1_Y = 384
MED2_Y = 550
MED_H = 162
WIDE_Y = 726
WIDE_H = 100
MAP_Y = 830
MAP_H = 132
MAP_W = 248
MAP_INNER_W = 220
MAP_INNER_H = 80
MAP_INNER_DX = 14
MAP_INNER_DY = 14
PIN_R = 7.5
ALSO_X = 270
ALSO_W = 742
ALSO_COL_X = [270, 646]
ALSO_COL_W = [366, 366]
BOTTOM_Y = 966
BOTTOM_H = 58
BOTTOM_TEXT_X = 24
BOTTOM_TEXT_W = 976

# Tier labels (PLAN v14 section 2.2): (text, band y, band h).
TIER_LABELS = [("LEAD STORIES", 114, 12),
               ("MORE TOP STORIES", 368, 16),
               ("ALSO PICTURED", 712, 14)]

# Card-internal geometry (PLAN v14 section 2.5; offsets are
# draw offsets whose ink boxes Session B measured with
# Pillow; every inter-block ink gap is 2px).
HERO_SCENE_DY = 0
HERO_SCENE_H = 102
HERO_KICKER_DY = 99
HERO_HEAD_DY = 107
HERO_HEAD_STEP = 30
HERO_FACT_DY = 171
HERO_FACT_STEP = 16
HERO_WHY_DY = 203
HERO_PIL_Y = 224
MED_SCENE_DY = 0
MED_SCENE_H = 54
MED_KICKER_DY = 52
# Re-measured at build: the J descender in panel 4's kicker
# (TIANJIN) reaches ink y68, one pixel into the PLAN head
# ink top 67 at HEAD_DY 60. Head and fact shift +2 and the
# fact pitch tightens to 15, restoring every ink gap to
# >= 1px (kicker 68 -> head 69 -> fact 116 -> pill 146).
MED_HEAD_DY = 62
MED_HEAD_STEP = 24
MED_FACT_DY = 112
MED_FACT_STEP = 15
MED_PIL_Y = 146
WIDE_SCENE_DY = 0
WIDE_SCENE_H = 40
# Re-measured at build: panel 12's headline descenders
# (patrols/Tokyo) reach ink y75 at HEAD_DY 46, three pixels
# into the fact ink top 72. The wide stack needs 102px for
# 1px gaps everywhere plus a white row above the card
# border (scene 40 + kicker 9 + head 22 + fact 14 + pill
# 13 + 4 gaps + clearance); the pill compacts to 10px with
# vertically centred text, giving kicker 41..50 -> head
# 51..73 -> fact 74..88 -> pill 88..98 -> white row 98 ->
# border 99. The fact-to-pill step has zero empty rows
# (fact ink ends row 87, pill starts row 88) but no shared
# pixel row; every other gap keeps an empty row.
WIDE_KICKER_DY = 37
WIDE_HEAD_DY = 44
WIDE_FACT_DY = 70
WIDE_PIL_Y = 88
HEAD_1LINE_OFFSETS = {"hero": 15, "medium": 12, "wide": 0}
FACT_1LINE_OFFSETS = {"hero": 8, "medium": 8, "wide": 0}
PILL_H = 15
PILL_H_WIDE = 10
PILL_CHROME = 27
BADGE_PILL_H_HERO = 23
BADGE_PILL_H_MED = 19
BADGE_PILL_H_WIDE = 17
BADGE_PILL_INSET = 6
HERO_CIRCLE = (6, 6, 26)
MED_CIRCLE = (6, 6, 20)

# Locked chrome ink offsets (PLAN v14 section 2.5).
DATE_DY = -16
SUBLINE_DY = 39
BADGE_X0 = 818
BADGE_X1 = 1012
BADGE_Y0 = 6
BADGE_Y1 = 52
BADGE_LINE1_CY = 20
BADGE_LINE2_CY = 38
MASTHEAD_RULE_Y = 56
STRIP_TITLE_X = 12
STRIP_TITLE_DYS = (2, 18)
STAT_NUM_DY = -8
STAT_COMBINED_DY = 19
TIMELINE_DY = 30
STRIP_RULE_DY = 49
MAP_TITLE_DY = -2
MAP_NOTE_DY = 96
MAP_BADGE_CY_DY = 118
MAP_BADGE_TEXT_DY = 110
ALSO_HEADER_DY = -5
ALSO_REGION_DY = 9
ALSO_ROW_DY0 = 19
ALSO_PITCH = 12
DATECHECK_DYS = (-3, 11)
LEGEND_DYS = (26, 40)

# File-size discipline (PLAN v14 section 6.2): MEDIANCUT
# without dither; the colour count is the smallest of
# 64 -> 56 -> 48 that meets the target with clean sheets.
# Self-fail past the line instead of shrinking type; file
# size is also the exact-tie break (RULES.txt Ranking).
QUANT_COLORS = 48
SIZE_TARGET = 110000
SIZE_SELF_FAIL = 180000

TITLE = ("31 stories · 10 regions · 13 panels · 3 heroes · "
         "Kyiv 5 Thu · Nov +2.05°C · Delhi 177–65 · 3 Dec 2026")

# Panel stories 1-13 (PLAN v14 section 5; wording copied
# exactly from v13, only panel 12's kicker_place returns to
# the full "EAST CHINA SEA" the wide text width now fits).
# Tiers: 1-3 heroes, 4-11 mediums, 12-13 wide banners.
# peg: TODAY = happened / first reported Thu 3 Dec 2026;
# UPDATE = older story with a named Thu development. chip:
# CONFIRMED / REPORTED / CLAIM. why: the three heroes only.
# badge: unit-labelled scene badge (a bare number badge is
# forbidden: it could be misread as a score).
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
         kicker_place="EAST CHINA SEA",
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

# ALSO stories 14-31 (PLAN v14 section 5): column 1 is the
# TODAY block 14-22, column 2 the UPDATE block 23-31, each
# row one line (number, place-region, headline, source).
# Wording is v13's. A row without a status word is
# CONFIRMED (defined in the legend).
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

# The five Thursday-in-Numbers statistics (kept through
# v12-v13), each from NUMBER_SOURCES, in locked cells
# (x, width) sized for NUM 27 over one combined
# "LABEL · SRC" line (PLAN v14 section 2.5).
STATS = [
    dict(num="5", label="KYIV DEAD THU", src="REUTERS", x=120, w=139),
    dict(num="+2.05°C", label="NOVEMBER, PRELIM", src="AP",
         x=283, w=131),
    dict(num="177–65", label="DELHI VOTE", src="BUSINESSLINE",
         x=438, w=149),
    dict(num="3,915", label="NEPAL DECLARED", src="REUTERS",
         x=611, w=149),
    dict(num="20:14 UTC", label="CLIPPER", src="NASA", x=784, w=135),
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
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3; "
         "region count; 3 heroes in the submit title",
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

# Map pins: (x fraction, y fraction, kind) on the 220x80
# inner area, following the panel numbering. Pin 2 (the
# November record) is a GLOBAL badge; pin 8 is the Clipper
# flyby west of Africa. Pins 5/9/11/13 carry the Session B
# shifts that keep every pair at least 16.5px apart at
# radius 7.5 (measured minimum 17.18px, pins 3-5).
PINS = {
    1: (0.555, 0.15, "geo"),    # Kyiv
    2: (0.0, 0.0, "badge"),     # November: global record
    3: (0.675, 0.47, "geo"),    # Delhi
    4: (0.795, 0.20, "geo"),    # Tianjin
    5: (0.75, 0.41, "geo"),     # Nepal
    6: (0.585, 0.54, "geo"),    # Riyadh
    7: (0.225, 0.30, "geo"),    # Washington
    8: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    9: (0.535, 0.365, "geo"),   # Gaza
    10: (0.875, 0.28, "geo"),   # Seoul
    11: (0.265, 0.49, "geo"),   # Haiti
    12: (0.83, 0.46, "geo"),    # East China Sea
    13: (0.42, 0.34, "geo"),    # Mauritania
}

# Honest charts (PLAN v14 sections 4.2-4.3): geometry lives
# in data constants so the tests can verify proportionality
# without reading pixels. Zero-baseline linear scales only;
# every chart number is in NUMBER_SOURCES. Chart plots stay
# out of the badge pill zone (gauge plot ends x252 under a
# pill that starts y6 and ends y29, rail at y54; Delhi bars
# start y44; Nepal bar y36 clears its pill bottom 25).
CLIMATE_GAUGE = dict(scale_max=2.5, threshold=2.00, value=2.05,
                     plot_x=12, plot_w=240,
                     rail=(12, 54, 240, 16), fill=(13, 55, 196, 14),
                     tick=(204, 50, 4, 26),
                     value_label="+2.05°C",
                     threshold_label="2.00 threshold",
                     baseline_label="°C vs 1850–1900",
                     zero_label="0", max_label="2.5")
DELHI_CHART = dict(values=(177, 65), plot_x=92, plot_w=228,
                   axis=(92, 42, 4, 56), bar177_y=44, bar65_y=72,
                   bar_h=24, labels=("177", "65"))
NEPAL_BAR = dict(parts=(3292, 623), total=3915, plot_x=8,
                 plot_w=226, bar_y=36, bar_h=14,
                 labels=("3,292", "623"))

# Every text string drawn inside a scene or chart, for the number
# allowlist. Scene badges are audited from the panel data.
CHART_TEXTS = [CLIMATE_GAUGE["value_label"],
               CLIMATE_GAUGE["threshold_label"],
               CLIMATE_GAUGE["baseline_label"],
               CLIMATE_GAUGE["zero_label"], CLIMATE_GAUGE["max_label"],
               DELHI_CHART["labels"][0], DELHI_CHART["labels"][1],
               NEPAL_BAR["labels"][0], NEPAL_BAR["labels"][1]]

# Scene element spec (PLAN v14 section 4, Session B
# geometry): each scene lists its counted elements as dicts
# with a bbox (dx, dy, w, h) inside the scene box, the
# element colour, an accent flag (region colour), a band
# flag (terrain reaching a scene edge), and the thinnest
# stroke used (>= 4px). Scene texts carry their ink bbox,
# colour, size and background for the contrast audit.
# bg_colors lists the structural colours allowed inside the
# badge pill rect and the numeral circle rect (both
# expanded 2px, verified per pixel); pill_rect is the
# locked badge pill (x, y, w, h) from the measured badge
# width; circle_rect is the numeral circle (6,6,26,26) on
# heroes and (6,6,20,20) on medium/wide cards.
# Counted-element geometry in the drawing code is read from
# these specs, not from duplicate literals. Three locked
# bboxes were re-measured at build so the strict zone test
# holds with the numeral circle present (PLAN section 4
# zone rule vs section 4.1-4.4 bboxes): the climate value
# text sits at x40 (clear of the circle rect), the Nepal
# house at x30, and the Delhi dome arc is clipped out of
# the circle rect; the ECS distant ship sits at y26 (clear
# of its pill rect). Element counts and silhouettes are
# unchanged.
def _el(name, bbox, color, accent=False, band=False, stroke=4):
    return dict(name=name, bbox=bbox, color=color, accent=accent,
                band=band, stroke=stroke)


def _tx(text, bbox, color, size, bg):
    return dict(text=text, bbox=bbox, color=color, size=size, bg=bg)


SCENE_SPECS = {
    "kyiv-hero": dict(
        elements=[
            _el("mall facade + navy roof band", (16, 34, 240, 44),
                NAVY, accent=True),
            _el("roof burst", (160, 32, 64, 34), ORANGE),
            _el("smoke", (96, 8, 64, 18), SMOKE_LT),
            _el("cars on the road", (36, 80, 136, 16), CREAM),
            _el("road band", (0, 78, 327, 24), SHADE, band=True),
        ],
        texts=[_tx("OASIS MALL · OBOLON", (190, 86, 123, 12),
                   WHITE, SIZE_SCENE_LABEL, SHADE)],
        bg_colors=[SKY_DAWN], pill_rect=(230, 6, 91, 23),
        circle_rect=(6, 6, 26, 26)),
    "climate-gauge": dict(
        elements=[
            _el("value text", (40, 10, 87, 24), RED),
            _el("gauge assembly", (12, 36, 240, 54), RED),
            _el("sun with teal ring", (268, 40, 40, 40), TEAL,
                accent=True),
        ],
        texts=[
            _tx("+2.05°C", (40, 10, 87, 24), RED, SIZE_CHART_VALUE,
                CREAM),
            _tx("2.00 threshold", (165, 36, 78, 12), DARK,
                SIZE_CHART_LABEL, CREAM),
            _tx("0", (12, 74, 8, 12), DARK, SIZE_CHART_LABEL, CREAM),
            _tx("2.5", (234, 74, 18, 12), DARK, SIZE_CHART_LABEL,
                CREAM),
            _tx("°C vs 1850–1900", (90, 74, 85, 12), MUTED,
                SIZE_CHART_LABEL, CREAM),
        ],
        bg_colors=[CREAM], pill_rect=(240, 6, 80, 23),
        circle_rect=(6, 6, 26, 26)),
    "delhi-bars": dict(
        elements=[
            _el("parliament dome building", (6, 24, 80, 44), BROWN),
            _el("flag", (44, 8, 30, 16), S_ASIA_C, accent=True),
            _el("bar 177", (92, 44, 228, 24), NAVY),
            _el("bar 65", (92, 72, 84, 24), S_ASIA_C, accent=True),
            _el("sun", (166, 8, 34, 34), GOLD),
        ],
        texts=[
            _tx("177", (96, 50, 20, 12), WHITE, SIZE_CHART_LABEL,
                NAVY),
            _tx("65", (180, 78, 14, 12), INK, SIZE_CHART_LABEL,
                MAPBG),
        ],
        bg_colors=[MAPBG], pill_rect=(234, 6, 87, 23),
        circle_rect=(6, 6, 26, 26)),
    "kim-train": dict(
        elements=[
            _el("train with red stripe", (28, 30, 196, 18), RED,
                accent=True),
            _el("station sign", (196, 28, 36, 20), SHADE),
            _el("rail band", (0, 48, 242, 6), DARK, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(139, 6, 97, 19),
        circle_rect=(6, 6, 20, 20)),
    "nepal-flood": dict(
        elements=[
            _el("house with region roof", (30, 12, 38, 24), S_ASIA_C,
                accent=True),
            _el("hill", (8, 28, 180, 8), SKY_DAWN),
            _el("composition bar", (8, 36, 226, 14), NAVY),
        ],
        texts=[
            _tx("3,292", (89, 38, 28, 12), WHITE, SIZE_CHART_LABEL,
                NAVY),
            _tx("623", (207, 38, 19, 12), INK, SIZE_CHART_LABEL,
                GOLD),
        ],
        bg_colors=[SKY], pill_rect=(105, 6, 132, 19),
        circle_rect=(6, 6, 20, 20)),
    "riyadh-tower": dict(
        elements=[
            _el("skyline band", (0, 44, 242, 10), BROWN,
                accent=True, band=True),
            _el("tower", (96, 28, 50, 22), CREAM),
            _el("burst", (40, 30, 44, 18), ORANGE),
            _el("moon", (32, 6, 30, 20), GOLD_LT),
        ],
        texts=[], bg_colors=[SKY_DAWN], pill_rect=(166, 6, 70, 19),
        circle_rect=(6, 6, 20, 20)),
    "huang-chip": dict(
        elements=[
            _el("senate building", (28, 28, 152, 22), SHADE),
            _el("chip", (186, 30, 44, 20), SEA, accent=True),
            # Re-measured at build: the PLAN bbox (170,44,58,8)
            # ends 2px from the scene foot, inside the 4px
            # edge rule; the trace now runs to the right edge
            # as a band (170,44,73,8).
            _el("circuit trace", (170, 44, 73, 8), GOLD, band=True),
        ],
        texts=[_tx("SENATE", (84, 38, 41, 12), WHITE,
                   SIZE_SCENE_LABEL, SHADE)],
        bg_colors=[CREAM], pill_rect=(175, 6, 62, 19),
        circle_rect=(6, 6, 20, 20)),
    "clipper-earth": dict(
        elements=[
            _el("orbit arc", (28, 24, 170, 26), TEAL, accent=True),
            _el("earth disc", (34, 32, 40, 18), SEA),
            _el("spacecraft", (120, 30, 90, 16), NAVY),
            _el("jupiter", (206, 34, 30, 14), SAND),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(149, 6, 87, 19),
        circle_rect=(6, 6, 20, 20)),
    "gaza-tents": dict(
        elements=[
            _el("tent row with brown doors", (28, 28, 186, 20), BROWN,
                accent=True),
            _el("rain", (30, 8, 80, 18), SEA_LT),
            _el("water band", (0, 48, 243, 6), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(118, 6, 119, 19),
        circle_rect=(6, 6, 20, 20)),
    "seoul-court": dict(
        elements=[
            _el("courthouse", (28, 28, 170, 22), SHADE),
            _el("flag", (104, 8, 34, 16), RED, accent=True),
            _el("steps", (40, 46, 160, 8), SHADE, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(178, 6, 58, 19),
        circle_rect=(6, 6, 20, 20)),
    "haiti-ship": dict(
        elements=[
            _el("ship", (28, 30, 150, 18), DARK),
            _el("shore headquarters", (186, 28, 44, 22), LATAM_C,
                accent=True),
            _el("sun", (32, 6, 30, 20), GOLD),
            _el("wave band", (0, 48, 243, 6), SEA, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(170, 6, 67, 19),
        circle_rect=(6, 6, 20, 20)),
    "ecs-patrol": dict(
        elements=[
            _el("patrol ship", (40, 10, 320, 26), RED, accent=True),
            _el("distant ship", (380, 26, 60, 10), GREY),
            _el("wake band", (0, 36, 495, 4), SEA_LT, band=True),
        ],
        texts=[], bg_colors=[SKY], pill_rect=(405, 6, 84, 17),
        circle_rect=(6, 6, 20, 20)),
    "mauritania-boat": dict(
        elements=[
            _el("boat", (40, 26, 300, 10), BROWN),
            _el("sail with green stripe", (150, 8, 60, 18), GREEN,
                accent=True),
            _el("shore", (420, 26, 70, 14), SAND, band=True),
        ],
        texts=[], bg_colors=[SKY_DAWN], pill_rect=(387, 6, 102, 17),
        circle_rect=(6, 6, 20, 20)),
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


def also_column(n):
    """ALSO column index for a story number: 14-22, 23-31."""
    return 0 if n <= 22 else 1


def kicker_segments(p):
    """Kicker as (text, colour) segments: number+region in the
    region colour, place in INK (PLAN v14 section 4)."""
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
    """Draw one scene on its own (w, h) layer (PLAN v14
    section 4). Counted-element geometry is read from
    SCENE_SPECS; decorations below the element floor are
    drawn inside the same boxes. The layer is pasted onto
    the page by draw_card, so nothing can overflow the scene
    box. The badge pill rect and the numeral circle rect
    (each expanded 2px) carry only bg_colors ink. An
    unknown key draws a plain grey box."""
    spec = SCENE_SPECS.get(key)
    if spec is None:
        layer = Image.new("RGB", (w, h), GREY)
        return layer
    layer = Image.new("RGB", (w, h), spec["bg_colors"][0])
    d = ImageDraw.Draw(layer)
    if key == "kyiv-hero":
        # Struck mall at dawn: cream facade with a navy roof
        # band and a lit window grid, a burst on the roof,
        # smoke left of the badge pill, and two bright CREAM
        # cars with gold roofs on a SHADE road (the v13
        # dark-on-dark car, contrast 1.00, is now 9.57).
        _rect(d, _bbox(spec, "road band"), fill=SHADE)
        fx, fy, fw, fh = _bbox(spec, "mall facade + navy roof band")
        _rect(d, (fx, fy, fw, fh), fill=CREAM, outline=DARK, width=1)
        _rect(d, (fx, fy, fw, 8), fill=NAVY)
        for i in range(8):
            wx = fx + 14 + i * 28
            fill = DARK if i in (2, 6) else GOLD_LT
            d.rectangle([wx, fy + 16, wx + 17, fy + 29], fill=fill)
        bx, by, bw, bh = _bbox(spec, "roof burst")
        draw_burst_wide(d, bx + bw // 2, by + bh // 2, bw // 2, bh // 2)
        sx, sy, sw2, sh2 = _bbox(spec, "smoke")
        d.ellipse([sx, sy + 2, sx + 40, sy + sh2 - 2], fill=SMOKE_LT)
        d.ellipse([sx + 24, sy, sx + sw2 - 1, sy + sh2 - 4],
                  fill=SMOKE_LT)
        cx, cy, cw, ch = _bbox(spec, "cars on the road")
        for car_x in (cx, cx + 84):
            d.rectangle([car_x + 10, cy, car_x + 41, cy + 7],
                        fill=GOLD_LT, outline=DARK, width=1)
            d.rectangle([car_x, cy + 6, car_x + 51, cy + ch - 1],
                        fill=CREAM, outline=DARK, width=2)
            d.rectangle([car_x + 47, cy + 9, car_x + 51, cy + 12],
                        fill=GOLD)
        f_lab = load_font(SANS_B, SIZE_SCENE_LABEL)
        d.text((190, 86), "OASIS MALL · OBOLON", font=f_lab, fill=WHITE)
    elif key == "climate-gauge":
        # Honest horizontal gauge: zero-baseline rail, red fill
        # to 2.05, threshold tick at 2.00 with centred label,
        # axis labels below, value text right of the numeral
        # circle, sun clear of the pill.
        g = CLIMATE_GAUGE
        validate_chart_labels([g["value_label"], g["threshold_label"],
                               g["baseline_label"], g["zero_label"],
                               g["max_label"]])
        f_val = load_font(SANS_B, SIZE_CHART_VALUE)
        d.text((40, 10), g["value_label"], font=f_val, fill=RED)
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
        d.text((132 - text_w(d, base_lab, f_lab) / 2, 74), base_lab,
               font=f_lab, fill=MUTED)
        sun = _bbox(spec, "sun with teal ring")
        d.ellipse([sun[0] + 5, sun[1] + 5, sun[0] + 34, sun[1] + 34],
                  fill=GOLD)
        d.ellipse([sun[0], sun[1], sun[0] + sun[2] - 1,
                   sun[1] + sun[3] - 1], outline=TEAL, width=4)
    elif key == "delhi-bars":
        # Parliament dome (left) + honest zero-baseline vote
        # bars 177 vs 65 filling the right two thirds, sun
        # top-centre, sand ground line under the bars. The
        # dome arc is clipped out of the numeral circle rect.
        chart = DELHI_CHART
        validate_chart_labels(list(chart["labels"]))
        sx, sy, sw2, sh2 = _bbox(spec, "sun")
        d.ellipse([sx, sy, sx + sw2 - 1, sy + sh2 - 1], fill=GOLD)
        d.pieslice([14, 24, 78, 56], 180, 360, fill=BROWN)
        _rect(d, (10, 42, 72, 22), fill=CREAM)
        for i in range(5):
            px = 16 + i * 14
            d.rectangle([px, 46, px + 7, 63], fill=BROWN)
        _rect(d, (6, 64, 80, 4), fill=BROWN)
        fx, fy, fw, fh = _bbox(spec, "flag")
        d.rectangle([fx, fy, fx + 3, fy + fh - 1], fill=DARK)
        d.rectangle([fx + 4, fy, fx + fw - 1, fy + 11], fill=S_ASIA_C)
        d.rectangle([4, 4, 33, 33], fill=MAPBG)
        _rect(d, (92, 97, 228, 4), fill=SAND)
        _rect(d, chart["axis"], fill=DARK)
        f_lab = load_font(SANS_B, SIZE_CHART_LABEL)
        bw177 = bar_w(177, 177, chart["plot_w"])
        d.rectangle([chart["plot_x"], chart["bar177_y"],
                     chart["plot_x"] + bw177 - 1,
                     chart["bar177_y"] + chart["bar_h"] - 1], fill=NAVY)
        d.text((chart["plot_x"] + 4, chart["bar177_y"] + 6),
               chart["labels"][0], font=f_lab, fill=WHITE)
        bw65 = bar_w(65, 177, chart["plot_w"])
        d.rectangle([chart["plot_x"], chart["bar65_y"],
                     chart["plot_x"] + bw65 - 1,
                     chart["bar65_y"] + chart["bar_h"] - 1],
                    fill=S_ASIA_C)
        d.text((chart["plot_x"] + bw65 + 4, chart["bar65_y"] + 6),
               chart["labels"][1], font=f_lab, fill=INK)
    elif key == "kim-train":
        # Departing train panorama: one long train with a red
        # stripe and lit windows on the rail band, station
        # sign at the right end.
        _rect(d, _bbox(spec, "rail band"), fill=DARK)
        tx, ty, tw2, th2 = _bbox(spec, "train with red stripe")
        _rect(d, (tx, ty + 2, tw2, th2 - 2), fill=GREEN, outline=DARK,
              width=1)
        _rect(d, (tx, ty + 8, tw2, 4), fill=RED)
        for i in range(7):
            wx = tx + 10 + i * 27
            d.rectangle([wx, ty + 13, wx + 17, ty + 17], fill=GOLD_LT)
        sx, sy, sw2, sh2 = _bbox(spec, "station sign")
        _rect(d, (sx, sy, sw2, 13), fill=SHADE)
        d.rectangle([sx + 4, sy + 4, sx + sw2 - 5, sy + 7], fill=GOLD_LT)
        d.rectangle([sx + 16, sy + 13, sx + 19, sy + sh2 - 1],
                    fill=SHADE)
    elif key == "nepal-flood":
        # Flooded valley panorama: house with a region-colour
        # roof right of the numeral circle, hill band, then
        # the honest composition bar 3,292 / 623.
        bar = NEPAL_BAR
        validate_chart_labels(list(bar["labels"]))
        d.polygon([(8, 36), (90, 28), (180, 28), (188, 36)],
                  fill=SKY_DAWN)
        d.rectangle([100, 34, 188, 35], fill=SEA_LT)
        hx, hy, hw, hh = _bbox(spec, "house with region roof")
        _rect(d, (hx + 4, hy + 10, 30, 14), fill=CREAM, outline=DARK,
              width=1)
        d.polygon([(hx, hy + 12), (hx + 19, hy), (hx + hw - 1, hy + 12)],
                  fill=S_ASIA_C, outline=DARK, width=1)
        d.rectangle([hx + 16, hy + 16, hx + 23, hy + hh - 1], fill=BROWN)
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
        # Lit tower at night over a skyline band, burst at
        # its left, moon. The one night scene.
        _rect(d, _bbox(spec, "skyline band"), fill=BROWN)
        for bx2, bh2 in ((8, 6), (52, 9), (150, 7), (196, 10), (228, 6)):
            d.rectangle([bx2, 44 - bh2, bx2 + 12, 43], fill=BROWN)
        mx, my, mw, mh = _bbox(spec, "moon")
        d.ellipse([mx, my, mx + mw - 1, my + mh - 1], fill=GOLD_LT)
        bx, by, bw, bh = _bbox(spec, "burst")
        draw_burst_wide(d, bx + bw // 2, by + bh // 2, bw // 2, bh // 2)
        tx, ty, tw2, th2 = _bbox(spec, "tower")
        d.polygon([(tx + 4, ty + th2 - 1), (tx + 12, ty),
                   (tx + 38, ty), (tx + 46, ty + th2 - 1)], fill=CREAM)
        d.rectangle([tx + 16, ty + 5, tx + 23, ty + 10], fill=GOLD_LT)
        d.rectangle([tx + 24, ty + 12, tx + 31, ty + 17], fill=GOLD_LT)
    elif key == "huang-chip":
        # Senate block (left) with its name on the base band,
        # one big pinned chip (right) on a gold circuit trace.
        cx, cy, cw, ch = _bbox(spec, "circuit trace")
        d.rectangle([cx, cy + 4, cx + cw - 1, cy + 7], fill=GOLD)
        d.polygon([(28, 36), (104, 28), (180, 36)], fill=GREY)
        _rect(d, (28, 36, 152, 14), fill=SHADE)
        for i in range(6):
            col_x = 38 + i * 24
            d.rectangle([col_x, 37, col_x + 6, 49], fill=CREAM)
        # Solid patch behind the name so the columns do not
        # stripe through the SENATE text.
        _rect(d, (72, 39, 64, 11), fill=SHADE)
        f_lab = load_font(SANS_B, SIZE_SCENE_LABEL)
        lab = "SENATE"
        d.text((104 - text_w(d, lab, f_lab) / 2, 38), lab, font=f_lab,
               fill=WHITE)
        chx, chy, chw, chh = _bbox(spec, "chip")
        for pin_y in (34, 40, 46):
            d.rectangle([chx - 8, pin_y, chx - 1, pin_y + 3], fill=GOLD)
        _rect(d, (chx, chy, chw, chh), fill=SEA, outline=DARK, width=2)
        _rect(d, (chx + 10, chy + 6, 24, 8), fill=CREAM)
    elif key == "clipper-earth":
        # Spacecraft with solar wings above an Earth disc,
        # teal orbit arc sweeping to the craft (the arc stays
        # at y>=28 right of x147, clear of the badge pill),
        # Jupiter at the right.
        d.line([(28, 48), (48, 32), (85, 24), (125, 28), (165, 38),
                (198, 48)], fill=TEAL, width=4, joint="curve")
        ex, ey, ew, eh = _bbox(spec, "earth disc")
        d.ellipse([ex, ey, ex + ew - 1, ey + eh - 1], fill=SEA)
        d.ellipse([42, 38, 62, 46], fill=GREEN)
        sx, sy, sw2, sh2 = _bbox(spec, "spacecraft")
        d.rectangle([sx, sy + 4, sx + 29, sy + 11], fill=NAVY)
        d.rectangle([sx + 60, sy + 4, sx + sw2 - 1, sy + 11], fill=NAVY)
        _rect(d, (sx + 30, sy, 30, sh2), fill=CREAM, outline=DARK,
              width=1)
        jx, jy, jw, jh = _bbox(spec, "jupiter")
        d.ellipse([jx, jy, jx + jw - 1, jy + jh - 1], fill=SAND)
        d.rectangle([jx + 2, jy + 6, jx + jw - 3, jy + 9], fill=BROWN)
    elif key == "gaza-tents":
        # Three tents in rain over a flood band at their feet.
        _rect(d, _bbox(spec, "water band"), fill=SEA)
        for tx in (28, 90, 152):
            d.polygon([(tx, 48), (tx + 31, 28), (tx + 62, 48)],
                      fill=CREAM, outline=BROWN, width=2)
            d.polygon([(tx + 21, 48), (tx + 31, 36), (tx + 41, 48)],
                      fill=BROWN)
        for rx, ry in ((36, 8), (56, 8), (76, 8), (96, 10)):
            d.line([rx, ry, rx - 6, ry + 16], fill=SEA_LT, width=4)
        d.line([40, 51, 110, 51], fill=SEA_LT, width=4)
    elif key == "seoul-court":
        # Courthouse panorama with pediment, columns, flag
        # and steps.
        fx, fy, fw, fh = _bbox(spec, "flag")
        d.rectangle([fx, fy, fx + 3, fy + fh - 1], fill=DARK)
        d.rectangle([fx + 4, fy, fx + fw - 1, fy + 10], fill=RED)
        d.polygon([(28, 36), (113, 28), (198, 36)], fill=SHADE)
        for i in range(6):
            col_x = 40 + i * 26
            d.rectangle([col_x, 36, col_x + 9, 47], fill=CREAM)
        _rect(d, (28, 44, 170, 6), fill=SHADE)
        _rect(d, (48, 48, 144, 3), fill=SHADE)
        _rect(d, (40, 51, 160, 3), fill=SHADE)
    elif key == "haiti-ship":
        # Patrol ship arriving by sea, shore headquarters at
        # the right, sun and wave band.
        _rect(d, _bbox(spec, "wave band"), fill=SEA)
        sx, sy, sw2, sh2 = _bbox(spec, "sun")
        d.ellipse([sx, sy, sx + sw2 - 1, sy + sh2 - 1], fill=GOLD)
        d.polygon([(28, 40), (178, 40), (166, 48), (40, 48)], fill=DARK)
        _rect(d, (90, 30, 36, 10), fill=WHITE, outline=DARK, width=1)
        d.rectangle([96, 33, 103, 37], fill=NAVY)
        d.rectangle([110, 33, 117, 37], fill=NAVY)
        d.rectangle([106, 24, 109, 29], fill=DARK)
        hx, hy, hw, hh = _bbox(spec, "shore headquarters")
        _rect(d, (hx, hy, hw, 8), fill=LATAM_C)
        _rect(d, (hx + 4, hy + 8, 36, 14), fill=CREAM, outline=DARK,
              width=1)
        d.line([40, 51, 110, 51], fill=WHITE, width=4)
        d.line([150, 51, 220, 51], fill=SEA_LT, width=4)
    elif key == "ecs-patrol":
        # Wide banner: patrol ship with a red stripe, mast
        # and flag, a distant ship, sea and wake band.
        d.rectangle([0, 30, w - 1, 35], fill=SEA)
        _rect(d, _bbox(spec, "wake band"), fill=SEA_LT)
        d.polygon([(380, 30), (440, 30), (432, 36), (388, 36)],
                  fill=GREY)
        _rect(d, (398, 26, 24, 4), fill=GREY)
        d.polygon([(40, 30), (360, 30), (340, 36), (60, 36)], fill=SHADE)
        _rect(d, (60, 32, 280, 3), fill=RED)
        _rect(d, (150, 22, 40, 8), fill=WHITE, outline=DARK, width=1)
        d.rectangle([168, 10, 171, 21], fill=DARK)
        d.rectangle([172, 10, 191, 16], fill=RED)
        d.line([60, 38, 180, 38], fill=WHITE, width=4)
    elif key == "mauritania-boat":
        # Wide banner: sailing boat arriving at a sand shore,
        # muted dawn sky. No human figures.
        d.rectangle([0, 30, w - 1, h - 1], fill=SEA)
        d.polygon([(40, 30), (340, 30), (320, 36), (60, 36)], fill=BROWN)
        d.rectangle([178, 8, 181, 29], fill=DARK)
        d.polygon([(182, 10), (182, 28), (210, 28)], fill=WHITE)
        d.line([184, 16, 202, 26], fill=GREEN, width=4)
        sx, sy, sw2, sh2 = _bbox(spec, "shore")
        _rect(d, (sx, sy, sw2, sh2), fill=SAND)
        d.polygon([(sx, sy + 6), (sx + 35, sy), (sx + sw2 - 1, sy + 6)],
                  fill=SAND)
        d.line([60, 38, 180, 38], fill=SEA_LT, width=4)
    return layer


def draw_scene(img, draw, key, x, y, w, h):
    """Paste one scene layer onto the page at (x, y). The
    layer is exactly the scene box, so the paste is clipped
    by construction. An unknown key pastes a grey box."""
    layer = render_scene_layer(key, w, h)
    img.paste(layer, (x, y))

CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_badge_pill(draw, p, x, scene_y):
    """Unit-labelled badge pill at the scene's top-right
    corner: opaque white pill inset 6px from the scene's top
    and right edges. The pill width is the measured badge
    text plus 20px and must equal the locked SCENE_SPECS
    pill_rect, so scene ink stays out of the pill zone."""
    tier = tier_of(p)
    size = {"hero": SIZE_BADGE_HERO, "medium": SIZE_BADGE_MED,
            "wide": SIZE_BADGE_WIDE}[tier]
    pill_h = {"hero": BADGE_PILL_H_HERO, "medium": BADGE_PILL_H_MED,
              "wide": BADGE_PILL_H_WIDE}[tier]
    scene_w = card_w_of(p)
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


def draw_numeral_circle(draw, p, x, y):
    """Numbered region circle at the scene's top-left corner
    (PLAN v14 section 4): region-colour disc, white outline,
    white numeral. It ties each panel to its map pin."""
    tier = tier_of(p)
    if tier == "hero":
        cx, cy, r = x + 19, y + 19, 13
        f_num = load_font(SANS_B, SIZE_NUMERAL_HERO)
    else:
        cx, cy, r = x + 16, y + 16, 10
        f_num = load_font(SANS_B, SIZE_NUMERAL_MED)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 fill=REGION_COLORS[p["region"]], outline=WHITE, width=2)
    draw.text((cx, cy), str(p["n"]), font=f_num, fill=WHITE, anchor="mm")


def draw_source_pill(draw, p, x, pil_y):
    """Source + status + peg pill at the card foot: chip
    square, source outlet, status word and the full peg word
    (TODAY red, UPDATE navy). Status and peg are printed
    words, never colour alone."""
    tier = tier_of(p)
    size = {"hero": SIZE_PILL_HERO, "medium": SIZE_PILL_MED,
            "wide": SIZE_PILL_WIDE}[tier]
    pill_h = PILL_H_WIDE if tier == "wide" else PILL_H
    text_w_card = text_w_of(p)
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
                            pil_y + pill_h - 1], 7, fill=CREAM,
                           outline=LAND_LINE, width=1)
    if tier == "wide":
        # 10px pill: chip square and text centred vertically.
        cy = pil_y + pill_h / 2
        draw.rectangle([pill_x + 4, cy - 4, pill_x + 11, cy + 3],
                       fill=CHIP_SQUARE[p["chip"]])
        tx = pill_x + 15
        draw.text((tx, cy), p["src"], font=f_src, fill=MUTED,
                  anchor="lm")
        tx += src_w + 4
        draw.text((tx, cy), p["chip"], font=f_b, fill=INK, anchor="lm")
        tx += chip_w + 4
        draw.text((tx, cy), p["peg"], font=f_b,
                  fill=RED if p["peg"] == "TODAY" else NAVY, anchor="lm")
        return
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
    """One story card (PLAN v14 section 2.5): full-bleed
    scene layer at the card top with a unit-labelled badge
    and a numbered region circle, kicker below the scene,
    headline, facts, WHY on the three heroes, source pill
    at the foot. Draw order: white card, pasted scene, the
    single tier border over both (NAVY 2px heroes, RULE 1px
    medium/wide), badge, circle, then text. One-line
    headlines and facts are centred in their two-line zones
    on hero/medium cards; wide banners are one line each.
    Missing data keys raise KeyError: a half-rendered card
    is a build failure, never a quiet blank."""
    tier = tier_of(p)
    w = card_w_of(p)
    text_w_card = text_w_of(p)
    scene_h = scene_h_of(p)
    if tier == "hero":
        h = HERO_H
        kicker_dy, kicker_size = HERO_KICKER_DY, SIZE_KICKER_HERO
        head_dy, head_step, head_size = (HERO_HEAD_DY, HERO_HEAD_STEP,
                                         SIZE_HERO_HEAD)
        fact_dy, fact_step, fact_size = (HERO_FACT_DY, HERO_FACT_STEP,
                                         SIZE_FACT_HERO)
        pil_y = HERO_PIL_Y
        head_max = fact_max = 2
    elif tier == "medium":
        h = MED_H
        kicker_dy, kicker_size = MED_KICKER_DY, SIZE_KICKER_MED
        head_dy, head_step, head_size = (MED_HEAD_DY, MED_HEAD_STEP,
                                         SIZE_PANEL_HEAD)
        fact_dy, fact_step, fact_size = (MED_FACT_DY, MED_FACT_STEP,
                                         SIZE_FACT)
        pil_y = MED_PIL_Y
        head_max = fact_max = 2
    else:
        h = WIDE_H
        kicker_dy, kicker_size = WIDE_KICKER_DY, SIZE_KICKER_WIDE
        head_dy, head_step, head_size = WIDE_HEAD_DY, 0, SIZE_WIDE_HEAD
        fact_dy, fact_step, fact_size = WIDE_FACT_DY, 0, SIZE_WIDE_FACT
        pil_y = WIDE_PIL_Y
        head_max = fact_max = 1
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=WHITE)
    draw_scene(img, draw, p["scene"], x, y, w, scene_h)
    if tier == "hero":
        draw.rectangle([x, y, x + w - 1, y + h - 1], outline=NAVY, width=2)
    else:
        draw.rectangle([x, y, x + w - 1, y + h - 1], outline=RULE, width=1)
    draw_badge_pill(draw, p, x, y)
    draw_numeral_circle(draw, p, x, y)
    f_kicker = load_font(SANS_B, kicker_size)
    tx = x + PAD
    for text, colour in kicker_segments(p):
        draw.text((tx, y + kicker_dy), text, font=f_kicker, fill=colour)
        tx += text_w(draw, text, f_kicker)
    if tx - (x + PAD) > text_w_card:
        raise ValueError(f"panel {p['n']} kicker overflows")
    f_head = load_font(SERIF_B, head_size)
    head_lines = wrap_strict(draw, p["head"], f_head, text_w_card,
                             head_max)
    ty = y + head_dy + (HEAD_1LINE_OFFSETS[tier]
                        if len(head_lines) == 1 else 0)
    for line in head_lines:
        draw.text((x + PAD, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, fact_size)
    fact_lines = wrap_strict(draw, p["facts"], f_fact, text_w_card,
                             fact_max)
    fy = y + fact_dy + (FACT_1LINE_OFFSETS[tier]
                        if len(fact_lines) == 1 else 0)
    for line in fact_lines:
        draw.text((x + PAD, fy), line, font=f_fact, fill=INK)
        fy += fact_step
    if p["why"]:
        f_why = load_font(SANS_SB, SIZE_WHY)
        for line in wrap_strict(draw, p["why"], f_why, text_w_card, 1):
            draw.text((x + PAD, y + HERO_WHY_DY), line, font=f_why,
                      fill=NAVY)
    draw_source_pill(draw, p, x, y + pil_y)


def draw_tier_label(draw, text, band_y, band_h):
    """Tier label with a rule line (PLAN v14 section 2.2):
    12px bold navy text centred in its band, rule from
    10px after the text to x1012 at the ink midline."""
    f_lab = load_font(SANS_B, SIZE_TIER_LABEL)
    box = draw.textbbox((0, 0), text, font=f_lab)
    ink_h = box[3] - box[1]
    draw_y = band_y + round((band_h - ink_h) / 2) - box[1]
    draw.text((MARGIN, draw_y), text, font=f_lab, fill=NAVY)
    mid_y = draw_y + (box[1] + box[3]) // 2
    rule_x0 = MARGIN + (box[2] - box[0]) + 10
    draw.line([rule_x0, mid_y, 1012, mid_y], fill=RULE, width=1)


def draw_masthead(draw):
    draw.rectangle([0, 0, W - 1, MASTHEAD_H - 1], fill=NAVY)
    f_date = load_font(SERIF_B, SIZE_DATE)
    if MARGIN + text_w(draw, DATE_TEXT, f_date) >= BADGE_X0:
        raise ValueError("masthead date reaches the badge pill")
    draw.text((MARGIN, DATE_DY), DATE_TEXT, font=f_date, fill=WHITE)
    f_sub = load_font(SANS_SB, SIZE_SUBLINE)
    if text_w(draw, SUBLINE, f_sub) > BADGE_X0 - MARGIN:
        raise ValueError("masthead subline reaches the badge pill")
    draw.text((MARGIN, SUBLINE_DY), SUBLINE, font=f_sub, fill=GOLD_LT)
    draw.rectangle([0, MASTHEAD_RULE_Y, W - 1, MASTHEAD_RULE_Y + 1],
                   fill=RED)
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
    """Statistics strip (50px): five sourced statistics, each
    a 27px number over one combined "LABEL · SRC" line, then
    the UTC timeline row (PLAN v14 section 2.5)."""
    f_title = load_font(SANS_B, SIZE_STRIP_TITLE)
    for line, dy in zip(STRIP_TITLE_LINES, STRIP_TITLE_DYS):
        draw.text((STRIP_TITLE_X, STRIP_Y + dy), line, font=f_title,
                  fill=NAVY)
    f_num = load_font(SANS_B, SIZE_NUM)
    f_comb = load_font(SANS_SB, SIZE_STAT_COMBINED)
    for s in STATS:
        combined = f"{s['label']} · {s['src']}"
        need = max(text_w(draw, s["num"], f_num),
                   text_w(draw, combined, f_comb))
        if need > s["w"]:
            raise ValueError(f"stat {s['num']} needs {need:.0f}px "
                             f"> cell {s['w']}px")
        draw.text((s["x"], STRIP_Y + STAT_NUM_DY), s["num"], font=f_num,
                  fill=NAVY)
        draw.text((s["x"], STRIP_Y + STAT_COMBINED_DY), combined,
                  font=f_comb, fill=INK)
    f_tl = load_font(SANS_SB, SIZE_TIMELINE)
    if text_w(draw, TIMELINE, f_tl) > 1000:
        raise ValueError("timeline wider than the strip")
    draw.text((MARGIN, STRIP_Y + TIMELINE_DY), TIMELINE, font=f_tl,
              fill=INK)
    draw.line([MARGIN, STRIP_Y + STRIP_RULE_DY, 1012,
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
                     fill=RED, outline=WHITE, width=1)
        draw.text((cx, cy), str(n), font=f_pin, fill=WHITE, anchor="mm")
    f_note = load_font(SANS_SB, SIZE_MAP_NOTE)
    if text_w(draw, MAP_NOTE1, f_note) > MAP_INNER_W:
        raise ValueError("map note wider than the map")
    draw.text((x + 14, y + MAP_NOTE_DY), MAP_NOTE1, font=f_note,
              fill=INK)
    badge_n = str([n for n, p in PINS.items() if p[2] == "badge"][0])
    bcx, bcy = x + 21, y + MAP_BADGE_CY_DY
    draw.ellipse([bcx - 7.5, bcy - 7.5, bcx + 7.5, bcy + 7.5], fill=RED,
                 outline=WHITE, width=1)
    draw.text((bcx, bcy), badge_n, font=f_pin, fill=WHITE, anchor="mm")
    if 40 + text_w(draw, MAP_BADGE_TEXT, f_note) > 234:
        raise ValueError("map badge text wider than its slot")
    draw.text((x + 40, y + MAP_BADGE_TEXT_DY), MAP_BADGE_TEXT,
              font=f_note, fill=INK)


def draw_also_row(draw, row, x, y, col_w):
    """One one-line ALSO row (PLAN v14 section 4.5): number
    in the region colour, place-region, headline, then the
    source (plus the status chip when not CONFIRMED), with
    6px segment gaps. Overflow is a build failure."""
    f_lead = load_font(SANS_B, SIZE_ALSO_LEAD)
    f_head = load_font(SANS_SB, SIZE_ALSO_HEAD)
    f_tail = load_font(SANS_SB, SIZE_ALSO_TAIL)
    f_tail_b = load_font(SANS_B, SIZE_ALSO_TAIL)
    lead_w = sum(text_w(draw, t, f_lead)
                 for t, _c in also_lead_segments(row))
    head_w = text_w(draw, row["head"], f_head)
    tail_w = text_w(draw, row["src"], f_tail)
    if row["chip"] != "CONFIRMED":
        tail_w += text_w(draw, " " + row["chip"], f_tail_b)
    total = lead_w + 6 + head_w + 6 + tail_w
    if total > col_w:
        raise ValueError(f"ALSO {row['n']} row overflows: "
                         f"{total:.0f}px > {col_w}px")
    tx = x
    for text, colour in also_lead_segments(row):
        draw.text((tx, y), text, font=f_lead, fill=colour)
        tx += text_w(draw, text, f_lead)
    tx += 6
    draw.text((tx, y), row["head"], font=f_head, fill=INK)
    tx += head_w + 6
    draw.text((tx, y), row["src"], font=f_tail, fill=MUTED)
    if row["chip"] != "CONFIRMED":
        draw.text((tx + text_w(draw, row["src"], f_tail), y),
                  " " + row["chip"], font=f_tail_b, fill=INK)


def draw_also(draw):
    f_head = load_font(SANS_B, SIZE_ALSO_HEADER)
    draw.text((ALSO_X, MAP_Y + ALSO_HEADER_DY), ALSO_HEADER,
              font=f_head, fill=NAVY)
    f_note = load_font(SANS_B, SIZE_ALSO_TAIL)
    draw.text((1012 - text_w(draw, ALSO_NOTE, f_note),
               MAP_Y + ALSO_HEADER_DY), ALSO_NOTE, font=f_note, fill=INK)
    f_region = load_font(SANS_B, SIZE_REGION_LINE)
    if text_w(draw, REGION_LINE, f_region) > ALSO_W:
        raise ValueError("region line wider than the ALSO header")
    draw.text((ALSO_X, MAP_Y + ALSO_REGION_DY), REGION_LINE,
              font=f_region, fill=NAVY)
    counters = [0, 0]
    for row in ALSO:
        col = also_column(row["n"])
        x = ALSO_COL_X[col]
        y = MAP_Y + ALSO_ROW_DY0 + counters[col] * ALSO_PITCH
        draw_also_row(draw, row, x, y, ALSO_COL_W[col])
        counters[col] += 1


def draw_bottom(draw):
    """Bottom strip (58px): DATE CHECK two lines over the
    two-line legend (PLAN v14 section 2.5). The timeline
    lives in the numbers strip. DATE CHECK keeps the v11
    text word for word, so the Wednesday Kyiv toll stays
    isolated here."""
    draw.rectangle([MARGIN, BOTTOM_Y, 1012, BOTTOM_Y + BOTTOM_H - 1],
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
    draw_tier_label(d, *TIER_LABELS[0])
    # Three heroes side by side: Kyiv, Climate, Delhi.
    for i, p in enumerate(PANELS[0:3]):
        draw_card(img, d, p, HERO_X[i], HERO_Y, "hero")
    draw_tier_label(d, *TIER_LABELS[1])
    # Medium rows 4x2: Kim, Nepal, Riyadh, Huang /
    # Clipper, Gaza, Seoul, Haiti.
    for i, p in enumerate(PANELS[3:7]):
        draw_card(img, d, p, MED_X[i], MED1_Y, "medium")
    for i, p in enumerate(PANELS[7:11]):
        draw_card(img, d, p, MED_X[i], MED2_Y, "medium")
    draw_tier_label(d, *TIER_LABELS[2])
    # Wide banners: East China Sea, Mauritania.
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
