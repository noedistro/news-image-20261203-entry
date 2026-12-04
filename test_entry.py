#!/usr/bin/env python3
"""Gate + data tests for the news-image-20261203 entry (v16).

Run: python3 -m unittest test_entry -v

This suite encodes PLAN v16 section 6 as locked by Session B
(section 10): T87-T90 are new, T62-T86 carry v16 numbers,
and the legacy tests keep their principles. ImageGateTest /
ProgramTest keep the program gate from RULES.txt: whole PNG
with valid CRCs, byte and pixel limits, two byte-identical
runs, a mounted output directory without EBUSY, no rmSync
of the output dir, and a standard-library-only entrypoint.

DataTestV16 encodes the v16 big-change redesign answering
the v15 duel loss (margin 3 on readability and craft:
cleaner layout, clearer graphics, better typography,
superior visual hierarchy): the kicker block leaves the
text stack and becomes a region-colour tab band at the
foot of each scene (white 12px "REGION · PLACE"), text
blocks per card drop 5 -> 4 with ink gaps >= 3px, the
type floor rises to 11.5px (fact 14, source 12, hero
headline 28, medium headline 22, date 41, WHY locked at
13), scenes grow (hero 330x121, medium 245x72, wide
160x60; stroke >= 6; silhouettes >= 220/150/120), the
strip merges label and source into one 11.5px line in
locked unequal cells, ALSO rows gain pitch 15.5 and INK
sources, and the pin map inner grows to 250x100 with
pins R9.5. The story data keeps v15's 31 stories and 10
regions with every fact correction K-1..K-18 intact; the
only text change drops "THU" from the strip label "TENTS
FLOODED". Every printed number is allowlisted in
NUMBER_SOURCES and the only sourced-but-unprinted key is
850 (K-16).
"""

import hashlib
import importlib.util
import os
import re
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "entry.png"
MAIN = ROOT / "main.ts"
MAX_BYTES = 1048576
MAX_SIDE = 1024


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def png_chunks(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "missing PNG signature"
    pos = 8
    chunks = []
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        (crc,) = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])
        chunks.append((ctype, body, crc))
        pos += 12 + length
    assert pos == len(data), "trailing bytes after last chunk"
    return chunks


