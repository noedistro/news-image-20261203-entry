#!/usr/bin/env python3
"""Render the Thursday 3 December 2026 one-day newspaper image.

Local build tool only: the grader runs main.ts, which copies entry.png.
This script draws the whole front page with Pillow from the story data
below, so every headline, number and source on the page can be checked
against the data. It is deterministic: no clock, no unseeded random,
fixed palette, fixed layout. Run: python3 render.py [out.png]
"""

import sys
import textwrap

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
PINK = (214, 150, 150)

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_SB = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


F_DATE = font(SERIF_B, 62)
F_LEAD_H = font(SERIF_B, 25)
F_GRID_H = font(SERIF_B, 17)
F_FACT = font(SANS_SB, 12)
F_FACT_L = font(SANS_SB, 13)
F_TAG = font(SANS_B, 11)
F_TAG_S = font(SANS_B, 10)
F_SRC = font(SANS_B, 10)
F_ALSO = font(SANS_SB, 11)
F_SMALL = font(SANS_SB, 11)
F_STRIP_BIG = font(SANS_B, 21)
F_STRIP_SUB = font(SANS_SB, 10)
F_KICKER = font(SANS_B, 13)
F_SUB = font(SERIF, 16)
F_ZONE = font(SANS_B, 13)

# Panel stories 1-15. peg: TODAY = happened/first reported 3 Dec 2026;
# UPDATE = 3 Dec development of an earlier event (origin date in facts).
# chip: CONFIRMED / REPORTED / CLAIM / OFFICIAL. scene: drawing key.
PANELS = [
    dict(n=1, tag="EUROPE · UKRAINE · WAR", peg="UPDATE", chip="CONFIRMED",
         head="Kyiv counts its dead",
         facts="8 killed in Kyiv, 6 in Kharkiv, 17 in Ukraine, officials say (struck 2 Dec).",
         src="BBC · AP", scene="kyiv"),
    dict(n=2, tag="EAST ASIA · CHINA · DIPLOMACY", peg="UPDATE", chip="CONFIRMED",
         head="Kim ends Beijing visit, heads home",
         facts="First state visit since 1982 ends; Seoul expects him home today (arrived 1 Dec).",
         src="Reuters · KCNA", scene="kim"),
    dict(n=3, tag="SOUTH ASIA · INDIA · POLITICS", peg="TODAY", chip="CONFIRMED",
         head="Delhi upper house votes on new map",
         facts="Lok Sabha 363-166 on 1 Dec; Rajya Sabha votes today (needs 163). 33% women.",
         src="PTI · Jagran", scene="delhi"),
    dict(n=4, tag="MIDDLE EAST · LEBANON · LAW", peg="UPDATE", chip="OFFICIAL",
         head="UN report: war crimes in Lebanon",
         facts="Released 1 Dec: reasonable grounds, both sides; 3,798 killed Mar-Jun.",
         src="OHCHR · HRW", scene="un"),
    dict(n=5, tag="AFRICA · MAURITANIA · MIGRATION", peg="UPDATE", chip="REPORTED",
         head="Mauritania boat toll disputed",
         facts="Capsized 1 Dec: official says 224 dead; IOM verifies 100+ feared.",
         src="BBC · IOM", scene="boat"),
    dict(n=6, tag="NORTH AMERICA · USA · POLITICS", peg="UPDATE", chip="CONFIRMED",
         head="Epstein bill awaits Trump",
         facts="Senate unanimous 2 Dec, House 419-4; signing uncertain, DOJ opposes.",
         src="NPR · Reuters", scene="epstein"),
    dict(n=7, tag="NORTH AMERICA · USA · ECONOMY", peg="TODAY", chip="CONFIRMED",
         head="Nvidia chief faces Senate",
         facts="Huang sole witness, export-controls hearing 10:00 ET today.",
         src="Senate · NPR", scene="chip"),
    dict(n=8, tag="GLOBAL · SPACE · SCIENCE", peg="TODAY", chip="CONFIRMED",
         head="Clipper slingshots past Earth",
         facts="Closest approach 20:14 UTC today, ~3,200 km west of Africa.",
         src="NASA/JPL", scene="clipper"),
    dict(n=9, tag="EUROPE · ESTONIA · SECURITY", peg="UPDATE", chip="CONFIRMED",
         head="Estonia border stays shut",
         facts="Shut since 1 Dec; sabotage blamed on GRU, Moscow denies.",
         src="AP · ERR", scene="border", claim=True),
    dict(n=10, tag="EUROPE · SPAIN · POLITICS", peg="UPDATE", chip="CONFIRMED",
         head="Spain's right holds majority",
         facts="PP 132 + Vox 52 = 184/350 (29 Nov vote); Vox role still argued.",
         src="AP · AFP", scene="spain"),
    dict(n=11, tag="MIDDLE EAST · GAZA · CLIMATE", peg="UPDATE", chip="REPORTED",
         head="Storm floods Gaza tents",
         facts="20,000 tents flooded; rains began 2 Dec, flooding overnight.",
         src="Al Jazeera · MSF", scene="gaza"),
    dict(n=12, tag="NORTH AMERICA · USA · CLIMATE", peg="UPDATE", chip="CONFIRMED",
         head="California counts storm damage",
         facts="Over 10 in rain 1-2 Dec; man, 72, presumed dead; emergency declared.",
         src="NWS · AP", scene="cali"),
    dict(n=13, tag="EUROPE · GENEVA · SPORT", peg="TODAY", chip="CONFIRMED",
         head="Gukesh chases: Game 8 today",
         facts="Sindarov leads 4.5-2.5 after Game 7 draw; Gukesh White, 14:00 UTC.",
         src="FIDE · Chess.com", scene="chess"),
    dict(n=14, tag="MIDDLE EAST · HORMUZ · ECONOMY", peg="UPDATE", chip="CLAIM",
         head="Iran says tankers hit mines",
         facts="IRGC claims 3+2 mine strikes 1 Dec, unconfirmed; Brent $96.06.",
         src="Reuters · Tasnim", scene="tanker"),
    dict(n=15, tag="OCEANIA · PNG · POLITICS", peg="UPDATE", chip="CONFIRMED",
         head="Bougainville vows peaceful push",
         facts="PNG voted 81-25 on 2 Dec vs 2019 vote (97.7%); Toroama: peace first.",
         src="RNZ · Reuters", scene="bougainville"),
]

