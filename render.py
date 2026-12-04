#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v9).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v9 (4 Dec 2026): rebuild after the v8 Top-5 duel loss, executing
PLAN-V9 as patched by Session B. 31 stories (11 pictured panels +
20 ALSO rows), 10 regions, 11 flat scenes. Four-column grid with
taller cards, at most four data points per panel, no scene badges,
headlines 21-30px, facts 13px in at most two lines, every headline
carrying its day token (Thu/Wed/date), ALSO split into a TODAY block
(12-21) and a dated UPDATE block (22-31), and Wednesday's Ukraine
toll of 25 kept out of the Kyiv lead and shown only in DATE CHECK.
Facts follow freshness-v9.md (two independent sources per fact);
NUMBER_SOURCES below maps every printed number to its freshness item.
Text that does not fit its measured budget raises instead of being
silently truncated (wrap_strict).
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

# Type sizes (PLAN-V9 section 2 targets; tests assert these floors).
SIZE_DATE = 48
SIZE_SUBTITLE = 16
SIZE_CHIP_NUM = 22
SIZE_CHIP_LABEL = 11
SIZE_STRIP = 14
SIZE_KYIV_HEAD = 30
SIZE_LEAD_HEAD = 24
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


# Layout (PLAN-V9 section 3, with the section 2 cut order applied:
# the map narrows 272 -> 248 so ALSO rows fit their measured width).
MARGIN = 12
COL_W = 244
COL_GAP = 8
COL_X = [12, 264, 516, 768]
KYIV_W = 496
PANEL_TEXT_W = 230
KYIV_TEXT_W = 482
MASTHEAD_H = 92
STRIP_Y = 92
LEAD_Y = 128
LEAD_H = 204
ROW2_Y = 336
ROW3_Y = 532
PANEL_H = 192
MAP_Y = 728
MAP_H = 224
MAP_W = 248
MAP_INNER_W = 236
MAP_INNER_H = 150
ALSO_X = 272
ALSO_W = 740
ALSO_COL_W = 364
DATECHECK_Y0 = 956
DATECHECK_Y1 = 996
FOOTER_Y0 = 996
FOOTER_Y1 = 1024

