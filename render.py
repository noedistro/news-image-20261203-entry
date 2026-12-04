#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image (v8.1).

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]

v8 (4 Dec 2026): readability rebuild after the Top-5 duel loss.
13 pictured panels (3 leads + 10 medium) with full-height scenes,
number circles and stat badges, 2-line specific headlines and
3-line facts; 20 ALSO rows; navy masthead; THURSDAY IN NUMBERS
stat band; taller pin map. 33 stories, 10 regions, 13 scenes.
Facts checked against freshness-0658.md (Kyiv Wed toll 25, 36 hurt;
Gaza boy buried Thu; Delhi states must ratify; Nvidia concedes
computers smuggled, denies knowing diversion; Trump energy law
and 63 pardons added; Houthi Riyadh promoted to a panel).
"""

import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

PAPER = (250, 246, 236)
INK = (24, 24, 28)
MUTED = (92, 88, 80)
RULE = (24, 24, 28)
RED = (178, 34, 34)
NAVY = (16, 42, 74)
TEAL = (14, 110, 110)
GOLD = (196, 138, 20)
GOLD_LT = (232, 196, 110)
GREEN = (22, 122, 62)
SKY = (168, 205, 232)
SEA = (44, 96, 150)
SAND = (232, 214, 170)
GREY = (120, 124, 130)
DARK = (30, 34, 48)
WHITE = (255, 255, 255)
CREAM = (244, 236, 214)
ORANGE = (214, 110, 30)
BROWN = (122, 82, 48)

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_SB = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


F_DATE = font(SERIF_B, 56)
F_LEAD_H = font(SERIF_B, 24)
F_GRID_H = font(SERIF_B, 17)
F_FACT = font(SANS_SB, 11)
F_FACT_L = font(SANS_SB, 12)
F_WHY = font(SANS_SB, 11)
F_TAG = font(SANS_B, 10)
F_TAG_S = font(SANS_B, 9)
F_SRC = font(SANS_B, 9)
F_ALSO = font(SANS_SB, 11)
F_ALSO_B = font(SANS_B, 11)
F_STAT_BIG = font(SANS_B, 23)
F_STAT_SUB = font(SANS_SB, 10)
F_STAT_LABEL = font(SANS_B, 11)
F_DATECHECK = font(SANS_SB, 11)
F_KICKER = font(SANS_B, 12)
F_SUB = font(SERIF, 15)
F_ZONE = font(SANS_B, 12)
F_PIN = font(SANS_B, 9)
F_BADGE = font(SANS_B, 9)
F_NUM = font(SANS_B, 12)
F_STRIP = font(SANS_B, 12)

# Panel stories 1-13. peg: TODAY = happened/first reported 3 Dec 2026;
# UPDATE = 3 Dec development of an earlier event (origin date in facts).
# chip: CONFIRMED / REPORTED / CLAIM / OFFICIAL. badge: stat pill drawn
# on the scene. scene: drawing key. Facts follow freshness-0658.md.
PANELS = [
    dict(n=1, tag="EUROPE · UKRAINE", peg="TODAY", chip="CONFIRMED",
         badge="5 KILLED",
         head="Kyiv struck again: 5 killed Thursday",
         facts="Thu strikes kill 5; 36 hurt, mayor says. Wed toll "
               "across Ukraine put at 25, incl. 10 in Kyiv.",
         why="Third day of strikes on the capital.",
         src="Reuters · Zmina · BBC", scene="kyiv"),
    dict(n=2, tag="EAST ASIA · CHINA", peg="UPDATE", chip="CONFIRMED",
         badge="VISIT ENDS",
         head="Kim ends China state visit, heads home",
         facts="Beijing said Thu the visit is over; Kim left "
               "Tianjin heading home.",
         why="Beijing-Pyongyang warms; Washington watches.",
         src="Reuters · KCNA", scene="kim"),
    dict(n=3, tag="SOUTH ASIA · INDIA", peg="TODAY", chip="CONFIRMED",
         badge="177-65",
         head="Delhi passes new map: 177-65",
         facts="Rajya Sabha 177-65 Thu; Lok Sabha 363-166 (1 Dec). "
               "States must ratify before assent.",
         why="850 seats + 33% women's quota move closer.",
         src="Hindu BusinessLine · LiveLaw", scene="delhi"),
    dict(n=4, tag="AFRICA · MAURITANIA", peg="UPDATE", chip="REPORTED",
         badge="224 FEARED",
         head="Up to 224 feared dead off Mauritania",
         facts="Boat capsized 1 Dec; 171 saved. Up to 224 feared "
               "- disputed; IOM: 100+ feared.",
         src="BBC · IOM", scene="boat"),
    dict(n=5, tag="MIDDLE EAST · SAUDI", peg="TODAY", chip="CONFIRMED",
         badge="4 INJURED",
         head="Houthi missile debris hits Riyadh tower",
         facts="Debris hit Olaya tower 01:59 local Thu; 4 hurt "
               "(2 Saudi, 2 Egyptian).",
         src="Reuters · SPA", scene="riyadh"),
    dict(n=6, tag="N.AMERICA · USA", peg="TODAY", chip="CONFIRMED",
         badge="HEARING THU",
         head="Nvidia chief concedes chips smuggled",
         facts="Concedes computers smuggled; denies knowing "
               "diversion. Records ordered kept.",
         src="AP · Senate", scene="chip"),
    dict(n=7, tag="GLOBAL · SPACE", peg="TODAY", chip="CONFIRMED",
         badge="20:14 UTC",
         head="Clipper slingshots past Earth",
         facts="Europa Clipper buzzed Earth 20:14 UTC Thu en "
               "route to Jupiter's moon.",
         src="NASA/JPL", scene="clipper"),
    dict(n=8, tag="GLOBAL · CLIMATE", peg="UPDATE", chip="OFFICIAL",
         badge="+2.05C",
         head="November is first month past 2C",
         facts="Nov averaged 2.05C above pre-industrial - first "
               "month past 2C (2 Dec data).",
         src="Copernicus · AP", scene="thermo"),
    dict(n=9, tag="EAST ASIA · S.KOREA", peg="TODAY", chip="OFFICIAL",
         badge="5 YEARS",
         head="Ex-first lady's 5-year term stands",
         facts="Court upholds 5 years Thu; separate 4-year term "
               "finalised 19 Nov.",
         src="Reuters · AP", scene="court"),
    dict(n=10, tag="MIDDLE EAST · GAZA", peg="UPDATE", chip="REPORTED",
         badge="20,000 TENTS",
         head="Storm floods Gaza tents; boy, 5, drowns",
         facts="Boy, 5, drowned Wed; buried Thu. 20,000+ tents "
               "flooded, 4,902 families.",
         src="BBC · UN News", scene="gaza"),
    dict(n=11, tag="EUROPE · GENEVA", peg="TODAY", chip="CONFIRMED",
         badge="5-3",
         head="Game 8 drawn: Sindarov leads 5-3",
         facts="Drawn in 41 moves Thu; Sindarov needs 2.5 pts. "
               "Game 9 Fri.",
         src="FIDE · Chess.com", scene="chess"),
    dict(n=12, tag="MIDDLE EAST · HORMUZ", peg="UPDATE", chip="CLAIM",
         badge="BRENT $92.94",
         head="Iran says tankers hit mines",
         facts="Claim 1 Dec, unconfirmed. Brent settled Thu "
               "$92.94, down 2.5%.",
         src="Reuters · Tasnim", scene="tanker"),
    dict(n=13, tag="OCEANIA · PNG", peg="UPDATE", chip="CONFIRMED",
         badge="81-25",
         head="PNG rejects Bougainville bid 81-25",
         facts="Vote 81-25 (2 Dec) against independence; "
               "Toroama: peace first.",
         src="RNZ · Reuters", scene="bougainville"),
]

# ALSO stories 14-33 (v8: UN Lebanon demoted from the panels; Trump
# energy law and 63 pardons added from freshness-0658; weak UPDATE
# rows Newcastle/Spain/Estonia moved to DATE CHECK):
# (number, headline, region tag, peg, chip, source)
ALSO = [
    (14, "Epstein bill to Trump", "N.AMERICA", "UPDATE", "CONFIRMED", "NPR"),
    (15, "UN: Lebanon war crimes", "M.EAST", "UPDATE", "OFFICIAL", "OHCHR"),
    (16, "Trump energy law", "N.AMERICA", "TODAY", "CONFIRMED", "Reuters"),
    (17, "Trump pardons 63", "N.AMERICA", "TODAY", "CONFIRMED", "AP"),
    (18, "Hasan: court halt Sat", "N.AMERICA", "UPDATE", "CONFIRMED", "AP"),
    (19, "California counts loss", "N.AMERICA", "UPDATE", "CONFIRMED", "AP"),
    (20, "Wall St mixed Thu close", "N.AMERICA", "TODAY", "CONFIRMED", "AP"),
    (21, "Eisenkot path narrows", "M.EAST", "UPDATE", "CONFIRMED", "Reuters"),
    (22, "Pope condemns church fires", "M.EAST", "UPDATE", "CONFIRMED", "AP"),
    (23, "Sudan, Somalia crisis", "AFRICA", "TODAY", "CONFIRMED", "UN News"),
    (24, "Gambia campaign ends", "AFRICA", "TODAY", "CONFIRMED", "AP"),
    (25, "Cape Town 122-bodies probe", "AFRICA", "UPDATE", "REPORTED", "BBC"),
    (26, "Niger raids: 40-52+ dead", "AFRICA", "UPDATE", "REPORTED", "Reuters"),
    (27, "Nepal toll 3,915 dead", "S.ASIA", "TODAY", "CONFIRMED", "Reuters"),
    (28, "Sensex falls 263 Thu", "S.ASIA", "TODAY", "CONFIRMED", "Hindu BL"),
    (29, "Thai acquittal upheld", "SE.ASIA", "TODAY", "CONFIRMED", "AP"),
    (30, "Muhyiddin acquitted", "SE.ASIA", "TODAY", "CONFIRMED", "Reuters"),
    (31, "Poland: NATO shoot-down", "EUROPE", "TODAY", "CLAIM", "AP"),
    (32, "Ex-first lady charged", "LAT.AMERICA", "TODAY", "CONFIRMED", "BBC"),
    (33, "GDP 1.9%; RBA hawkish", "OCEANIA", "UPDATE", "CONFIRMED", "ABS"),
]

REGION_ORDER = ["EUROPE", "N.AMERICA", "M.EAST", "AFRICA", "S.ASIA",
                "E.ASIA", "SE.ASIA", "LAT.AMERICA", "OCEANIA", "GLOBAL"]

STRIP = [
    ("5 + 25", "Kyiv Thu + Ukraine Wed"),
    ("224?", "disputed; IOM 100+"),
    ("177-65", "Delhi: Rajya Sabha"),
    ("20:14 UTC", "Clipper flyby"),
    ("5-3", "Sindarov leads"),
    ("2.05C", "Nov record (Copernicus)"),
]

TIMELINE = ("22:59 GMT Wed Riyadh 01:59 Thu local  ·  Thu morning Kyiv  ·  "
            "14:00 Game 8  ·  15:00 Huang  ·  20:14 Clipper")

DATE_CHECK = (
    "Buffett died 1 Dec. Kyiv first struck 2 Dec. UN Lebanon 1 Dec. "
    "Boat 1 Dec. Niger raids 30 Nov-1 Dec. Estonia shut since 1 Dec. "
    "Spain majority 29 Nov. Ahead: RBI Fri, Game 9 Fri, Gambia vote 5 Dec, "
    "Hasan execution Sat."
)


def tw(draw, text, f):
    box = draw.textbbox((0, 0), text, font=f)
    return box[2] - box[0]


def wrap(draw, text, f, max_w, max_lines):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if tw(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def chip(draw, x, y, label, fill, f=None):
    f = f or F_SRC
    w = tw(draw, label, f) + 10
    draw.rounded_rectangle([x, y, x + w, y + 13], 3, fill=fill)
    draw.text((x + 5, y + 2), label, font=f, fill=WHITE)
    return w


CHIP_FILL = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED, "OFFICIAL": NAVY}


def peg_chip(draw, x, y, peg):
    fill = TEAL if peg == "TODAY" else BROWN
    return chip(draw, x, y, peg, fill)


def scene_box(draw, x, y, w, h, bg):
    draw.rectangle([x, y, x + w, y + h], fill=bg, outline=RULE, width=1)
    return (x, y, x + w, y + h)


def draw_scene(draw, key, x, y, w, h):
    """One flat, chunky full scene per panel. All shapes drawn by hand."""
    if key == "kyiv":
        scene_box(draw, x, y, w, h, (22, 28, 52))
        for sx, sy in [(0.08, 0.12), (0.2, 0.2), (0.86, 0.1), (0.94, 0.22)]:
            draw.ellipse([x + w * sx, y + h * sy, x + w * sx + 3, y + h * sy + 3], fill=WHITE)
        draw.ellipse([x + w * 0.78, y + h * 0.08, x + w * 0.78 + 34, y + h * 0.3], fill=(96, 102, 118))
        draw.ellipse([x + w * 0.84, y + h * 0.04, x + w * 0.84 + 26, y + h * 0.22], fill=(120, 126, 140))
        ground = y + h * 0.86
        for i, bh in enumerate([0.55, 0.4, 0.66, 0.48, 0.6, 0.38, 0.52]):
            bx = x + 8 + i * (w - 16) / 7
            bw = (w - 16) / 7 - 5
            by = ground - bh * h
            draw.rectangle([bx, by, bx + bw, ground], fill=(54, 64, 94))
            for r in range(3):
                wy = by + 4 + r * (bh * h / 3.4)
                for c in range(2):
                    draw.rectangle([bx + 4 + c * (bw / 2), wy,
                                    bx + 4 + c * (bw / 2) + 5, wy + 5], fill=(245, 205, 95))
        draw.line([x + w * 0.1, y + 5, x + w * 0.5, y + h * 0.4], fill=(255, 120, 60), width=4)
        draw.line([x + w * 0.3, y + 4, x + w * 0.58, y + h * 0.34], fill=(255, 160, 80), width=3)
        cx, cy = x + w * 0.54, y + h * 0.44
        draw.ellipse([cx - 16, cy - 11, cx + 16, cy + 11], fill=(255, 150, 40))
        draw.ellipse([cx - 8, cy - 5, cx + 8, cy + 5], fill=(255, 225, 130))
        draw.rectangle([x, ground, x + w, y + h], fill=(16, 20, 36))
        for px in (0.22, 0.34, 0.68):
            hx, hy = x + w * px, ground - 9
            draw.ellipse([hx - 3, hy - 6, hx + 3, hy], fill=(230, 200, 170))
            draw.rectangle([hx - 3, hy, hx + 3, hy + 8], fill=(200, 60, 50))
        draw.rectangle([x + w * 0.78, ground - 7, x + w * 0.92, ground], fill=(210, 90, 40))
        draw.ellipse([x + w * 0.8, ground - 2, x + w * 0.8 + 5, ground + 3], fill=DARK)
        draw.ellipse([x + w * 0.88, ground - 2, x + w * 0.88 + 5, ground + 3], fill=DARK)
    elif key == "kim":
        scene_box(draw, x, y, w, h, SKY)
        draw.ellipse([x + w * 0.06, y + h * 0.08, x + w * 0.06 + 30, y + h * 0.26], fill=WHITE)
        draw.ellipse([x + w * 0.3, y + h * 0.05, x + w * 0.3 + 24, y + h * 0.2], fill=WHITE)
        draw.rectangle([x + w * 0.54, y + h * 0.32, x + w * 0.96, y + h * 0.8], fill=CREAM)
        draw.polygon([(x + w * 0.52, y + h * 0.32), (x + w * 0.75, y + h * 0.12), (x + w * 0.98, y + h * 0.32)], fill=RED)
        for i in range(5):
            cx = x + w * 0.59 + i * w * 0.07
            draw.rectangle([cx, y + h * 0.44, cx + 6, y + h * 0.76], fill=GREY)
        draw.line([x + w * 0.75, y + h * 0.12, x + w * 0.75, y + h * 0.02], fill=DARK, width=2)
        draw.rectangle([x + w * 0.75, y + h * 0.02, x + w * 0.81, y + h * 0.09], fill=RED)
        draw.rectangle([x + 6, y + h * 0.54, x + w * 0.5, y + h * 0.8], fill=(26, 92, 56))
        for i in range(4):
            draw.rectangle([x + 12 + i * w * 0.105, y + h * 0.59, x + 12 + i * w *  0.105 + 14, y + h * 0.7], fill=(240, 220, 140))
        draw.ellipse([x + w * 0.14, y + h * 0.8, x + w * 0.14 + 8, y + h * 0.87], fill=DARK)
        draw.ellipse([x + w * 0.4, y + h * 0.8, x + w * 0.4 + 8, y + h * 0.87], fill=DARK)
        for px in (0.62, 0.7, 0.86):
            hx, hy = x + w * px, y + h * 0.8
            draw.ellipse([hx - 3, hy - 7, hx + 3, hy - 1], fill=(230, 200, 170))
            draw.rectangle([hx - 3, hy - 1, hx + 3, hy + 7], fill=DARK)
        draw.rectangle([x, y + h * 0.88, x + w, y + h], fill=RED)
        for i in range(9):
            draw.rectangle([x + 10 + i * w / 9, y + h * 0.9, x + 14 + i * w / 9, y + h * 0.96], fill=DARK)
    elif key == "delhi":
        scene_box(draw, x, y, w, h, (222, 232, 244))
        draw.ellipse([x + w * 0.82, y + h * 0.06, x + w * 0.82 + 20, y + h * 0.26], fill=(250, 200, 60))
        draw.ellipse([x + w * 0.06, y + h * 0.1, x + w * 0.06 + 26, y + h * 0.26], fill=WHITE)
        cx = x + w * 0.4
        draw.pieslice([cx - w * 0.2, y + h * 0.14, cx + w * 0.2, y + h * 0.6], 180, 360, fill=(150, 84, 44))
        draw.rectangle([cx - 2, y + h * 0.06, cx + 2, y + h * 0.16], fill=DARK)
        draw.rectangle([x + w * 0.12, y + h * 0.4, x + w * 0.68, y + h * 0.8], fill=CREAM)
        for i in range(6):
            cx2 = x + w * 0.17 + i * w * 0.085
            draw.rectangle([cx2, y + h * 0.47, cx2 + 6, y + h * 0.76], fill=GREY)
        draw.rectangle([x + w * 0.08, y + h * 0.8, x + w * 0.72, y + h * 0.86], fill=(170, 120, 80))
        for px in (0.2, 0.32, 0.46, 0.58):
            hx, hy = x + w * px, y + h * 0.86
            draw.ellipse([hx - 3, hy - 7, hx + 3, hy - 1], fill=(200, 150, 110))
            draw.rectangle([hx - 3, hy - 1, hx + 3, hy + 7], fill=(60, 90, 160))
        draw.rectangle([x + w * 0.74, y + h * 0.26, x + w * 0.94, y + h * 0.52], fill=WHITE, outline=RULE)
        draw.line([x + w * 0.78, y + h * 0.4, x + w * 0.83, y + h * 0.47], fill=GREEN, width=4)
        draw.line([x + w * 0.83, y + h * 0.47, x + w * 0.91, y + h * 0.31], fill=GREEN, width=4)
        draw.rectangle([x + w * 0.74, y + h * 0.6, x + w * 0.94, y + h * 0.7], fill=(255, 153, 51))
        draw.rectangle([x + w * 0.74, y + h * 0.7, x + w * 0.94, y + h * 0.8], fill=WHITE)
        draw.rectangle([x + w * 0.74, y + h * 0.8, x + w * 0.94, y + h * 0.9], fill=(19, 136, 8))
        draw.ellipse([x + w * 0.82, y + h * 0.72, x + w * 0.86, y + h * 0.78], outline=NAVY, width=2)
    elif key == "boat":
        scene_box(draw, x, y, w, h, SEA)
        for r in range(3):
            for i in range(6):
                wx = x + 6 + i * w / 6
                wy = y + h * 0.52 + r * (h * 0.16)
                draw.arc([wx, wy, wx + w / 7, wy + h * 0.3], 0, 180, fill=SKY, width=2)
        draw.polygon([(x + w * 0.2, y + h * 0.42), (x + w * 0.62, y + h * 0.42),
                      (x + w * 0.54, y + h * 0.56), (x + w * 0.28, y + h * 0.56)], fill=BROWN)
        draw.line([x + w * 0.4, y + h * 0.42, x + w * 0.4, y + h * 0.2], fill=DARK, width=3)
        draw.polygon([(x + w * 0.4, y + h * 0.2), (x + w * 0.4, y + h * 0.4),
                      (x + w * 0.52, y + h * 0.4)], fill=CREAM)
        cx, cy = x + w * 0.78, y + h * 0.5
        rr = min(11, int(h * 0.42))
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=WHITE, width=4)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ORANGE, width=2)
        draw.ellipse([x + w * 0.08, y + h * 0.08, x + w * 0.08 + 18, y + h * 0.28], fill=(250, 200, 60))
    elif key == "riyadh":
        # New v8 scene: Olaya office tower at night, interception burst
        # and falling debris over the Riyadh skyline.
        scene_box(draw, x, y, w, h, (24, 30, 58))
        for sx, sy in [(0.06, 0.14), (0.18, 0.08), (0.9, 0.12)]:
            draw.ellipse([x + w * sx, y + h * sy, x + w * sx + 3, y + h * sy + 3], fill=WHITE)
        ground = y + h * 0.88
        for i, bh in enumerate([0.34, 0.5, 0.28, 0.44]):
            bx = x + 6 + i * (w * 0.2)
            bw = w * 0.15
            by = ground - bh * h
            draw.rectangle([bx, by, bx + bw, ground], fill=(52, 62, 92))
            for r in range(3):
                wy = by + 4 + r * (bh * h / 3.4)
                draw.rectangle([bx + 4, wy, bx + 9, wy + 4], fill=(245, 205, 95))
                draw.rectangle([bx + bw - 9, wy, bx + bw - 4, wy + 4], fill=(245, 205, 95))
        tx = x + w * 0.66
        twd = w * 0.2
        draw.rectangle([tx, y + h * 0.14, tx + twd, ground], fill=(70, 84, 120))
        draw.polygon([(tx, y + h * 0.14), (tx + twd / 2, y + h * 0.05),
                      (tx + twd, y + h * 0.14)], fill=(90, 104, 140))
        for r in range(5):
            wy = y + h * 0.2 + r * (h * 0.13)
            draw.rectangle([tx + 4, wy, tx + 9, wy + 4], fill=(245, 205, 95))
            draw.rectangle([tx + twd - 9, wy, tx + twd - 4, wy + 4], fill=(245, 205, 95))
        draw.rectangle([tx + twd * 0.3, y + h * 0.3, tx + twd * 0.7, y + h * 0.44],
                       fill=(255, 120, 50))
        cx, cy = x + w * 0.44, y + h * 0.26
        draw.ellipse([cx - 14, cy - 10, cx + 14, cy + 10], fill=(255, 150, 40))
        draw.ellipse([cx - 7, cy - 5, cx + 7, cy + 5], fill=(255, 225, 130))
        for dx, dy in [(-18, -8), (18, -6), (-12, 10), (14, 10), (0, -14)]:
            draw.line([cx, cy, cx + dx, cy + dy], fill=(255, 190, 90), width=2)
        draw.line([x + w * 0.08, y + 4, cx - 8, cy - 4], fill=(255, 120, 60), width=3)
        draw.line([cx + 8, cy + 4, tx + twd * 0.4, y + h * 0.34], fill=(255, 160, 80), width=2)
        for px, py in [(0.52, 0.5), (0.58, 0.62), (0.48, 0.66)]:
            draw.ellipse([x + w * px, y + h * py, x + w * px + 4, y + h * py + 4],
                         fill=(255, 190, 90))
        draw.rectangle([x, ground, x + w, y + h], fill=(16, 20, 36))
        for px in (0.24, 0.34):
            hx, hy = x + w * px, ground - 8
            draw.ellipse([hx - 3, hy - 6, hx + 3, hy], fill=(230, 200, 170))
            draw.rectangle([hx - 3, hy, hx + 3, hy + 8], fill=(200, 60, 50))
    elif key == "chip":
        scene_box(draw, x, y, w, h, (232, 236, 240))
        for i in range(4):
            cx = x + 10 + i * w * 0.12
            draw.rectangle([cx, y + h * 0.3, cx + 7, y + h * 0.84], fill=(150, 160, 175))
        draw.polygon([(x + 6, y + h * 0.3), (x + w * 0.28, y + h * 0.14), (x + w * 0.5, y + h * 0.3)], fill=(120, 130, 150))
        cx, cy = x + w * 0.72, y + h * 0.5
        draw.rectangle([cx - 18, cy - 8, cx + 18, cy + 8], fill=(24, 90, 60), outline=DARK)
        draw.rectangle([cx - 8, cy - 3, cx + 8, cy + 3], fill=(60, 180, 110))
        for i in range(4):
            px = cx - 14 + i * 9
            draw.line([px, cy - 8, px, cy - 12], fill=GOLD, width=3)
            draw.line([px, cy + 8, px, cy + 12], fill=GOLD, width=3)
        draw.line([x + w * 0.55, y + h * 0.78, x + w * 0.9, y + h * 0.78], fill=DARK, width=3)
        draw.rectangle([x + w * 0.6, y + h * 0.6, x + w * 0.85, y + h * 0.76], fill=WHITE, outline=GREY)
    elif key == "clipper":
        scene_box(draw, x, y, w, h, (14, 24, 54))
        for sx, sy in [(0.12, 0.2), (0.3, 0.12), (0.55, 0.18), (0.8, 0.14), (0.9, 0.3), (0.2, 0.4)]:
            draw.ellipse([x + w * sx, y + h * sy, x + w * sx + 3, y + h * sy + 3], fill=WHITE)
        draw.ellipse([x + w * 0.18, y + h * 0.52, x + w * 0.78, y + h * 1.3], fill=(52, 120, 190))
        draw.polygon([(x + w * 0.36, y + h * 0.66), (x + w * 0.48, y + h * 0.62),
                      (x + w * 0.5, y + h * 0.78), (x + w * 0.38, y + h * 0.8)], fill=(66, 150, 80))
        draw.arc([x + w * 0.05, y + h * 0.05, x + w * 0.95, y + h * 0.95], 300, 60, fill=(255, 210, 90), width=2)
        cx, cy = x + w * 0.8, y + h * 0.3
        draw.rectangle([cx - 5, cy - 5, cx + 5, cy + 5], fill=(220, 220, 230))
        draw.rectangle([cx - 24, cy - 3, cx - 7, cy + 3], fill=(90, 130, 210))
        draw.rectangle([cx + 7, cy - 3, cx + 24, cy + 3], fill=(90, 130, 210))
    elif key == "thermo":
        # New v8 full scene: globe, thermometer and bars rising past
        # the 2C line.
        scene_box(draw, x, y, w, h, (20, 30, 60))
        cx, cy = x + w * 0.24, y + h * 0.52
        rr = max(10, int(h * 0.36))
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(52, 120, 190))
        draw.polygon([(cx - rr * 0.5, cy - rr * 0.3), (cx + rr * 0.1, cy - rr * 0.5),
                      (cx + rr * 0.3, cy + rr * 0.2), (cx - rr * 0.2, cy + rr * 0.4)], fill=(66, 150, 80))
        draw.arc([cx - rr, cy - rr * 0.4, cx + rr, cy + rr * 0.4], 0, 180, fill=SKY, width=1)
        base = y + h * 0.88
        heights = [0.22, 0.34, 0.46, 0.62, 0.78]
        for i, bh in enumerate(heights):
            bx = x + w * 0.46 + i * w * 0.09
            fill = (255, 120, 50) if i == 4 else (240, 170, 70)
            draw.rectangle([bx, base - bh * h, bx + w * 0.06, base], fill=fill)
        line_y = base - 0.6 * h
        draw.line([x + w * 0.44, line_y, x + w * 0.94, line_y], fill=WHITE, width=2)
        draw.text((x + w * 0.46, line_y - 11), "2C", font=F_TAG_S, fill=WHITE)
        tx = x + w * 0.93
        draw.rounded_rectangle([tx - 4, y + h * 0.12, tx + 4, y + h * 0.8], 4, fill=WHITE)
        draw.rectangle([tx - 2, y + h * 0.2, tx + 2, y + h * 0.78], fill=RED)
        br = max(5, int(h * 0.14))
        draw.ellipse([tx - br, y + h * 0.82 - br, tx + br, y + h * 0.82 + br], fill=RED)
        draw.line([x + w * 0.44, base, x + w * 0.96, base], fill=WHITE, width=2)
    elif key == "court":
        # New v8 full scene: courthouse, gavel and the 5-year verdict.
        scene_box(draw, x, y, w, h, (232, 234, 238))
        draw.polygon([(x + 8, y + h * 0.3), (x + w * 0.3, y + h * 0.1),
                      (x + w * 0.52, y + h * 0.3)], fill=(90, 100, 120))
        draw.rectangle([x + 8, y + h * 0.3, x + w * 0.52, y + h * 0.84], fill=CREAM)
        for i in range(4):
            cx = x + w * 0.13 + i * w * 0.1
            draw.rectangle([cx, y + h * 0.4, cx + 6, y + h * 0.8], fill=GREY)
        draw.rectangle([x + 6, y + h * 0.84, x + w * 0.54, y + h * 0.9], fill=(170, 160, 140))
        draw.ellipse([x + w * 0.26, y + h * 0.16, x + w * 0.34, y + h * 0.26], fill=GOLD)
        gx, gy = x + w * 0.7, y + h * 0.36
        draw.rectangle([gx - 17, gy - 7, gx + 17, gy + 7], fill=BROWN)
        draw.rectangle([gx - 17, gy - 7, gx - 12, gy + 7], fill=(90, 60, 35))
        draw.rectangle([gx + 12, gy - 7, gx + 17, gy + 7], fill=(90, 60, 35))
        draw.line([gx + 9, gy + 5, gx + 26, gy + 20], fill=BROWN, width=5)
        draw.rectangle([gx - 22, y + h * 0.78, gx + 22, y + h * 0.84], fill=DARK)
        draw.rectangle([x + w * 0.86, y + h * 0.12, x + w * 0.97, y + h * 0.62], fill=RED)
        draw.text((x + w * 0.885, y + h * 0.2), "5", font=F_NUM, fill=WHITE)
        draw.text((x + w * 0.87, y + h * 0.44), "YR", font=F_TAG_S, fill=WHITE)
        for px in (0.62, 0.72):
            hx, hy = x + w * px, y + h * 0.84
            draw.ellipse([hx - 3, hy - 7, hx + 3, hy - 1], fill=(230, 200, 170))
            draw.rectangle([hx - 3, hy - 1, hx + 3, hy + 7], fill=DARK)
    elif key == "gaza":
        scene_box(draw, x, y, w, h, (120, 140, 160))
        for i in range(3):
            tx = x + 10 + i * w * 0.3
            draw.polygon([(tx, y + h * 0.84), (tx + w * 0.13, y + h * 0.42), (tx + w * 0.26, y + h * 0.84)], fill=CREAM, outline=GREY)
        draw.rectangle([x, y + h * 0.84, x + w, y + h], fill=SEA)
        for i in range(8):
            rx = x + 8 + i * w / 8
            draw.line([rx, y + 4, rx - 5, y + 14], fill=SKY, width=2)
            draw.line([rx + 6, y + h * 0.2, rx + 1, y + h * 0.2 + 10], fill=SKY, width=2)
        hx, hy = x + w * 0.52, y + h * 0.84
        draw.ellipse([hx - 3, hy - 9, hx + 3, hy - 3], fill=(200, 150, 110))
        draw.rectangle([hx - 3, hy - 3, hx + 3, hy + 5], fill=(60, 90, 160))
    elif key == "chess":
        scene_box(draw, x, y, w, h, (240, 232, 210))
        s = min(w * 0.52, h * 0.84) / 4
        ox, oy = x + 8, y + (h - 4 * s) / 2
        for r in range(4):
            for c in range(4):
                fill = (70, 50, 30) if (r + c) % 2 else (245, 240, 220)
                draw.rectangle([ox + c * s, oy + r * s, ox + (c + 1) * s, oy + (r + 1) * s], fill=fill)
        draw.ellipse([ox + s * 1.2, oy + s * 0.2, ox + s * 1.8, oy + s * 0.8], fill=DARK)
        draw.ellipse([ox + s * 2.2, oy + s * 2.2, ox + s * 2.8, oy + s * 2.8], fill=WHITE, outline=DARK)
        cx, cy = x + w * 0.78, y + h * 0.5
        r = max(7, int(h * 0.32))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=DARK, width=2)
        draw.line([cx, cy, cx, cy - r + 3], fill=DARK, width=2)
        draw.line([cx, cy, cx + r - 3, cy + 2], fill=RED, width=2)
    elif key == "tanker":
        scene_box(draw, x, y, w, h, (190, 214, 230))
        draw.rectangle([x, y + h * 0.68, x + w, y + h], fill=SEA)
        draw.polygon([(x + w * 0.14, y + h * 0.68), (x + w * 0.84, y + h * 0.68),
                      (x + w * 0.78, y + h * 0.56), (x + w * 0.2, y + h * 0.56)], fill=(60, 60, 70))
        draw.rectangle([x + w * 0.68, y + h * 0.34, x + w * 0.8, y + h * 0.56], fill=WHITE, outline=GREY)
        draw.rectangle([x + w * 0.3, y + h * 0.48, x + w * 0.62, y + h * 0.56], fill=ORANGE)
        cx, cy = x + w * 0.5, y + h * 0.76
        draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=DARK)
        for a in range(6):
            import math
            ex = cx + 8 * math.cos(a * math.pi / 3)
            ey = cy + 8 * math.sin(a * math.pi / 3)
            draw.line([cx, cy, ex, ey], fill=DARK, width=2)
        draw.ellipse([cx + 12, cy - 6, cx + 18, cy], outline=RED, width=2)
        draw.polygon([(x + w * 0.88, y + h * 0.2), (x + w * 0.97, y + h * 0.68),
                      (x + w * 0.82, y + h * 0.68)], fill=(150, 140, 110))
    elif key == "bougainville":
        scene_box(draw, x, y, w, h, SEA)
        draw.polygon([(x + w * 0.1, y + h * 0.66), (x + w * 0.34, y + h * 0.36),
                      (x + w * 0.62, y + h * 0.44), (x + w * 0.9, y + h * 0.66)], fill=(66, 150, 80))
        draw.polygon([(x + w * 0.3, y + h * 0.42), (x + w * 0.44, y + h * 0.24), (x + w * 0.56, y + h * 0.44)], fill=(50, 120, 65))
        draw.rectangle([x + w * 0.68, y + h * 0.52, x + w * 0.92, y + h * 0.92], fill=WHITE, outline=RULE)
        draw.line([x + w * 0.72, y + h * 0.72, x + w * 0.79, y + h * 0.84], fill=GREEN, width=2)
        draw.line([x + w * 0.79, y + h * 0.84, x + w * 0.89, y + h * 0.6], fill=GREEN, width=2)
        draw.ellipse([x + w * 0.06, y + h * 0.08, x + w * 0.06 + 18, y + h * 0.28], fill=(250, 200, 60))
    else:
        scene_box(draw, x, y, w, h, GREY)


# Simplified world outline for the pin map (own polygons, rough shapes).
CONTINENTS = [
    [(0.01, 0.32), (0.04, 0.16), (0.09, 0.07), (0.16, 0.05), (0.23, 0.07), (0.28, 0.05),
     (0.305, 0.11), (0.29, 0.17), (0.30, 0.23), (0.27, 0.29), (0.275, 0.35), (0.25, 0.39),
     (0.24, 0.44), (0.255, 0.47), (0.225, 0.47), (0.19, 0.44), (0.165, 0.50), (0.145, 0.53),
     (0.13, 0.49), (0.09, 0.42), (0.04, 0.39), (0.015, 0.36)],
    [(0.195, 0.55), (0.24, 0.52), (0.295, 0.54), (0.325, 0.62), (0.31, 0.72), (0.29, 0.84),
     (0.27, 0.95), (0.25, 0.96), (0.235, 0.84), (0.215, 0.70), (0.20, 0.61)],
    [(0.41, 0.32), (0.415, 0.25), (0.445, 0.22), (0.455, 0.15), (0.495, 0.08), (0.54, 0.09),
     (0.545, 0.16), (0.575, 0.17), (0.575, 0.24), (0.55, 0.29), (0.52, 0.27), (0.50, 0.31),
     (0.475, 0.30), (0.46, 0.35), (0.44, 0.35), (0.42, 0.35)],
    [(0.42, 0.16), (0.44, 0.13), (0.445, 0.20), (0.425, 0.22)],
    [(0.425, 0.42), (0.46, 0.38), (0.53, 0.38), (0.57, 0.41), (0.60, 0.47), (0.585, 0.54),
     (0.56, 0.62), (0.545, 0.74), (0.52, 0.82), (0.495, 0.80), (0.47, 0.67), (0.445, 0.55),
     (0.43, 0.49)],
    [(0.565, 0.65), (0.585, 0.66), (0.575, 0.77), (0.56, 0.75)],
    [(0.575, 0.22), (0.61, 0.09), (0.71, 0.04), (0.83, 0.05), (0.92, 0.11), (0.905, 0.20),
     (0.855, 0.25), (0.835, 0.34), (0.795, 0.38), (0.775, 0.47), (0.755, 0.56), (0.735, 0.49),
     (0.715, 0.42), (0.69, 0.50), (0.672, 0.62), (0.655, 0.55), (0.64, 0.44), (0.62, 0.42),
     (0.605, 0.36), (0.59, 0.44), (0.575, 0.32)],
    [(0.845, 0.30), (0.868, 0.25), (0.885, 0.20), (0.872, 0.31), (0.85, 0.35)],
    [(0.715, 0.63), (0.76, 0.63), (0.78, 0.66), (0.725, 0.67)],
    [(0.80, 0.60), (0.845, 0.61), (0.835, 0.65), (0.80, 0.64)],
    [(0.775, 0.70), (0.82, 0.64), (0.885, 0.64), (0.915, 0.70), (0.90, 0.80), (0.85, 0.85),
     (0.795, 0.84), (0.77, 0.78)],
    [(0.93, 0.83), (0.952, 0.87), (0.94, 0.92), (0.922, 0.88)],
]

# Pins match panels 1-13: Kyiv, Tianjin, Delhi, Mauritania, Riyadh,
# Washington DC, mid-Atlantic (Clipper), global (climate), Seoul,
# Gaza, Geneva, Hormuz, PNG.
PINS = {
    1: (0.568, 0.23), 2: (0.805, 0.30), 3: (0.672, 0.48), 4: (0.435, 0.47),
    5: (0.60, 0.46), 6: (0.24, 0.32), 7: (0.36, 0.55), 8: (0.52, 0.62),
    9: (0.85, 0.33), 10: (0.575, 0.38), 11: (0.475, 0.24), 12: (0.645, 0.42),
    13: (0.92, 0.62),
}


def region_counts():
    counts = {r: 0 for r in REGION_ORDER}
    key = {"EUROPE": "EUROPE", "EAST ASIA": "E.ASIA", "SOUTH ASIA": "S.ASIA",
           "MIDDLE EAST": "M.EAST", "AFRICA": "AFRICA", "N.AMERICA": "N.AMERICA",
           "GLOBAL": "GLOBAL", "OCEANIA": "OCEANIA"}
    for p in PANELS:
        counts[key[p["tag"].split(" · ")[0]]] += 1
    for row in ALSO:
        counts[row[2]] += 1
    return counts


def number_circle(draw, cx, cy, n, r=11):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHITE, width=2)
    s = str(n)
    draw.text((cx - tw(draw, s, F_NUM) / 2, cy - 7), s, font=F_NUM, fill=WHITE)


def badge_pill(draw, x_right, y_bottom, label):
    w = tw(draw, label, F_BADGE) + 12
    draw.rounded_rectangle([x_right - w, y_bottom - 15, x_right, y_bottom], 4, fill=RED)
    draw.text((x_right - w + 6, y_bottom - 12), label, font=F_BADGE, fill=WHITE)
    return w


def draw_panel(draw, p, x, y, w, h, lead):
    # White card; full scene on top with number circle, stat badge and
    # a navy tag strip; 2-line headline; facts; source + chip at foot.
    draw.rectangle([x, y, x + w, y + h], fill=WHITE, outline=RULE, width=1)
    if lead:
        draw.rectangle([x, y, x + w, y + 4], fill=RED)
    scene_h = 90 if lead else 54
    sx, sy, sw = x + 5, y + 5, w - 10
    draw_scene(draw, p["scene"], sx, sy, sw, scene_h)
    number_circle(draw, sx + 13, sy + 13, p["n"], 11 if lead else 10)
    strip_y = sy + scene_h - 14
    badge_pill(draw, sx + sw - 4, strip_y - 3, p["badge"])
    draw.rectangle([sx, strip_y, sx + sw, sy + scene_h], fill=NAVY)
    draw.text((sx + 5, strip_y + 3), p["tag"], font=F_TAG_S, fill=WHITE)
    peg_w = tw(draw, p["peg"], F_SRC) + 10
    peg_chip(draw, sx + sw - 4 - peg_w, strip_y + 1, p["peg"])
    ty = sy + scene_h + 3
    if lead:
        # h200 budget: scene 90, headline 2x24, facts 2x13, WHY 1 line,
        # source row anchored at the foot - no overlap.
        for line in wrap(draw, p["head"], F_LEAD_H, w - 14, 2):
            draw.text((x + 7, ty), line, font=F_LEAD_H, fill=INK)
            ty += 24
        for line in wrap(draw, p["facts"], F_FACT_L, w - 14, 2):
            draw.text((x + 7, ty), line, font=F_FACT_L, fill=INK)
            ty += 13
        draw.text((x + 7, ty), "WHY: ", font=F_WHY, fill=RED)
        why_x = x + 7 + tw(draw, "WHY: ", F_WHY)
        for line in wrap(draw, p["why"], F_WHY, w - 14 - (why_x - x - 7), 1):
            draw.text((why_x, ty), line, font=F_WHY, fill=INK)
    else:
        # h146 budget: scene 54, headline 2x18, facts 3x11, source foot.
        for line in wrap(draw, p["head"], F_GRID_H, w - 12, 2):
            draw.text((x + 6, ty), line, font=F_GRID_H, fill=INK)
            ty += 18
        for line in wrap(draw, p["facts"], F_FACT, w - 12, 3):
            draw.text((x + 6, ty), line, font=F_FACT, fill=INK)
            ty += 11
    by = y + h - 14
    draw.text((x + 6, by + 2), "SOURCE: " + p["src"], font=F_SRC, fill=MUTED)
    cx = x + w - 6 - (tw(draw, p["chip"], F_SRC) + 10)
    chip(draw, cx, by, p["chip"], CHIP_FILL[p["chip"]])


def draw_also_row(draw, row, x, y, col_w):
    n, head, region, peg, ch, src = row
    peg_l = "T" if peg == "TODAY" else "U"
    cx = x
    draw.text((cx, y), f"{n} {peg_l}", font=F_ALSO_B, fill=INK)
    cx += tw(draw, f"{n} {peg_l}", F_ALSO_B) + 5
    draw.text((cx, y), region, font=F_ALSO_B, fill=RED)
    cx += tw(draw, region, F_ALSO_B) + 5
    tail = f" - {src} · "
    tail_w = tw(draw, tail, F_ALSO) + tw(draw, ch, F_ALSO_B)
    head_room = x + col_w - cx - tail_w
    head_lines = wrap(draw, head, F_ALSO, head_room, 1)
    head_text = head_lines[0] if head_lines else head
    draw.text((cx, y), head_text, font=F_ALSO, fill=INK)
    cx += tw(draw, head_text, F_ALSO)
    draw.text((cx, y), tail, font=F_ALSO, fill=MUTED)
    cx += tw(draw, tail, F_ALSO)
    draw.text((cx, y), ch, font=F_ALSO_B, fill=CHIP_FILL[ch])


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    counts = region_counts()
    total = len(PANELS) + len(ALSO)
    n_regions = sum(1 for v in counts.values() if v > 0)

    # Masthead y0-116: navy, gold kicker, white date, 5-story sublead.
    d.rectangle([0, 0, W, 116], fill=NAVY)
    d.text((10, 8), "THE WORLD IN ONE DAY", font=F_KICKER, fill=GOLD_LT)
    right = f"{total} STORIES · {n_regions} REGIONS · 13 DRAWN SCENES"
    d.text((W - 10 - tw(d, right, F_KICKER), 8), right, font=F_KICKER, fill=WHITE)
    d.text((8, 24), "Thursday 3 December 2026", font=F_DATE, fill=WHITE)
    d.text((10, 88), "Kyiv struck again  ·  Kim ends visit  ·  Delhi passes map  ·  "
                     "Riyadh tower hit  ·  Clipper 20:14 UTC",
           font=F_SUB, fill=(210, 222, 238))
    d.rectangle([0, 112, W, 116], fill=RED)

    # Stat band y116-166: THURSDAY IN NUMBERS, six big figures.
    d.rectangle([0, 116, W, 166], fill=CREAM)
    d.text((10, 118), "THURSDAY IN NUMBERS", font=F_STAT_LABEL, fill=RED)
    stat_w = (W - 16) // 6
    for i, (big, sub) in enumerate(STRIP):
        cx = 8 + i * stat_w + 6
        d.text((cx, 129), big, font=F_STAT_BIG, fill=NAVY)
        d.text((cx, 153), sub, font=F_STAT_SUB, fill=INK)
        if i:
            d.line([8 + i * stat_w, 130, 8 + i * stat_w, 160], fill=(196, 186, 158), width=1)
    d.line([0, 166, W, 166], fill=RULE, width=1)

    # Region counts + UTC timeline y166-198.
    parts = "  ·  ".join(f"{r} {counts[r]}" for r in REGION_ORDER if counts[r] > 0)
    d.text((10, 170), parts, font=F_STRIP, fill=INK)
    d.text((10, 184), TIMELINE, font=F_STRIP, fill=RED)
    d.line([8, 198, W - 8, 198], fill=RULE, width=1)

    # Leads 1-3 y202-402 (h200): 90px scenes, 24px headlines.
    lead_w = (W - 16 - 12) // 3
    for i in range(3):
        draw_panel(d, PANELS[i], 8 + i * (lead_w + 6), 202, lead_w, 200, True)

    # Medium panels 4-13 y406-702: 2 rows x 5 cols of h146.
    gw = (W - 16 - 24) // 5
    for i, p in enumerate(PANELS[3:]):
        gx = 8 + (i % 5) * (gw + 6)
        gy = 406 + (i // 5) * 150
        draw_panel(d, p, gx, gy, gw, 146, False)

    # Map (left 330px) + ALSO (right) y706-918.
    d.rectangle([8, 706, 338, 918], fill=(214, 230, 240), outline=RULE, width=1)
    d.text((14, 710), "WHERE IT HAPPENED", font=F_ZONE, fill=INK)
    d.text((14, 724), "PINS 1-13 = PICTURED STORIES", font=F_TAG, fill=RED)
    mx, my, mw, mh = 14, 742, 318, 132
    for poly in CONTINENTS:
        pts = [(mx + px * mw, my + py * mh) for px, py in poly]
        d.polygon(pts, fill=(196, 186, 158), outline=(140, 130, 102))
    for n, (px, py) in PINS.items():
        cx, cy = mx + px * mw, my + py * mh
        d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=RED, outline=WHITE, width=1)
        s = str(n)
        d.text((cx - tw(d, s, F_PIN) / 2, cy - 5), s, font=F_PIN, fill=WHITE)
    d.text((14, 880), "7 = mid-Atlantic (Clipper flyby).", font=F_FACT, fill=INK)
    d.text((14, 894), "8 = global: the November record.", font=F_FACT, fill=INK)
    d.text((14, 906), "33 stories · 10 regions · 13 scenes.", font=F_TAG, fill=NAVY)

    d.text((352, 708), "ALSO - STORIES 14-33", font=F_ZONE, fill=INK)
    d.text((352 + tw(d, "ALSO - STORIES 14-33", F_ZONE) + 10, 710),
           "(T = TODAY · U = UPDATE)", font=F_TAG, fill=RED)
    col_w2 = (W - 352 - 8 - 12) // 2
    rows = 10
    for i, row in enumerate(ALSO):
        col, r = i // rows, i % rows
        x = 352 + col * (col_w2 + 12)
        y = 728 + r * 19
        draw_also_row(d, row, x, y, col_w2)
    d.line([352, 920, W - 8, 920], fill=RULE, width=1)

    # DATE CHECK y922-968 (v8.1: taller box so both text lines sit
    # fully inside it, clear of the footer legend below).
    d.rectangle([8, 922, W - 8, 968], outline=RED, width=1)
    d.text((14, 925), "DATE CHECK - NOT 3 DECEMBER", font=F_ZONE, fill=RED)
    dy = 941
    for line in wrap(d, DATE_CHECK, F_DATECHECK, W - 28, 2):
        d.text((14, dy), line, font=F_DATECHECK, fill=INK)
        dy += 12

    # Footer y971-1019: chip legend + closing lines.
    lx = 10
    for label, expl in [("CONFIRMED", "2+ outlets"), ("REPORTED", "1 outlet"),
                        ("CLAIM", "party claim"), ("OFFICIAL", "official report")]:
        lx += chip(d, lx, 971, label, CHIP_FILL[label]) + 3
        d.text((lx, 973), expl, font=F_SRC, fill=INK)
        lx += tw(d, expl, F_SRC) + 10
    lx += peg_chip(d, lx, 971, "TODAY") + 3
    d.text((lx, 973), "3 Dec event", font=F_SRC, fill=INK)
    lx += tw(d, "3 Dec event", F_SRC) + 10
    lx += peg_chip(d, lx, 971, "UPDATE") + 3
    d.text((lx, 973), "3 Dec update, origin dated", font=F_SRC, fill=INK)
    d.text((10, 987), "Every story happened or was first reported Thursday 3 December 2026. "
                      "Updates name the earlier date.",
           font=F_SRC, fill=INK)
    d.text((10, 998), "Scenes drawn, not photos. Sources named per story; "
                      "numbers checked 4 Dec 2026.",
           font=F_SRC, fill=INK)
    d.text((10, 1009), "THE WORLD IN ONE DAY - Thu 3 Dec 2026 - 33 stories · 10 regions · 13 scenes",
           font=F_TAG, fill=NAVY)
    return img


def save(img, path):
    pal = img.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal.save(path, format="PNG", optimize=True)
    return pal


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    image = render()
    save(image, out)
    print(f"wrote {out}")