# ALSO stories 16-48: (number, headline, region tag, peg, chip, source)
ALSO = [
    (16, "Eisenkot path narrows in Israel", "M.EAST", "UPDATE", "CONFIRMED", "Reuters"),
    (17, "Pope condemns church fires", "M.EAST", "UPDATE", "CONFIRMED", "AP"),
    (18, "UN famine warning: Sudan, Somalia", "AFRICA", "TODAY", "CONFIRMED", "UN News"),
    (19, "Gambia campaign ends; vote Sat", "AFRICA", "TODAY", "CONFIRMED", "AP"),
    (20, "Disabilities Day: CRPD turns 20", "GLOBAL", "TODAY", "CONFIRMED", "UN"),
    (21, "Newcastle 2-1 Man Utd (late Wed)", "EUROPE", "UPDATE", "CONFIRMED", "BBC"),
    (22, "US court split on rifle bans", "N.AMERICA", "TODAY", "CONFIRMED", "AP"),
    (23, "Trump secures 300th judge", "N.AMERICA", "TODAY", "CONFIRMED", "Reuters"),
    (24, "Mexico lawmakers camp in HQ", "LAT.AMERICA", "UPDATE", "CONFIRMED", "Reuters"),
    (25, "Paraguay charges ex-first lady", "LAT.AMERICA", "TODAY", "CONFIRMED", "BBC"),
    (26, "EU boards tanker Soufia 1", "GLOBAL", "UPDATE", "CONFIRMED", "EUNAVFOR"),
    (27, "Hakimi African Player of Year", "AFRICA", "TODAY", "CONFIRMED", "Reuters"),
    (28, "Cape Town: 122 bodies probe", "AFRICA", "UPDATE", "REPORTED", "BBC"),
    (29, "DRC cobalt miners fear ban", "AFRICA", "TODAY", "REPORTED", "Reuters"),
    (30, "Senegal asks TikTok to cut posts", "AFRICA", "TODAY", "CONFIRMED", "Reuters"),
    (31, "New Jersey shooting: 3 killed", "N.AMERICA", "TODAY", "CONFIRMED", "BBC"),
    (32, "El Nino fuels Amazon fires", "LAT.AMERICA", "TODAY", "REPORTED", "AP"),
    (33, "UAE quits Sudan peace group", "M.EAST", "TODAY", "CONFIRMED", "AP"),
    (34, "Kuwait inquiry: defences failed", "M.EAST", "TODAY", "REPORTED", "AP"),
    (35, "Ford recalls 704,000+ vehicles", "N.AMERICA", "TODAY", "CONFIRMED", "AP"),
    (36, "Buffett tributes (died 1 Dec)", "N.AMERICA", "UPDATE", "CONFIRMED", "Berkshire"),
    (37, "Poland urges NATO shoot-down", "EUROPE", "TODAY", "CLAIM", "AP"),
    (38, "France poverty hits record", "EUROPE", "TODAY", "REPORTED", "AP"),
    (39, "Rubio warns war may spread", "EUROPE", "TODAY", "CONFIRMED", "BBC"),
    (40, "Oxford word: 'slopaganda' (1 Dec)", "EUROPE", "UPDATE", "CONFIRMED", "OUP"),
    (41, "Delhi air 287 Thu morning", "S.ASIA", "TODAY", "REPORTED", "Weather.com"),
    (42, "Sensex down 852; RBI decides Fri", "S.ASIA", "UPDATE", "CONFIRMED", "PTI"),
    (43, "Taiwan PMI 55.7 as Asia expands", "E.ASIA", "UPDATE", "CONFIRMED", "S&P"),
    (44, "Korea Nov exports pass $1tn", "E.ASIA", "UPDATE", "CONFIRMED", "MOTIE"),
    (45, "Thai court upholds acquittal", "SE.ASIA", "TODAY", "CONFIRMED", "AP"),
    (46, "Cambodia probes 'forced' plea", "SE.ASIA", "TODAY", "CLAIM", "AP"),
    (47, "Australia GDP 1.9%; RBA hawkish", "OCEANIA", "UPDATE", "CONFIRMED", "ABS"),
    (48, "NZ U15s face Australia today", "OCEANIA", "TODAY", "CONFIRMED", "FIBA"),
]