def load_render():
    spec = importlib.util.spec_from_file_location(
        "render_data", ROOT / "render.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def luminance(rgb):
    def chan(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


class ImageGateTest(unittest.TestCase):
    """T01-T04: the sealed gate, determinism, size, downscale."""

    def test_t01_entry_exists_and_within_byte_limit(self):
        self.assertTrue(ENTRY.is_file(), "entry.png missing")
        self.assertLessEqual(ENTRY.stat().st_size, MAX_BYTES)

    def test_t01_dimensions_are_1024_square(self):
        data = ENTRY.read_bytes()
        chunks = png_chunks(data)
        self.assertEqual(chunks[0][0], b"IHDR")
        width, height = struct.unpack(">II", chunks[0][1][:8])
        self.assertEqual((width, height), (1024, 1024))
        self.assertLessEqual(width, MAX_SIDE)
        self.assertLessEqual(height, MAX_SIDE)

    def test_t01_png_is_whole_with_valid_crcs(self):
        data = ENTRY.read_bytes()
        chunks = png_chunks(data)
        self.assertEqual(chunks[-1][0], b"IEND")
        self.assertTrue(any(c[0] == b"IDAT" for c in chunks), "no IDAT chunk")
        for ctype, body, crc in chunks:
            self.assertEqual(zlib.crc32(ctype + body) & 0xFFFFFFFF, crc,
                             f"bad CRC in {ctype!r}")

    def test_t02_render_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "again.png"
            subprocess.run(["python3", str(ROOT / "render.py"), str(out)],
                           check=True, capture_output=True, text=True)
            self.assertEqual(sha256(out), sha256(ENTRY))

    def test_t03_file_size_target_and_self_fail(self):
        m = load_render()
        size = ENTRY.stat().st_size
        print(f"\nentry.png size: {size} bytes "
              f"(gate {MAX_BYTES}, target <= {m.SIZE_TARGET}, "
              f"self-fail > {m.SIZE_SELF_FAIL}, v13 88835)")
        self.assertEqual(m.SIZE_TARGET, 110000)
        self.assertEqual(m.SIZE_SELF_FAIL, 180000)
        self.assertLessEqual(size, m.SIZE_SELF_FAIL,
                             "over self-fail size: cut palette/scenes")
        self.assertLessEqual(size, m.SIZE_TARGET,
                             "over size target: requantize 64->56->48")
        self.assertIn(m.QUANT_COLORS, (64, 56, 48))

    def test_t04_downscale_dimensions(self):
        from PIL import Image
        img = Image.open(ENTRY)
        for width in (768, 480, 300):
            small = img.resize((width, width))
            self.assertEqual(small.size, (width, width))


class ProgramTest(unittest.TestCase):
    """T02: the grader-facing program contract."""

    def run_main(self, out_dir):
        env = dict(os.environ, MAKEFUN_OUTPUT_DIR=str(out_dir))
        return subprocess.run(["node", str(MAIN)], env=env,
                              capture_output=True, text=True, timeout=60)

    def test_t02_two_runs_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            r1 = self.run_main(first)
            r2 = self.run_main(second)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertEqual(sha256(first / "entry.png"), sha256(ENTRY))
            self.assertEqual(sha256(second / "entry.png"), sha256(ENTRY))

    def test_t02_mounted_output_dir_does_not_error(self):
        script = (
            f"mkdir -p {ROOT}/.mount-out && "
            f"mount -t tmpfs tmpfs {ROOT}/.mount-out && "
            f"MAKEFUN_OUTPUT_DIR={ROOT}/.mount-out node {MAIN} && "
            f"sha256sum {ROOT}/.mount-out/entry.png"
        )
        try:
            result = subprocess.run(["unshare", "-rm", "bash", "-c", script],
                                    capture_output=True, text=True, timeout=60)
        except FileNotFoundError:
            self.skipTest("unshare not available in this environment")
        if result.returncode != 0 and "Operation not permitted" in result.stderr:
            self.skipTest("user namespaces not permitted here")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(sha256(ENTRY), result.stdout)

    def test_t02_main_never_removes_output_dir(self):
        source = MAIN.read_text()
        self.assertNotIn("rmSync", source)
        self.assertNotIn("rmdir", source)

    def test_t02_main_imports_only_node_stdlib(self):
        for line in MAIN.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith("import ") and " from " in stripped:
                module = stripped.split(" from ")[1].strip().strip('";')
                self.assertTrue(module.startswith("node:"),
                                f"non-stdlib import: {module}")


EXPECTED_REGIONS = {
    "EUROPE": 2, "E.ASIA": 3, "S.ASIA": 3, "LATAM": 1, "M.EAST": 4,
    "N.AMERICA": 7, "GLOBAL": 3, "AFRICA": 4, "SE.ASIA": 2, "OCEANIA": 2,
}
PANEL_REGIONS = {"EUROPE", "GLOBAL", "S.ASIA", "E.ASIA",
                 "M.EAST", "N.AMERICA", "LATAM", "AFRICA"}
DAY_TOKENS = ("Thu", "Wed", "28 Nov", "1-2 Dec", "1–2 Dec")
TOKEN_RE = re.compile(r"\d{1,2}:\d{2}|\d[\d,]*\.?\d*")


def extract_numbers(text):
    return [tok.replace(",", "").rstrip(".")
            for tok in TOKEN_RE.findall(text)]


class DataTestV16(unittest.TestCase):
    """PLAN v16 T62-T90 + updated legacy tests: data, fits, pixels."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_render()
        from PIL import Image, ImageDraw
        cls.draw = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        cls.img = None

    def _font(self, path, size):
        from PIL import ImageFont
        return ImageFont.truetype(path, size)

    def _ink(self, xy, text, font):
        return self.draw.textbbox(xy, text, font=font)

    def _panel(self, n):
        return [p for p in self.mod.PANELS if p["n"] == n][0]

    def _also(self, n):
        return [r for r in self.mod.ALSO if r["n"] == n][0]

    def _render(self):
        if self.img is None:
            type(self).img = self.mod.render()
        return self.img

    def _tier(self, p):
        if p["n"] <= 3:
            return "hero"
        if p["n"] <= 11:
            return "medium"
        return "wide"

    def _card_w(self, p):
        m = self.mod
        tier = self._tier(p)
        if tier == "hero":
            return m.HERO_W_LIST[p["n"] - 1]
        if tier == "medium":
            return m.MED_W_LIST[(p["n"] - 4) % 4]
        return m.WIDE_W

    def _text_w(self, p):
        m = self.mod
        tier = self._tier(p)
        if tier == "hero":
            return m.HERO_TEXT_W_LIST[p["n"] - 1]
        if tier == "medium":
            return m.MED_TEXT_W_LIST[(p["n"] - 4) % 4]
        return m.WIDE_TEXT_W

    def _scene_size(self, p):
        """Full scene box including the region tab band."""
        m = self.mod
        tier = self._tier(p)
        if tier == "wide":
            return (getattr(m, "WIDE_SCENE_W", 160), m.WIDE_SCENE_H)
        h = {"hero": m.HERO_SCENE_H, "medium": m.MED_SCENE_H}[tier]
        return (self._card_w(p), h)

    def _pic_size(self, p):
        """Picture layer box above the tab band (v16 section 4)."""
        m = self.mod
        tier = self._tier(p)
        if tier == "wide":
            return (getattr(m, "WIDE_SCENE_W", 160),
                    getattr(m, "WIDE_PIC_H", 42))
        h = {"hero": getattr(m, "HERO_PIC_H", 101),
             "medium": getattr(m, "MED_PIC_H", 52)}[tier]
        return (self._card_w(p), h)

    def _tab_h(self, p):
        m = self.mod
        if self._tier(p) == "wide":
            return getattr(m, "WIDE_TAB_H", 18)
        return getattr(m, "TAB_H", 20)

    def _card_box(self, p):
        m = self.mod
        tier = self._tier(p)
        n = p["n"]
        if tier == "hero":
            return (m.HERO_X[n - 1], m.HERO_Y, self._card_w(p), m.HERO_H)
        if tier == "medium":
            col = (n - 4) % 4
            y = m.MED1_Y if n <= 7 else m.MED2_Y
            return (m.MED_X[col], y, self._card_w(p), m.MED_H)
        return (m.WIDE_X[n - 12], m.WIDE_Y, m.WIDE_W, m.WIDE_H)

    def _scene_box(self, p):
        """(x0, y0, x1, y1) exclusive-end scene box of a panel."""
        x, y, _w, _h = self._card_box(p)
        sw, sh = self._scene_size(p)
        return (x, y, x + sw, y + sh)

    def _tab_size(self, p):
        m = self.mod
        return getattr(m, "SIZE_TAB", 12)

    def _src_ink_box(self, p, dy):
        """Union ink box of the segmented source row at draw y dy:
        source SemiBold, separators/chip/peg Bold (PLAN 2.4)."""
        m = self.mod
        size = self._src_size(p)
        f_src = self._font(m.SANS_SB, size)
        f_b = self._font(m.SANS_B, size)
        fonts = [f_src, f_b, f_b, f_b, f_b]
        tops, bots = [], []
        for (text, _c), f in zip(m.source_segments(p), fonts):
            box = self._ink((0, dy), text, f)
            tops.append(box[1])
            bots.append(box[3])
        return (min(tops), max(bots))

    def _head_size(self, p):
        m = self.mod
        return {"hero": m.SIZE_HERO_HEAD, "medium": m.SIZE_PANEL_HEAD,
                "wide": m.SIZE_WIDE_HEAD}[self._tier(p)]

    def _fact_size(self, p):
        return getattr(self.mod, "SIZE_FACT", 14)

    def _badge_size(self, p):
        return getattr(self.mod, "SIZE_BADGE_HERO", 19)

    def _src_size(self, p):
        return getattr(self.mod, "SIZE_SRC", 12)

    # -- T61 tier widths (v15 numbers) ------------------------------------
    def test_t61_tier_widths_sum_1024(self):
        m = self.mod
        self.assertEqual(m.MARGIN, 10)
        self.assertEqual(m.PAD, 10)
        self.assertEqual(m.HERO_W_LIST, [330, 330, 330])
        self.assertEqual(m.HERO_X, [9, 347, 685])
        self.assertEqual(m.HERO_TEXT_W_LIST, [310, 310, 310])
        self.assertEqual(m.MED_W_LIST, [245, 245, 245, 245])
        self.assertEqual(m.MED_X, [10, 263, 516, 769])
        self.assertEqual(m.MED_TEXT_W_LIST, [225, 225, 225, 225])
        self.assertEqual(m.WIDE_W, 497)
        self.assertEqual(m.WIDE_X, [10, 517])
        self.assertEqual(m.WIDE_TEXT_W, 317)
        self.assertEqual(9 + 330 + 8 + 330 + 8 + 330 + 9, 1024)
        self.assertEqual(10 + 245 + 8 + 245 + 8 + 245 + 8 + 245 + 10, 1024)
        self.assertEqual(10 + 497 + 10 + 497 + 10, 1024)
        self.assertEqual((m.MAP_W, m.ALSO_X), (278, 292))
        self.assertEqual(10 + 278 + 4 + 341 + 8 + 373 + 10, 1024)
        self.assertEqual(m.ALSO_COL_X, [292, 641])
        self.assertEqual(m.ALSO_COL_W, [341, 373])
        for p in m.PANELS:
            if self._tier(p) == "wide":
                self.assertEqual(m.WIDE_W - m.WIDE_SCENE_W - 20,
                                 self._text_w(p),
                                 f"panel {p['n']} wide text width")
            else:
                self.assertEqual(self._card_w(p) - 2 * m.PAD,
                                 self._text_w(p),
                                 f"panel {p['n']} text width")

    # -- T62 scene minimums (v16 numbers) ----------------------------------
    def test_t62_scene_minimums_and_floors(self):
        m = self.mod
        self.assertEqual((m.HERO_SCENE_H, m.MED_SCENE_H, m.WIDE_SCENE_H),
                         (121, 72, 60))
        self.assertEqual((getattr(m, "HERO_PIC_H", None),
                          getattr(m, "MED_PIC_H", None),
                          getattr(m, "WIDE_PIC_H", None)),
                         (101, 52, 42))
        self.assertEqual(getattr(m, "WIDE_SCENE_W", None), 160)
        # PLAN v16 section 4 floors: non-band w >= 36/36/32,
        # h >= 20/14/12; band terrain h >= 6; the Nepal
        # composition bar h12 is the named chart exception
        # (label+bar assembly h33); widest silhouette
        # including bands >= 220/150/120; stroke >= 6.
        floors = {"hero": (3, 4, 220, 20, 36), "medium": (2, 3, 150, 14, 36),
                  "wide": (2, 3, 120, 12, 32)}
        for p in m.PANELS:
            tier = self._tier(p)
            sw, sh = self._scene_size(p)
            pw, ph = self._pic_size(p)
            if tier == "wide":
                self.assertEqual((sw, sh), (160, 60),
                                 f"panel {p['n']} wide scene box")
                self.assertEqual((pw, ph), (160, 42),
                                 f"panel {p['n']} wide picture box")
            else:
                self.assertEqual(sw, self._card_w(p),
                                 f"panel {p['n']} scene full-bleed")
                self.assertEqual(pw, self._card_w(p),
                                 f"panel {p['n']} picture full-bleed")
            self.assertEqual(ph + self._tab_h(p), sh,
                             f"panel {p['n']} picture + tab = scene")
            spec = m.SCENE_SPECS[p["scene"]]
            lo, hi, widest_min, h_min, w_min = floors[tier]
            self.assertTrue(lo <= len(spec["elements"]) <= hi,
                            f"{p['scene']} element count "
                            f"{len(spec['elements'])}")
            widest = 0
            accents = 0
            for el in spec["elements"]:
                dx, dy, w, h = el["bbox"]
                self.assertGreaterEqual(w, w_min,
                                        f"{p['scene']} {el['name']} w")
                if el["name"] == "composition bar":
                    self.assertEqual(h, 12,
                                     "Nepal bar is the h12 chart exception")
                else:
                    self.assertGreaterEqual(
                        h, 6 if el["band"] else h_min,
                        f"{p['scene']} {el['name']} h")
                self.assertGreaterEqual(el["stroke"], 6,
                                        f"{p['scene']} {el['name']} stroke")
                widest = max(widest, w)
                if el["accent"]:
                    accents += 1
                    self.assertEqual(el["color"],
                                     m.REGION_COLORS[p["region"]],
                                     f"{p['scene']} accent colour")
            self.assertGreaterEqual(widest, widest_min,
                                    f"{p['scene']} silhouette {widest}")
            self.assertGreaterEqual(accents, 1, f"{p['scene']} accent")
            for t in spec["texts"]:
                self.assertGreaterEqual(t["size"], 12.5,
                                        f"{p['scene']} text size")
                dx, dy, w, h = t["bbox"]
                self.assertTrue(0 <= dx and dx + w <= pw,
                                f"{p['scene']} text {t['text']!r} x")
                self.assertTrue(0 <= dy and dy + h <= ph,
                                f"{p['scene']} text {t['text']!r} y")
                self.assertGreaterEqual(
                    contrast(t["color"], t["bg"]), 4.5,
                    f"{p['scene']} text {t['text']!r} contrast")
            layer = m.render_scene_layer(p["scene"], pw, ph)
            self.assertEqual(layer.size, (pw, ph), f"{p['scene']} layer")
        src = (ROOT / "render.py").read_text()
        self.assertIn("render_scene_layer", src)
        self.assertIn("SCENE_SPECS", src.split("def draw_scene")[1])

    # -- T63 type sizes (v16 numbers) ---------------------------------------
    def test_t63_type_sizes_exact_v16(self):
        m = self.mod
        want = {
            "SIZE_DATE": 41, "SIZE_SUBLINE": 13,
            "SIZE_MASTHEAD_BADGE": 12, "SIZE_NUM": 28,
            "SIZE_STRIP_TITLE": 11.5, "SIZE_STAT_LABEL": 11.5,
            "SIZE_TAB": 12,
            "SIZE_HERO_HEAD": 28, "SIZE_PANEL_HEAD": 22,
            "SIZE_WIDE_HEAD": 21,
            "SIZE_FACT": 14, "SIZE_WHY": 13,
            "SIZE_BADGE_HERO": 19, "SIZE_SRC": 12,
            "SIZE_ALSO_HEADER": 13, "SIZE_ALSO": 13,
            "SIZE_ALSO_NOTE": 11.5,
            "SIZE_TIMELINE": 11.5, "SIZE_DATECHECK": 12.5,
            "SIZE_LEGEND": 12.5,
            "SIZE_PIN": 11.5, "SIZE_MAP_TITLE": 13,
            "SIZE_MAP_NOTE": 11.5,
            "SIZE_CHART_LABEL": 12.5,
            "SIZE_CHART_VALUE_GAUGE": 30, "SIZE_CHART_VALUE_BAR": 22,
            "SIZE_SCENE_LABEL": 12.5,
            "SIZE_NUMERAL_HERO": 16, "SIZE_NUMERAL_MED": 14,
        }
        for name, size in want.items():
            self.assertEqual(getattr(m, name, None), size, name)
        self.assertFalse(hasattr(m, "SIZE_KICKER"),
                         "kicker size removed in v16 (tab replaces it)")
        self.assertGreaterEqual(m.SIZE_HERO_HEAD, 28)
        self.assertGreaterEqual(m.SIZE_PANEL_HEAD, 22)
        self.assertGreaterEqual(m.SIZE_FACT, 14)
        self.assertGreaterEqual(getattr(m, "SIZE_ALSO", 0), 13)

    # -- T64 vertical zones (v16 numbers) -----------------------------------
    def test_t64_zones_sum_1024_and_chrome_ink(self):
        m = self.mod
        total = (58 + 4 + 58 + 4 + 251 + 5 + 173 + 5 + 173 + 5
                 + 60 + 4 + 158 + 4 + 62)
        self.assertEqual(total, 1024)
        self.assertEqual((m.MASTHEAD_H, m.STRIP_Y, m.STRIP_H), (58, 62, 58))
        self.assertEqual((m.HERO_Y, m.HERO_H), (124, 251))
        self.assertEqual((m.MED1_Y, m.MED2_Y, m.MED_H), (380, 558, 173))
        self.assertEqual((m.WIDE_Y, m.WIDE_H), (736, 60))
        self.assertEqual((m.MAP_Y, m.MAP_H), (800, 158))
        self.assertEqual((m.BOTTOM_Y, m.BOTTOM_H), (962, 62))
        self.assertEqual(m.BOTTOM_TEXT_X, 22)
        self.assertEqual(m.BOTTOM_TEXT_W, 980)
        self.assertFalse(hasattr(m, "TIER_LABELS"),
                         "tier bands removed in v15")
        self.assertFalse(hasattr(m, "STAT_SRC_DY"),
                         "strip source merged into the label line in v16")
        # Masthead ink: date 2..39, subline 44..57, rule at 59.
        self.assertEqual((m.DATE_DY, m.SUBLINE_DY), (-12, 40))
        dbox = self._ink((10, m.DATE_DY), m.DATE_TEXT,
                         self._font(m.SERIF_B, m.SIZE_DATE))
        sbox = self._ink((10, m.SUBLINE_DY), m.SUBLINE,
                         self._font(m.SANS_SB, m.SIZE_SUBLINE))
        self.assertEqual((dbox[1], dbox[3]), (2, 39),
                         "serif41 date ink 2..39")
        self.assertLess(dbox[2], 880)
        self.assertGreaterEqual(sbox[1] - dbox[3], 2)
        self.assertLessEqual(sbox[3], 57)
        self.assertEqual(m.MASTHEAD_RULE_Y, 59)
        self.assertGreaterEqual(m.MASTHEAD_RULE_Y - sbox[3], 2)
        self.assertEqual(tuple(getattr(m, "BADGE_LINE_DYS", ())),
                         (8, 24))
        # Strip ink: NUM 1..26, label line 30..41, timeline 44..57.
        self.assertEqual((m.STRIP_TITLE_DYS, m.STAT_NUM_DY,
                          getattr(m, "STAT_LABEL_DY", None),
                          m.TIMELINE_DY),
                         ((4, 20), -8, 26, 41))
        tbox = self._ink((0, m.TIMELINE_DY), m.TIMELINE,
                         self._font(m.SANS_SB, m.SIZE_TIMELINE))
        self.assertLessEqual(tbox[3], 57)
        nbox = self._ink((0, m.STAT_NUM_DY), "20,000+",
                         self._font(m.SANS_B, m.SIZE_NUM))
        lbox = self._ink((0, m.STAT_LABEL_DY), "DELHI VOTE · BUSINESSLINE",
                         self._font(m.SANS_SB, m.SIZE_STAT_LABEL))
        self.assertGreaterEqual(nbox[1], 1)
        self.assertLessEqual(nbox[3], 26)
        self.assertGreaterEqual(lbox[1] - nbox[3], 2)
        self.assertGreaterEqual(tbox[1] - lbox[3], 2)
        # Bottom ink: 4 lines, gaps >= 2, last ink ends at 61.
        self.assertEqual(m.DATECHECK_DYS, (-1, 14))
        self.assertEqual(m.LEGEND_DYS, (29, 44))
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        dc_lines = m.wrap_strict(self.draw, m.DATE_CHECK, fdc,
                                 m.BOTTOM_TEXT_W, 2)
        self.assertEqual(len(dc_lines), 2)
        bottom_boxes = [
            self._ink((0, m.DATECHECK_DYS[0]), dc_lines[0], fdc),
            self._ink((0, m.DATECHECK_DYS[1]), dc_lines[1], fdc),
            self._ink((0, m.LEGEND_DYS[0]), m.LEGEND1,
                      self._font(m.SANS_R, m.SIZE_LEGEND)),
            self._ink((0, m.LEGEND_DYS[1]), m.LEGEND2,
                      self._font(m.SANS_R, m.SIZE_LEGEND)),
        ]
        for a, b in zip(bottom_boxes, bottom_boxes[1:]):
            self.assertGreaterEqual(b[1] - a[3], 2,
                                    f"bottom ink gap {a} -> {b}")
        self.assertLessEqual(bottom_boxes[-1][3], 61)
        self.assertLessEqual(bottom_boxes[-1][3], m.BOTTOM_H - 1)
        # Map and ALSO chrome offsets (PLAN 10.3).
        self.assertEqual((m.MAP_TITLE_DY, getattr(m, "MAP_INNER_DY", None),
                          m.MAP_NOTE_DY, m.MAP_BADGE_CY_DY,
                          m.MAP_BADGE_TEXT_DY),
                         (-2, 18, 119, 145, 136))
        self.assertEqual((m.ALSO_HEADER_DY, m.ALSO_NOTE_DY), (-2, -2))

    # -- T65 ink stacks (v16 numbers) -----------------------------------------
    def test_t65_ink_stacks_locked_offsets(self):
        m = self.mod
        self.assertEqual(
            (m.HERO_SCENE_H, getattr(m, "HERO_PIC_H", None),
             getattr(m, "TAB_H", None), m.HERO_HEAD_DY,
             m.HERO_HEAD_STEP, m.HERO_FACT_DY, m.HERO_FACT_STEP,
             m.HERO_WHY_DY, getattr(m, "HERO_SRC_DY", None)),
            (121, 101, 20, 116, 32, 183, 17, 217, 234))
        self.assertEqual(
            (m.MED_SCENE_H, getattr(m, "MED_PIC_H", None),
             m.MED_HEAD_DY, m.MED_HEAD_STEP, m.MED_FACT_DY,
             m.MED_FACT_STEP, getattr(m, "MED_SRC_DY", None)),
            (72, 52, 68, 25, 121, 17, 155))
        self.assertEqual(
            (getattr(m, "WIDE_SCENE_W", None), m.WIDE_SCENE_H,
             getattr(m, "WIDE_PIC_H", None),
             getattr(m, "WIDE_TAB_H", None),
             getattr(m, "WIDE_TEXT_DX", None), m.WIDE_HEAD_DY,
             m.WIDE_FACT_DY, getattr(m, "WIDE_SRC_DY", None)),
            (160, 60, 42, 18, 170, -4, 23, 39))
        self.assertEqual(m.FACT_1LINE_OFFSETS,
                         {"hero": 8, "medium": 8, "wide": 0})
        self.assertEqual(getattr(m, "TAB_DY_OFFSET", None), 1)
        for gone in ("HERO_KICKER_DY", "MED_KICKER_DY", "WIDE_KICKER_DY"):
            self.assertFalse(hasattr(m, gone), f"{gone} removed in v16")
        min_text = {"hero": 310, "medium": 225, "wide": 317}
        src_ink_max = {"hero": 247, "medium": 168, "wide": 52}
        gap_floor = {"hero": 3, "medium": 3, "wide": 2}
        for p in m.PANELS:
            tier = self._tier(p)
            tw = min_text[tier]
            fh = self._font(m.SERIF_B, self._head_size(p))
            ff = self._font(m.SANS_SB, self._fact_size(p))
            head_max = 1 if tier == "wide" else 2
            fact_max = 1 if tier == "wide" else 2
            head_lines = m.wrap_strict(self.draw, p["head"], fh, tw,
                                       head_max)
            fact_lines = m.wrap_strict(self.draw, p["facts"], ff, tw,
                                       fact_max)
            if tier == "wide":
                self.assertEqual(len(head_lines), 1, f"wide {p['n']} head")
                self.assertEqual(len(fact_lines), 1, f"wide {p['n']} fact")
            elif tier == "hero":
                self.assertEqual(len(head_lines), 2, f"hero {p['n']} head")
                self.assertEqual(len(fact_lines), 2, f"hero {p['n']} fact")
            else:
                self.assertEqual(len(head_lines), 2, f"med {p['n']} head")
                want_fact = 1 if p["n"] == 10 else 2
                self.assertEqual(len(fact_lines), want_fact,
                                 f"med {p['n']} fact")
            # Ink stack with locked offsets (1-line facts centred).
            # The scene block includes the tab band; there is no
            # kicker block in v16.
            if tier == "hero":
                h_dy, h_step = m.HERO_HEAD_DY, m.HERO_HEAD_STEP
                f_dy, f_step, src_y = (m.HERO_FACT_DY, m.HERO_FACT_STEP,
                                       m.HERO_SRC_DY)
                scene_h, card_h = m.HERO_SCENE_H, m.HERO_H
            elif tier == "medium":
                h_dy, h_step = m.MED_HEAD_DY, m.MED_HEAD_STEP
                f_dy, f_step, src_y = (m.MED_FACT_DY, m.MED_FACT_STEP,
                                       m.MED_SRC_DY)
                scene_h, card_h = m.MED_SCENE_H, m.MED_H
            else:
                h_dy, h_step = m.WIDE_HEAD_DY, 0
                f_dy, f_step, src_y = m.WIDE_FACT_DY, 0, m.WIDE_SRC_DY
                scene_h, card_h = m.WIDE_SCENE_H, m.WIDE_H
            boxes = []
            if tier != "wide":
                boxes.append((0, 0, 0, scene_h))
            for i, line in enumerate(head_lines):
                boxes.append(self._ink((0, h_dy + i * h_step), line, fh))
            f_off = (m.FACT_1LINE_OFFSETS[tier]
                     if len(fact_lines) == 1 else 0)
            for i, line in enumerate(fact_lines):
                boxes.append(self._ink((0, f_dy + f_off + i * f_step),
                                       line, ff))
            if p["why"]:
                fwhy = self._font(m.SANS_SB, m.SIZE_WHY)
                fwhyb = self._font(m.SANS_B, m.SIZE_WHY)
                why_w = (m.text_w(self.draw, "WHY ", fwhyb)
                         + m.text_w(self.draw, p["why"], fwhy))
                self.assertLessEqual(why_w, 304, f"WHY {p['n']} width")
                boxes.append(self._ink((0, m.HERO_WHY_DY),
                                       "WHY " + p["why"], fwhy))
            s_top, s_bot = self._src_ink_box(p, src_y)
            boxes.append((0, s_top, 0, s_bot))
            if tier == "wide":
                self.assertGreaterEqual(boxes[0][1], 2,
                                        f"panel {p['n']} top margin")
            for a, b in zip(boxes, boxes[1:]):
                self.assertGreaterEqual(
                    b[1] - a[3], gap_floor[tier],
                    f"panel {p['n']} ink gap {a} -> {b}")
            self.assertLessEqual(boxes[-1][3], src_ink_max[tier],
                                 f"panel {p['n']} source past card foot")
            self.assertLessEqual(boxes[-1][3], card_h - 2,
                                 f"panel {p['n']} source ink edge")

    # -- T66 pins -----------------------------------------------------------------
    def test_t66_pins_follow_panels_spaced(self):
        m = self.mod
        self.assertEqual(sorted(m.PINS.keys()), list(range(1, 14)))
        # v16 locked fractions: pins 4/5/10 shifted so every
        # pair clears 21px at R9.5 (PLAN section 4).
        want = {
            1: (0.555, 0.15), 3: (0.675, 0.47), 4: (0.81, 0.18),
            5: (0.75, 0.36), 6: (0.585, 0.54), 7: (0.225, 0.30),
            8: (0.40, 0.55), 9: (0.535, 0.365), 10: (0.89, 0.26),
            11: (0.265, 0.49), 12: (0.83, 0.46), 13: (0.42, 0.34),
        }
        for n, frac in want.items():
            self.assertEqual(m.PINS[n][:2], frac, f"pin {n} fraction")
            self.assertEqual(m.PINS[n][2], "geo", f"pin {n} kind")
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PIN_R, 9.5)
        self.assertEqual((m.MAP_INNER_W, m.MAP_INNER_H), (250, 100))
        self.assertEqual((m.MAP_INNER_DX, m.MAP_INNER_DY), (14, 18))
        geo = {n: (fx * m.MAP_INNER_W, fy * m.MAP_INNER_H)
               for n, (fx, fy, kind) in m.PINS.items() if kind == "geo"}
        self.assertEqual(len(geo), 12)
        nums = sorted(geo)
        min_dist = 1e9
        for i, a in enumerate(nums):
            for b in nums[i + 1:]:
                dx = geo[a][0] - geo[b][0]
                dy = geo[a][1] - geo[b][1]
                dist = (dx * dx + dy * dy) ** 0.5
                min_dist = min(min_dist, dist)
                self.assertGreaterEqual(
                    dist, 21, f"pins {a}-{b} only {dist:.2f}px apart")
        self.assertAlmostEqual(min_dist, 21.47, delta=0.6)
        min_edge = 1e9
        for n, (cx, cy) in geo.items():
            edge = min(cx, cy, m.MAP_INNER_W - cx, m.MAP_INNER_H - cy)
            min_edge = min(min_edge, edge)
            self.assertGreaterEqual(edge, 11.5, f"pin {n} edge")
        self.assertAlmostEqual(min_edge, 15.0, delta=0.6)
        fpin = self._font(m.SANS_B, m.SIZE_PIN)
        box = self._ink((0, 0), "13", fpin)
        self.assertLessEqual(box[2] - box[0], 17, "pin 13 width in disc")
        self.assertLessEqual(box[3] - box[1], 13, "pin 13 height")
        self.assertIn("Pins 1–13", m.MAP_NOTE1)
        self.assertIn("8 = Clipper", m.MAP_NOTE1)
        self.assertEqual((m.MAP_TITLE_DY, m.MAP_NOTE_DY,
                          m.MAP_BADGE_CY_DY, m.MAP_BADGE_TEXT_DY),
                         (-2, 119, 145, 136))
        fmap = self._font(m.SANS_SB, m.SIZE_MAP_NOTE)
        self.assertLessEqual(m.text_w(self.draw, m.MAP_NOTE1, fmap), 250)
        self.assertLessEqual(40 + m.text_w(self.draw, m.MAP_BADGE_TEXT,
                                           fmap), 264)

    # -- T67 Kyiv car contrast -------------------------------------------------------
    def test_t67_kyiv_car_bright_on_shade_road(self):
        m = self.mod
        self.assertGreaterEqual(contrast(m.CREAM, m.SHADE), 3.0)
        self.assertAlmostEqual(contrast(m.CREAM, m.SHADE), 9.57, delta=0.6)
        spec = m.SCENE_SPECS["kyiv-hero"]
        cars = [el for el in spec["elements"]
                if el["name"] == "car on the road"][0]
        self.assertEqual(cars["color"], m.CREAM)
        self.assertNotEqual(cars["color"], m.DARK)
        self.assertEqual(cars["bbox"], (44, 79, 96, 20))
        road = [el for el in spec["elements"]
                if el["name"] == "road band"][0]
        self.assertEqual(road["color"], m.SHADE)
        self.assertTrue(road["band"])
        self.assertEqual(road["bbox"], (0, 76, 330, 23))
        self.assertEqual(spec["texts"], [],
                         "OASIS MALL label removed in v15")
        layer = m.render_scene_layer("kyiv-hero", 330, 101)
        self.assertEqual(layer.getpixel((60, 90)), m.CREAM,
                         "car body must read bright at 300px")
        self.assertEqual(layer.getpixel((320, 95)), m.SHADE,
                         "road must be SHADE, not DARK")
        src = (ROOT / "render.py").read_text()
        kyiv_fn = src.split('key == "kyiv-hero"')[1].split("elif")[0]
        self.assertIn("GOLD_LT", kyiv_fn, "rim-light roof band missing")
        self.assertIn("CREAM", kyiv_fn)

    # -- T68 Delhi right filled ---------------------------------------------------------
    def test_t68_delhi_right_third_filled(self):
        m = self.mod
        chart = m.DELHI_CHART
        self.assertEqual(chart["values"], (177, 65))
        self.assertEqual((chart["plot_x"], chart["plot_w"],
                          chart["bar_h"]), (108, 220, 31))
        self.assertEqual(m.bar_w(177, 177, 220), 220)
        self.assertEqual(m.bar_w(65, 177, 220), 81)
        self.assertEqual((chart["bar177_y"], chart["bar65_y"]), (34, 68))
        layer = m.render_scene_layer("delhi-bars", 330, 101)
        x0, total = 220, 110 * 101
        filled = 0
        for y in range(101):
            for x in range(x0, 330):
                if layer.getpixel((x, y)) != m.MAPBG:
                    filled += 1
        self.assertGreaterEqual(filled / total, 0.21,
                                f"Delhi right third {filled}/{total}")
        self.assertAlmostEqual(filled / total, 0.301, delta=0.05,
                               msg="Delhi right-third coverage 30.1%")
        spec = m.SCENE_SPECS["delhi-bars"]
        self.assertEqual(spec["pill_rect"], (240, 6, 84, 26))

    # -- T69 ALSO one-line (v15 numbers) -------------------------------------------------
    def _also_row_width(self, r):
        m = self.mod
        flead = self._font(m.SANS_B, getattr(m, "SIZE_ALSO", 13))
        fhead = self._font(m.SANS_R, getattr(m, "SIZE_ALSO", 13))
        ftail = self._font(m.SANS_R, getattr(m, "SIZE_ALSO", 13))
        ftail_b = self._font(m.SANS_SB, getattr(m, "SIZE_ALSO", 13))
        lead_w = m.text_w(self.draw, f"{r['n']} {r['region']}", flead)
        head_w = m.text_w(self.draw, r["head"], fhead)
        tail_w = m.text_w(self.draw, r["src"], ftail)
        if r["chip"] != "CONFIRMED":
            tail_w += m.text_w(self.draw, " " + r["chip"], ftail_b)
        return lead_w + 3 + head_w + 6 + tail_w

    def test_t69_also_one_line_rows_fit(self):
        m = self.mod
        self.assertEqual(len(m.ALSO), 18)
        dys = (16, 31.5, 47, 62.5, 78, 93.5, 109, 124.5, 140)
        self.assertEqual(tuple(map(tuple, getattr(m, "ALSO_COL_DYS", ()))),
                         (dys, dys))
        self.assertEqual(m.ALSO_HEADER_DY, -2)
        self.assertEqual(m.ALSO_NOTE_DY, -2)
        self.assertEqual([r["n"] for r in m.ALSO if m.also_column(r["n"]) == 0],
                         list(range(14, 23)))
        self.assertEqual([r["n"] for r in m.ALSO if m.also_column(r["n"]) == 1],
                         list(range(23, 32)))
        for r in m.ALSO:
            col_w = m.ALSO_COL_W[m.also_column(r["n"])]
            w = self._also_row_width(r)
            self.assertLessEqual(w, col_w - 4,
                                 f"ALSO {r['n']} row {w:.0f}px slack")
        fhead = self._font(m.SANS_R, m.SIZE_ALSO)
        for col in (0, 1):
            rows = [r for r in m.ALSO if m.also_column(r["n"]) == col]
            boxes = [self._ink((0, dy), r["head"], fhead)
                     for r, dy in zip(rows, m.ALSO_COL_DYS[col])]
            for a, b in zip(boxes, boxes[1:]):
                self.assertGreaterEqual(b[1] - a[3], 2.5,
                                        f"ALSO col{col} ink gap")
            self.assertLessEqual(boxes[-1][3], 157,
                                 f"ALSO col{col} last ink")
        fh = self._font(m.SANS_B, m.SIZE_ALSO_HEADER)
        self.assertLessEqual(m.text_w(self.draw, m.ALSO_HEADER, fh), 341)
        src = (ROOT / "render.py").read_text()
        also_fn = src.split("def draw_also_row")[1].split("def ")[0]
        self.assertIn("chip", also_fn, "non-CONFIRMED chip must print")

    # -- T70 numeral circles -------------------------------------------------------------------
    def test_t70_numeral_circles_region_coloured(self):
        m = self.mod
        self.assertEqual(m.HERO_CIRCLE, (6, 6, 30))
        self.assertEqual(m.MED_CIRCLE, (6, 6, 26))
        self.assertEqual(getattr(m, "SIZE_NUMERAL_HERO", None), 16)
        self.assertEqual(getattr(m, "SIZE_NUMERAL_MED", None), 14)
        img = self._render()
        for p in m.PANELS:
            tier = self._tier(p)
            cx, cy, cw, ch = self._card_box(p)
            if tier == "hero":
                ccx, ccy, r = cx + 21, cy + 21, 15
            else:
                ccx, ccy, r = cx + 19, cy + 19, 13
            colour = m.REGION_COLORS[p["region"]]
            self.assertGreaterEqual(contrast(m.WHITE, colour), 4.5,
                                    f"panel {p['n']} numeral contrast")
            self.assertEqual(img.getpixel((ccx, ccy - r + 3)), colour,
                             f"panel {p['n']} circle fill missing")
            whites = sum(1 for yy in range(ccy - r, ccy + r)
                         for xx in range(ccx - r, ccx + r)
                         if img.getpixel((xx, yy)) == m.WHITE)
            self.assertGreater(whites, 10,
                               f"panel {p['n']} numeral ink missing")
            spec = m.SCENE_SPECS[p["scene"]]
            want_circle = (6, 6, 30, 30) if tier == "hero" else (6, 6, 26, 26)
            self.assertEqual(spec["circle_rect"], want_circle,
                             f"panel {p['n']} circle rect")
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("draw_numeral_circle", card_fn)

    # -- T71 scene zones, bboxes, borders ---------------------------------------------------------
    def test_t71_scene_zones_bboxes_borders(self):
        m = self.mod
        want_pill = {
            1: (236, 6, 88, 26), 2: (247, 6, 77, 26), 3: (240, 6, 84, 26),
        }
        self.assertEqual(getattr(m, "BADGE_PILL_H", None), 26)
        # Locked picture bboxes, PLAN section 10.4.
        want_bbox = {
            "kyiv-hero": {"mall facade + navy roof band": (20, 40, 260, 38),
                          "roof burst": (168, 34, 64, 36),
                          "car on the road": (44, 79, 96, 20),
                          "road band": (0, 76, 330, 23)},
            "climate-gauge": {"value text": (44, 2, 109, 33),
                              "gauge assembly": (14, 48, 272, 40),
                              "sun with teal ring": (290, 50, 36, 36)},
            "delhi-bars": {"flag": (58, 24, 40, 20),
                           "parliament dome building": (14, 40, 92, 59),
                           "bar 177": (108, 34, 220, 31),
                           "bar 65": (108, 68, 81, 31)},
            "kim-train": {"train with red stripe": (36, 14, 194, 30),
                          "rail band": (0, 44, 245, 6)},
            "nepal-flood": {"house with region roof": (36, 0, 48, 14),
                            "hill": (96, 0, 128, 14),
                            "composition bar": (14, 38, 218, 12)},
            "riyadh-tower": {"skyline band": (0, 26, 245, 24),
                             "tower": (100, 8, 52, 32),
                             "burst": (36, 12, 52, 28)},
            # Senate w150: PLAN 10.4 says 144, but the locked
            # medium silhouette floor >= 150 (sections 1/4)
            # cannot be met at 144; 6px deviation reported.
            "huang-chip": {"senate building": (36, 16, 150, 34),
                           "chip": (192, 14, 44, 36)},
            "clipper-earth": {"orbit arc": (36, 8, 188, 42),
                              "earth disc": (36, 12, 56, 36),
                              "spacecraft": (116, 16, 104, 30)},
            # Rain h14: PLAN 10.4 says 12, but the locked
            # medium floor h >= 14 cannot be met at 12;
            # 2px deviation reported.
            "gaza-tents": {"rain": (40, 4, 120, 14),
                           "tent row with brown doors": (36, 18, 182, 26),
                           "water band": (0, 44, 245, 6)},
            "seoul-court": {"flag": (104, 4, 36, 16),
                            "courthouse": (36, 20, 166, 30)},
            "haiti-ship": {"ship": (36, 18, 158, 26),
                           "shore headquarters": (200, 14, 40, 30),
                           "wave band": (0, 44, 245, 6)},
            "ecs-patrol": {"patrol ship": (36, 6, 120, 34),
                           "sea band": (0, 34, 160, 6)},
            "mauritania-boat": {"boat and sail": (36, 4, 120, 36),
                                "shore": (124, 28, 36, 12),
                                "sea band": (0, 34, 160, 6)},
        }
        img = self._render()
        for p in m.PANELS:
            tier = self._tier(p)
            pw, ph = self._pic_size(p)
            spec = m.SCENE_SPECS[p["scene"]]
            if p["n"] in want_pill:
                self.assertEqual(spec["pill_rect"], want_pill[p["n"]],
                                 f"panel {p['n']} pill rect")
            else:
                self.assertIsNone(spec.get("pill_rect"),
                                  f"panel {p['n']} must have no badge pill")
            by_name = {el["name"]: el["bbox"] for el in spec["elements"]}
            for name, bbox in want_bbox[p["scene"]].items():
                self.assertEqual(by_name.get(name), bbox,
                                 f"{p['scene']} {name} bbox")
            for el in spec["elements"]:
                dx, dy, w, h = el["bbox"]
                if el["band"]:
                    self.assertTrue(
                        dx == 0 or dx + w == pw or dy + h == ph - 2
                        or dy + h == ph,
                        f"{p['scene']} {el['name']} band edge")
                else:
                    self.assertGreaterEqual(dx, 4,
                                            f"{p['scene']} {el['name']}")
                    self.assertGreaterEqual(dy, 0,
                                            f"{p['scene']} {el['name']}")
                    self.assertLessEqual(dx + w, pw - 2,
                                         f"{p['scene']} {el['name']}")
                self.assertLessEqual(dy + h, ph - 2,
                                     f"{p['scene']} {el['name']} foot")
            layer = m.render_scene_layer(p["scene"], pw, ph)
            bg = set(spec["bg_colors"])
            rects = [spec["circle_rect"]]
            if spec.get("pill_rect"):
                rects.append(spec["pill_rect"])
            for rect in rects:
                px, py, pw2, ph2 = rect
                for y in range(max(0, py - 2), min(ph, py + ph2 + 2)):
                    for x in range(max(0, px - 2), min(pw, px + pw2 + 2)):
                        self.assertIn(
                            layer.getpixel((x, y)), bg,
                            f"{p['scene']} zone ink at {(x, y)}")
            cx, cy, cw, ch = self._card_box(p)
            border = m.NAVY if tier == "hero" else m.RULE
            for x in range(cx, cx + cw, 16):
                self.assertEqual(img.getpixel((x, cy)), border,
                                 f"panel {p['n']} top border")
                self.assertEqual(img.getpixel((x, cy + ch - 1)), border,
                                 f"panel {p['n']} bottom border")
            for y in range(cy, cy + ch, 16):
                self.assertEqual(img.getpixel((cx, y)), border,
                                 f"panel {p['n']} left border")
                self.assertEqual(img.getpixel((cx + cw - 1, y)), border,
                                 f"panel {p['n']} right border")
            if tier == "hero":
                self.assertEqual(img.getpixel((cx + 40, cy + 1)), m.NAVY,
                                 f"panel {p['n']} hero 2px border")
            sx0, sy0, sx1, sy1 = self._scene_box(p)
            probe_y = sy0 + (2 if tier == "hero" else 1)
            row = [img.getpixel((x, probe_y))
                   for x in range(sx0 + 40, sx1 - 40)]
            dark_frac = sum(1 for pxv in row
                            if pxv in (m.RULE, m.NAVY)) / len(row)
            self.assertLess(dark_frac, 0.5,
                            f"panel {p['n']} scene top is a second border")
            if spec.get("pill_rect"):
                px, py, pw2, ph2 = spec["pill_rect"]
                self.assertEqual(
                    img.getpixel((sx0 + px + 5, sy0 + py + ph2 // 2)),
                    m.WHITE, f"panel {p['n']} badge pill missing")

    # -- T72 strip (v16 numbers) ---------------------------------------------------------------------------
    def test_t72_strip_six_stats_timeline(self):
        m = self.mod
        self.assertEqual(len(m.STATS), 6)
        self.assertEqual([(s["x"], s["w"]) for s in m.STATS],
                         [(104, 149), (259, 140), (405, 160),
                          (571, 160), (737, 128), (871, 138)])
        self.assertEqual(m.STRIP_TITLE_X, 10)
        fnum = self._font(m.SANS_B, m.SIZE_NUM)
        flab = self._font(m.SANS_SB, getattr(m, "SIZE_STAT_LABEL", 11.5))
        for s in m.STATS:
            seg_w = (m.text_w(self.draw, s["label"], flab)
                     + m.text_w(self.draw, " · ", flab)
                     + m.text_w(self.draw, s["src"], flab))
            need = max(m.text_w(self.draw, s["num"], fnum), seg_w)
            self.assertLessEqual(need, s["w"] - 4,
                                 f"stat {s['num']} needs {need:.0f}px")
        ftl = self._font(m.SANS_SB, m.SIZE_TIMELINE)
        self.assertLessEqual(m.text_w(self.draw, m.TIMELINE, ftl), 1004)
        src = (ROOT / "render.py").read_text()
        strip_fn = src.split("def draw_strip")[1].split("def ")[0]
        self.assertIn("TIMELINE", strip_fn)
        bottom_fn = src.split("def draw_bottom")[1].split("def ")[0]
        self.assertNotIn("TIMELINE", bottom_fn)
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        self.assertEqual(len(m.wrap_strict(
            self.draw, m.DATE_CHECK, fdc, m.BOTTOM_TEXT_W, 2)), 2)
        fl = self._font(m.SANS_R, m.SIZE_LEGEND)
        for line in (m.LEGEND1, m.LEGEND2):
            self.assertLessEqual(m.text_w(self.draw, line, fl),
                                 m.BOTTOM_TEXT_W)

    # -- T73 zones, gutters, PAD (PLAN v16 section 2.2) ----------------------
    def test_t73_zones_gutters_pad(self):
        m = self.mod
        zones = [58, 4, 58, 4, 251, 5, 173, 5, 173, 5, 60, 4, 158, 4, 62]
        self.assertEqual(sum(zones), 1024)
        self.assertEqual(m.PAD, 10)
        self.assertEqual((m.MASTHEAD_H, m.STRIP_Y, m.HERO_Y, m.MED1_Y,
                          m.MED2_Y, m.WIDE_Y, m.MAP_Y, m.BOTTOM_Y),
                         (58, 62, 124, 380, 558, 736, 800, 962))
        self.assertEqual(m.HERO_Y + m.HERO_H, 375,
                         "hero zone ends at y375")
        self.assertEqual(m.HERO_X, [9, 347, 685])
        self.assertEqual(m.HERO_W_LIST, [330, 330, 330])
        self.assertEqual(m.MED_X, [10, 263, 516, 769])
        self.assertEqual(m.MED_W_LIST, [245, 245, 245, 245])
        self.assertEqual((m.WIDE_X, m.WIDE_W), ([10, 517], 497))
        self.assertEqual((m.HERO_TEXT_W_LIST, m.MED_TEXT_W_LIST,
                          m.WIDE_TEXT_W),
                         ([310, 310, 310], [225, 225, 225, 225], 317))
        self.assertEqual(m.MAP_W, 278)
        self.assertEqual((m.ALSO_COL_X, m.ALSO_COL_W),
                         ([292, 641], [341, 373]))
        self.assertEqual(m.HERO_X[1] - (m.HERO_X[0] + 330), 8)
        self.assertEqual(m.MED_X[1] - (m.MED_X[0] + 245), 8)
        self.assertEqual(m.WIDE_X[1] - (m.WIDE_X[0] + 497), 10)
        self.assertEqual(m.MED1_Y - (m.HERO_Y + m.HERO_H), 5)
        self.assertEqual(m.MED2_Y - (m.MED1_Y + m.MED_H), 5)
        self.assertEqual(m.WIDE_Y - (m.MED2_Y + m.MED_H), 5)

    # -- T74 no tier bands ---------------------------------------------------
    def test_t74_no_tier_bands_or_region_line(self):
        m = self.mod
        self.assertFalse(hasattr(m, "TIER_LABELS"))
        self.assertFalse(hasattr(m, "REGION_LINE"))
        printed = " ".join(self._printed_texts())
        for band in ("LEAD STORIES", "MORE TOP STORIES", "ALSO PICTURED"):
            self.assertNotIn(band, printed)
        src = (ROOT / "render.py").read_text()
        self.assertNotIn("draw_tier_label", src)

    # -- T75 label elements: circle + tab + source row -----------------------
    def test_t75_label_elements_circle_tab_source(self):
        m = self.mod
        self.assertFalse(hasattr(m, "kicker_segments"),
                         "kicker segments removed in v16")
        tab_text = getattr(m, "tab_text", None)
        self.assertIsNotNone(tab_text, "tab_text missing")
        for p in m.PANELS:
            self.assertEqual(tab_text(p),
                             f"{p['region']} · {p['kicker_place']}",
                             f"panel {p['n']} tab text")
            self.assertFalse(tab_text(p).startswith(str(p["n"])),
                             f"panel {p['n']} tab repeats its number")
            if p["n"] <= 3:
                self.assertTrue(p["badge"], f"hero {p['n']} badge kept")
            else:
                self.assertEqual(p["badge"], "",
                                 f"panel {p['n']} badge removed")
                self.assertIsNone(
                    m.SCENE_SPECS[p["scene"]].get("pill_rect"))
        src = (ROOT / "render.py").read_text()
        self.assertIn("def draw_source_row", src)
        row_fn = src.split("def draw_source_row")[1].split("def ")[0]
        self.assertNotIn("rounded_rectangle", row_fn,
                         "source row must not be a boxed pill")
        self.assertIn("CHIP_SQUARE", row_fn)
        self.assertNotIn("def draw_source_pill", src)
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("draw_numeral_circle", card_fn)
        self.assertIn("draw_source_row", card_fn)
        self.assertIn("draw_tab", card_fn)
        tab_fn = src.split("def draw_tab")[1].split("def ")[0]
        self.assertIn("tab_text", tab_fn)

    # -- T76 peg once, no per-card date tag ----------------------------------
    def test_t76_peg_once_no_date_tag(self):
        m = self.mod
        segs_fn = getattr(m, "source_segments", None)
        self.assertIsNotNone(segs_fn, "source_segments missing")
        for p in m.PANELS:
            segs = segs_fn(p)
            texts = [t for t, _c in segs]
            self.assertEqual(texts.count(p["peg"]), 1,
                             f"panel {p['n']} peg printed once")
            self.assertIn(p["peg"], ("TODAY", "UPDATE"))
            self.assertEqual(texts[0], p["src"])
            self.assertIn(p["chip"], texts)
            joined = "".join(texts)
            self.assertNotIn("2026", joined)
            self.assertNotIn("Dec", joined)

    # -- T77 wrap budgets v16 --------------------------------------------------
    def test_t77_wrap_budgets_v16(self):
        m = self.mod
        fh28 = self._font(m.SERIF_B, 28)
        fh22 = self._font(m.SERIF_B, 22)
        fh21 = self._font(m.SERIF_B, 21)
        ff14 = self._font(m.SANS_SB, 14)
        for p in m.PANELS:
            tier = self._tier(p)
            self.assertLessEqual(len(p["facts"]), 58,
                                 f"panel {p['n']} fact budget 58 chars")
            if tier == "hero":
                lines = m.wrap_strict(self.draw, p["head"], fh28, 310, 2)
                self.assertEqual(len(lines), 2, f"hero {p['n']} head")
                flines = m.wrap_strict(self.draw, p["facts"], ff14, 310, 2)
                self.assertEqual(len(flines), 2, f"hero {p['n']} facts")
                why_w = (m.text_w(self.draw, "WHY ",
                                  self._font(m.SANS_B, 13))
                         + m.text_w(self.draw, p["why"],
                                    self._font(m.SANS_SB, 13)))
                self.assertLessEqual(why_w, 304, f"WHY {p['n']} slack")
                self.assertGreaterEqual(310 - why_w, 6)
            elif tier == "medium":
                lines = m.wrap_strict(self.draw, p["head"], fh22, 225, 2)
                self.assertEqual(len(lines), 2, f"med {p['n']} head")
                flines = m.wrap_strict(self.draw, p["facts"], ff14, 225, 2)
                self.assertEqual(len(flines), 1 if p["n"] == 10 else 2,
                                 f"med {p['n']} facts")
            else:
                lines = m.wrap_strict(self.draw, p["head"], fh21, 317, 1)
                self.assertEqual(len(lines), 1, f"wide {p['n']} head")
                flines = m.wrap_strict(self.draw, p["facts"], ff14, 317, 1)
                self.assertEqual(len(flines), 1, f"wide {p['n']} facts")
        self.assertEqual(len(self._panel(1)["facts"]), 58,
                         "P1 fact is the 58-char budget case")
        p12 = self._panel(12)
        self.assertGreaterEqual(
            317 - m.text_w(self.draw, p12["head"], fh21), 8,
            "wide P12 headline slack 8px")
        self.assertGreaterEqual(
            317 - m.text_w(self.draw, p12["facts"], ff14), 9,
            "wide P12 fact slack 9px")
        self.assertEqual(self._panel(6)["facts"],
                         "Debris 01:59 Thu. Injuries: 4, light–moderate.")
        self.assertIn("4", extract_numbers(self._panel(6)["facts"]))

    # -- T78 ink stacks v16 ------------------------------------------------------
    def test_t78_ink_stacks_v16(self):
        m = self.mod
        self.assertEqual(
            (m.HERO_HEAD_DY, m.HERO_FACT_DY, m.HERO_WHY_DY,
             getattr(m, "HERO_SRC_DY", None), m.HERO_HEAD_STEP,
             m.HERO_FACT_STEP),
            (116, 183, 217, 234, 32, 17))
        self.assertEqual(
            (m.MED_HEAD_DY, m.MED_FACT_DY,
             getattr(m, "MED_SRC_DY", None), m.MED_HEAD_STEP,
             m.MED_FACT_STEP),
            (68, 121, 155, 25, 17))
        self.assertEqual(
            (m.WIDE_HEAD_DY, m.WIDE_FACT_DY,
             getattr(m, "WIDE_SRC_DY", None)),
            (-4, 23, 39))
        self.assertEqual((m.STAT_NUM_DY, getattr(m, "STAT_LABEL_DY", None),
                          m.TIMELINE_DY),
                         (-8, 26, 41))
        self.assertFalse(hasattr(m, "STAT_SRC_DY"))
        self.assertEqual((m.DATE_DY, m.SUBLINE_DY), (-12, 40))
        dys = (16, 31.5, 47, 62.5, 78, 93.5, 109, 124.5, 140)
        self.assertEqual(tuple(map(tuple, getattr(m, "ALSO_COL_DYS", ()))),
                         (dys, dys))
        # Chrome ink never touches its zone edge.
        tbox = self._ink((0, m.TIMELINE_DY), m.TIMELINE,
                         self._font(m.SANS_SB, m.SIZE_TIMELINE))
        self.assertLessEqual(tbox[3], 57)
        sbox = self._ink((0, m.SUBLINE_DY), m.SUBLINE,
                         self._font(m.SANS_SB, m.SIZE_SUBLINE))
        self.assertLessEqual(sbox[3], 57)
        fhead = self._font(m.SANS_R, getattr(m, "SIZE_ALSO", 13))
        for col in (0, 1):
            rows = [r for r in m.ALSO if m.also_column(r["n"]) == col]
            last = self._ink((0, m.ALSO_COL_DYS[col][-1]),
                             rows[-1]["head"], fhead)
            self.assertLessEqual(last[3], 157, f"ALSO col{col} edge")
        src_ink_max = {"hero": 247, "medium": 168, "wide": 52}
        for p in m.PANELS:
            tier = self._tier(p)
            src_dy = {"hero": m.HERO_SRC_DY, "medium": m.MED_SRC_DY,
                      "wide": m.WIDE_SRC_DY}[tier]
            _top, bot = self._src_ink_box(p, src_dy)
            self.assertLessEqual(bot, src_ink_max[tier],
                                 f"panel {p['n']} source ink edge")

    # -- T79 scene zones v16 -------------------------------------------------------
    def test_t79_scene_zones_v16(self):
        m = self.mod
        self.assertEqual(m.HERO_CIRCLE, (6, 6, 30))
        self.assertEqual(m.MED_CIRCLE, (6, 6, 26))
        self.assertEqual(getattr(m, "SIZE_NUMERAL_HERO", None), 16)
        self.assertEqual(getattr(m, "SIZE_NUMERAL_MED", None), 14)
        want_pill = {1: (236, 6, 88, 26), 2: (247, 6, 77, 26),
                     3: (240, 6, 84, 26)}
        for p in m.PANELS:
            tier = self._tier(p)
            pw, ph = self._pic_size(p)
            spec = m.SCENE_SPECS[p["scene"]]
            want_circle = (6, 6, 30, 30) if tier == "hero" else (6, 6, 26, 26)
            self.assertEqual(spec["circle_rect"], want_circle)
            if p["n"] in want_pill:
                self.assertEqual(spec["pill_rect"], want_pill[p["n"]])
            else:
                self.assertIsNone(spec.get("pill_rect"))
            layer = m.render_scene_layer(p["scene"], pw, ph)
            bg = set(spec["bg_colors"])
            rects = [spec["circle_rect"]]
            if spec.get("pill_rect"):
                rects.append(spec["pill_rect"])
            for rect in rects:
                px, py, pw2, ph2 = rect
                for y in range(max(0, py - 2), min(ph, py + ph2 + 2)):
                    for x in range(max(0, px - 2), min(pw, px + pw2 + 2)):
                        self.assertIn(layer.getpixel((x, y)), bg,
                                      f"{p['scene']} zone {(x, y)}")
            for el in spec["elements"]:
                dx, dy, w, h = el["bbox"]
                self.assertLessEqual(dy + h, ph - 2,
                                     f"{p['scene']} {el['name']} foot")
                if el["band"]:
                    continue
                if tier == "hero":
                    self.assertTrue(dy >= 40 or dx >= 40,
                                    f"{p['scene']} {el['name']} zone")
                else:
                    self.assertTrue(dy > 34 or dx >= 36,
                                    f"{p['scene']} {el['name']} zone")

    # -- T80 scenes big and simple ---------------------------------------------------
    def test_t80_scenes_big_simple(self):
        m = self.mod
        self.assertEqual((m.HERO_SCENE_H, m.MED_SCENE_H,
                          getattr(m, "WIDE_SCENE_W", None), m.WIDE_SCENE_H),
                         (121, 72, 160, 60))
        self.assertEqual((getattr(m, "HERO_PIC_H", None),
                          getattr(m, "MED_PIC_H", None),
                          getattr(m, "WIDE_PIC_H", None)),
                         (101, 52, 42))
        self.assertEqual(getattr(m, "WIDE_TEXT_DX", None), 170)
        floors = {"hero": (3, 4, 36, 20, 220), "medium": (2, 3, 36, 14, 150),
                  "wide": (2, 3, 32, 12, 120)}
        scene_texts = []
        for p in m.PANELS:
            tier = self._tier(p)
            spec = m.SCENE_SPECS[p["scene"]]
            lo, hi, w_min, h_min, sil_min = floors[tier]
            self.assertTrue(lo <= len(spec["elements"]) <= hi,
                            f"{p['scene']} count")
            widest = 0
            for el in spec["elements"]:
                dx, dy, w, h = el["bbox"]
                self.assertGreaterEqual(el["stroke"], 6,
                                        f"{p['scene']} {el['name']}")
                self.assertGreaterEqual(w, w_min)
                if el["name"] == "composition bar":
                    self.assertEqual(h, 12, "Nepal bar h12 exception")
                else:
                    self.assertGreaterEqual(h, 6 if el["band"] else h_min)
                widest = max(widest, w)
            self.assertGreaterEqual(widest, sil_min, f"{p['scene']} sil")
            scene_texts += [t["text"] for t in spec["texts"]]
        self.assertNotIn("OASIS MALL · OBOLON", scene_texts)
        self.assertIn("SENATE", scene_texts)
        allowed = {"SENATE", "+2.05°C", "2.00 threshold", "0", "2.5",
                   "°C vs 1850–1900", "177", "65", "3,292", "623"}
        self.assertEqual(set(scene_texts), allowed)

    # -- T81 honest charts v16 ---------------------------------------------------------
    def test_t81_charts_honest_v16(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual((g["plot_x"], g["plot_w"]), (14, 272))
        self.assertEqual(g["rail"], (14, 52, 272, 22))
        self.assertEqual(g["tick"], (229, 48, 6, 30))
        self.assertEqual(g["fill"], (15, 54, 222, 18))
        tick_x = g["plot_x"] + m.gauge_x(2.00, 272, 2.5)
        fill_x = g["plot_x"] + m.gauge_x(2.05, 272, 2.5)
        self.assertAlmostEqual(tick_x, 231.6, delta=0.01)
        self.assertAlmostEqual(fill_x, 237.04, delta=0.01)
        self.assertAlmostEqual(fill_x - tick_x, 5.44, delta=0.01)
        self.assertEqual(g["fill"][0] + g["fill"][2], 237,
                         "fill ends at x237")
        self.assertEqual(getattr(m, "SIZE_CHART_VALUE_GAUGE", None), 30)
        lab = self._ink((0, 32), "2.00 threshold",
                        self._font(m.SANS_B, m.SIZE_CHART_LABEL))
        self.assertEqual((lab[1], lab[3]), (36, 46))
        self.assertGreaterEqual(48 - lab[3], 2)
        d = m.DELHI_CHART
        self.assertEqual((d["plot_x"], d["plot_w"], d["bar_h"]),
                         (108, 220, 31))
        self.assertEqual((d["bar177_y"], d["bar65_y"]), (34, 68))
        self.assertEqual(m.bar_w(65, 177, 220), 81)
        self.assertEqual(getattr(m, "SIZE_CHART_VALUE_BAR", None), 22)
        layer = m.render_scene_layer("delhi-bars", 330, 101)
        filled = sum(1 for y in range(101) for x in range(220, 330)
                     if layer.getpixel((x, y)) != m.MAPBG)
        self.assertGreaterEqual(filled / (110 * 101), 0.21)
        bar = m.NEPAL_BAR
        self.assertEqual((bar["plot_x"], bar["plot_w"],
                          bar["bar_y"], bar["bar_h"]), (14, 218, 38, 12))
        self.assertEqual(m.segment_widths((3292, 623), 218), [183, 35])
        spec = m.SCENE_SPECS["nepal-flood"]
        labels = {t["text"]: t["bbox"] for t in spec["texts"]}
        self.assertEqual(set(labels), {"3,292", "623"})
        for text, (dx, dy, w, h) in labels.items():
            self.assertGreaterEqual(38 - (dy + h), 3, f"{text} bar gap")
            self.assertGreaterEqual(dy - 14, 3, f"{text} house gap")
            self.assertEqual(dy, 17, f"{text} ink top 17")
            self.assertLessEqual(dy + h, 35, f"{text} ink within 17..35")
        with self.assertRaises(ValueError):
            m.gauge_x(2.6, 272, 2.5)
        with self.assertRaises(ValueError):
            m.bar_w(-1, 177, 220)

    # -- T82 type floors v16 --------------------------------------------------------------
    def test_t82_type_floors_v16(self):
        m = self.mod
        self.assertEqual(getattr(m, "SIZE_HERO_HEAD", None), 28)
        self.assertEqual(getattr(m, "SIZE_PANEL_HEAD", None), 22)
        self.assertEqual(getattr(m, "SIZE_WIDE_HEAD", None), 21)
        self.assertEqual(getattr(m, "SIZE_FACT", None), 14)
        self.assertEqual(getattr(m, "SIZE_WHY", None), 13)
        self.assertEqual(getattr(m, "SIZE_NUM", None), 28)
        self.assertEqual(getattr(m, "SIZE_ALSO", None), 13)
        self.assertEqual(getattr(m, "SIZE_PIN", None), 11.5)
        self.assertEqual(getattr(m, "SIZE_CHART_VALUE_GAUGE", None), 30)
        self.assertEqual(getattr(m, "SIZE_CHART_VALUE_BAR", None), 22)
        self.assertEqual(getattr(m, "SIZE_TAB", None), 12)
        self.assertFalse(hasattr(m, "SIZE_KICKER"))
        self.assertEqual(getattr(m, "SIZE_SRC", None), 12)
        self.assertEqual(getattr(m, "SIZE_BADGE_HERO", None), 19)
        self.assertEqual(getattr(m, "SIZE_DATE", None), 41)
        self.assertEqual(getattr(m, "SIZE_TIMELINE", None), 11.5)
        self.assertGreaterEqual(m.SIZE_HERO_HEAD, 28)
        self.assertGreaterEqual(m.SIZE_PANEL_HEAD, 22)
        sizes = [v for k, v in vars(m).items()
                 if k.startswith("SIZE_") and isinstance(v, (int, float))]
        self.assertTrue(sizes, "no SIZE_* constants found")
        self.assertGreaterEqual(min(sizes), 11.5,
                                "global type floor 11.5px")

    # -- T83 ALSO format v15 -----------------------------------------------------------------
    def test_t83_also_format_v15(self):
        m = self.mod
        want = {
            14: "Iran says tanker mined Thu",
            15: "Dow 7-day streak ends Thu",
            16: "Trump signs energy law Thu",
            17: "Trump signs 63 pardons Thu",
            18: "Newsom: storm emergency Thu",
            19: "Banjul: campaign ends Thu; vote Sat",
            20: "Sensex falls 3rd day Thu",
            21: "Muhyiddin acquitted Thu",
            22: "Game 8 draw Thu; Sindarov 5-3",
            23: "6 break ranks Thu; Eisenkot up",
            24: "Hasan execution Sat; appeal Thu",
            25: "UN Wed: Horn famine flashing red",
            26: "Epstein bill to Trump Wed",
            27: "PNG: Toroama vows on; Wed 81-25",
            28: "Kremlin Thu confrontational",
            29: "Nigeria raids 1-2 Dec; toll?",
            30: "Wed: Thaksin acquittal stands",
            31: "Sydney: Wed GDP +1.9%; yields up Thu",
        }
        for n, head in want.items():
            self.assertEqual(self._also(n)["head"], head, f"ALSO {n}")
        self.assertEqual((m.ALSO_COL_X, m.ALSO_COL_W),
                         ([292, 641], [341, 373]))
        dys = (16, 31.5, 47, 62.5, 78, 93.5, 109, 124.5, 140)
        self.assertEqual(tuple(map(tuple, getattr(m, "ALSO_COL_DYS", ()))),
                         (dys, dys))
        chips = [r["n"] for r in m.ALSO if r["chip"] != "CONFIRMED"]
        self.assertEqual(chips, [14, 28, 29])
        self.assertEqual(self._also(14)["chip"], "CLAIM")
        self.assertEqual(self._also(28)["chip"], "REPORTED")
        self.assertEqual(self._also(29)["chip"], "REPORTED")
        also_segs = getattr(m, "also_segments", None)
        self.assertIsNotNone(also_segs)
        slacks = []
        for r in m.ALSO:
            lead, head, tail = also_segs(r)
            self.assertEqual(lead[1], m.REGION_COLORS[r["region"]])
            self.assertEqual(head, (r["head"], m.INK))
            self.assertEqual(tail[0], (r["src"], m.INK),
                             f"ALSO {r['n']} source INK in v16")
            col_w = m.ALSO_COL_W[m.also_column(r["n"])]
            w = self._also_row_width(r)
            slacks.append(col_w - w)
            self.assertLessEqual(w, col_w - 4, f"ALSO {r['n']} slack")
        self.assertGreaterEqual(min(slacks), 4)
        self.assertAlmostEqual(min(slacks), 4, delta=1.5)
        self.assertFalse(hasattr(m, "REGION_LINE"))

    # -- T84 map v16 ----------------------------------------------------------------------------
    def test_t84_map_v16(self):
        m = self.mod
        self.assertEqual(m.MAP_W, 278)
        self.assertEqual((m.MAP_INNER_W, m.MAP_INNER_H), (250, 100))
        self.assertEqual(m.PIN_R, 9.5)
        self.assertEqual(getattr(m, "SIZE_PIN", None), 11.5)
        self.assertEqual(m.PINS[4][:2], (0.81, 0.18), "pin 4 Tianjin")
        self.assertEqual(m.PINS[5][:2], (0.75, 0.36), "pin 5 Nepal")
        self.assertEqual(m.PINS[10][:2], (0.89, 0.26), "pin 10 Seoul")
        geo = {n: (fx * 250, fy * 100)
               for n, (fx, fy, kind) in m.PINS.items() if kind == "geo"}
        nums = sorted(geo)
        min_dist = 1e9
        min_edge = 1e9
        pairs = 0
        for i, a in enumerate(nums):
            for b in nums[i + 1:]:
                pairs += 1
                dist = ((geo[a][0] - geo[b][0]) ** 2
                        + (geo[a][1] - geo[b][1]) ** 2) ** 0.5
                min_dist = min(min_dist, dist)
                self.assertGreaterEqual(dist, 21, f"pins {a}-{b}")
            cx, cy = geo[a]
            min_edge = min(min_edge, cx, cy, 250 - cx, 100 - cy)
            self.assertGreaterEqual(min(cx, cy, 250 - cx, 100 - cy), 11.5)
        self.assertEqual(pairs, 66)
        self.assertAlmostEqual(min_dist, 21.47, delta=0.6)
        self.assertAlmostEqual(min_edge, 15.0, delta=0.6)
        box = self._ink((0, 0), "13", self._font(m.SANS_B, 11.5))
        self.assertLessEqual(box[2] - box[0], 17)
        self.assertEqual(box[2] - box[0], 14, "pin 13 text w14")
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertIn("Pins 1–13", m.MAP_NOTE1)

    # -- T85 strip six statistics ------------------------------------------------------------------
    def test_t85_strip_six_stats(self):
        m = self.mod
        self.assertEqual(len(m.STATS), 6)
        self.assertEqual([(s["x"], s["w"]) for s in m.STATS],
                         [(104, 149), (259, 140), (405, 160),
                          (571, 160), (737, 128), (871, 138)])
        want = [("5", "KYIV DEAD THU", "REUTERS"),
                ("+2.05°C", "NOVEMBER, PRELIM", "AP"),
                ("177–65", "DELHI VOTE", "BUSINESSLINE"),
                ("3,915", "NEPAL DECLARED", "REUTERS"),
                ("20,000+", "TENTS FLOODED", "BBC"),
                ("20:14 UTC", "CLIPPER", "NASA")]
        self.assertEqual([(s["num"], s["label"], s["src"]) for s in m.STATS],
                         want)
        self.assertIn("20000", m.NUMBER_SOURCES)
        fnum = self._font(m.SANS_B, 28)
        flab = self._font(m.SANS_SB, 11.5)
        for s in m.STATS:
            seg_w = (m.text_w(self.draw, s["label"], flab)
                     + m.text_w(self.draw, " · ", flab)
                     + m.text_w(self.draw, s["src"], flab))
            need = max(m.text_w(self.draw, s["num"], fnum), seg_w)
            self.assertLessEqual(need, s["w"] - 4, f"stat {s['num']}")
        tbox = self._ink((0, m.TIMELINE_DY), m.TIMELINE,
                         self._font(m.SANS_SB, 11.5))
        self.assertLessEqual(tbox[3], 57)
        self.assertAlmostEqual(m.text_w(self.draw, m.TIMELINE,
                                        self._font(m.SANS_SB, 11.5)),
                               644, delta=2)

    # -- T86 downscale 300px ---------------------------------------------------------------------------
    def test_t86_downscale_300(self):
        m = self.mod
        img = self._render()
        small = img.resize((300, 300))
        self.assertEqual(small.size, (300, 300))
        scale = 300 / 1024
        for p in m.PANELS:
            x0, y0, x1, y1 = self._scene_box(p)
            colours = set()
            for yy in range(int(y0 * scale), max(int(y0 * scale) + 2,
                                                 int(y1 * scale))):
                for xx in range(int(x0 * scale), int(x1 * scale)):
                    colours.add(small.getpixel((xx, yy)))
            self.assertGreaterEqual(len(colours), 3,
                                    f"panel {p['n']} scene at 300px")
            spec = m.SCENE_SPECS[p["scene"]]
            # Silhouette extents at 300px: the widest element
            # stays >= 6px, and the tallest assembly stays
            # >= 6px. The Nepal label+bar assembly (ink
            # 17..50, h33) is the chart case: its bar alone
            # is thin by design, the assembly reads.
            bw = max(el["bbox"][2] for el in spec["elements"])
            bh = max(el["bbox"][3] for el in spec["elements"])
            if spec["texts"]:
                top = min(t["bbox"][1] for t in spec["texts"])
                bot = max(el["bbox"][1] + el["bbox"][3]
                          for el in spec["elements"])
                bh = max(bh, bot - top)
            self.assertGreaterEqual(bw * scale, 6,
                                    f"{p['scene']} width at 300px")
            self.assertGreaterEqual(bh * scale, 6,
                                    f"{p['scene']} height at 300px")
        # Type carried at 300px, asserted from constants.
        self.assertAlmostEqual(m.SIZE_HERO_HEAD * scale, 8.2, delta=0.1)
        self.assertAlmostEqual(m.SIZE_NUM * scale, 8.2, delta=0.1)
        self.assertAlmostEqual(m.SIZE_DATE * scale, 12.0, delta=0.1)
        # R7 fallback trigger: vertical PAPER profiles at
        # 300px NEAREST must keep a >= 1px PAPER run between
        # the medium card rows; failure invokes the locked
        # fallback geometry (PLAN section 7 R7).
        from PIL import Image
        near = img.resize((300, 300), Image.NEAREST)
        gap_top = int((m.MED1_Y + m.MED_H) * scale)
        gap_bot = int(m.MED2_Y * scale) + 1
        for x1024 in (100, 300, 500, 700, 900):
            x300 = int(x1024 * scale)
            run = [near.getpixel((x300, yy)) == m.PAPER
                   for yy in range(gap_top, gap_bot)]
            self.assertTrue(any(run),
                            f"300px profile x={x1024} lost the card gap")

    # -- T87 region tab in the scene (new in v16) --------------------------------
    def test_t87_region_tab_in_scene(self):
        m = self.mod
        self.assertFalse(hasattr(m, "SIZE_KICKER"),
                         "kicker size must not exist in v16")
        self.assertFalse(hasattr(m, "kicker_segments"),
                         "kicker segments must not exist in v16")
        self.assertEqual(getattr(m, "SIZE_TAB", None), 12)
        self.assertEqual(getattr(m, "TAB_DY_OFFSET", None), 1)
        self.assertEqual((getattr(m, "TAB_H", None),
                          getattr(m, "WIDE_TAB_H", None)), (20, 18))
        for region, colour in m.REGION_COLORS.items():
            self.assertGreaterEqual(contrast(m.WHITE, colour), 4.5,
                                    f"tab white on {region}")
        self.assertGreaterEqual(
            min(contrast(m.WHITE, c) for c in m.REGION_COLORS.values()),
            5.6, "tab contrast minimum S.ASIA 5.69")
        ftab = self._font(m.SANS_B, m.SIZE_TAB)
        img = self._render()
        for p in m.PANELS:
            tier = self._tier(p)
            sw, sh = self._scene_size(p)
            pw, ph = self._pic_size(p)
            tab_h = self._tab_h(p)
            self.assertEqual(tab_h, 18 if tier == "wide" else 20,
                             f"panel {p['n']} tab height")
            self.assertEqual(ph + tab_h, sh, f"panel {p['n']} scene stack")
            text = m.tab_text(p)
            self.assertEqual(text, f"{p['region']} · {p['kicker_place']}",
                             f"panel {p['n']} tab text")
            self.assertEqual(extract_numbers(text), [],
                             f"panel {p['n']} tab carries no number")
            budget = {"hero": 320, "medium": 235, "wide": 150}[tier]
            self.assertEqual(budget, sw - 10)
            self.assertLessEqual(m.text_w(self.draw, text, ftab), budget,
                                 f"panel {p['n']} tab width")
            # The picture layer carries no tab; the tab is
            # drawn by draw_card at the scene foot.
            layer = m.render_scene_layer(p["scene"], pw, ph)
            self.assertEqual(layer.size, (pw, ph),
                             f"panel {p['n']} picture layer only")
            cx, cy, _cw, _ch = self._card_box(p)
            tab_y = cy + ph
            colour = m.REGION_COLORS[p["region"]]
            bw = 2 if tier == "hero" else 1
            # Right end of the band is pure region colour.
            self.assertEqual(img.getpixel((cx + sw - bw - 3, tab_y + tab_h // 2)),
                             colour, f"panel {p['n']} tab band missing")
            # White tab text ink is present inside the band.
            whites = sum(1 for yy in range(tab_y + bw, tab_y + tab_h - bw)
                         for xx in range(cx + bw, cx + sw - bw)
                         if img.getpixel((xx, yy)) == m.WHITE)
            self.assertGreater(whites, 40,
                               f"panel {p['n']} tab text ink missing")
            # Outside the tab text ink box the band is exactly
            # the region colour (no scene ink in the tab).
            tbox = self._ink((cx + 10, tab_y + 1), text, ftab)
            for yy in range(tab_y + bw, tab_y + tab_h - bw):
                for xx in range(cx + bw, cx + sw - bw):
                    if tbox[0] - 1 <= xx <= tbox[2] and tbox[1] - 1 <= yy <= tbox[3]:
                        continue
                    self.assertEqual(
                        img.getpixel((xx, yy)), colour,
                        f"panel {p['n']} tab ink leak at {(xx, yy)}")
        self.assertLessEqual(
            m.text_w(self.draw, m.tab_text(self._panel(7)), ftab), 162 + 1,
            "P7 tab is the widest at 162px")
        self.assertLessEqual(
            m.text_w(self.draw, m.tab_text(self._panel(12)), ftab), 144 + 1,
            "P12 tab 144px within the 150px wide budget")

    # -- T88 global type floor (new in v16) ----------------------------------------
    def test_t88_global_type_floor(self):
        m = self.mod
        sizes = {k: v for k, v in vars(m).items()
                 if k.startswith("SIZE_") and isinstance(v, (int, float))}
        self.assertTrue(sizes, "no SIZE_* constants")
        for name, size in sizes.items():
            self.assertGreaterEqual(size, 11.5, f"{name} below the floor")
        want = {
            "SIZE_STRIP_TITLE": 11.5, "SIZE_STAT_LABEL": 11.5,
            "SIZE_TIMELINE": 11.5, "SIZE_PIN": 11.5,
            "SIZE_MAP_NOTE": 11.5, "SIZE_ALSO_NOTE": 11.5,
            "SIZE_FACT": 14, "SIZE_SRC": 12, "SIZE_HERO_HEAD": 28,
            "SIZE_PANEL_HEAD": 22, "SIZE_WHY": 13, "SIZE_DATE": 41,
            "SIZE_DATECHECK": 12.5, "SIZE_LEGEND": 12.5,
            "SIZE_CHART_LABEL": 12.5, "SIZE_CHART_VALUE_GAUGE": 30,
            "SIZE_CHART_VALUE_BAR": 22, "SIZE_NUMERAL_HERO": 16,
            "SIZE_NUMERAL_MED": 14, "SIZE_BADGE_HERO": 19,
            "SIZE_TAB": 12,
        }
        for name, size in want.items():
            self.assertEqual(getattr(m, name, None), size, name)
        self.assertGreaterEqual(min(sizes.values()) * 0.75, 8.6,
                                "11.5px floor is 8.6px at 768")
        self.assertAlmostEqual(13 * 0.75, 9.8, delta=0.1,
                               msg="13px body floor is 9.8px at 768")
        self.assertGreaterEqual(m.SIZE_FACT * 0.75, 10.5,
                                "fact 14px is 10.5px at 768")

    # -- T89 per-panel text budgets (new in v16) ------------------------------------
    def test_t89_panel_text_budgets(self):
        m = self.mod
        # Fonts come from the module constants, so this test
        # measures the shipped sizes: on v15 (27/21/13/11,
        # P3 fact one line) it must fail.
        self.assertEqual((m.SIZE_HERO_HEAD, m.SIZE_PANEL_HEAD,
                          m.SIZE_WIDE_HEAD, m.SIZE_FACT, m.SIZE_SRC),
                         (28, 22, 21, 14, 12))
        fh28 = self._font(m.SERIF_B, m.SIZE_HERO_HEAD)
        fh22 = self._font(m.SERIF_B, m.SIZE_PANEL_HEAD)
        fh21 = self._font(m.SERIF_B, m.SIZE_WIDE_HEAD)
        ff14 = self._font(m.SANS_SB, m.SIZE_FACT)
        head_fonts = {"hero": fh28, "medium": fh22, "wide": fh21}
        widths = {"hero": 310, "medium": 225, "wide": 317}
        src_max = {"hero": 260, "medium": 198, "wide": 198}
        src_seen = {"hero": 0, "medium": 0, "wide": 0}
        for p in m.PANELS:
            tier = self._tier(p)
            tw = widths[tier]
            fh = head_fonts[tier]
            head_max = 1 if tier == "wide" else 2
            fact_max = 1 if tier == "wide" else 2
            head_lines = m.wrap_strict(self.draw, p["head"], fh, tw, head_max)
            fact_lines = m.wrap_strict(self.draw, p["facts"], ff14, tw,
                                       fact_max)
            if tier == "hero":
                self.assertEqual(len(head_lines), 2, f"hero {p['n']} head")
                self.assertEqual(len(fact_lines), 2, f"hero {p['n']} facts")
                self.assertLessEqual(
                    max(m.text_w(self.draw, ln, fh) for ln in head_lines),
                    244, f"hero {p['n']} widest head line")
                self.assertLessEqual(
                    max(m.text_w(self.draw, ln, ff14) for ln in fact_lines),
                    197, f"hero {p['n']} widest fact line")
            elif tier == "medium":
                self.assertEqual(len(head_lines), 2, f"med {p['n']} head")
                self.assertLessEqual(
                    max(m.text_w(self.draw, ln, fh) for ln in head_lines),
                    189, f"med {p['n']} widest head line")
                want_fact = 1 if p["n"] == 10 else 2
                self.assertEqual(len(fact_lines), want_fact,
                                 f"med {p['n']} facts")
                if p["n"] == 10:
                    self.assertAlmostEqual(
                        m.text_w(self.draw, fact_lines[0], ff14), 213,
                        delta=1, msg="P10 one-line fact 213px")
            else:
                self.assertEqual(len(head_lines), 1, f"wide {p['n']} head")
                self.assertEqual(len(fact_lines), 1, f"wide {p['n']} facts")
            self.assertLessEqual(len(p["facts"]), 58,
                                 f"panel {p['n']} fact characters")
            if p["why"]:
                why_w = (m.text_w(self.draw, "WHY ",
                                  self._font(m.SANS_B, 13))
                         + m.text_w(self.draw, p["why"],
                                    self._font(m.SANS_SB, 13)))
                self.assertLessEqual(why_w, 304, f"WHY {p['n']} one line")
            src_seen[tier] = max(src_seen[tier], self._src_row_width(p))
            self.assertLessEqual(self._src_row_width(p), tw,
                                 f"panel {p['n']} source row")
        self.assertEqual(len(self._panel(1)["facts"]), 58)
        for tier, cap in src_max.items():
            self.assertLessEqual(src_seen[tier], cap + 1,
                                 f"{tier} widest source row")
        p12 = self._panel(12)
        self.assertAlmostEqual(m.text_w(self.draw, p12["head"], fh21),
                               309, delta=1, msg="P12 headline 309px")
        self.assertAlmostEqual(m.text_w(self.draw, p12["facts"], ff14),
                               308, delta=1, msg="P12 fact 308px")
        with self.assertRaises(ValueError):
            m.wrap_strict(self.draw, "Supercalifragilisticword", fh28, 60, 2)
        with self.assertRaises(ValueError):
            m.wrap_strict(self.draw, "", fh28, 310, 2)
        with self.assertRaises(ValueError):
            m.wrap_strict(self.draw, "word " * 40, ff14, 310, 2)

    # -- T90 hierarchy and breathing room (new in v16) -------------------------------
    def test_t90_hierarchy_and_rhythm(self):
        m = self.mod
        self.assertGreater(m.SIZE_DATE, m.SIZE_HERO_HEAD)
        self.assertGreater(m.SIZE_HERO_HEAD, m.SIZE_PANEL_HEAD)
        self.assertGreater(m.SIZE_PANEL_HEAD, m.SIZE_FACT)
        self.assertGreater(m.SIZE_FACT, m.SIZE_SRC)
        self.assertEqual((m.SIZE_DATE, m.SIZE_HERO_HEAD, m.SIZE_PANEL_HEAD,
                          m.SIZE_FACT, m.SIZE_SRC), (41, 28, 22, 14, 12))
        hero_area = 330 * m.HERO_H
        med_area = 245 * m.MED_H
        wide_area = m.WIDE_W * m.WIDE_H
        self.assertEqual((hero_area, med_area, wide_area),
                         (82830, 42385, 29820))
        self.assertGreater(hero_area, med_area)
        self.assertGreater(med_area, wide_area)
        self.assertEqual(m.HERO_Y + m.HERO_H, 375, "hero zone ends y375")
        self.assertFalse(hasattr(m, "SIZE_KICKER"),
                         "no fifth text block: kicker is gone")
        # Ink gaps between blocks, measured per panel on the
        # real strings with the locked DY chain.
        for p in m.PANELS:
            tier = self._tier(p)
            tw = {"hero": 310, "medium": 225, "wide": 317}[tier]
            fh = self._font(m.SERIF_B, self._head_size(p))
            ff = self._font(m.SANS_SB, self._fact_size(p))
            head_lines = m.wrap_strict(self.draw, p["head"], fh, tw,
                                       1 if tier == "wide" else 2)
            fact_lines = m.wrap_strict(self.draw, p["facts"], ff, tw,
                                       1 if tier == "wide" else 2)
            if tier == "hero":
                h_dy, h_step = m.HERO_HEAD_DY, m.HERO_HEAD_STEP
                f_dy, f_step, src_y = (m.HERO_FACT_DY, m.HERO_FACT_STEP,
                                       m.HERO_SRC_DY)
                blocks = [(0, 0, 0, m.HERO_SCENE_H)]
            elif tier == "medium":
                h_dy, h_step = m.MED_HEAD_DY, m.MED_HEAD_STEP
                f_dy, f_step, src_y = (m.MED_FACT_DY, m.MED_FACT_STEP,
                                       m.MED_SRC_DY)
                blocks = [(0, 0, 0, m.MED_SCENE_H)]
            else:
                h_dy, h_step = m.WIDE_HEAD_DY, 0
                f_dy, f_step, src_y = m.WIDE_FACT_DY, 0, m.WIDE_SRC_DY
                blocks = []
            head_boxes = [self._ink((0, h_dy + i * h_step), ln, fh)
                          for i, ln in enumerate(head_lines)]
            if len(head_boxes) == 2:
                self.assertGreaterEqual(
                    head_boxes[1][1] - head_boxes[0][3], 3,
                    f"panel {p['n']} headline inter-line gap")
            f_off = (m.FACT_1LINE_OFFSETS[tier]
                     if len(fact_lines) == 1 else 0)
            fact_boxes = [self._ink((0, f_dy + f_off + i * f_step), ln, ff)
                          for i, ln in enumerate(fact_lines)]
            blocks.append((0, head_boxes[0][1], 0, head_boxes[-1][3]))
            blocks.append((0, fact_boxes[0][1], 0, fact_boxes[-1][3]))
            if p["why"]:
                wbox = self._ink((0, m.HERO_WHY_DY),
                                 "WHY " + p["why"],
                                 self._font(m.SANS_SB, m.SIZE_WHY))
                blocks.append((0, wbox[1], 0, wbox[3]))
            s_top, s_bot = self._src_ink_box(p, src_y)
            blocks.append((0, s_top, 0, s_bot))
            # Text blocks: headline + fact + source (+ WHY on
            # heroes) = 4 on heroes, 3 elsewhere; the scene
            # block above them is not a text block.
            text_blocks = len(blocks) - (0 if tier == "wide" else 1)
            self.assertEqual(text_blocks, 4 if tier == "hero" else 3,
                             f"panel {p['n']} text block count")
            floor = 2 if tier == "wide" else 3
            for a, b in zip(blocks, blocks[1:]):
                self.assertGreaterEqual(
                    b[1] - a[3], floor,
                    f"panel {p['n']} block gap {a} -> {b}")

    # -- legacy: counts, numbering, tiers --------------------------------------
    def test_t51_thirteen_panels_18_also_tiers(self):
        m = self.mod
        self.assertEqual(len(m.PANELS), 13)
        self.assertEqual(len(m.ALSO), 18)
        self.assertEqual(len(m.PANELS) + len(m.ALSO), 31)
        self.assertEqual([p["n"] for p in m.PANELS], list(range(1, 14)))
        self.assertEqual([r["n"] for r in m.ALSO], list(range(14, 32)))
        self.assertEqual([p["scene"] for p in m.PANELS],
                         ["kyiv-hero", "climate-gauge", "delhi-bars",
                          "kim-train", "nepal-flood", "riyadh-tower",
                          "huang-chip", "clipper-earth", "gaza-tents",
                          "seoul-court", "haiti-ship", "ecs-patrol",
                          "mauritania-boat"])
        self.assertEqual([p["n"] for p in m.PANELS if p["why"].strip()],
                         [1, 2, 3])
        for p in m.PANELS[3:]:
            self.assertEqual(p["why"], "", f"panel {p['n']} WHY empty")
        for r in m.ALSO:
            want = "TODAY" if r["n"] <= 22 else "UPDATE"
            self.assertEqual(r["peg"], want, f"ALSO {r['n']} block peg")
        panel_pegs = [p["peg"] for p in m.PANELS]
        self.assertEqual(panel_pegs.count("TODAY"), 7)
        self.assertEqual(panel_pegs.count("UPDATE"), 6)
        tiers = [self._tier(p) for p in m.PANELS]
        self.assertEqual(tiers, ["hero"] * 3 + ["medium"] * 8 + ["wide"] * 2)

    def test_t06_ten_regions_counts_match_header(self):
        counts = {}
        for p in self.mod.PANELS:
            counts[p["region"]] = counts.get(p["region"], 0) + 1
        for r in self.mod.ALSO:
            counts[r["region"]] = counts.get(r["region"], 0) + 1
        self.assertEqual(counts, EXPECTED_REGIONS)
        self.assertFalse(hasattr(self.mod, "REGION_LINE"),
                         "region-count line removed in v15")

    def test_t06_no_region_over_30_percent(self):
        total = len(self.mod.PANELS) + len(self.mod.ALSO)
        for region, count in EXPECTED_REGIONS.items():
            self.assertLessEqual(count / total, 0.30,
                                 f"{region} {count}/{total} over 30%")

    def test_t06_panels_cover_eight_regions(self):
        self.assertEqual({p["region"] for p in self.mod.PANELS},
                         PANEL_REGIONS)

    def test_t07_peg_counts_today16_update15(self):
        pegs = [p["peg"] for p in self.mod.PANELS] + \
               [r["peg"] for r in self.mod.ALSO]
        self.assertEqual(pegs.count("TODAY"), 16)
        self.assertEqual(pegs.count("UPDATE"), 15)

    def test_t07_every_headline_carries_a_day_token(self):
        for p in self.mod.PANELS:
            self.assertTrue(any(t in p["head"] for t in DAY_TOKENS),
                            f"panel {p['n']} head lacks day token")
        for r in self.mod.ALSO:
            self.assertTrue(any(t in r["head"] for t in DAY_TOKENS),
                            f"ALSO {r['n']} head lacks day token")

    def test_t07_today_heads_name_thursday(self):
        for p in self.mod.PANELS:
            if p["peg"] == "TODAY":
                self.assertIn("Thu", p["head"], f"panel {p['n']}")
        for r in self.mod.ALSO:
            if r["peg"] == "TODAY":
                self.assertIn("Thu", r["head"], f"ALSO {r['n']}")

    def test_t07_update_panels_name_thu_or_wed(self):
        for p in self.mod.PANELS:
            if p["peg"] == "UPDATE":
                self.assertTrue(
                    "Thu" in p["head"] or "Thu" in p["facts"]
                    or "Wed" in p["head"] or "Wed" in p["facts"],
                    f"UPDATE panel {p['n']} names no Thu/Wed step")

    # -- legacy: fact corrections K-1..K-18 ---------------------------------------
    def test_t08_kyiv_wednesday_toll_only_in_date_check(self):
        kyiv = self.mod.PANELS[0]
        for field in ("head", "facts", "why"):
            self.assertNotIn("25", kyiv[field],
                             f"Wednesday 25 leaked into Kyiv {field}")
        self.assertIn("25", self.mod.DATE_CHECK)

    def test_t08_kyiv_facts_label_city_and_region_scope(self):
        facts = self.mod.PANELS[0]["facts"]
        self.assertIn("City:", facts)
        self.assertIn("Region:", facts)
        self.assertNotIn("(Fastiv)", facts, "K-2: (Fastiv) must be gone")

    def test_t08_kyiv_why_is_third_straight_day(self):
        self.assertEqual(self.mod.PANELS[0]["why"],
                         "Third straight day of strikes on the capital.")
        self.assertEqual(self.mod.PANELS[0]["head"],
                         "Kyiv strikes kill 5 Thu; 36 hurt")

    def test_t09_every_story_has_src_and_valid_chip(self):
        allowed = {"CONFIRMED", "REPORTED", "CLAIM"}
        for p in self.mod.PANELS:
            self.assertTrue(p["src"], f"panel {p['n']} missing src")
            self.assertIn(p["chip"], allowed, f"panel {p['n']} chip")
            self.assertIn(p["peg"], {"TODAY", "UPDATE"})
        for r in self.mod.ALSO:
            self.assertTrue(r["src"], f"ALSO {r['n']} missing src")
            self.assertIn(r["chip"], allowed, f"ALSO {r['n']} chip")
            self.assertIn(r["peg"], {"TODAY", "UPDATE"})

    def test_t09_claim_and_reported_rows_attribute(self):
        for r in self.mod.ALSO:
            if r["chip"] == "CLAIM":
                self.assertIn("says", r["head"], f"ALSO {r['n']} CLAIM")
        for p in self.mod.PANELS:
            if p["chip"] == "CLAIM":
                self.assertIn("says", p["head"], f"panel {p['n']} CLAIM")
        self.assertIn("Preliminary", self._panel(2)["facts"])
        self.assertIn("Bukele", self._panel(11)["head"])
        self.assertIn("IOM", self._panel(13)["head"])

    def test_t10_november_is_preliminary_reported(self):
        nov = self.mod.PANELS[1]
        self.assertEqual(nov["chip"], "REPORTED")
        self.assertIn("Preliminary", nov["facts"])
        self.assertIn("(Wed data)", nov["head"])
        self.assertEqual(nov["why"],
                         "One hot month is not the Paris limit.")

    def test_t10_delhi_why_eyed_for_2029(self):
        self.assertEqual(self.mod.PANELS[2]["why"],
                         "33% women's seats eyed for 2029 election.")

    def test_t10_nepal_facts_name_19_countries(self):
        self.assertIn("19 countries", self._panel(5)["facts"])

    def test_t10_huang_k10_chip_computers_kept(self):
        huang = self._panel(7)
        self.assertIn("chip computers", huang["head"].lower())
        self.assertIn("Huang", huang["facts"])
        self.assertIn("denies diversion", huang["facts"])
        self.assertIn("2023", huang["facts"])

    def test_t11_row22_sindarov_score_named(self):
        row = self._also(22)
        self.assertEqual(row["head"], "Game 8 draw Thu; Sindarov 5-3")

    def test_t11_panel13_mauritania_iom_wed_reported(self):
        p = self._panel(13)
        self.assertEqual(p["src"], "IOM")
        self.assertEqual(p["chip"], "REPORTED")
        self.assertEqual(p["head"], "IOM Wed: 100+ feared dead")
        self.assertEqual(p["facts"],
                         "Boat arrived 28 Nov. Toll unconfirmed.")
        self.assertEqual(p["badge"], "",
                         "v15: badges on heroes only; 100+ stays in head")

    def test_t11_row25_horn_of_africa_un_wed(self):
        row = self._also(25)
        self.assertEqual(row["region"], "AFRICA")
        self.assertEqual(row["place"], "HORN OF AFRICA")
        self.assertTrue(row["head"].startswith("UN Wed:"))
        self.assertEqual(row["src"], "UN News")

    def test_t11_row28_kremlin_confrontational(self):
        row = self._also(28)
        self.assertEqual(row["chip"], "REPORTED")
        self.assertEqual(row["head"], "Kremlin Thu confrontational")

    def test_t11_row29_nigeria_reported_chip(self):
        row = self._also(29)
        self.assertEqual(row["chip"], "REPORTED", "K-18 chip correction")

    def test_t12_date_check_contents(self):
        dc = self.mod.DATE_CHECK
        for needle in ("Wed 2 Dec", "Tue 1 Dec", "25", "Pope",
                       "Cape Town", "Paraguay", "UN Lebanon",
                       "RBA Tue 8 Dec"):
            self.assertIn(needle, dc)
        self.assertNotIn("mourning", dc)

    def test_t12_no_placeholder_text(self):
        texts = []
        for p in self.mod.PANELS:
            texts += [p["head"], p["facts"], p["why"], p["src"],
                      p["place"], p["badge"]]
            self.assertTrue(p["head"].strip())
            self.assertTrue(p["facts"].strip())
        for r in self.mod.ALSO:
            texts += [r["head"], r["src"], r["place"]]
            self.assertTrue(r["head"].strip())
        texts += [self.mod.DATE_CHECK, self.mod.LEGEND1, self.mod.LEGEND2,
                  self.mod.TIMELINE,
                  self.mod.SUBLINE, self.mod.TITLE]
        for t in texts:
            for bad in ("TODO", "Lorem", "XXX", "TBD"):
                self.assertNotIn(bad, t)

    def test_t42_locked_strings_v14(self):
        m = self.mod
        locked = {
            4: ("Kim's China visit ends Thu",
                "Mao Ning Thu: 'the visit is over'. Left Tianjin Thu."),
            5: ("Declares 3,915 Aug dead Thu",
                "Aug floods: 3,292 Nepalis, 623 from 19 countries."),
            6: ("Houthi debris hits tower Thu",
                "Debris 01:59 Thu. Injuries: 4, light–moderate."),
            7: ("Chip computers smuggled Thu",
                "Huang denies diversion Thu. Records since 2023."),
            8: ("Clipper flyby Thu 20:14 UTC",
                "Closest ~3,200 km off Africa. Jupiter Apr 2030."),
            9: ("Boy, 5, buried Thu; tents flood",
                "Drowned Wed. 20,000+ tents, 67 sites flooded Thu."),
            10: ("Ex-first lady 5 yrs upheld Thu",
                 "Thu ruling: 5-year term upheld."),
            11: ("Bukele Thu: sites held; Wed by sea",
                 "Bukele: plant, HQ secured Thu. Landed Wed by sea."),
            12: ("Wed patrols; Tokyo alert Thu",
                 "Patrols tracked Wed. Tokyo Thu: still on alert."),
        }
        for n, (head, facts) in locked.items():
            self.assertEqual(self._panel(n)["head"], head, f"panel {n}")
            self.assertEqual(self._panel(n)["facts"], facts, f"panel {n}")
        nepal = self._panel(5)
        self.assertEqual(nepal["place"], "NEPAL")
        self.assertEqual(nepal["kicker_place"], "NEPAL")
        self.assertIn("Declares", nepal["head"])
        self.assertIn("Aug", nepal["head"])
        ecs = self._panel(12)
        self.assertEqual(ecs["place"], "EAST CHINA SEA")
        self.assertEqual(ecs["kicker_place"], "EAST CHINA SEA",
                         "v14 restores the full kicker place")
        for p in m.PANELS:
            self.assertEqual(p["kicker_place"], p["place"],
                             f"panel {p['n']} kicker place full form")
        haiti = self._panel(11)
        self.assertEqual((haiti["region"], haiti["chip"],
                          haiti["src"], haiti["peg"]),
                         ("LATAM", "REPORTED", "Reuters", "UPDATE"))
        seoul = self._panel(10)
        self.assertEqual((seoul["region"], seoul["chip"], seoul["peg"]),
                         ("E.ASIA", "CONFIRMED", "TODAY"))
        self.assertIn("22:59 GMT Wed", m.TIMELINE)
        self.assertEqual(
            m.LEGEND1,
            "No mark = CONFIRMED (2+ outlets) · REPORTED = attributed · "
            "CLAIM = unverified · TODAY = Thu 3 Dec 2026 · "
            "UPDATE = older story, Thu step named.")
        self.assertEqual(
            m.LEGEND2,
            "Sources per story (Reuters · AP · BBC · NASA · IOM · "
            "UN News · ABS + others) · Pins 1–13 = panels · "
            "Scenes drawn, not photos.")

    def test_t41_submit_title_exact_v15(self):
        want = ("31 stories · 10 regions · 13 panels · Kyiv 5 Thu · "
                "Nov +2.05°C · Delhi 177–65 · Clipper 20:14 UTC · "
                "3 Dec 2026")
        self.assertEqual(self.mod.TITLE, want)
        self.assertEqual(len(self.mod.TITLE), 110)

    def test_t36_word_budgets_v16(self):
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(p["head"]), 34, f"hero {p['n']} head")
            self.assertLessEqual(len(p["why"]), 46, f"hero {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(p["head"]), 36, f"panel {p['n']} head")
        for p in m.PANELS:
            self.assertLessEqual(len(p["facts"]), 58,
                                 f"panel {p['n']} facts budget 58")
        for r in m.ALSO:
            self.assertLessEqual(len(r["head"]), 37, f"ALSO {r['n']} head")

    def test_t38_badges_labelled_locked_widths(self):
        m = self.mod
        want = {1: "5 DEAD", 2: "+2.05°", 3: "177–65"}
        want_w = {1: 88, 2: 77, 3: 84}
        self.assertEqual(getattr(m, "BADGE_PILL_H", None), 26)
        self.assertEqual(getattr(m, "SIZE_BADGE_HERO", None), 19)
        for p in m.PANELS:
            if p["n"] in want:
                self.assertEqual(p["badge"], want[p["n"]],
                                 f"panel {p['n']} badge")
                self.assertEqual(
                    m.SCENE_SPECS[p["scene"]]["pill_rect"][2],
                    want_w[p["n"]], f"badge {p['n']} pill width")
                self.assertIsNone(
                    re.fullmatch(r"[\d,\.]+", p["badge"]),
                    f"badge {p['n']} is a bare number")
            else:
                self.assertEqual(p["badge"], "",
                                 f"panel {p['n']} badge removed in v15")
                self.assertIsNone(
                    m.SCENE_SPECS[p["scene"]].get("pill_rect"),
                    f"panel {p['n']} pill removed in v15")

    # -- legacy: charts honest ------------------------------------------------------
    def test_t55_charts_v16_geometry(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual((g["threshold"], g["value"], g["scale_max"]),
                         (2.00, 2.05, 2.5))
        self.assertEqual((g["plot_x"], g["plot_w"]), (14, 272))
        self.assertAlmostEqual(m.gauge_x(2.00, 272, 2.5), 217.6, delta=0.01)
        self.assertAlmostEqual(m.gauge_x(2.05, 272, 2.5), 223.04, delta=0.01)
        self.assertAlmostEqual(
            m.gauge_x(2.05, 272, 2.5) - m.gauge_x(2.00, 272, 2.5), 5.44,
            delta=0.01)
        self.assertEqual(g["rail"], (14, 52, 272, 22))
        self.assertEqual(g["fill"], (15, 54, 222, 18))
        self.assertEqual(g["tick"], (229, 48, 6, 30))
        self.assertAlmostEqual(g["plot_x"] + m.gauge_x(2.00, 272, 2.5),
                               231.6, delta=0.01)
        self.assertEqual(15 + 222, 237)
        bar = m.NEPAL_BAR
        self.assertEqual(bar["parts"], (3292, 623))
        self.assertEqual(bar["total"], 3915)
        self.assertEqual((bar["plot_x"], bar["plot_w"],
                          bar["bar_y"], bar["bar_h"]), (14, 218, 38, 12))
        widths = m.segment_widths((3292, 623), 218)
        self.assertEqual(widths, [183, 35])
        self.assertEqual(sum(widths), 218)
        fseg = self._font(m.SANS_B, getattr(m, "SIZE_CHART_VALUE_BAR", 22))
        self.assertGreater(m.text_w(self.draw, "623", fseg), widths[1],
                           "623 label must sit above its segment")
        self.assertLessEqual(m.text_w(self.draw, "3,292", fseg), 70)
        with self.assertRaises(ValueError):
            m.gauge_x(2.6, 272, 2.5)
        with self.assertRaises(ValueError):
            m.gauge_x(-0.1, 272, 2.5)
        with self.assertRaises(ValueError):
            m.bar_w(-5, 177, 220)
        with self.assertRaises(ValueError):
            m.segment_widths((3292, -1), 226)
        with self.assertRaises(ValueError):
            m.validate_chart_labels(("", "65"))

    # -- legacy: anti-overflow ring -----------------------------------------------------
    def _ring_violations(self, img, box, border_w=1,
                         right_bg=None, bottom_bg=None,
                         right_skip_border_rows=False):
        m = self.mod
        x0, y0, x1, y1 = box
        right_bg = m.PAPER if right_bg is None else right_bg
        bottom_bg = m.WHITE if bottom_bg is None else bottom_bg
        bad = []
        for y in range(y0, y1):
            if img.getpixel((x0 - 1, y)) != m.PAPER:
                bad.append(("left", x0 - 1, y))
            # Wide scenes: the right neighbour column is card
            # interior, whose top and bottom rows are the card
            # border itself, not scene overflow.
            if right_skip_border_rows and y in (y0, y1 - 1):
                continue
            if img.getpixel((x1, y)) != right_bg:
                bad.append(("right", x1, y))
        # Top/bottom ring rows exclude the card-border
        # columns (2px on heroes, 1px elsewhere), which are
        # border colour by design.
        for x in range(x0 + border_w, x1 - border_w):
            if img.getpixel((x, y0 - 1)) != m.PAPER:
                bad.append(("top", x, y0 - 1))
            if img.getpixel((x, y1)) != bottom_bg:
                bad.append(("bottom", x, y1))
        return bad

    def test_t56_scene_layers_clip_and_ring_clean(self):
        m = self.mod
        from PIL import Image
        for p in m.PANELS:
            sw, sh = self._pic_size(p)
            canvas = Image.new("RGB", (sw + 40, sh + 40), (1, 2, 3))
            layer = m.render_scene_layer(p["scene"], sw, sh)
            canvas.paste(layer, (20, 20))
            for xy in ((19, 30), (20 + sw, 30), (30, 19), (30, 20 + sh)):
                self.assertEqual(canvas.getpixel(xy), (1, 2, 3),
                                 f"{p['scene']} paste leaked at {xy}")
        img = self._render()
        for p in m.PANELS:
            bw = 2 if self._tier(p) == "hero" else 1
            if self._tier(p) == "wide":
                # Wide scene hugs the card's left edge: its
                # right neighbour is card white, its bottom
                # neighbour is the page gap below the card.
                bad = self._ring_violations(img, self._scene_box(p), bw,
                                            right_bg=m.WHITE,
                                            bottom_bg=m.PAPER,
                                            right_skip_border_rows=True)
            else:
                bad = self._ring_violations(img, self._scene_box(p), bw)
            self.assertEqual(bad, [], f"panel {p['n']} ring {bad[:3]}")
        x0, y0, x1, y1 = self._scene_box(self._panel(8))
        sea = []
        for y in range(y0 - 3, y1 + 3):
            for x in range(x0 - 3, x1 + 3):
                if x0 <= x < x1 and y0 <= y < y1:
                    continue
                if img.getpixel((x, y)) == m.SEA:
                    sea.append((x, y))
        self.assertEqual(sea, [], f"panel 8 SEA frame {sea[:3]}")

    def test_t56_ring_test_catches_v12_style_overflow(self):
        m = self.mod
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (1024, 1024), m.PAPER)
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = 362, 510, 662, 545
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=m.WHITE)
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=m.SKY)
        d.rectangle([322, 527, 729, 545], fill=m.SEA)
        bad = self._ring_violations(img, (x0, y0, x1, y1))
        self.assertTrue(bad, "ring test must catch the v12 smear")

    # -- legacy: region colours ---------------------------------------------------------------
    def test_t57_region_colours_coordinated(self):
        m = self.mod
        want = {
            "EUROPE": (11, 42, 74), "E.ASIA": (176, 0, 32),
            "S.ASIA": (170, 74, 10), "M.EAST": (120, 80, 45),
            "N.AMERICA": (40, 95, 150), "GLOBAL": (14, 105, 105),
            "AFRICA": (20, 110, 60), "LATAM": (140, 84, 4),
            "SE.ASIA": (95, 70, 150), "OCEANIA": (30, 105, 135),
        }
        self.assertEqual(m.REGION_COLORS, want)
        for region, colour in want.items():
            self.assertGreaterEqual(contrast(colour, m.WHITE), 4.5, region)
            self.assertGreaterEqual(contrast(colour, m.PAPER), 4.5, region)
        self.assertGreaterEqual(
            min(contrast(c, m.WHITE) for c in want.values()), 5.6)
        for p in m.PANELS:
            self.assertEqual(m.tab_text(p),
                             f"{p['region']} · {p['kicker_place']}",
                             f"panel {p['n']} tab carries region colour")
            self.assertGreaterEqual(
                contrast(m.WHITE, m.REGION_COLORS[p["region"]]), 4.5,
                f"panel {p['n']} white tab text contrast")
        also_segs = getattr(m, "also_segments", None)
        self.assertIsNotNone(also_segs, "also_segments missing")
        for r in m.ALSO:
            lead, head, tail = also_segs(r)
            self.assertEqual(lead, (f"{r['n']} {r['region']}",
                                    m.REGION_COLORS[r["region"]]))
            self.assertEqual(head, (r["head"], m.INK))
            self.assertEqual(tail[0], (r["src"], m.INK))
        self.assertEqual(len(set(m.PALETTE.values())), 29)
        self.assertNotIn("LIGHT_LINE", m.PALETTE)
        src = (ROOT / "render.py").read_text()
        map_fn = src.split("def draw_map")[1].split("def ")[0]
        self.assertIn("RED", map_fn)

    # -- legacy: measured widths ------------------------------------------------------------------
    def _src_row_width(self, p):
        m = self.mod
        size = self._src_size(p)
        f_src = self._font(m.SANS_SB, size)
        f_b = self._font(m.SANS_B, size)
        return (8 + 4 + m.text_w(self.draw, p["src"], f_src)
                + m.text_w(self.draw, " · ", f_b)
                + m.text_w(self.draw, p["chip"], f_b)
                + m.text_w(self.draw, " · ", f_b)
                + m.text_w(self.draw, p["peg"], f_b))

    def test_t59_all_widths_fit_measured(self):
        m = self.mod
        for p in m.PANELS:
            tw = self._text_w(p)
            sw, _sh = self._scene_size(p)
            ft = self._font(m.SANS_B, self._tab_size(p))
            tab_w = m.text_w(self.draw, m.tab_text(p), ft)
            self.assertLessEqual(tab_w, sw - 10,
                                 f"tab {p['n']} {tab_w:.0f}px")
            self.assertLessEqual(self._src_row_width(p), tw,
                                 f"source row {p['n']}")
            if p["badge"]:
                f_badge = self._font(m.SANS_B, self._badge_size(p))
                pill_w = round(m.text_w(self.draw, p["badge"],
                                        f_badge)) + 20
                self.assertLessEqual(pill_w, sw - 12, f"badge {p['n']}")
                self.assertEqual(
                    pill_w, m.SCENE_SPECS[p["scene"]]["pill_rect"][2],
                    f"badge {p['n']} locked pill width")
            if self._tier(p) == "hero":
                why_w = (m.text_w(self.draw, "WHY ",
                                  self._font(m.SANS_B, m.SIZE_WHY))
                         + m.text_w(self.draw, p["why"],
                                    self._font(m.SANS_SB, m.SIZE_WHY)))
                self.assertLessEqual(why_w, 304, f"WHY {p['n']}")
        fdate = self._font(m.SERIF_B, m.SIZE_DATE)
        self.assertLess(10 + m.text_w(self.draw, m.DATE_TEXT, fdate), 880)
        fsub = self._font(m.SANS_SB, m.SIZE_SUBLINE)
        self.assertLessEqual(m.text_w(self.draw, m.SUBLINE, fsub), 600)
        fmb = self._font(m.SANS_B, m.SIZE_MASTHEAD_BADGE)
        for line in m.MASTHEAD_BADGE_LINES:
            self.assertLessEqual(m.text_w(self.draw, line, fmb), 150)
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("draw_tab", card_fn)
        self.assertIn("draw_source_row", card_fn)
        self.assertIn("FACT_1LINE_OFFSETS", card_fn)

    # -- legacy: number allowlist ---------------------------------------------------------------------
    def _printed_texts(self):
        m = self.mod
        texts = [m.DATE_TEXT, m.SUBLINE, m.TIMELINE,
                 m.DATE_CHECK, m.LEGEND1, m.LEGEND2, m.MAP_TITLE,
                 m.MAP_NOTE1, m.MAP_BADGE_TEXT, m.ALSO_HEADER, m.ALSO_NOTE,
                 m.TITLE, "WHY "]
        texts += list(m.MASTHEAD_BADGE_LINES)
        texts += list(m.STRIP_TITLE_LINES)
        for s in m.STATS:
            texts += [s["num"], s["label"], s["src"]]
        for p in m.PANELS:
            texts += [p["head"], p["facts"], p["why"], p["badge"],
                      f"{p['src']} {p['chip']} {p['peg']}"]
            texts += [m.tab_text(p)]
        also_segs = getattr(m, "also_segments", None)
        for r in m.ALSO:
            texts += [r["head"],
                      r["src"] + ("" if r["chip"] == "CONFIRMED"
                                  else f" {r['chip']}")]
            if also_segs is not None:
                lead, head, tail = also_segs(r)
                texts += [lead[0], head[0]] + [t for t, _c in tail]
        texts += list(m.CHART_TEXTS)
        for spec in m.SCENE_SPECS.values():
            texts += [t["text"] for t in spec["texts"]]
        return texts

    def test_t49_every_number_allowlisted_v15(self):
        m = self.mod
        allowed = m.NUMBER_SOURCES
        ordinals = {str(i) for i in range(1, 32)}
        printed = set()
        for text in self._printed_texts():
            for num in extract_numbers(text):
                printed.add(num)
                self.assertTrue(num in allowed or num in ordinals,
                                f"number {num} in {text!r} not allowlisted")
        for key, note in allowed.items():
            self.assertTrue(note, f"number {key} has no source note")
        unprinted = set(allowed) - printed - ordinals
        self.assertEqual(unprinted, {"850"},
                         f"unprinted keys must be only 850: {unprinted}")
        for key in ("19", "2029", "850", "0", "2.5", "2.00", "22", "23"):
            self.assertIn(key, allowed, f"missing key {key}")
        self.assertNotIn("Y-9", allowed["2"])
        self.assertNotIn("H-6", allowed["6"])
        self.assertIn("Game 9", allowed["9"])
        for p in m.PANELS:
            toks = extract_numbers(m.tab_text(p))
            self.assertEqual(toks, [],
                             f"panel {p['n']} tab carries no number")
        also_segs = getattr(m, "also_segments", None)
        self.assertIsNotNone(also_segs)
        for r in m.ALSO:
            lead, _head, _tail = also_segs(r)
            toks = extract_numbers(lead[0])
            self.assertEqual(toks[0], str(r["n"]),
                             f"ALSO {r['n']} ordinal")

    def test_t49_number_extraction_examples(self):
        self.assertEqual(
            extract_numbers("20,000+ tents, 3,915 declared"),
            ["20000", "3915"])
        self.assertEqual(extract_numbers("+2.05°C"), ["2.05"])
        self.assertEqual(extract_numbers("01:59"), ["01:59"])
        for num in ("20000", "3915", "2.05", "01:59"):
            self.assertIn(num, self.mod.NUMBER_SOURCES)

    # -- legacy: wrap_strict hard failures -------------------------------------------------------------
    def test_t16_wrap_strict_raises_on_overflow(self):
        f = self._font(self.mod.SERIF_B, 22)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "a very long headline indeed",
                                 f, 40, 1)
        lines = self.mod.wrap_strict(self.draw, "short head", f, 400, 2)
        self.assertEqual(lines, ["short head"])

    def test_t16_wrap_strict_extremes(self):
        f = self._font(self.mod.SERIF_B, 22)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "", f, 200, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "   ", f, 200, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "Supercalifragilisticword",
                                 f, 60, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "word " * 40, f, 300, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(
                self.draw, "Nepal declares 3,915 Aug dead Thu", f, 120, 2)

    def test_t16_wrap_strict_finds_balanced_split(self):
        m = self.mod
        f = self._font(m.SERIF_B, m.SIZE_PANEL_HEAD)
        lines = m.wrap_strict(self.draw, "Declares 3,915 Aug dead Thu",
                              f, 225, 2)
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertLessEqual(m.text_w(self.draw, line, f), 225)

    def test_t16_panel_text_fits_measured(self):
        m = self.mod
        for p in m.PANELS:
            tier = self._tier(p)
            tw = self._text_w(p)
            head_max = 1 if tier == "wide" else 2
            fact_max = 1 if tier == "wide" else 2
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, self._head_size(p)),
                tw, head_max)), head_max, f"panel {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"],
                self._font(m.SANS_SB, self._fact_size(p)),
                tw, fact_max)), fact_max, f"panel {p['n']} facts")
            if p["why"]:
                why_w = (m.text_w(self.draw, "WHY ",
                                  self._font(m.SANS_B, m.SIZE_WHY))
                         + m.text_w(self.draw, p["why"],
                                    self._font(m.SANS_SB, m.SIZE_WHY)))
                self.assertLessEqual(why_w, tw, f"hero {p['n']} why")

    # -- legacy: edge cases --------------------------------------------------------------------------------
    def test_t24_unknown_scene_grey_no_crash(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (240, 80))
        d = ImageDraw.Draw(img)
        self.mod.draw_scene(img, d, "no-such-scene", 4, 4, 232, 72)
        self.assertEqual(img.getpixel((60, 40)), self.mod.GREY)

    def test_t25_missing_head_key_fails_hard(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (340, 260))
        d = ImageDraw.Draw(img)
        broken = dict(self.mod.PANELS[0])
        del broken["head"]
        with self.assertRaises(KeyError):
            self.mod.draw_card(img, d, broken, 0, 0, "hero")

    # -- legacy: downscale sheet statistics ---------------------------------------------------------------------
    def test_t50_downscale_sheet_scene_contrast(self):
        m = self.mod
        img = self._render()
        for width in (768, 480, 300):
            small = img.resize((width, width))
            self.assertEqual(small.size, (width, width))
        self.assertGreaterEqual(m.MED_SCENE_H * 300 / 1024, 15)
        self.assertGreaterEqual(contrast(m.WHITE, m.NAVY), 7)
        self.assertGreaterEqual(contrast(m.INK, m.PAPER), 7)
        scale = 300 / 1024
        small = img.resize((300, 300))
        for p in m.PANELS:
            x0, y0, x1, y1 = self._scene_box(p)
            colours = set()
            for yy in range(int(y0 * scale), max(int(y0 * scale) + 2,
                                                 int(y1 * scale))):
                for xx in range(int(x0 * scale), int(x1 * scale)):
                    colours.add(small.getpixel((xx, yy)))
            self.assertGreaterEqual(len(colours), 3,
                                    f"panel {p['n']} scene blank at 300px")


if __name__ == "__main__":
    unittest.main()