# Panel stories 1-11 (PLAN-V9 section 4, Session B wording).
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
    dict(n=2, region="E.ASIA", place="TIANJIN", peg="UPDATE",
         chip="CONFIRMED", src="Reuters", scene="kim",
         head="Kim's China visit ends Thu",
         facts="Mao Ning Thu: 'the visit is over'. "
               "Kim left Tianjin Thu.",
         why="1–3 Dec visit; Thu exit confirmed."),
    dict(n=3, region="S.ASIA", place="DELHI", peg="TODAY",
         chip="CONFIRMED", src="Hindu BusinessLine", scene="delhi",
         head="Delhi parliament 177–65 Thu",
         facts="Rajya Sabha Thu. Needs 14+ state "
               "ratifications to become law.",
         why="33% women's quota rides on it."),
    dict(n=4, region="S.ASIA", place="NEPAL", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="nepal",
         head="Nepal declares 3,915 Aug dead Thu",
         facts="Thu declaration covers Aug floods. "
               "3,292 Nepalis, 623 foreigners.",
         why=""),
    dict(n=5, region="LATAM", place="HAITI", peg="UPDATE",
         chip="REPORTED", src="Reuters", scene="haiti",
         head="Bukele Thu: Haiti sites secured",
         facts="Power plant, coast HQ secured. "
               "Launched Wed by sea.",
         why=""),
    dict(n=6, region="M.EAST", place="RIYADH", peg="TODAY",
         chip="CONFIRMED", src="Reuters", scene="riyadh",
         head="Houthi debris hits tower Thu, 4 hurt",
         facts="01:59 Thu local (22:59 GMT Wed). "
               "Injuries light–moderate.",
         why=""),
    dict(n=7, region="N.AMERICA", place="WASHINGTON", peg="TODAY",
         chip="CONFIRMED", src="AP", scene="nvidia",
         head="Huang Thu: chips smuggled to China",
         facts="Senate Thu: denies knowing diversion. "
               "Records since 2023 kept.",
         why=""),
    dict(n=8, region="GLOBAL", place="SPACE", peg="TODAY",
         chip="CONFIRMED", src="NASA", scene="clipper",
         head="Clipper past Earth Thu 20:14 UTC",
         facts="Closest Thu ~3,200 km W of Africa. "
               "Jupiter arrival Apr 2030.",
         why=""),
    dict(n=9, region="GLOBAL", place="CLIMATE", peg="UPDATE",
         chip="REPORTED", src="AP", scene="november",
         head="Nov first past +2°C (Wed data)",
         facts="Preliminary Wed data: +2.05°C vs "
               "1850–1900. Bulletin pending.",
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

MAP_NOTE1 = "Pins 1–11 = panels · 8 = Clipper flyby"
MAP_NOTE2 = "9 GLOBAL = November record"

# Every number printed on the page, mapped to its freshness-v9 item.
# The test suite fails on any printed number missing from this map.
NUMBER_SOURCES = {
    "1": "freshness #2 Kyiv region 1 dead; #9 visit 1-3 Dec; "
         "#29 raids 1-2 Dec; pins 1-11",
    "2": "freshness #8 +2C threshold; #17 two Y-9; region counts; "
         "Wed 2 Dec; 2+ outlets",
    "3": "3 Dec 2026; freshness #19 Sensex 3rd day; #21 score 5-3",
    "4": "freshness #15 Riyadh 4 hurt",
    "5": "freshness #1 Kyiv 5 dead; #7 boy aged 5; #14 Seoul 5 years; "
         "#21 score 5-3",
    "6": "freshness #17 H-6 bomber; #23 six break ranks",
    "7": "freshness #19 Dow 7-day streak; region count",
    "8": "freshness #13 Game 8; #37 RBA 8 Dec; pin 8 Clipper",
    "9": "freshness #17 Y-9 aircraft; #13 Game 9; pin 9 global",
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

# Map pins: (x fraction, y fraction, kind). Pin 9 (the November
# record) is a GLOBAL badge, not a misleading ocean pin. Geographic
# pin centres stay at least 23px apart on the 236x150 map area.
PINS = {
    1: (0.555, 0.17, "geo"),    # Kyiv
    2: (0.805, 0.24, "geo"),    # Tianjin
    3: (0.685, 0.58, "geo"),    # Delhi
    4: (0.74, 0.38, "geo"),     # Nepal
    5: (0.255, 0.50, "geo"),    # Haiti
    6: (0.59, 0.50, "geo"),     # Riyadh
    7: (0.225, 0.30, "geo"),    # Washington
    8: (0.40, 0.55, "geo"),     # Clipper flyby, W of Africa
    9: (0.0, 0.0, "badge"),     # November: global record
    10: (0.54, 0.36, "geo"),    # Gaza
    11: (0.85, 0.47, "geo"),    # East China Sea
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


def draw_scene(draw, key, x, y, w, h):
    """One flat scene per panel: at most three large shapes plus one
    accent, high contrast, no element smaller than 10px in both
    dimensions (rain and pin strokes are at least 3px thick and 20px
    long). Drawn only with rectangles, polygons, ellipses and lines.
    """
    if key == "kyiv":
        # Navy sky, one skyline silhouette, one burst disc, one smoke
        # blob: three shapes.
        scene_box(draw, x, y, w, h, (22, 28, 52))
        ground = y + h - 10
        heights = [0.42, 0.62, 0.5, 0.72, 0.55, 0.66, 0.46, 0.6, 0.4]
        pts = [(x, ground)]
        step = w / len(heights)
        for i, bh in enumerate(heights):
            bx = x + i * step
            top = ground - bh * (h - 14)
            pts += [(bx, top), (bx + step, top)]
        pts += [(x + w, ground)]
        draw.polygon(pts, fill=(52, 62, 92))
        draw.rectangle([x, ground, x + w, y + h], fill=(16, 20, 36))
        cx, cy = x + w * 0.56, y + h * 0.34
        draw.ellipse([cx - 20, cy - 13, cx + 20, cy + 13], fill=ORANGE)
        draw.ellipse([cx - 10, cy - 6, cx + 10, cy + 6], fill=GOLD_LT)
        draw.ellipse([x + w * 0.74, y + 5, x + w * 0.74 + 52, y + 27],
                     fill=(110, 116, 130))
    elif key == "kim":
        # One train carriage, one red carpet, a pair of flags.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x + 8, y + h * 0.3, x + w * 0.62, y + h * 0.78],
                       fill=(26, 92, 56))
        draw.rectangle([x + 16, y + h * 0.4, x + w * 0.58, y + h * 0.58],
                       fill=(240, 220, 140))
        draw.rectangle([x, y + h * 0.84, x + w, y + h], fill=RED)
        for fx, fill in ((0.72, RED), (0.86, NAVY)):
            px = x + w * fx
            draw.line([px, y + h * 0.2, px, y + h * 0.84], fill=DARK, width=3)
            draw.rectangle([px, y + h * 0.2, px + 20, y + h * 0.2 + 12],
                           fill=fill)
    elif key == "delhi":
        # One dome on one base block.
        scene_box(draw, x, y, w, h, (222, 232, 244))
        cx = x + w * 0.5
        draw.pieslice([cx - w * 0.3, y + h * 0.08, cx + w * 0.3,
                       y + h * 0.72], 180, 360, fill=(150, 84, 44))
        draw.rectangle([x + w * 0.14, y + h * 0.4, x + w * 0.86, y + h * 0.86],
                       fill=CREAM)
        draw.rectangle([x + w * 0.1, y + h * 0.86, x + w * 0.9, y + h],
                       fill=(170, 120, 80))
    elif key == "nepal":
        # Two-peak mountain polygon, one river band, one house
        # half-submerged in the band.
        scene_box(draw, x, y, w, h, SKY)
        draw.polygon([(x + 4, y + h * 0.78), (x + w * 0.3, y + h * 0.16),
                      (x + w * 0.52, y + h * 0.5), (x + w * 0.72, y + h * 0.24),
                      (x + w - 4, y + h * 0.78)], fill=(90, 110, 140))
        draw.rectangle([x, y + h * 0.72, x + w, y + h], fill=SEA)
        hx = x + w * 0.6
        draw.rectangle([hx, y + h * 0.56, hx + 34, y + h * 0.88], fill=CREAM)
        draw.polygon([(hx - 4, y + h * 0.56), (hx + 17, y + h * 0.4),
                      (hx + 38, y + h * 0.56)], fill=BROWN)
    elif key == "haiti":
        # Sea band, boat hull, coast-guard block, flag accent.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x, y + h * 0.62, x + w, y + h], fill=SEA)
        draw.polygon([(x + w * 0.1, y + h * 0.62), (x + w * 0.5, y + h * 0.62),
                      (x + w * 0.42, y + h * 0.8), (x + w * 0.18, y + h * 0.8)],
                     fill=DARK)
        draw.rectangle([x + w * 0.66, y + h * 0.3, x + w * 0.94, y + h * 0.62],
                       fill=CREAM)
        px = x + w * 0.8
        draw.line([px, y + h * 0.1, px, y + h * 0.3], fill=DARK, width=3)
        draw.rectangle([px, y + h * 0.1, px + 20, y + h * 0.1 + 12], fill=RED)
    elif key == "riyadh":
        # One tower, one burst disc, one debris group of 10px squares.
        scene_box(draw, x, y, w, h, (24, 30, 58))
        ground = y + h - 8
        tx = x + w * 0.58
        draw.rectangle([tx, y + h * 0.12, tx + w * 0.26, ground],
                       fill=(70, 84, 120))
        draw.rectangle([x, ground, x + w, y + h], fill=(16, 20, 36))
        cx, cy = x + w * 0.34, y + h * 0.3
        draw.ellipse([cx - 18, cy - 12, cx + 18, cy + 12], fill=ORANGE)
        draw.ellipse([cx - 9, cy - 6, cx + 9, cy + 6], fill=GOLD_LT)
        for dx, dy in ((0.46, 0.52), (0.52, 0.66), (0.42, 0.7)):
            sx, sy = x + w * dx, y + h * dy
            draw.rectangle([sx, sy, sx + 10, sy + 10], fill=GOLD_LT)
    elif key == "nvidia":
        # One chip with thick pins, one group of senate columns.
        scene_box(draw, x, y, w, h, (232, 236, 240))
        for i in range(3):
            bx = x + 12 + i * w * 0.14
            draw.rectangle([bx, y + h * 0.3, bx + 14, y + h * 0.86],
                           fill=(150, 160, 175))
        draw.rectangle([x + 8, y + h * 0.86, x + w * 0.48, y + h * 0.94],
                       fill=(120, 130, 150))
        cx, cy = x + w * 0.74, y + h * 0.52
        draw.rectangle([cx - 26, cy - 18, cx + 26, cy + 18],
                       fill=(24, 90, 60), outline=DARK, width=2)
        draw.rectangle([cx - 11, cy - 8, cx + 11, cy + 8], fill=(60, 180, 110))
        for i in range(3):
            px = cx - 18 + i * 18
            draw.line([px, cy - 18, px, cy - 28], fill=GOLD, width=4)
            draw.line([px, cy + 18, px, cy + 28], fill=GOLD, width=4)
    elif key == "clipper":
        # Earth disc, craft triangle, orbit arc.
        scene_box(draw, x, y, w, h, (14, 24, 54))
        r = int(h * 0.42)
        cx, cy = x + w * 0.34, y + h * 0.62
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(52, 120, 190))
        draw.arc([x + 6, y + 4, x + w - 6, y + h - 4], 300, 70,
                 fill=GOLD_LT, width=3)
        tx, ty = x + w * 0.8, y + h * 0.28
        draw.polygon([(tx, ty), (tx + 26, ty + 12), (tx, ty + 24)],
                     fill=(220, 220, 230))
    elif key == "november":
        # Thermometer bar, sun disc, two-segment rising line.
        scene_box(draw, x, y, w, h, (250, 240, 220))
        draw.ellipse([x + w * 0.72, y + 6, x + w * 0.72 + 34, y + 40],
                     fill=(250, 170, 40))
        tx = x + w * 0.2
        draw.rounded_rectangle([tx - 7, y + 8, tx + 7, y + h - 16], 7,
                               fill=WHITE, outline=DARK, width=2)
        draw.rectangle([tx - 3, y + 16, tx + 3, y + h - 20], fill=RED)
        draw.ellipse([tx - 11, y + h - 26, tx + 11, y + h - 4], fill=RED)
        draw.line([x + w * 0.42, y + h * 0.78, x + w * 0.66, y + h * 0.52],
                  fill=RED, width=4)
        draw.line([x + w * 0.66, y + h * 0.52, x + w * 0.9, y + h * 0.3],
                  fill=RED, width=4)
    elif key == "gaza":
        # Tent group, rain group (4px strokes, 22px long), water band.
        scene_box(draw, x, y, w, h, (150, 165, 180))
        for i in range(3):
            tx = x + 10 + i * w * 0.3
            draw.polygon([(tx, y + h * 0.8), (tx + w * 0.13, y + h * 0.4),
                          (tx + w * 0.26, y + h * 0.8)], fill=CREAM)
        draw.rectangle([x, y + h * 0.8, x + w, y + h], fill=SEA)
        for i in range(3):
            rx = x + w * (0.24 + i * 0.24)
            draw.line([rx, y + 6, rx - 6, y + 28], fill=WHITE, width=4)
    elif key == "eastchina":
        # Sea band, ship hull trapezoid, notched delta jet polygon.
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x, y + h * 0.6, x + w, y + h], fill=SEA)
        draw.polygon([(x + w * 0.12, y + h * 0.6), (x + w * 0.52, y + h * 0.6),
                      (x + w * 0.46, y + h * 0.78), (x + w * 0.18, y + h * 0.78)],
                     fill=DARK)
        jx, jy = x + w * 0.68, y + h * 0.16
        draw.polygon([(jx, jy + 22), (jx + 20, jy), (jx + 34, jy + 22),
                      (jx + 20, jy + 15), (jx + 10, jy + 26)], fill=NAVY)
    else:
        scene_box(draw, x, y, w, h, GREY)