REGION_ORDER = ["EUROPE", "N.AMERICA", "M.EAST", "AFRICA", "S.ASIA",
                "E.ASIA", "SE.ASIA", "LAT.AMERICA", "OCEANIA", "GLOBAL"]

STRIP = [
    ("8 + 6", "Kyiv/Kharkiv dead (officials)"),
    ("224?", "reported, disputed; IOM 100+"),
    ("363-166", "Lok Sabha 1 Dec"),
    ("20:14 UTC", "Clipper flyby"),
    ("4.5-2.5", "Sindarov leads Gukesh"),
    ("81-25", "PNG vote 2 Dec"),
]

DATE_CHECK = (
    "Buffett died 1 Dec - today is the tributes. Kyiv struck 2 Dec - today Kyiv counts the dead. "
    "UN Lebanon report released 1 Dec. Kim arrived Beijing 1 Dec - today he heads home. "
    "Mauritania boat capsized 1 Dec - toll disputed. MSF strike 27 Nov; Myanmar bus 29 Nov; "
    "India-NZ Test ended 1 Dec; Alaska M7.4 + Mexico M6.8 quakes 30 Nov; Gaia DR4 2 Dec; "
    "China space-weapon test reported 1 Dec. Not yet: RBI 4 Dec, Fed 9 Dec, Gambia votes 5 Dec."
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


def chip(draw, x, y, label, fill):
    w = tw(draw, label, F_SRC) + 10
    draw.rounded_rectangle([x, y, x + w, y + 14], 3, fill=fill)
    draw.text((x + 5, y + 2), label, font=F_SRC, fill=WHITE)
    return w


CHIP_FILL = {"CONFIRMED": GREEN, "REPORTED": GOLD, "CLAIM": RED, "OFFICIAL": NAVY}


def peg_chip(draw, x, y, peg):
    fill = TEAL if peg == "TODAY" else BROWN
    return chip(draw, x, y, peg, fill)


def scene_box(draw, x, y, w, h, bg):
    draw.rectangle([x, y, x + w, y + h], fill=bg, outline=RULE, width=1)
    return (x, y, x + w, y + h)


def draw_scene(draw, key, x, y, w, h):
    """One flat, chunky scene per panel. All shapes drawn here by hand."""
    if key == "kyiv":
        scene_box(draw, x, y, w, h, DARK)
        for i, bh in enumerate([0.62, 0.45, 0.7, 0.5, 0.66, 0.42]):
            bx = x + 8 + i * (w - 16) / 6
            bw = (w - 16) / 6 - 4
            by = y + h - bh * h
            draw.rectangle([bx, by, bx + bw, y + h], fill=(52, 60, 88))
            for r in range(3):
                for c in range(2):
                    draw.rectangle([bx + 3 + c * (bw / 2), by + 4 + r * 9,
                                    bx + 3 + c * (bw / 2) + 4, by + 4 + r * 9 + 5], fill=(240, 200, 90))
        draw.line([x + w * 0.15, y + 6, x + w * 0.52, y + h * 0.42], fill=(255, 120, 60), width=3)
        cx, cy = x + w * 0.55, y + h * 0.45
        draw.ellipse([cx - 12, cy - 8, cx + 12, cy + 8], fill=(255, 150, 40))
        draw.ellipse([cx - 6, cy - 4, cx + 6, cy + 4], fill=(255, 220, 120))
        draw.ellipse([x + w * 0.72, y + 8, x + w * 0.72 + 22, y + 22], fill=(90, 96, 110))
    elif key == "kim":
        scene_box(draw, x, y, w, h, SKY)
        draw.rectangle([x + w * 0.52, y + h * 0.3, x + w * 0.94, y + h * 0.78], fill=CREAM)
        draw.polygon([(x + w * 0.5, y + h * 0.3), (x + w * 0.73, y + h * 0.14), (x + w * 0.96, y + h * 0.3)], fill=RED)
        for i in range(4):
            cx = x + w * 0.58 + i * w * 0.09
            draw.rectangle([cx, y + h * 0.42, cx + 5, y + h * 0.72], fill=GREY)
        draw.rectangle([x + 6, y + h * 0.58, x + w * 0.48, y + h * 0.82], fill=(26, 92, 56))
        for i in range(4):
            draw.rectangle([x + 12 + i * w * 0.1, y + h * 0.63, x + 12 + i * w * 0.1 + 12, y + h * 0.72], fill=(240, 220, 140))
        draw.rectangle([x, y + h * 0.86, x + w, y + h], fill=RED)
        draw.rectangle([x + w * 0.44, y + h * 0.82, x + w * 0.52, y + h * 0.88], fill=DARK)
    elif key == "delhi":
        scene_box(draw, x, y, w, h, (222, 232, 244))
        cx = x + w * 0.42
        draw.pieslice([cx - w * 0.2, y + h * 0.18, cx + w * 0.2, y + h * 0.62], 180, 360, fill=(150, 84, 44))
        draw.rectangle([x + w * 0.14, y + h * 0.42, x + w * 0.7, y + h * 0.78], fill=CREAM)
        for i in range(5):
            cx2 = x + w * 0.2 + i * w * 0.1
            draw.rectangle([cx2, y + h * 0.48, cx2 + 5, y + h * 0.74], fill=GREY)
        draw.rectangle([x + w * 0.72, y + h * 0.3, x + w * 0.92, y + h * 0.52], fill=WHITE, outline=RULE)
        draw.line([x + w * 0.76, y + h * 0.42, x + w * 0.81, y + h * 0.48], fill=GREEN, width=4)
        draw.line([x + w * 0.81, y + h * 0.48, x + w * 0.89, y + h * 0.34], fill=GREEN, width=4)
        draw.rectangle([x + w * 0.72, y + h * 0.6, x + w * 0.92, y + h * 0.7], fill=(255, 153, 51))
        draw.rectangle([x + w * 0.72, y + h * 0.7, x + w * 0.92, y + h * 0.8], fill=WHITE)
        draw.rectangle([x + w * 0.72, y + h * 0.8, x + w * 0.92, y + h * 0.9], fill=(19, 136, 8))
    elif key == "un":
        scene_box(draw, x, y, w, h, (214, 228, 240))
        draw.rectangle([x + 8, y + h * 0.3, x + w * 0.55, y + h * 0.82], fill=(140, 170, 205))
        for r in range(4):
            draw.line([x + 12, y + h * 0.4 + r * 8, x + w * 0.52, y + h * 0.4 + r * 8], fill=WHITE, width=2)
        fx = x + w * 0.62
        draw.line([fx, y + h * 0.16, fx, y + h * 0.86], fill=DARK, width=3)
        draw.rectangle([fx, y + h * 0.16, fx + w * 0.3, y + h * 0.44], fill=(70, 130, 200))
        draw.ellipse([fx + w * 0.1, y + h * 0.22, fx + w * 0.2, y + h * 0.38], outline=WHITE, width=2)
        draw.line([x + w * 0.6, y + h * 0.62, x + w * 0.94, y + h * 0.62], fill=DARK, width=3)
        draw.polygon([(x + w * 0.64, y + h * 0.62), (x + w * 0.7, y + h * 0.74), (x + w * 0.58, y + h * 0.74)], fill=GOLD)
        draw.polygon([(x + w * 0.88, y + h * 0.62), (x + w * 0.94, y + h * 0.74), (x + w * 0.82, y + h * 0.74)], fill=GOLD)
    elif key == "boat":
        scene_box(draw, x, y, w, h, SEA)
        for r in range(3):
            for i in range(6):
                wx = x + 6 + i * w / 6
                wy = y + h * 0.55 + r * 10
                draw.arc([wx, wy, wx + w / 7, wy + 10], 0, 180, fill=SKY, width=2)
        draw.polygon([(x + w * 0.2, y + h * 0.42), (x + w * 0.62, y + h * 0.42),
                      (x + w * 0.54, y + h * 0.56), (x + w * 0.28, y + h * 0.56)], fill=BROWN)
        draw.line([x + w * 0.4, y + h * 0.42, x + w * 0.4, y + h * 0.2], fill=DARK, width=3)
        cx, cy = x + w * 0.78, y + h * 0.5
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], outline=WHITE, width=4)
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], outline=ORANGE, width=2)
    elif key == "epstein":
        scene_box(draw, x, y, w, h, (224, 232, 240))
        draw.rectangle([x + 8, y + h * 0.44, x + w * 0.52, y + h * 0.84], fill=CREAM)
        draw.pieslice([x + w * 0.16, y + h * 0.16, x + w * 0.44, y + h * 0.5], 180, 360, fill=(120, 140, 170))
        for i in range(4):
            cx = x + 14 + i * w * 0.1
            draw.rectangle([cx, y + h * 0.54, cx + 5, y + h * 0.8], fill=GREY)
        draw.rectangle([x + w * 0.6, y + h * 0.24, x + w * 0.94, y + h * 0.8], fill=WHITE, outline=RULE)
        for r in range(4):
            draw.line([x + w * 0.65, y + h * 0.34 + r * 8, x + w * 0.9, y + h * 0.34 + r * 8], fill=GREY, width=2)
        draw.rectangle([x + w * 0.65, y + h * 0.68, x + w * 0.78, y + h * 0.76], fill=RED)
    elif key == "chip":
        scene_box(draw, x, y, w, h, (232, 236, 240))
        for i in range(4):
            cx = x + 10 + i * w * 0.12
            draw.rectangle([cx, y + h * 0.3, cx + 7, y + h * 0.84], fill=(150, 160, 175))
        draw.polygon([(x + 6, y + h * 0.3), (x + w * 0.28, y + h * 0.14), (x + w * 0.5, y + h * 0.3)], fill=(120, 130, 150))
        cx, cy = x + w * 0.72, y + h * 0.48
        draw.rectangle([cx - 20, cy - 16, cx + 20, cy + 16], fill=(24, 90, 60), outline=DARK)
        draw.rectangle([cx - 9, cy - 7, cx + 9, cy + 7], fill=(60, 180, 110))
        for i in range(4):
            px = cx - 18 + i * 11
            draw.line([px, cy - 16, px, cy - 22], fill=GOLD, width=3)
            draw.line([px, cy + 16, px, cy + 22], fill=GOLD, width=3)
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
    elif key == "border":
        scene_box(draw, x, y, w, h, (210, 220, 226))
        for i in range(6):
            px = x + 8 + i * (w - 16) / 5
            draw.rectangle([px - 3, y + h * 0.22, px + 3, y + h * 0.88], fill=DARK)
        draw.rectangle([x + 4, y + h * 0.36, x + w - 4, y + h * 0.44], fill=RED)
        draw.rectangle([x + 4, y + h * 0.62, x + w - 4, y + h * 0.7], fill=WHITE)
        draw.rectangle([x + w * 0.38, y + h * 0.48, x + w * 0.62, y + h * 0.6], fill=RED)
        draw.text((x + w * 0.42, y + h * 0.49), "SHUT", font=font(SANS_B, 10), fill=WHITE)
    elif key == "spain":
        scene_box(draw, x, y, w, h, (236, 230, 214))
        draw.rectangle([x + 8, y + h * 0.3, x + w * 0.62, y + h * 0.82], fill=CREAM)
        for i in range(4):
            cx = x + 14 + i * w * 0.12
            draw.rectangle([cx, y + h * 0.42, cx + 5, y + h * 0.78], fill=GREY)
        draw.polygon([(x + 6, y + h * 0.3), (x + w * 0.34, y + h * 0.16), (x + w * 0.64, y + h * 0.3)], fill=(170, 60, 50))
        bx = x + w * 0.68
        draw.rectangle([bx, y + h * 0.3, bx + w * 0.2, y + h * 0.44], fill=NAVY)
        draw.rectangle([bx + w * 0.2, y + h * 0.3, bx + w * 0.29, y + h * 0.44], fill=GREEN)
        draw.text((bx + 3, y + h * 0.32), "132", font=font(SANS_B, 10), fill=WHITE)
        draw.text((bx + w * 0.2 + 2, y + h * 0.32), "52", font=font(SANS_B, 10), fill=WHITE)
        draw.text((bx, y + h * 0.5), "184/350", font=font(SANS_B, 11), fill=INK)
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
    elif key == "cali":
        scene_box(draw, x, y, w, h, (150, 170, 190))
        draw.polygon([(x, y + h), (x + w * 0.4, y + h * 0.42), (x + w * 0.72, y + h)], fill=(90, 120, 90))
        draw.polygon([(x + w * 0.5, y + h), (x + w * 0.82, y + h * 0.5), (x + w, y + h)], fill=(70, 100, 75))
        draw.rectangle([x + w * 0.42, y + h * 0.62, x + w * 0.58, y + h * 0.8], fill=CREAM)
        draw.polygon([(x + w * 0.4, y + h * 0.62), (x + w * 0.5, y + h * 0.52), (x + w * 0.6, y + h * 0.62)], fill=BROWN)
        for i in range(9):
            rx = x + 6 + i * w / 9
            draw.line([rx, y + 4, rx - 6, y + 16], fill=WHITE, width=2)
        draw.rectangle([x, y + h * 0.9, x + w, y + h], fill=SEA)
    elif key == "chess":
        scene_box(draw, x, y, w, h, (240, 232, 210))
        s = min(w * 0.52, h * 0.8) / 4
        ox, oy = x + 8, y + h * 0.1
        for r in range(4):
            for c in range(4):
                fill = (70, 50, 30) if (r + c) % 2 else (245, 240, 220)
                draw.rectangle([ox + c * s, oy + r * s, ox + (c + 1) * s, oy + (r + 1) * s], fill=fill)
        cx, cy = x + w * 0.78, y + h * 0.44
        r = max(7, int(h * 0.3))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=DARK, width=2)
        draw.line([cx, cy, cx, cy - r + 3], fill=DARK, width=2)
        draw.line([cx, cy, cx + r - 3, cy + 2], fill=RED, width=2)
        draw.text((x + w * 0.64, y + h * 0.76), "14:00", font=font(SANS_B, 10), fill=INK)
    elif key == "tanker":
        scene_box(draw, x, y, w, h, (190, 214, 230))
        draw.rectangle([x, y + h * 0.68, x + w, y + h], fill=SEA)
        draw.polygon([(x + w * 0.14, y + h * 0.68), (x + w * 0.84, y + h * 0.68),
                      (x + w * 0.78, y + h * 0.56), (x + w * 0.2, y + h * 0.56)], fill=(60, 60, 70))
        draw.rectangle([x + w * 0.68, y + h * 0.34, x + w * 0.8, y + h * 0.56], fill=WHITE, outline=GREY)
        draw.rectangle([x + w * 0.3, y + h * 0.48, x + w * 0.62, y + h * 0.56], fill=ORANGE)
        cx, cy = x + w * 0.5, y + h * 0.8
        draw.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=DARK)
        for a in range(6):
            import math
            ex = cx + 11 * math.cos(a * math.pi / 3)
            ey = cy + 11 * math.sin(a * math.pi / 3)
            draw.line([cx, cy, ex, ey], fill=DARK, width=2)
        draw.text((cx + 14, cy - 6), "?", font=font(SANS_B, 14), fill=RED)
    elif key == "bougainville":
        scene_box(draw, x, y, w, h, SEA)
        draw.polygon([(x + w * 0.1, y + h * 0.66), (x + w * 0.34, y + h * 0.36),
                      (x + w * 0.62, y + h * 0.44), (x + w * 0.9, y + h * 0.66)], fill=(66, 150, 80))
        draw.polygon([(x + w * 0.3, y + h * 0.42), (x + w * 0.44, y + h * 0.24), (x + w * 0.56, y + h * 0.44)], fill=(50, 120, 65))
        draw.rectangle([x + w * 0.66, y + h * 0.58, x + w * 0.94, y + h * 0.96], fill=WHITE, outline=RULE)
        draw.text((x + w * 0.7, y + h * 0.62), "81-25", font=font(SANS_B, 9), fill=RED)
    else:
        scene_box(draw, x, y, w, h, GREY)


