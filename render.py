#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v10).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v10 (4 Dec 2026): big-change rebuild executing PLAN v10 as patched by
Session B (K1-K12), answering the run-1058 judge signal that v9's
geometric icons were "highly abstract ... difficult to interpret at a
glance" while the winner used clear illustrations, charts and
structured story cards. The data is unchanged from v9 (31 stories,
10 regions, freshness-v9 facts, NUMBER_SOURCES plus one new gauge key
"2.00"); the visual language changes: three equal 328x264 lead story
cards with 118px semantic scenes (Kyiv mall + burst + smoke, a
threshold-marked temperature gauge, Delhi dome + honest 177-65 vote
bars), eight 244x184 medium cards with 72px semantic scenes, panels
renumbered by prominence (1 Kyiv, 2 Climate, 3 Delhi, 4 Kim, 5 Nepal,
6 Haiti, 7 Riyadh, 8 Huang, 9 Clipper, 10 Gaza, 11 East China Sea),
map pins following the new numbering (badge 2, Clipper geo pin 9),
and charts drawn only from allowlisted numbers (gauge 2.00/2.05,
Delhi 177/65, Nepal 3292+623=3915). Wednesday's Ukraine toll of 25
stays in DATE CHECK only. Text that does not fit its measured budget
raises instead of being silently truncated (wrap_strict).
"""

import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

# Flat palette (about twenty colours, no gradients) so the quantized
# PNG stays small without dithering the text.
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

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_SB = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

# Type sizes (PLAN v10 section 3.5 floors; tests assert these).
SIZE_DATE = 48
SIZE_SUBTITLE = 16
SIZE_CHIP_NUM = 22
SIZE_CHIP_LABEL = 11
SIZE_STRIP = 14
SIZE_LEAD_HEAD = 26
SIZE_PANEL_HEAD = 21
SIZE_FACT = 13
SIZE_WHY = 12
SIZE_PANEL_STRIP = 11
SIZE_PANEL_FOOTER = 11
SIZE_ALSO = 13
SIZE_ALSO_TAIL = 11
SIZE_DATECHECK = 12
SIZE_FOOTER = 11
SIZE_PIN = 11
SIZE_MAP_TITLE = 12
SIZE_MAP_NOTE = 11


def load_font(path, size):
    return ImageFont.truetype(path, size)


# Layout (PLAN v10 section 3.1, Session B locked pixel budget:
# masthead 92 + strip 32 + lead 264 + gap 4 + medium 184 + gap 4 +
# medium 184 + gap 4 + map/ALSO 192 + gap 4 + DATE CHECK 34 +
# footer 26 = 1024). Lead cards are three equal 328px cards; medium
# cards keep the v9 244px columns; the map stays 248px wide so ALSO
# rows keep their measured 364px columns.
MARGIN = 12
COL_W = 244
COL_GAP = 8
COL_X = [12, 264, 516, 768]
LEAD_W = 328
LEAD_X = [12, 348, 684]
PANEL_TEXT_W = 230
LEAD_TEXT_W = 314
MASTHEAD_H = 92
STRIP_Y = 92
LEAD_Y = 124
LEAD_H = 264
LEAD_SCENE_H = 118
ROW2_Y = 392
ROW3_Y = 580
PANEL_H = 184
MED_SCENE_H = 72
MAP_Y = 768
MAP_H = 192
MAP_W = 248
MAP_INNER_W = 236
MAP_INNER_H = 122
PIN_R = 10
ALSO_X = 272
ALSO_W = 740
ALSO_COL_W = 364
DATECHECK_Y0 = 964
DATECHECK_Y1 = 998
FOOTER_Y0 = 998
FOOTER_Y1 = 1024

# Panel stories 1-11 in v10 prominence order (PLAN section 3.3):
# 1 Kyiv, 2 Climate, 3 Delhi (leads), then 4 Kim, 5 Nepal, 6 Haiti,
# 7 Riyadh, 8 Huang, 9 Clipper, 10 Gaza, 11 East China Sea. Story
# text is the v9 freshness-checked wording; only the numbering and
# the climate WHY (PLAN section 3.1) are new.
# peg: TODAY = happened / first reported Thu 3 Dec 2026;
# UPDATE = older story with a named Thu development.
# chip: CONFIRMED / REPORTED / CLAIM. why: leads only, one line.
PANELS = [
    dict(n=1, region="EUROPE", place="KYIV", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="kyiv",
         head="Kyiv city strikes kill 5 Thu; 36 hurt",
         facts="City: Oasis mall, Obolon hit Thu. "
               "Region: 1 dead, 13 hurt (Fastiv).",
         why="Second straight day of strikes on the capital."),
    dict(n=2, region="GLOBAL", place="CLIMATE", peg="UPDATE",
         chip="REPORTED", src="AP", scene="november",
         head="Nov first past +2°C (Wed data)",
         facts="Preliminary Wed data: +2.05°C vs "
               "1850–1900. Bulletin pending.",
         why="Preliminary Wed data; official bulletin pending."),
    dict(n=3, region="S.ASIA", place="DELHI", peg="TODAY",
         chip="CONFIRMED", src="Hindu BusinessLine", scene="delhi",
         head="Delhi parliament 177–65 Thu",
         facts="Rajya Sabha Thu. Needs 14+ state "
               "ratifications to become law.",
         why="33% women's quota rides on it."),
    dict(n=4, region="E.ASIA", place="TIANJIN", peg="UPDATE",
         chip="CONFIRMED", src="Reuters", scene="kim",
         head="Kim's China visit ends Thu",
         facts="Mao Ning Thu: 'the visit is over'. "
               "Kim left Tianjin Thu after 1–3 Dec visit.",
         why=""),
    dict(n=5, region="S.ASIA", place="NEPAL", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="nepal",
         head="Nepal declares 3,915 Aug dead Thu",
         facts="Thu declaration covers Aug floods. "
               "3,292 Nepalis, 623 foreigners.",
         why=""),
    dict(n=6, region="LATAM", place="HAITI", peg="UPDATE",
         chip="REPORTED", src="Reuters", scene="haiti",
         head="Bukele Thu: Haiti sites secured",
         facts="Power plant, coast HQ secured. "
               "Launched Wed by sea.",
         why=""),
    dict(n=7, region="M.EAST", place="RIYADH", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="riyadh",
         head="Houthi debris hits tower Thu, 4 hurt",
         facts="01:59 Thu local (22:59 GMT Wed). "
               "Injuries light–moderate.",
         why=""),
    dict(n=8, region="N.AMERICA", place="WASHINGTON", peg="TODAY",
         chip="CONFIRMED", src="AP", scene="nvidia",
         head="Huang Thu: chips smuggled to China",
         facts="Senate Thu: denies knowing diversion. "
               "Records since 2023 kept.",
         why=""),
    dict(n=9, region="GLOBAL", place="SPACE", peg="TODAY",
         chip="CONFIRMED", src="NASA", scene="clipper",
         head="Clipper past Earth Thu 20:14 UTC",
         facts="Closest Thu ~3,200 km W of Africa. "
               "Jupiter arrival Apr 2030.",
         why=""),
    dict(n=10, region="M.EAST", place="GAZA", peg="UPDATE",
         chip="CONFIRMED", src="BBC", scene="gaza",
         head="Boy, 5, buried Thu as tents flood",
         facts="Drowned Wed. Committee Thu: "
               "20,000+ tents, 67 sites flooded.",
         why=""),
    dict(n=11, region="E.ASIA", place="EAST CHINA SEA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters", scene="eastchina",
         head="Wed patrols; Tokyo on alert Thu",
         facts="H-6 + 2 Y-9 tracked Wed. "
               "Tokyo Thu: still on alert.",
         why=""),
]

# ALSO stories 12-31: block TODAY 12-21, then dated UPDATE 22-31.
# A row without a status word is CONFIRMED (defined in the footer).
ALSO = [
    dict(n=12, place="SEOUL", region="E.ASIA", peg="TODAY",
         chip="CONFIRMED", src="Reuters",
         head="Ex-first lady 5 yrs upheld Thu"),
    dict(n=13, place="TEHRAN", region="M.EAST", peg="TODAY",
         chip="CLAIM", src="Reuters",
         head="Iran says tanker Thu"),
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
         head="Game 8 drawn Thu; 5-3 lead"),
    dict(n=22, place="MAURITANIA", region="AFRICA", peg="UPDATE",
         chip="REPORTED", src="IOM",
         head="Boat: 100+ feared 28 Nov"),
    dict(n=23, place="JERUSALEM", region="M.EAST", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="6 break ranks Thu; Eisenkot up"),
    dict(n=24, place="WASHINGTON", region="N.AMERICA", peg="UPDATE",
         chip="CONFIRMED", src="AP",
         head="Hasan execution Sat; appeal Thu"),
    dict(n=25, place="SUDAN", region="GLOBAL", peg="UPDATE",
         chip="CONFIRMED", src="UN News",
         head="Famine 'flashing red' Wed"),
    dict(n=26, place="WASHINGTON", region="N.AMERICA", peg="UPDATE",
         chip="CONFIRMED", src="NPR",
         head="Epstein bill to Trump Wed"),
    dict(n=27, place="BUKA (PNG)", region="OCEANIA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="Toroama vows on; Wed 81-25"),
    dict(n=28, place="WARSAW", region="EUROPE", peg="UPDATE",
         chip="REPORTED", src="Reuters",
         head="Kremlin warns Thu"),
    dict(n=29, place="ABUJA", region="AFRICA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="Nigeria raids 1-2 Dec; toll?"),
    dict(n=30, place="BANGKOK", region="SE.ASIA", peg="UPDATE",
         chip="CONFIRMED", src="Reuters",
         head="Wed: Thaksin acquittal stands"),
    dict(n=31, place="SYDNEY", region="OCEANIA", peg="UPDATE",
         chip="CONFIRMED", src="ABS",
         head="Wed GDP +1.9%; yields up Thu"),
]

SUBTITLE = "31 stories · 10 regions · date-checked · Kyiv strikes kill 5"

CHIPS = [
    ("5", "KYIV DEAD THU"),
    ("177–65", "DELHI VOTE"),
    ("3,915", "NEPAL DECLARED"),
    ("20:14 UTC", "CLIPPER"),
]

STRIP_LINE1 = ("EUROPE 2 · E.ASIA 3 · S.ASIA 3 · LATAM 1 · M.EAST 4 · "
               "N.AMERICA 7 · GLOBAL 4 · AFRICA 3 · SE.ASIA 2 · OCEANIA 2")
STRIP_LINE2 = ("22:59 GMT Wed Riyadh (01:59 Thu) · Thu Kyiv · "
               "Thu Huang · 20:14 UTC Clipper · Thu Kim leaves")

DATE_CHECK = (
    "DATE CHECK — Wed 2 Dec: Ukraine toll 25 (10 in Kyiv) · "
    "Pope condemns settler attacks · Cape Town 122-bodies briefing · "
    "Paraguay charges ex-first lady · Tue 1 Dec: UN Lebanon report · "
    "Ahead: RBI + Game 9 Fri · Gambia vote + Hasan Sat · "
    "Eisenkot Sun · RBA Tue 8 Dec."
)

FOOTER1 = ("No mark = CONFIRMED (2+ outlets) · REPORTED = attributed "
           "report · CLAIM = unverified claim · TODAY = Thu 3 Dec 2026 "
           "event or report · UPDATE = older story, Thu development named.")
FOOTER2 = ("Sources named per story (Reuters · AP · BBC · NASA · IOM · "
           "UN News · ABS + others). Pins 1–11 = panels. "
           "Scenes drawn, not photos.")

MAP_NOTE1 = "Pins 1–11 = panels · 9 = Clipper flyby"
MAP_NOTE2 = "2 GLOBAL = November record"

# Every number printed on the page, mapped to its freshness-v9 item.
# The test suite fails on any printed number missing from this map.
NUMBER_SOURCES = {
    "1": "freshness #2 Kyiv region 1 dead; #9 visit 1-3 Dec; "
         "#29 raids 1-2 Dec; pins 1-11",
    "2": "freshness #8 +2C threshold; #17 two Y-9; region counts; "
         "Wed 2 Dec; 2+ outlets; pin 2 global badge",
    "2.00": "freshness #8 +2C threshold, gauge tick label",
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3",
    "4": "freshness #15 Riyadh 4 hurt",
    "5": "freshness #1 Kyiv 5 dead; #7 boy aged 5; #14 Seoul 5 years; "
         "#21 score 5-3",
    "6": "freshness #17 H-6 bomber; #23 six break ranks",
    "7": "freshness #19 Dow 7-day streak; region count",
    "8": "freshness #13 Game 8; #37 RBA 8 Dec",
    "9": "freshness #17 Y-9 aircraft; #13 Game 9; pin 9 Clipper flyby",
    "10": "freshness #3 Wed 10 in Kyiv; 10 regions",
    "11": "pins 1-11 are the panels",
    "13": "freshness #2 Kyiv region 13 hurt",
    "14": "freshness #10 needs 14+ state ratifications",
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
    "1850": "freshness #8 baseline 1850-1900",
    "1900": "freshness #8 baseline 1850-1900",
    "2023": "freshness #11 records kept since 2023",
    "2026": "news day year 2026",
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

# Map pins: (x fraction, y fraction, kind), following the v10 panel
# numbering. Pin 2 (the November record) is a GLOBAL badge, not a
# misleading ocean pin; pin 9 is the Clipper flyby west of Africa.
# Gaza (0.535, 0.345) and Riyadh (0.60, 0.515) carry the Session B
# shifts for the 236x122 map area; geographic pin centres stay at
# least 21px apart at pin radius 10 (measured minimum 21.57px).
PINS = {
    1: (0.555, 0.17, "geo"),    # Kyiv
    2: (0.0, 0.0, "badge"),     # November: global record
    3: (0.685, 0.58, "geo"),    # Delhi
    4: (0.805, 0.24, "geo"),    # Tianjin
    5: (0.74, 0.38, "geo"),     # Nepal
    6: (0.255, 0.50, "geo"),    # Haiti
    7: (0.60, 0.515, "geo"),    # Riyadh
    8: (0.225, 0.30, "geo"),    # Washington
    9: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    10: (0.535, 0.345, "geo"),  # Gaza
    11: (0.85, 0.47, "geo"),    # East China Sea
}

# Honest charts (PLAN section 3.4): geometry lives in data constants
# so the tests can verify proportionality without reading pixels.
# Every chart number is in NUMBER_SOURCES; the only new key is the
# gauge tick label "2.00". No time series, no derived percentages,
# no numbers from any other entry.
CLIMATE_GAUGE = dict(scale_max=2.5, threshold=2.00, value=2.05,
                     column_h=90, value_label="+2.05°C",
                     threshold_label="2.00 threshold",
                     baseline_label="°C vs 1850–1900")
DELHI_CHART = dict(values=(177, 65), plot_h=78,
                   labels=("177", "65"), caption="Rajya Sabha Thu")
NEPAL_BAR = dict(parts=(3292, 623), total=3915,
                 labels=("3,292", "623"))

# Every text string drawn inside a chart, for the number allowlist
# and the token-based 850 ban.
CHART_TEXTS = [CLIMATE_GAUGE["value_label"],
               CLIMATE_GAUGE["threshold_label"],
               CLIMATE_GAUGE["baseline_label"],
               DELHI_CHART["labels"][0], DELHI_CHART["labels"][1],
               DELHI_CHART["caption"],
               NEPAL_BAR["labels"][0], NEPAL_BAR["labels"][1],
               "OASIS MALL · OBOLON"]


def gauge_y(value, column_h, scale_max):
    """Y offset from the top of the gauge column for a value on a
    0..scale_max scale. Raises outside the scale: a gauge that
    cannot show its value honestly must fail, not clip."""
    if value < 0 or value > scale_max:
        raise ValueError(f"gauge_y: {value} outside 0..{scale_max}")
    return column_h * (1 - value / scale_max)


def bar_h(value, max_value, plot_h):
    """Zero-baseline bar height proportional to value. Negative
    values raise instead of drawing a misleading bar."""
    if value < 0 or max_value <= 0:
        raise ValueError(f"bar_h: bad value {value} / max {max_value}")
    return round(plot_h * value / max_value)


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


# Scene element spec (PLAN section 3.2, patch K9): each scene lists
# its smallest elements as ("shape", w, h) or ("stroke", thickness,
# length). Shapes are at least 12px in both dimensions; strokes at
# least 3px thick and 20px long. The drawing code below honours
# these minima so scenes stay readable at thumbnail size.
SCENE_SPECS = {
    "kyiv": [("shape", 170, 74), ("shape", 14, 12), ("shape", 48, 26),
             ("shape", 60, 60)],
    "november": [("shape", 26, 90), ("shape", 40, 26), ("shape", 44, 44),
                 ("stroke", 4, 60)],
    "delhi": [("shape", 148, 39), ("shape", 12, 34), ("shape", 34, 29)],
    "kim": [("shape", 142, 34), ("shape", 18, 18), ("shape", 26, 16),
            ("stroke", 4, 44)],
    "nepal": [("shape", 220, 44), ("shape", 34, 20), ("shape", 35, 16)],
    "haiti": [("shape", 110, 18), ("shape", 64, 22), ("shape", 26, 14),
              ("stroke", 4, 28)],
    "riyadh": [("shape", 40, 60), ("shape", 12, 12), ("shape", 14, 14),
               ("shape", 52, 52)],
    "nvidia": [("shape", 14, 44), ("shape", 44, 28), ("shape", 20, 14),
               ("stroke", 4, 20)],
    "clipper": [("shape", 60, 60), ("shape", 30, 14), ("shape", 24, 12),
                ("stroke", 3, 60)],
    "gaza": [("shape", 56, 34), ("shape", 232, 16), ("stroke", 4, 25)],
    "eastchina": [("shape", 100, 16), ("shape", 54, 30), ("stroke", 3, 34)],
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


def scene_box(draw, x, y, w, h, bg):
    draw.rectangle([x, y, x + w, y + h], fill=bg, outline=RULE, width=1)


def draw_burst(draw, cx, cy, r):
    """Eight-point explosion star: one orange star, one gold core."""
    import math
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=ORANGE)
    draw.ellipse([cx - r * 0.32, cy - r * 0.32, cx + r * 0.32,
                  cy + r * 0.32], fill=GOLD_LT)


def draw_windows(draw, x0, y0, cols, rows, ww, wh, gapx, gapy, fill):
    for r in range(rows):
        for c in range(cols):
            wx = x0 + c * (ww + gapx)
            wy = y0 + r * (wh + gapy)
            draw.rectangle([wx, wy, wx + ww, wy + wh], fill=fill)


def draw_scene(draw, key, x, y, w, h):
    """One semantic scene per panel (PLAN section 3.2): the picture
    names its story without text. At most three large shapes plus
    one accent; shapes at least 12px in both dimensions, strokes at
    least 3px thick and 20px long (SCENE_SPECS). Drawn only with
    rectangles, polygons, ellipses and lines.
    """
    if key == "kyiv":
        # Struck mall: big lit facade, explosion burst on its roof,
        # smoke column rising, place label on the ground band.
        scene_box(draw, x, y, w, h, (22, 28, 52))
        bx0, bx1 = x + 26, x + 196
        by0, by1 = y + 26, y + h - 18
        draw.rectangle([bx0, by0, bx1, by1], fill=(64, 74, 104))
        draw_windows(draw, bx0 + 10, by0 + 8, 6, 3, 14, 12, 10, 8,
                     (250, 214, 120))
        draw.rectangle([bx0 - 6, by0 - 8, bx1 + 6, by0], fill=(40, 48, 74))
        draw_burst(draw, x + 222, y + 40, 30)
        for sx, sy, sw, sh in ((236, 6, 52, 26), (252, 26, 58, 30),
                               (244, 48, 48, 26)):
            draw.ellipse([x + sx, y + sy, x + sx + sw, y + sy + sh],
                         fill=(128, 134, 146))
        draw.rectangle([x, y + h - 18, x + w, y + h], fill=(16, 20, 36))
        f_lab = load_font(SANS_B, 12)
        draw.text((x + 8, y + h - 16), "OASIS MALL · OBOLON",
                  font=f_lab, fill=WHITE)
    elif key == "november":
        # Threshold gauge: thermometer column on a 0-2.5 scale, tick
        # at 2.00, fill to 2.05 (the small gap is the fact), sun.
        scene_box(draw, x, y, w, h, (250, 240, 220))
        g = CLIMATE_GAUGE
        validate_chart_labels([g["value_label"], g["threshold_label"],
                               g["baseline_label"]])
        scx, scy = x + w - 52, y + 30
        draw.ellipse([scx - 22, scy - 22, scx + 22, scy + 22],
                     fill=(250, 170, 40))
        for x0, y0, x1, y1 in ((24, 0, 44, 0), (-24, 0, -44, 0),
                               (17, 17, 32, 32), (-17, 17, -32, 32)):
            draw.line([scx + x0, scy + y0, scx + x1, scy + y1],
                      fill=(250, 170, 40), width=4)
        tx = x + 64
        top = y + 10
        col_h = g["column_h"]
        draw.rounded_rectangle([tx - 13, top, tx + 13, top + col_h],
                               12, fill=WHITE, outline=DARK, width=2)
        fill_top = top + gauge_y(g["value"], col_h, g["scale_max"])
        draw.rectangle([tx - 7, fill_top, tx + 7, top + col_h - 6],
                       fill=RED)
        draw.ellipse([tx - 20, top + col_h - 16, tx + 20,
                      top + col_h + 10], fill=RED)
        tick_y = top + gauge_y(g["threshold"], col_h, g["scale_max"])
        draw.line([tx - 16, tick_y, tx + 44, tick_y], fill=DARK, width=4)
        f_val = load_font(SANS_B, 24)
        draw.text((x + 104, y + 2), g["value_label"], font=f_val,
                  fill=RED)
        f_tick = load_font(SANS_B, 12)
        draw.text((tx + 50, tick_y + 6), g["threshold_label"],
                  font=f_tick, fill=DARK)
        f_base = load_font(SANS_SB, 12)
        draw.text((x + 104, y + h - 20), g["baseline_label"],
                  font=f_base, fill=MUTED)
    elif key == "delhi":
        # Parliament dome (left) + honest zero-baseline vote bars
        # 177 vs 65 (right), values labelled, caption below baseline.
        scene_box(draw, x, y, w, h, (222, 232, 244))
        chart = DELHI_CHART
        validate_chart_labels(list(chart["labels"]) + [chart["caption"]])
        cx = x + 86
        draw.pieslice([cx - 74, y + 6, cx + 74, y + 84], 180, 360,
                      fill=(150, 84, 44))
        draw.rectangle([x + 16, y + 44, x + 156, y + 92], fill=CREAM)
        for i in range(5):
            px = x + 26 + i * 26
            draw.rectangle([px, y + 54, px + 12, y + 88],
                           fill=(170, 120, 80))
        draw.rectangle([x + 10, y + 92, x + 162, y + 102],
                       fill=(170, 120, 80))
        base_y = y + 96
        plot_h = chart["plot_h"]
        f_lab = load_font(SANS_B, 12)
        for i, (val, label) in enumerate(zip(chart["values"],
                                             chart["labels"])):
            bh = bar_h(val, max(chart["values"]), plot_h)
            bx = x + 196 + i * 52
            draw.rectangle([bx, base_y - bh, bx + 34, base_y],
                           fill=NAVY if i == 0 else GOLD)
            draw.text((bx + 17 - text_w(draw, label, f_lab) / 2,
                       base_y - bh - 16), label, font=f_lab, fill=INK)
        draw.line([x + 188, base_y, x + 300, base_y], fill=DARK, width=3)
        f_cap = load_font(SANS_SB, 11)
        cap = chart["caption"]
        draw.text((x + 244 - text_w(draw, cap, f_cap) / 2, base_y + 4),
                  cap, font=f_cap, fill=MUTED)
    elif key == "kim":
        # Big side-view locomotive on a platform with two large flags:
        # a leader's train departure, readable without the headline.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x + 8, y + 16, x + 150, y + 50],
                       fill=(26, 92, 56))
        draw.rectangle([x + 126, y + 2, x + 150, y + 16],
                       fill=(26, 92, 56))
        draw.rectangle([x + 16, y + 24, x + 108, y + 38],
                       fill=(240, 220, 140))
        for wx in (24, 62, 100, 132):
            draw.ellipse([x + wx, y + 48, x + wx + 18, y + 66],
                         fill=DARK)
        draw.line([x, y + 68, x + w, y + 68], fill=DARK, width=4)
        for fx, fill in ((172, RED), (206, NAVY)):
            draw.line([x + fx, y + 8, x + fx, y + 52], fill=DARK, width=4)
            draw.rectangle([x + fx, y + 8, x + fx + 26, y + 24],
                           fill=fill)
    elif key == "nepal":
        # Flooded mountains + half-submerged house (top 46px), then
        # the honest composition bar 3,292 + 623 = 3,915 (16px).
        scene_box(draw, x, y, w, h, SKY)
        draw.polygon([(x + 4, y + 40), (x + 64, y + 4), (x + 108, y + 26),
                      (x + 150, y + 8), (x + w - 4, y + 40)],
                     fill=(90, 110, 140))
        draw.polygon([(x + 52, y + 14), (x + 64, y + 4), (x + 76, y + 14),
                      (x + 68, y + 18), (x + 60, y + 18)], fill=WHITE)
        draw.rectangle([x, y + 36, x + w, y + 48], fill=SEA)
        hx = x + 150
        draw.rectangle([hx, y + 24, hx + 34, y + 44], fill=CREAM)
        draw.polygon([(hx - 4, y + 24), (hx + 17, y + 12),
                      (hx + 38, y + 24)], fill=BROWN)
        bar = NEPAL_BAR
        validate_chart_labels(list(bar["labels"]))
        widths = segment_widths(bar["parts"], w - 12)
        bx = x + 6
        f_seg = load_font(SANS_B, 10)
        for seg_w, label, fill in zip(widths, bar["labels"],
                                      (NAVY, GOLD)):
            draw.rectangle([bx, y + 52, bx + seg_w, y + 68], fill=fill)
            draw.text((bx + seg_w / 2 - text_w(draw, label, f_seg) / 2,
                       y + 54), label, font=f_seg, fill=WHITE)
            bx += seg_w
    elif key == "haiti":
        # Large patrol ship arriving by sea + coast-guard HQ block.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x, y + 44, x + w, y + h], fill=SEA)
        draw.polygon([(x + 10, y + 44), (x + 120, y + 44),
                      (x + 106, y + 62), (x + 24, y + 62)], fill=DARK)
        draw.rectangle([x + 34, y + 26, x + 84, y + 44], fill=WHITE)
        draw.rectangle([x + 44, y + 30, x + 74, y + 42], fill=NAVY)
        draw.line([x + 100, y + 16, x + 100, y + 44], fill=DARK, width=4)
        draw.rectangle([x + 100, y + 16, x + 126, y + 30], fill=RED)
        draw.rectangle([x + 152, y + 22, x + 216, y + 44], fill=CREAM)
        draw.rectangle([x + 146, y + 12, x + 222, y + 24],
                       fill=(170, 120, 80))
        draw.line([x + 184, y + 2, x + 184, y + 22], fill=DARK, width=4)
        draw.rectangle([x + 184, y + 2, x + 208, y + 14], fill=NAVY)
    elif key == "riyadh":
        # Tall lit tower, burst beside it, debris squares falling.
        scene_box(draw, x, y, w, h, (24, 30, 58))
        tx = x + 156
        draw.rectangle([tx, y + 6, tx + 40, y + 66], fill=(70, 84, 120))
        draw_windows(draw, tx + 6, y + 12, 2, 3, 12, 12, 4, 4,
                     (250, 214, 120))
        draw.rectangle([x, y + 66, x + w, y + h], fill=(16, 20, 36))
        draw_burst(draw, x + 52, y + 24, 26)
        for dx, dy in ((104, 30), (122, 44), (96, 50)):
            draw.rectangle([x + dx, y + dy, x + dx + 14, y + dy + 14],
                           fill=GOLD_LT)
    elif key == "nvidia":
        # Senate columns + pediment (left), one big pinned chip.
        scene_box(draw, x, y, w, h, (232, 236, 240))
        draw.polygon([(x + 8, y + 16), (x + 56, y + 4), (x + 104, y + 16)],
                     fill=(120, 130, 150))
        for i in range(3):
            bx = x + 16 + i * 32
            draw.rectangle([bx, y + 18, bx + 14, y + 62],
                           fill=(150, 160, 175))
        draw.rectangle([x + 8, y + 62, x + 104, y + 68],
                       fill=(120, 130, 150))
        cx, cy = x + 168, y + 36
        draw.rectangle([cx - 22, cy - 14, cx + 22, cy + 14],
                       fill=(24, 90, 60), outline=DARK, width=2)
        draw.rectangle([cx - 10, cy - 7, cx + 10, cy + 7],
                       fill=(60, 180, 110))
        for i in range(3):
            px = cx - 14 + i * 14
            draw.line([px, cy - 14, px, cy - 34], fill=GOLD, width=4)
            draw.line([px, cy + 14, px, cy + 34], fill=GOLD, width=4)
            draw.line([cx - 22, cy - 8 + i * 8, cx - 42,
                       cy - 8 + i * 8], fill=GOLD, width=4)
            draw.line([cx + 22, cy - 8 + i * 8, cx + 42,
                       cy - 8 + i * 8], fill=GOLD, width=4)
    elif key == "clipper":
        # Big Earth disc with continents, orbit arc, spacecraft with
        # dish and solar panels swinging past.
        scene_box(draw, x, y, w, h, (14, 24, 54))
        cx, cy, r = x + 62, y + 40, 30
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(52, 120, 190))
        draw.ellipse([cx - 18, cy - 14, cx + 2, cy + 2], fill=(70, 160, 90))
        draw.ellipse([cx + 4, cy + 6, cx + 20, cy + 20], fill=(70, 160, 90))
        draw.arc([x + 6, y + 2, x + w - 6, y + h - 2], 300, 70,
                 fill=GOLD_LT, width=3)
        sx, sy = x + 168, y + 18
        draw.rectangle([sx, sy + 6, sx + 30, sy + 20], fill=(220, 220, 230))
        draw.polygon([(sx + 30, sy), (sx + 48, sy + 13), (sx + 30, sy + 26)],
                     fill=(220, 220, 230))
        draw.rectangle([sx - 26, sy + 8, sx - 2, sy + 20], fill=NAVY)
        draw.rectangle([sx + 4, sy + 22, sx + 26, sy + 34], fill=NAVY)
    elif key == "gaza":
        # Three big tents in heavy rain over a flood band.
        scene_box(draw, x, y, w, h, (150, 165, 180))
        for i in range(3):
            tx = x + 10 + i * 72
            draw.polygon([(tx, y + 56), (tx + 28, y + 22),
                          (tx + 56, y + 56)], fill=CREAM)
            draw.polygon([(tx + 22, y + 56), (tx + 28, y + 42),
                          (tx + 34, y + 56)], fill=BROWN)
        draw.rectangle([x, y + 56, x + w, y + h], fill=SEA)
        for i in range(4):
            rx = x + 30 + i * 52
            draw.line([rx, y + 4, rx - 8, y + 28], fill=WHITE, width=4)
    elif key == "eastchina":
        # Ship hull on a sea band, large delta jet above it.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x, y + 44, x + w, y + h], fill=SEA)
        draw.polygon([(x + 12, y + 44), (x + 112, y + 44),
                      (x + 100, y + 60), (x + 24, y + 60)], fill=DARK)
        draw.rectangle([x + 40, y + 32, x + 72, y + 44], fill=WHITE)
        jx, jy = x + 150, y + 8
        draw.polygon([(jx, jy + 26), (jx + 27, jy), (jx + 54, jy + 26),
                      (jx + 32, jy + 18), (jx + 20, jy + 30)], fill=NAVY)
        draw.line([jx - 34, jy + 24, jx, jy + 24], fill=WHITE, width=3)
    else:
        scene_box(draw, x, y, w, h, GREY)


CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_card(draw, p, x, y, w, h, head_size, head_step, scene_h, lead):
    """One story card (PLAN section 3.1): navy strip 20px (number,
    region-place, peg), semantic scene, headline, two fact lines,
    source-status footer. Lead geometry (264px): scene 118, headline
    2x28, facts 2x15, WHY 14, footer 12. Medium geometry (184px):
    scene 72, headline 2x24, facts 2x14, footer 11. At most five
    factual claims per lead, four per medium card."""
    draw.rectangle([x, y, x + w, y + h], fill=WHITE, outline=RULE, width=1)
    draw.rectangle([x, y, x + w, y + 20], fill=NAVY)
    f_strip = load_font(SANS_B, SIZE_PANEL_STRIP)
    left = f"{p['n']} {p['region']}·{p['place']}"
    draw.text((x + 6, y + 5), left, font=f_strip, fill=WHITE)
    peg_w = text_w(draw, p["peg"], f_strip)
    draw.text((x + w - 6 - peg_w, y + 5), p["peg"], font=f_strip,
              fill=GOLD_LT)
    draw_scene(draw, p["scene"], x + 7, y + 20, w - 14, scene_h)
    text_w_max = w - 14
    ty = y + 20 + scene_h + (4 if lead else 3)
    f_head = load_font(SERIF_B, head_size)
    for line in wrap_strict(draw, p["head"], f_head, text_w_max, 2):
        draw.text((x + 7, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, SIZE_FACT)
    fy = ty + (3 if lead else 2)
    for line in wrap_strict(draw, p["facts"], f_fact, text_w_max, 2):
        draw.text((x + 7, fy), line, font=f_fact, fill=(51, 51, 51))
        fy += 15 if lead else 14
    if lead:
        f_why = load_font(SANS_SB, SIZE_WHY)
        for line in wrap_strict(draw, p["why"], f_why, text_w_max, 1):
            draw.text((x + 7, fy + 2), line, font=f_why, fill=INK)
    foot_y = y + h - 17 if lead else y + h - 12
    draw.rectangle([x + 7, foot_y + 1, x + 17, foot_y + 11],
                   fill=CHIP_SQUARE[p["chip"]])
    f_src = load_font(SANS_SB, SIZE_PANEL_FOOTER)
    f_chip = load_font(SANS_B, SIZE_PANEL_FOOTER)
    src_text = p["src"] + " · "
    draw.text((x + 21, foot_y), src_text, font=f_src, fill=MUTED)
    chip_x = x + 21 + text_w(draw, src_text, f_src)
    draw.text((chip_x, foot_y), p["chip"], font=f_chip, fill=INK)


def draw_masthead(draw):
    draw.rectangle([0, 0, W, MASTHEAD_H], fill=NAVY)
    draw.rectangle([0, MASTHEAD_H - 3, W, MASTHEAD_H], fill=RED)
    f_date = load_font(SERIF_B, SIZE_DATE)
    draw.text((MARGIN, 2), "THURSDAY, 3 DECEMBER 2026", font=f_date,
              fill=WHITE)
    f_sub = load_font(SANS_SB, SIZE_SUBTITLE)
    draw.text((MARGIN, 62), SUBTITLE, font=f_sub, fill=(210, 222, 238))
    # Stat chips (contents retained from v9, PLAN K5) stacked in one
    # right-hand column clear of the date ink (right edge x=739):
    # the v9 2x2 grid overlapped the date and clipped chip numbers.
    f_num = load_font(SANS_B, SIZE_CHIP_NUM)
    f_lab = load_font(SANS_B, SIZE_CHIP_LABEL)
    chip_w, chip_h, gap = 264, 20, 2
    x0 = W - MARGIN - chip_w
    for i, (num, label) in enumerate(CHIPS):
        cy = 2 + i * (chip_h + gap)
        draw.rounded_rectangle([x0, cy, x0 + chip_w, cy + chip_h], 3,
                               fill=WHITE)
        draw.text((x0 + 8, cy + chip_h / 2), num, font=f_num,
                  fill=NAVY, anchor="lm")
        lab_x = x0 + 8 + text_w(draw, num, f_num) + 6
        draw.text((lab_x, cy + chip_h / 2), label, font=f_lab,
                  fill=INK, anchor="lm")


def draw_strip(draw):
    f = load_font(SANS_B, SIZE_STRIP)
    draw.text((MARGIN, STRIP_Y + 2), STRIP_LINE1, font=f, fill=INK)
    draw.text((MARGIN, STRIP_Y + 17), STRIP_LINE2, font=f, fill=NAVY)
    draw.line([MARGIN, STRIP_Y + 31, W - MARGIN, STRIP_Y + 31],
              fill=RULE, width=1)


def draw_map(draw):
    x, y = MARGIN, MAP_Y
    draw.rectangle([x, y, x + MAP_W, y + MAP_H], fill=MAPBG,
                   outline=RULE, width=1)
    f_title = load_font(SANS_B, SIZE_MAP_TITLE)
    draw.text((x + 6, y + 5), "WHERE IT HAPPENED", font=f_title, fill=INK)
    mx, my = x + 6, y + 24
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
        s = str(n)
        draw.text((cx - text_w(draw, s, f_pin) / 2, cy - 6), s,
                  font=f_pin, fill=WHITE)
    f_note = load_font(SANS_SB, SIZE_MAP_NOTE)
    draw.text((x + 6, y + 152), MAP_NOTE1, font=f_note, fill=INK)
    badge_n = str([n for n, p in PINS.items() if p[2] == "badge"][0])
    draw.ellipse([x + 6, y + 168, x + 6 + 2 * PIN_R, y + 168 + 2 * PIN_R],
                 fill=RED, outline=WHITE, width=2)
    draw.text((x + 6 + PIN_R - text_w(draw, badge_n, f_pin) / 2, y + 173),
              badge_n, font=f_pin, fill=WHITE)
    draw.text((x + 32, y + 173), MAP_NOTE2[2:], font=f_note, fill=INK)


def draw_also_row(draw, row, x, y):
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
    if cx - x > ALSO_COL_W:
        raise ValueError(f"ALSO {row['n']} row overflows: "
                         f"{cx - x:.0f}px > {ALSO_COL_W}px")


def draw_also(draw):
    f_head = load_font(SANS_B, SIZE_ALSO)
    draw.text((ALSO_X, MAP_Y + 2), "ALSO ON THURSDAY, 3 DECEMBER 2026",
              font=f_head, fill=NAVY)
    f_note = load_font(SANS_B, SIZE_ALSO_TAIL)
    note = "12–21 TODAY · 22–31 UPDATE"
    draw.text((W - MARGIN - text_w(draw, note, f_note), MAP_Y + 4),
              note, font=f_note, fill=INK)
    div_x = ALSO_X + ALSO_COL_W + 6
    draw.line([div_x, MAP_Y + 22, div_x, MAP_Y + MAP_H - 4],
              fill=LIGHT_LINE, width=1)
    for i, row in enumerate(ALSO):
        col, r = (0, i) if i < 10 else (1, i - 10)
        x = ALSO_X + col * (ALSO_COL_W + 12)
        y = MAP_Y + 22 + r * 17
        draw_also_row(draw, row, x, y)


def draw_date_check(draw):
    draw.rectangle([MARGIN, DATECHECK_Y0, W - MARGIN, DATECHECK_Y1],
                   fill=WHITE, outline=RULE, width=1)
    draw.rectangle([MARGIN, DATECHECK_Y0, MARGIN + 4, DATECHECK_Y1],
                   fill=RED)
    f = load_font(SANS_SB, SIZE_DATECHECK)
    lines = wrap_strict(draw, DATE_CHECK, f, 976, 2)
    for i, line in enumerate(lines):
        draw.text((MARGIN + 12, DATECHECK_Y0 + 4 + i * 14), line,
                  font=f, fill=INK)


def draw_footer(draw):
    f = load_font(SANS_R, SIZE_FOOTER)
    draw.text((MARGIN, FOOTER_Y0 + 2), FOOTER1, font=f, fill=INK)
    draw.text((MARGIN, FOOTER_Y0 + 14), FOOTER2, font=f, fill=INK)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_strip(d)
    # Lead row: three equal story cards - Kyiv, Climate, Delhi.
    for i, p in enumerate(PANELS[0:3]):
        draw_card(d, p, LEAD_X[i], LEAD_Y, LEAD_W, LEAD_H,
                  SIZE_LEAD_HEAD, 28, LEAD_SCENE_H, True)
    # Medium panels: Kim, Nepal, Haiti, Riyadh / Huang, Clipper,
    # Gaza, East China Sea.
    for i, p in enumerate(PANELS[3:7]):
        draw_card(d, p, COL_X[i], ROW2_Y, COL_W, PANEL_H,
                  SIZE_PANEL_HEAD, 24, MED_SCENE_H, False)
    for i, p in enumerate(PANELS[7:11]):
        draw_card(d, p, COL_X[i], ROW3_Y, COL_W, PANEL_H,
                  SIZE_PANEL_HEAD, 24, MED_SCENE_H, False)
    draw_map(d)
    draw_also(d)
    draw_date_check(d)
    draw_footer(d)
    return img


def save(img, path, colors=64):
    # 64-colour MEDIANCUT, no dither: v10 measures 83,467B (v9 was
    # 79,480B), under the 90,000B target, text sharp in the 300px
    # check.
    pal = img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    pal.save(path, format="PNG", optimize=True)
    return pal


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    image = render()
    save(image, out)
    print(f"wrote {out}")