CHIP_SQUARE = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED}


def draw_card(draw, p, x, y, w, h, head_size, head_step, scene_h, lead):
    """One panel card: navy strip (number, region-place, peg), flat
    scene, headline, two fact lines, source-status footer. Leads add
    a one-line WHY. At most four data points (five for leads)."""
    draw.rectangle([x, y, x + w, y + h], fill=WHITE, outline=RULE, width=1)
    draw.rectangle([x, y, x + w, y + 18], fill=NAVY)
    f_strip = load_font(SANS_B, SIZE_PANEL_STRIP)
    left = f"{p['n']} {p['region']}·{p['place']}"
    draw.text((x + 6, y + 4), left, font=f_strip, fill=WHITE)
    peg_w = text_w(draw, p["peg"], f_strip)
    draw.text((x + w - 6 - peg_w, y + 4), p["peg"], font=f_strip,
              fill=GOLD_LT)
    draw_scene(draw, p["scene"], x + 6, y + 22, w - 12, scene_h)
    text_w_max = w - 14
    ty = y + 22 + scene_h + 4
    f_head = load_font(SERIF_B, head_size)
    for line in wrap_strict(draw, p["head"], f_head, text_w_max, 2):
        draw.text((x + 7, ty), line, font=f_head, fill=INK)
        ty += head_step
    f_fact = load_font(SANS_SB, SIZE_FACT)
    fact_top = (y + 150) if lead else (y + 144)
    fy = fact_top
    for line in wrap_strict(draw, p["facts"], f_fact, text_w_max, 2):
        draw.text((x + 7, fy), line, font=f_fact, fill=(51, 51, 51))
        fy += 14 if lead else 16
    if lead:
        # WHY sits clear of both the fact lines above (ink ends about
        # y+176) and the footer below (ink starts about y+193).
        f_why = load_font(SANS_SB, SIZE_WHY)
        for line in wrap_strict(draw, p["why"], f_why, text_w_max, 1):
            draw.text((x + 7, y + 179), line, font=f_why, fill=INK)
    foot_y = y + h - 13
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
    draw.text((MARGIN, 6), "THURSDAY, 3 DECEMBER 2026", font=f_date,
              fill=WHITE)
    f_sub = load_font(SANS_SB, SIZE_SUBTITLE)
    draw.text((MARGIN, 60), SUBTITLE, font=f_sub, fill=(210, 222, 238))
    f_num = load_font(SANS_B, SIZE_CHIP_NUM)
    f_lab = load_font(SANS_B, SIZE_CHIP_LABEL)
    chip_w, chip_h, gap = 168, 20, 4
    x0 = W - MARGIN - chip_w * 2 - gap
    for i, (num, label) in enumerate(CHIPS):
        cx = x0 + (i % 2) * (chip_w + gap)
        cy = 48 + (i // 2) * (chip_h + gap)
        draw.rounded_rectangle([cx, cy, cx + chip_w, cy + chip_h], 3,
                               fill=WHITE)
        draw.text((cx + 5, cy + 1), num, font=f_num, fill=NAVY)
        lab_x = cx + 5 + text_w(draw, num, f_num) + 4
        draw.text((lab_x, cy + 5), label, font=f_lab, fill=INK)


def draw_strip(draw):
    f = load_font(SANS_B, SIZE_STRIP)
    draw.text((MARGIN, STRIP_Y + 4), STRIP_LINE1, font=f, fill=INK)
    draw.text((MARGIN, STRIP_Y + 20), STRIP_LINE2, font=f, fill=NAVY)
    draw.line([MARGIN, STRIP_Y + 32, W - MARGIN, STRIP_Y + 32],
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
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=RED,
                     outline=WHITE, width=2)
        s = str(n)
        draw.text((cx - text_w(draw, s, f_pin) / 2, cy - 6), s,
                  font=f_pin, fill=WHITE)
    f_note = load_font(SANS_SB, SIZE_MAP_NOTE)
    draw.text((x + 6, y + 180), MAP_NOTE1, font=f_note, fill=INK)
    draw.ellipse([x + 6, y + 198, x + 28, y + 220], fill=RED,
                 outline=WHITE, width=2)
    draw.text((x + 6 + 11 - text_w(draw, "9", f_pin) / 2, y + 203),
              "9", font=f_pin, fill=WHITE)
    draw.text((x + 34, y + 203), "GLOBAL = November record",
              font=f_note, fill=INK)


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
        y = MAP_Y + 22 + r * 20
        draw_also_row(draw, row, x, y)


def draw_date_check(draw):
    draw.rectangle([MARGIN, DATECHECK_Y0, W - MARGIN, DATECHECK_Y1],
                   fill=WHITE, outline=RULE, width=1)
    draw.rectangle([MARGIN, DATECHECK_Y0, MARGIN + 4, DATECHECK_Y1],
                   fill=RED)
    f = load_font(SANS_SB, SIZE_DATECHECK)
    lines = wrap_strict(draw, DATE_CHECK, f, 976, 2)
    for i, line in enumerate(lines):
        draw.text((MARGIN + 12, DATECHECK_Y0 + 5 + i * 15), line,
                  font=f, fill=INK)


def draw_footer(draw):
    f = load_font(SANS_R, SIZE_FOOTER)
    draw.text((MARGIN, FOOTER_Y0 + 3), FOOTER1, font=f, fill=INK)
    draw.text((MARGIN, FOOTER_Y0 + 16), FOOTER2, font=f, fill=INK)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_strip(d)
    # Lead row: Kyiv spans two columns; Kim and Delhi beside it.
    draw_card(d, PANELS[0], COL_X[0], LEAD_Y, KYIV_W, LEAD_H,
              SIZE_KYIV_HEAD, 30, 64, True)
    draw_card(d, PANELS[1], COL_X[2], LEAD_Y, COL_W, LEAD_H,
              SIZE_LEAD_HEAD, 27, 64, True)
    draw_card(d, PANELS[2], COL_X[3], LEAD_Y, COL_W, LEAD_H,
              SIZE_LEAD_HEAD, 27, 64, True)
    # Medium panels: Nepal, Haiti, Riyadh, Nvidia / Clipper,
    # November, Gaza, East China Sea.
    for i, p in enumerate(PANELS[3:7]):
        draw_card(d, p, COL_X[i], ROW2_Y, COL_W, PANEL_H,
                  SIZE_PANEL_HEAD, 25, 66, False)
    for i, p in enumerate(PANELS[7:11]):
        draw_card(d, p, COL_X[i], ROW3_Y, COL_W, PANEL_H,
                  SIZE_PANEL_HEAD, 25, 66, False)
    draw_map(d)
    draw_also(d)
    draw_date_check(d)
    draw_footer(d)
    return img


def save(img, path, colors=64):
    # 64-colour MEDIANCUT, no dither: measured 79,480B vs 86,687B at
    # 128 colours, with text equally sharp in the 300px check.
    pal = img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    pal.save(path, format="PNG", optimize=True)
    return pal


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    image = render()
    save(image, out)
    print(f"wrote {out}")