# Simplified world outline for the pin map (own polygons, rough shapes).
CONTINENTS = [
    [(0.04, 0.30), (0.10, 0.16), (0.22, 0.12), (0.30, 0.18), (0.31, 0.30), (0.26, 0.40), (0.20, 0.46), (0.13, 0.42), (0.06, 0.38)],
    [(0.22, 0.50), (0.30, 0.52), (0.33, 0.64), (0.29, 0.82), (0.25, 0.88), (0.22, 0.70), (0.20, 0.58)],
    [(0.44, 0.20), (0.54, 0.14), (0.58, 0.22), (0.54, 0.30), (0.47, 0.30), (0.43, 0.26)],
    [(0.45, 0.36), (0.57, 0.34), (0.60, 0.48), (0.55, 0.66), (0.50, 0.72), (0.46, 0.58), (0.44, 0.44)],
    [(0.58, 0.16), (0.78, 0.10), (0.90, 0.16), (0.88, 0.30), (0.80, 0.42), (0.70, 0.46), (0.64, 0.56), (0.60, 0.44), (0.58, 0.30)],
    [(0.66, 0.48), (0.72, 0.50), (0.70, 0.60), (0.67, 0.56)],
    [(0.78, 0.62), (0.90, 0.60), (0.93, 0.72), (0.86, 0.80), (0.79, 0.74)],
]

PINS = {
    1: (0.575, 0.17), 2: (0.81, 0.28), 3: (0.69, 0.40), 4: (0.60, 0.33),
    5: (0.43, 0.44), 6: (0.21, 0.28), 7: (0.175, 0.35), 8: (0.46, 0.55),
    9: (0.52, 0.10), 10: (0.435, 0.28), 11: (0.57, 0.44), 12: (0.075, 0.33),
    13: (0.465, 0.19), 14: (0.635, 0.37), 15: (0.915, 0.60),
}


def region_counts():
    counts = {r: 0 for r in REGION_ORDER}
    key = {"EUROPE": "EUROPE", "EAST ASIA": "E.ASIA", "SOUTH ASIA": "S.ASIA",
           "MIDDLE EAST": "M.EAST", "AFRICA": "AFRICA", "NORTH AMERICA": "N.AMERICA",
           "GLOBAL": "GLOBAL", "OCEANIA": "OCEANIA"}
    for p in PANELS:
        counts[key[p["tag"].split(" · ")[0]]] += 1
    for row in ALSO:
        counts[row[2]] += 1
    return counts


SHORT_REGION = {"MIDDLE EAST": "M.EAST", "NORTH AMERICA": "N.AMERICA",
                "SOUTH ASIA": "S.ASIA", "EAST ASIA": "E.ASIA"}


def draw_panel(draw, p, x, y, w, h, lead):
    draw.rectangle([x, y, x + w, y + h], outline=RULE, width=1)
    scene_h = 52 if lead else 28
    draw_scene(draw, p["scene"], x + 5, y + 4, w - 10, scene_h)
    ty = y + 4 + scene_h + 3
    tag_text = p["tag"]
    if not lead:
        for full, short in SHORT_REGION.items():
            tag_text = tag_text.replace(full, short)
    tag = f'{p["n"]} · {tag_text}'
    draw.text((x + 6, ty), tag, font=F_TAG if lead else F_TAG_S, fill=RED)
    peg_chip(draw, x + w - 6 - (tw(draw, p["peg"], F_SRC) + 10), ty - 1, p["peg"])
    ty += 14 if lead else 13
    hf = F_LEAD_H if lead else F_GRID_H
    hlh = 27 if lead else 17
    for line in wrap(draw, p["head"], hf, w - 12, 2):
        draw.text((x + 6, ty), line, font=hf, fill=INK)
        ty += hlh
    ff = F_FACT_L if lead else F_FACT
    flh = 15 if lead else 13
    by = y + h - 17
    for line in wrap(draw, p["facts"], ff, w - 12, 3):
        if ty + flh > by - 1:
            break
        draw.text((x + 6, ty), line, font=ff, fill=INK)
        ty += flh
    draw.text((x + 6, by + 2), "SOURCE: " + p["src"], font=F_SRC, fill=MUTED)
    cx = x + w - 6 - (tw(draw, p["chip"], F_SRC) + 10)
    chip(draw, cx, by, p["chip"], CHIP_FILL[p["chip"]])
    if p.get("claim"):
        cx2 = cx - 4 - (tw(draw, "CLAIM", F_SRC) + 10)
        chip(draw, cx2, by, "CLAIM", RED)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    counts = region_counts()
    total = len(PANELS) + len(ALSO)
    n_regions = sum(1 for v in counts.values() if v > 0)

    # Masthead y 0-100
    d.text((10, 3), "THE WORLD IN ONE DAY", font=F_KICKER, fill=RED)
    right = f"{total} STORIES · {n_regions} REGIONS · 15 DRAWN SCENES · THU 3 DEC 2026"
    d.text((W - 10 - tw(d, right, F_KICKER), 3), right, font=F_KICKER, fill=INK)
    d.text((8, 17), "Thursday 3 December 2026", font=F_DATE, fill=INK)
    d.text((10, 84), "Kyiv counts its dead · Kim heads home · Delhi votes on new map", font=F_SUB, fill=INK)
    d.line([8, 102, W - 8, 102], fill=RULE, width=2)

    # Region strip + timeline y 104-126
    parts = " · ".join(f"{r} {counts[r]}" for r in REGION_ORDER)
    d.text((10, 103), parts, font=F_TAG, fill=INK)
    timeline = [("OVERNIGHT", "Kyiv toll counted"), ("MORNING", "Gambia campaign ends"),
                ("MIDDAY", "Delhi vote (IST)"), ("AFTERNOON", "Game 8 14:00 · Huang 15:00"),
                ("TONIGHT", "Clipper 20:14 UTC")]
    for i, (label, what) in enumerate(timeline):
        tx = 10 + i * 202
        d.text((tx, 114), label, font=F_SRC, fill=RED)
        d.text((tx, 122), what, font=F_SRC, fill=INK)
    d.line([8, 131, W - 8, 131], fill=RULE, width=1)

    # Leads y 133-309
    lead_w = (W - 16 - 12) // 3
    for i in range(3):
        draw_panel(d, PANELS[i], 8 + i * (lead_w + 6), 133, lead_w, 176, True)

    # Grid 4-15 y 313-695 (3 rows of 126)
    gw = (W - 16 - 18) // 4
    for i, p in enumerate(PANELS[3:]):
        gx = 8 + (i % 4) * (gw + 6)
        gy = 313 + (i // 4) * 129
        draw_panel(d, p, gx, gy, gw, 126, False)

    # Map + number strip y 699-811
    d.rectangle([8, 699, 560, 811], outline=RULE, width=1)
    d.text((14, 701), "WHERE IT HAPPENED — PINS 1-15", font=F_ZONE, fill=INK)
    mx, my, mw, mh = 14, 716, 540, 92
    for poly in CONTINENTS:
        pts = [(mx + px * mw, my + py * mh) for px, py in poly]
        d.polygon(pts, fill=(196, 186, 158), outline=(150, 140, 112))
    f_pin = font(SANS_B, 9)
    for n, (px, py) in PINS.items():
        cx, cy = mx + px * mw, my + py * mh
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=RED)
        s = str(n)
        d.text((cx - tw(d, s, f_pin) / 2, cy - 5), s, font=f_pin, fill=WHITE)
    d.rectangle([568, 699, W - 8, 811], fill=NAVY)
    d.text((576, 701), "KEY NUMBERS — SOURCES ON PANELS", font=F_ZONE, fill=WHITE)
    col_w = (W - 8 - 568 - 16) // 2
    for i, (big, sub) in enumerate(STRIP):
        cx = 576 + (i % 2) * col_w
        cy = 720 + (i // 2) * 30
        d.text((cx, cy), big, font=F_STRIP_BIG, fill=WHITE)
        d.text((cx, cy + 21), sub, font=F_STRIP_SUB, fill=(210, 222, 238))

    # ALSO y 815-955
    d.text((10, 815), "ALSO ON THURSDAY 3 DECEMBER — STORIES 16-48  (T = TODAY · U = UPDATE)", font=F_ZONE, fill=INK)
    col_w2 = (W - 16 - 12) // 3
    rows = 11
    for i, (n, head, region, peg, ch, src) in enumerate(ALSO):
        col, row = i // rows, i % rows
        x = 8 + col * (col_w2 + 6)
        y = 829 + row * 12
        peg_l = "T" if peg == "TODAY" else "U"
        tag = f"{region}·{ch[:4]}"
        tag_w = tw(d, tag, F_SRC)
        head_fit = head
        while tw(d, f"{n} {peg_l} {head_fit} — {src}", F_ALSO) > col_w2 - tag_w - 6 and " " in head_fit:
            head_fit = head_fit.rsplit(" ", 1)[0]
        d.text((x, y), f"{n} {peg_l} {head_fit} — {src}", font=F_ALSO, fill=INK)
        d.text((x + col_w2 - tag_w, y + 1), tag, font=F_SRC, fill=RED)

    # DATE CHECK y 958-998
    d.rectangle([8, 958, W - 8, 998], outline=RED, width=1)
    d.text((14, 960), "DATE CHECK — NOT 3 DECEMBER, AND WHY THEY ARE HERE", font=F_ZONE, fill=RED)
    dy = 973
    for line in wrap(d, DATE_CHECK, F_SMALL, W - 28, 3):
        d.text((14, dy), line, font=F_SMALL, fill=INK)
        dy += 10

    # Footer y 1001-1024
    lx = 10
    for label, expl in [("CONFIRMED", "2+ outlets"), ("REPORTED", "1 outlet"),
                        ("CLAIM", "party claim"), ("OFFICIAL", "official report")]:
        lx += chip(d, lx, 1001, label, CHIP_FILL[label]) + 3
        d.text((lx, 1003), expl, font=F_SRC, fill=INK)
        lx += tw(d, expl, F_SRC) + 10
    lx += peg_chip(d, lx, 1001, "TODAY") + 3
    d.text((lx, 1003), "3 Dec event", font=F_SRC, fill=INK)
    lx += tw(d, "3 Dec event", F_SRC) + 10
    lx += peg_chip(d, lx, 1001, "UPDATE") + 3
    d.text((lx, 1003), "3 Dec update, origin dated", font=F_SRC, fill=INK)
    d.text((10, 1016), "Every story here happened or was first reported on Thursday 3 December 2026 — updates name the earlier date they update. Scenes drawn, not photos.",
           font=F_SRC, fill=INK)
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
