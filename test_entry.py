#!/usr/bin/env python3
"""Gate + data tests for the news-image-20261203 entry (v14).

Run: python3 -m unittest test_entry -v

This suite encodes PLAN v14 section 6 as locked by Session B:
T61-T72 are new, the v13 legacy tests keep their principles
with v14 numbers. ImageGateTest / ProgramTest keep the
program gate from RULES.txt: whole PNG with valid CRCs, byte
and pixel limits, two byte-identical runs, a mounted output
directory without EBUSY, no rmSync of the output dir, and a
standard-library-only entrypoint.

DataTestV14 encodes the v14 redesign answering the v13 duel
loss (0 wins, 3 losses, margin 3 on every answered proxy
call; complaints: three-tier hierarchy, cramped density,
small-scale legibility): three labelled tiers (3 heroes
327/326/327x242 scene 102, 8 mediums 242/243x162 scene 54
in 4x2, 2 wide banners 495x100 scene 40), kickers below the
scene, numbered region circles in every scene, one semantic
silhouette per medium/wide scene, 18 one-line ALSO rows in
two columns, pins 1-13 at R7.5, the locked 1024px pixel
budget, and the 101-character spec-sheet title. The story
data keeps v13's 31 stories and 10 regions with every fact
correction K-1..K-18 intact and no new facts; every printed
number is allowlisted in NUMBER_SOURCES and the only
sourced-but-unprinted key is 850 (correction K-16).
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


class DataTestV14(unittest.TestCase):
    """PLAN v14 T61-T72 + updated legacy tests: data, fits, pixels."""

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
        m = self.mod
        tier = self._tier(p)
        h = {"hero": m.HERO_SCENE_H, "medium": m.MED_SCENE_H,
             "wide": m.WIDE_SCENE_H}[tier]
        return (self._card_w(p), h)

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
        x, y, w, _h = self._card_box(p)
        _sw, sh = self._scene_size(p)
        return (x, y, x + w, y + sh)

    def _kicker_size(self, p):
        m = self.mod
        return {"hero": m.SIZE_KICKER_HERO, "medium": m.SIZE_KICKER_MED,
                "wide": m.SIZE_KICKER_WIDE}[self._tier(p)]

    def _head_size(self, p):
        m = self.mod
        return {"hero": m.SIZE_HERO_HEAD, "medium": m.SIZE_PANEL_HEAD,
                "wide": m.SIZE_WIDE_HEAD}[self._tier(p)]

    def _fact_size(self, p):
        m = self.mod
        return {"hero": m.SIZE_FACT_HERO, "medium": m.SIZE_FACT,
                "wide": m.SIZE_WIDE_FACT}[self._tier(p)]

    def _badge_size(self, p):
        m = self.mod
        return {"hero": m.SIZE_BADGE_HERO, "medium": m.SIZE_BADGE_MED,
                "wide": m.SIZE_BADGE_WIDE}[self._tier(p)]

    def _pill_size(self, p):
        m = self.mod
        return {"hero": m.SIZE_PILL_HERO, "medium": m.SIZE_PILL_MED,
                "wide": m.SIZE_PILL_WIDE}[self._tier(p)]

    # -- T61 tier widths -------------------------------------------------
    def test_t61_tier_widths_sum_1024(self):
        m = self.mod
        self.assertEqual(m.MARGIN, 12)
        self.assertEqual(m.PAD, 9)
        self.assertEqual(m.HERO_W_LIST, [327, 326, 327])
        self.assertEqual(m.HERO_X, [12, 349, 685])
        self.assertEqual(m.HERO_TEXT_W_LIST, [309, 308, 309])
        self.assertEqual(m.MED_W_LIST, [242, 243, 242, 243])
        self.assertEqual(m.MED_X, [12, 264, 517, 769])
        self.assertEqual(m.MED_TEXT_W_LIST, [224, 225, 224, 225])
        self.assertEqual(m.WIDE_W, 495)
        self.assertEqual(m.WIDE_X, [12, 517])
        self.assertEqual(m.WIDE_TEXT_W, 477)
        self.assertEqual(12 + 327 + 10 + 326 + 10 + 327 + 12, 1024)
        self.assertEqual(12 + 242 + 10 + 243 + 10 + 242 + 10 + 243 + 12, 1024)
        self.assertEqual(12 + 495 + 10 + 495 + 12, 1024)
        self.assertEqual((m.MAP_W, m.ALSO_X, m.ALSO_W), (248, 270, 742))
        self.assertEqual(12 + 248 + 10 + 742 + 12, 1024)
        self.assertEqual(m.ALSO_COL_X, [270, 646])
        self.assertEqual(m.ALSO_COL_W, [366, 366])
        for p in m.PANELS:
            self.assertEqual(self._card_w(p) - 2 * m.PAD, self._text_w(p),
                             f"panel {p['n']} text width")
            self.assertGreaterEqual(self._card_w(p), 242,
                                    f"panel {p['n']} card width")
        self.assertGreaterEqual(min(m.HERO_W_LIST), 326)
        self.assertGreaterEqual(min(m.MED_W_LIST), 242)

    # -- T62 scene minimums ------------------------------------------------
    def test_t62_scene_minimums_and_floors(self):
        m = self.mod
        self.assertEqual((m.HERO_SCENE_H, m.MED_SCENE_H, m.WIDE_SCENE_H),
                         (102, 54, 40))
        self.assertGreater(m.HERO_SCENE_H, 100)
        floors = {"hero": (3, 5, 220, 16), "medium": (3, 4, 150, 8),
                  "wide": (3, 3, 300, 8)}
        for p in m.PANELS:
            tier = self._tier(p)
            sw, sh = self._scene_size(p)
            self.assertEqual(sw, self._card_w(p),
                             f"panel {p['n']} scene full-bleed")
            spec = m.SCENE_SPECS[p["scene"]]
            lo, hi, widest_min, h_min = floors[tier]
            self.assertTrue(lo <= len(spec["elements"]) <= hi,
                            f"{p['scene']} element count "
                            f"{len(spec['elements'])}")
            widest = 0
            accents = 0
            for el in spec["elements"]:
                dx, dy, w, h = el["bbox"]
                self.assertGreaterEqual(w, 30,
                                        f"{p['scene']} {el['name']} w")
                # Band terrain reaching an edge has its own
                # 4px floor (PLAN section 4); other elements
                # keep the tier floor.
                self.assertGreaterEqual(h, 4 if el["band"] else h_min,
                                        f"{p['scene']} {el['name']} h")
                self.assertGreaterEqual(el["stroke"], 4,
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
                self.assertGreaterEqual(t["size"], 11,
                                        f"{p['scene']} text size")
                dx, dy, w, h = t["bbox"]
                self.assertTrue(0 <= dx and dx + w <= sw,
                                f"{p['scene']} text {t['text']!r} x")
                self.assertTrue(0 <= dy and dy + h <= sh,
                                f"{p['scene']} text {t['text']!r} y")
                self.assertGreaterEqual(
                    contrast(t["color"], t["bg"]), 4.5,
                    f"{p['scene']} text {t['text']!r} contrast")
            layer = m.render_scene_layer(p["scene"], sw, sh)
            self.assertEqual(layer.size, (sw, sh), f"{p['scene']} layer")
        src = (ROOT / "render.py").read_text()
        self.assertIn("render_scene_layer", src)
        self.assertIn("SCENE_SPECS", src.split("def draw_scene")[1])

    # -- T63 type sizes ------------------------------------------------------
    def test_t63_type_sizes_exact_v14(self):
        m = self.mod
        want = {
            "SIZE_DATE": 46, "SIZE_SUBLINE": 12.5,
            "SIZE_MASTHEAD_BADGE": 13, "SIZE_NUM": 27,
            "SIZE_STRIP_TITLE": 12, "SIZE_STAT_COMBINED": 10.5,
            "SIZE_KICKER_HERO": 12.5, "SIZE_KICKER_MED": 12,
            "SIZE_KICKER_WIDE": 11.5,
            "SIZE_HERO_HEAD": 28, "SIZE_PANEL_HEAD": 22,
            "SIZE_WIDE_HEAD": 22,
            "SIZE_FACT_HERO": 14.5, "SIZE_FACT": 13.5,
            "SIZE_WIDE_FACT": 14, "SIZE_WHY": 14.5,
            "SIZE_BADGE_HERO": 20, "SIZE_BADGE_MED": 14,
            "SIZE_BADGE_WIDE": 13,
            "SIZE_PILL_HERO": 11.5, "SIZE_PILL_MED": 11,
            "SIZE_PILL_WIDE": 11,
            "SIZE_ALSO_HEADER": 12.5, "SIZE_ALSO_LEAD": 11,
            "SIZE_ALSO_HEAD": 10.5, "SIZE_ALSO_TAIL": 10,
            "SIZE_TIMELINE": 12.5, "SIZE_DATECHECK": 12.5,
            "SIZE_LEGEND": 11.5, "SIZE_REGION_LINE": 11,
            "SIZE_PIN": 9.5, "SIZE_MAP_TITLE": 12,
            "SIZE_MAP_NOTE": 10.5,
            "SIZE_CHART_LABEL": 11, "SIZE_CHART_VALUE": 24,
            "SIZE_SCENE_LABEL": 11, "SIZE_TIER_LABEL": 12,
            "SIZE_NUMERAL_HERO": 14, "SIZE_NUMERAL_MED": 12,
        }
        for name, size in want.items():
            self.assertEqual(getattr(m, name), size, name)
        self.assertGreaterEqual(m.SIZE_HERO_HEAD, 28)
        self.assertGreaterEqual(m.SIZE_PANEL_HEAD, 22)
        self.assertGreaterEqual(m.SIZE_WIDE_HEAD, 22)
        self.assertGreaterEqual(m.SIZE_FACT_HERO, 13)
        self.assertGreaterEqual(m.SIZE_FACT, 13)
        self.assertGreaterEqual(m.SIZE_WIDE_FACT, 13)

    # -- T64 vertical zones ---------------------------------------------------
    def test_t64_zones_sum_1024_and_chrome_ink(self):
        m = self.mod
        total = (58 + 4 + 50 + 2 + 254 + 16 + 162 + 4 + 162 + 14
                 + 100 + 4 + 132 + 4 + 58)
        self.assertEqual(total, 1024)
        self.assertEqual((m.MASTHEAD_H, m.STRIP_Y, m.STRIP_H), (58, 62, 50))
        self.assertEqual((m.HERO_ZONE_Y, m.HERO_Y, m.HERO_H), (114, 126, 242))
        self.assertEqual((m.MED1_Y, m.MED2_Y, m.MED_H), (384, 550, 162))
        self.assertEqual((m.WIDE_Y, m.WIDE_H), (726, 100))
        self.assertEqual((m.MAP_Y, m.MAP_H), (830, 132))
        self.assertEqual((m.BOTTOM_Y, m.BOTTOM_H), (966, 58))
        self.assertEqual(m.BOTTOM_TEXT_X, 24)
        self.assertEqual(m.BOTTOM_TEXT_W, 976)
        self.assertEqual([t[0] for t in m.TIER_LABELS],
                         ["LEAD STORIES", "MORE TOP STORIES",
                          "ALSO PICTURED"])
        self.assertEqual([(t[1], t[2]) for t in m.TIER_LABELS],
                         [(114, 12), (368, 16), (712, 14)])
        flab = self._font(m.SANS_B, m.SIZE_TIER_LABEL)
        for text, _y, band_h in m.TIER_LABELS:
            box = self._ink((0, 0), text, flab)
            self.assertLessEqual(box[3] - box[1], band_h,
                                 f"tier label {text} ink height")
            self.assertLess(12 + (box[2] - box[0]) + 10, 1012,
                            f"tier label {text} rule start")
        # Masthead ink: date above subline, subline ends before rule.
        self.assertEqual((m.DATE_DY, m.SUBLINE_DY), (-16, 39))
        dbox = self._ink((12, m.DATE_DY), m.DATE_TEXT,
                         self._font(m.SERIF_B, m.SIZE_DATE))
        sbox = self._ink((12, m.SUBLINE_DY), m.SUBLINE,
                         self._font(m.SANS_SB, m.SIZE_SUBLINE))
        self.assertGreaterEqual(dbox[1], 0)
        self.assertLess(dbox[2], m.BADGE_X0)
        self.assertGreaterEqual(sbox[1] - dbox[3], 1)
        # textbbox bottoms are exclusive: ink ends at row 55,
        # the red rule starts at row 56 (PLAN tinta 43..56).
        self.assertLessEqual(sbox[3], 56)
        self.assertLessEqual(sbox[3], m.MASTHEAD_RULE_Y)
        self.assertEqual((m.BADGE_X0, m.BADGE_X1, m.BADGE_Y0, m.BADGE_Y1),
                         (818, 1012, 6, 52))
        self.assertEqual(m.MASTHEAD_RULE_Y, 56)
        # Strip ink ends at or before 47 of 50.
        self.assertEqual((m.STRIP_TITLE_DYS, m.STAT_NUM_DY,
                          m.STAT_COMBINED_DY, m.TIMELINE_DY),
                         ((2, 18), -8, 19, 30))
        tbox = self._ink((0, m.TIMELINE_DY), m.TIMELINE,
                         self._font(m.SANS_SB, m.SIZE_TIMELINE))
        self.assertLessEqual(tbox[3], 47)
        nbox = self._ink((0, m.STAT_NUM_DY), "5",
                         self._font(m.SANS_B, m.SIZE_NUM))
        cbox = self._ink((0, m.STAT_COMBINED_DY), "KYIV DEAD THU · REUTERS",
                         self._font(m.SANS_SB, m.SIZE_STAT_COMBINED))
        self.assertGreaterEqual(cbox[1] - nbox[3], 1)
        self.assertGreaterEqual(tbox[1] - cbox[3], 1)
        # Bottom ink: 4 lines, gaps >= 1, last ink ends at 56.
        self.assertEqual(m.DATECHECK_DYS, (-3, 11))
        self.assertEqual(m.LEGEND_DYS, (26, 40))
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
            self.assertGreaterEqual(b[1] - a[3], 1,
                                    f"bottom ink gap {a} -> {b}")
        self.assertLessEqual(bottom_boxes[-1][3], 56)
        self.assertLessEqual(bottom_boxes[-1][3], m.BOTTOM_H)

    # -- T65 ink stacks ---------------------------------------------------------
    def test_t65_ink_stacks_locked_offsets(self):
        m = self.mod
        self.assertEqual(
            (m.HERO_SCENE_DY, m.HERO_SCENE_H, m.HERO_KICKER_DY,
             m.HERO_HEAD_DY, m.HERO_HEAD_STEP, m.HERO_FACT_DY,
             m.HERO_FACT_STEP, m.HERO_WHY_DY, m.HERO_PIL_Y),
            (0, 102, 99, 107, 30, 171, 16, 203, 224))
        self.assertEqual(
            (m.MED_SCENE_DY, m.MED_SCENE_H, m.MED_KICKER_DY,
             m.MED_HEAD_DY, m.MED_HEAD_STEP, m.MED_FACT_DY,
             m.MED_FACT_STEP, m.MED_PIL_Y),
            (0, 54, 52, 62, 24, 112, 15, 146))
        self.assertEqual(
            (m.WIDE_SCENE_DY, m.WIDE_SCENE_H, m.WIDE_KICKER_DY,
             m.WIDE_HEAD_DY, m.WIDE_FACT_DY, m.WIDE_PIL_Y),
            (0, 40, 37, 44, 70, 88))
        self.assertEqual(m.HEAD_1LINE_OFFSETS,
                         {"hero": 15, "medium": 12, "wide": 0})
        self.assertEqual(m.FACT_1LINE_OFFSETS,
                         {"hero": 8, "medium": 8, "wide": 0})
        self.assertEqual((m.PILL_H, m.PILL_H_WIDE), (15, 10))
        min_text = {"hero": 308, "medium": 224, "wide": 477}
        for p in m.PANELS:
            tier = self._tier(p)
            tw = min_text[tier]
            fk = self._font(m.SANS_B, self._kicker_size(p))
            kicker_text = "".join(t for t, _c in m.kicker_segments(p))
            self.assertLessEqual(m.text_w(self.draw, kicker_text, fk), tw,
                                 f"kicker {p['n']}")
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
            if tier == "hero":
                k_dy, h_dy, h_step = (m.HERO_KICKER_DY, m.HERO_HEAD_DY,
                                      m.HERO_HEAD_STEP)
                f_dy, f_step, pil_y = (m.HERO_FACT_DY, m.HERO_FACT_STEP,
                                       m.HERO_PIL_Y)
                scene_h, card_h, pill_h = m.HERO_SCENE_H, m.HERO_H, m.PILL_H
            elif tier == "medium":
                k_dy, h_dy, h_step = (m.MED_KICKER_DY, m.MED_HEAD_DY,
                                      m.MED_HEAD_STEP)
                f_dy, f_step, pil_y = (m.MED_FACT_DY, m.MED_FACT_STEP,
                                       m.MED_PIL_Y)
                scene_h, card_h, pill_h = m.MED_SCENE_H, m.MED_H, m.PILL_H
            else:
                k_dy, h_dy, h_step = m.WIDE_KICKER_DY, m.WIDE_HEAD_DY, 0
                f_dy, f_step, pil_y = m.WIDE_FACT_DY, 0, m.WIDE_PIL_Y
                scene_h, card_h, pill_h = (m.WIDE_SCENE_H, m.WIDE_H,
                                           m.PILL_H_WIDE)
            boxes = [(0, 0, 0, scene_h),
                     self._ink((0, k_dy), kicker_text, fk)]
            h_off = (m.HEAD_1LINE_OFFSETS[tier]
                     if len(head_lines) == 1 else 0)
            for i, line in enumerate(head_lines):
                boxes.append(self._ink((0, h_dy + h_off + i * h_step),
                                       line, fh))
            f_off = (m.FACT_1LINE_OFFSETS[tier]
                     if len(fact_lines) == 1 else 0)
            for i, line in enumerate(fact_lines):
                boxes.append(self._ink((0, f_dy + f_off + i * f_step),
                                       line, ff))
            if p["why"]:
                why_lines = m.wrap_strict(
                    self.draw, p["why"],
                    self._font(m.SANS_SB, m.SIZE_WHY), tw, 1)
                self.assertEqual(len(why_lines), 1, f"WHY {p['n']}")
                boxes.append(self._ink(
                    (0, m.HERO_WHY_DY), p["why"],
                    self._font(m.SANS_SB, m.SIZE_WHY)))
            boxes.append((0, pil_y, 0, pil_y + pill_h))
            for i, (a, b) in enumerate(zip(boxes, boxes[1:])):
                # Wide fact->pill: zero empty rows (descender
                # budget, see render.py) but no shared row.
                min_gap = 0 if (tier == "wide"
                                and i == len(boxes) - 2) else 1
                self.assertGreaterEqual(
                    b[1] - a[3], min_gap,
                    f"panel {p['n']} ink gap {a} -> {b}")
            self.assertLessEqual(pil_y + pill_h, card_h,
                                 f"panel {p['n']} pill past card foot")
        self.assertEqual(m.HERO_PIL_Y + m.PILL_H, 239)
        self.assertEqual(m.MED_PIL_Y + m.PILL_H, 161)
        self.assertEqual(m.WIDE_PIL_Y + m.PILL_H_WIDE, 98)

    # -- T66 pins -----------------------------------------------------------------
    def test_t66_pins_follow_panels_spaced(self):
        m = self.mod
        self.assertEqual(sorted(m.PINS.keys()), list(range(1, 14)))
        want = {
            1: (0.555, 0.15), 3: (0.675, 0.47), 4: (0.795, 0.20),
            5: (0.75, 0.41), 6: (0.585, 0.54), 7: (0.225, 0.30),
            8: (0.40, 0.55), 9: (0.535, 0.365), 10: (0.875, 0.28),
            11: (0.265, 0.49), 12: (0.83, 0.46), 13: (0.42, 0.34),
        }
        for n, frac in want.items():
            self.assertEqual(m.PINS[n][:2], frac, f"pin {n} fraction")
            self.assertEqual(m.PINS[n][2], "geo", f"pin {n} kind")
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PIN_R, 7.5)
        self.assertEqual((m.MAP_INNER_W, m.MAP_INNER_H), (220, 80))
        self.assertEqual((m.MAP_INNER_DX, m.MAP_INNER_DY), (14, 14))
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
                    dist, 16.5, f"pins {a}-{b} only {dist:.2f}px apart")
        self.assertAlmostEqual(min_dist, 17.18, delta=0.6)
        for n, (cx, cy) in geo.items():
            self.assertGreaterEqual(cx, 9.5, f"pin {n} left edge")
            self.assertGreaterEqual(cy, 9.5, f"pin {n} top edge")
            self.assertLessEqual(cx, m.MAP_INNER_W - 9.5, f"pin {n} right")
            self.assertLessEqual(cy, m.MAP_INNER_H - 9.5, f"pin {n} bottom")
        fpin = self._font(m.SANS_B, m.SIZE_PIN)
        box = self._ink((0, 0), "13", fpin)
        self.assertLessEqual(box[2] - box[0], 13, "pin 13 width in disc")
        self.assertLessEqual(box[3] - box[1], 9, "pin 13 height")
        self.assertIn("Pins 1–13", m.MAP_NOTE1)
        self.assertIn("8 = Clipper", m.MAP_NOTE1)
        self.assertEqual((m.MAP_TITLE_DY, m.MAP_NOTE_DY,
                          m.MAP_BADGE_CY_DY, m.MAP_BADGE_TEXT_DY),
                         (-2, 96, 118, 110))
        fmap = self._font(m.SANS_SB, m.SIZE_MAP_NOTE)
        self.assertLessEqual(m.text_w(self.draw, m.MAP_NOTE1, fmap), 220)
        self.assertLessEqual(40 + m.text_w(self.draw, m.MAP_BADGE_TEXT,
                                           fmap), 234)

    # -- T67 Kyiv car contrast -------------------------------------------------------
    def test_t67_kyiv_car_bright_on_shade_road(self):
        m = self.mod
        self.assertGreaterEqual(contrast(m.CREAM, m.SHADE), 3.0)
        self.assertAlmostEqual(contrast(m.CREAM, m.SHADE), 9.57, delta=0.6)
        spec = m.SCENE_SPECS["kyiv-hero"]
        cars = [el for el in spec["elements"]
                if el["name"] == "cars on the road"][0]
        self.assertEqual(cars["color"], m.CREAM)
        self.assertNotEqual(cars["color"], m.DARK)
        self.assertEqual(cars["bbox"], (36, 80, 136, 16))
        road = [el for el in spec["elements"]
                if el["name"] == "road band"][0]
        self.assertEqual(road["color"], m.SHADE)
        self.assertTrue(road["band"])
        label = spec["texts"][0]
        self.assertEqual(label["text"], "OASIS MALL · OBOLON")
        self.assertEqual(label["color"], m.WHITE)
        self.assertEqual(label["bg"], m.SHADE)
        self.assertGreaterEqual(contrast(m.WHITE, m.SHADE), 4.5)
        layer = m.render_scene_layer("kyiv-hero", 327, 102)
        self.assertEqual(layer.getpixel((50, 90)), m.CREAM,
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
                          chart["bar_h"]), (92, 228, 24))
        self.assertEqual(m.bar_w(177, 177, 228), 228)
        self.assertEqual(m.bar_w(65, 177, 228), 84)
        self.assertEqual((chart["bar177_y"], chart["bar65_y"]), (44, 72))
        layer = m.render_scene_layer("delhi-bars", 327, 102)
        x0, total = 218, 109 * 102
        filled = 0
        for y in range(102):
            for x in range(x0, 327):
                if layer.getpixel((x, y)) != m.MAPBG:
                    filled += 1
        self.assertGreaterEqual(filled / total, 0.20,
                                f"Delhi right third {filled}/{total}")
        spec = m.SCENE_SPECS["delhi-bars"]
        self.assertEqual(spec["pill_rect"], (234, 6, 87, 23))

    # -- T69 ALSO one-line -----------------------------------------------------------------
    def _also_row_width(self, r):
        m = self.mod
        flead = self._font(m.SANS_B, m.SIZE_ALSO_LEAD)
        fhead = self._font(m.SANS_SB, m.SIZE_ALSO_HEAD)
        ftail = self._font(m.SANS_SB, m.SIZE_ALSO_TAIL)
        ftail_b = self._font(m.SANS_B, m.SIZE_ALSO_TAIL)
        lead_w = sum(m.text_w(self.draw, t, flead)
                     for t, _c in m.also_lead_segments(r))
        head_w = m.text_w(self.draw, r["head"], fhead)
        tail_w = m.text_w(self.draw, r["src"], ftail)
        if r["chip"] != "CONFIRMED":
            tail_w += m.text_w(self.draw, " " + r["chip"], ftail_b)
        return lead_w + 6 + head_w + 6 + tail_w

    def test_t69_also_one_line_rows_fit(self):
        m = self.mod
        self.assertEqual(len(m.ALSO), 18)
        self.assertEqual(m.ALSO_PITCH, 12)
        self.assertEqual((m.ALSO_HEADER_DY, m.ALSO_REGION_DY,
                          m.ALSO_ROW_DY0), (-5, 9, 19))
        self.assertEqual([r["n"] for r in m.ALSO if m.also_column(r["n"]) == 0],
                         list(range(14, 23)))
        self.assertEqual([r["n"] for r in m.ALSO if m.also_column(r["n"]) == 1],
                         list(range(23, 32)))
        widths = []
        for r in m.ALSO:
            w = self._also_row_width(r)
            widths.append(w)
            self.assertLessEqual(w, 366, f"ALSO {r['n']} row {w:.0f}px")
            segs = m.also_lead_segments(r)
            self.assertEqual(segs[0][1], m.REGION_COLORS[r["region"]],
                             f"ALSO {r['n']} lead colour")
            self.assertIn(f"·{r['region']}", segs[1][0],
                          f"ALSO {r['n']} region tag")
        self.assertLessEqual(max(widths), 366)
        self.assertGreaterEqual(max(widths), 340,
                                "longest ALSO row sanity (PLAN 360)")
        flead = self._font(m.SANS_B, m.SIZE_ALSO_LEAD)
        row0 = self._ink((0, m.ALSO_ROW_DY0), "14 TEHRAN·M.EAST", flead)
        row1 = self._ink((0, m.ALSO_ROW_DY0 + m.ALSO_PITCH),
                         "15 NEW YORK·N.AMERICA", flead)
        self.assertGreaterEqual(row1[1] - row0[3], 1,
                                "ALSO rows ink gap")
        last = self._ink((0, m.ALSO_ROW_DY0 + 8 * m.ALSO_PITCH),
                         "31 SYDNEY·OCEANIA", flead)
        self.assertLessEqual(last[3], 130)
        fh = self._font(m.SANS_B, m.SIZE_ALSO_HEADER)
        self.assertLessEqual(m.text_w(self.draw, m.ALSO_HEADER, fh),
                             m.ALSO_W)
        frg = self._font(m.SANS_B, m.SIZE_REGION_LINE)
        self.assertLessEqual(m.text_w(self.draw, m.REGION_LINE, frg),
                             m.ALSO_W)
        src = (ROOT / "render.py").read_text()
        also_fn = src.split("def draw_also_row")[1].split("def ")[0]
        self.assertIn("chip", also_fn, "non-CONFIRMED chip must print")

    # -- T70 numeral circles -------------------------------------------------------------------
    def test_t70_numeral_circles_region_coloured(self):
        m = self.mod
        self.assertEqual(m.HERO_CIRCLE, (6, 6, 26))
        self.assertEqual(m.MED_CIRCLE, (6, 6, 20))
        img = self._render()
        for p in m.PANELS:
            tier = self._tier(p)
            cx, cy, cw, ch = self._card_box(p)
            if tier == "hero":
                ccx, ccy, r = cx + 19, cy + 19, 13
            else:
                ccx, ccy, r = cx + 16, cy + 16, 10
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
            want_circle = (6, 6, 26, 26) if tier == "hero" else (6, 6, 20, 20)
            self.assertEqual(spec["circle_rect"], want_circle,
                             f"panel {p['n']} circle rect")
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("draw_numeral_circle", card_fn)

    # -- T71 scene zones, bboxes, borders ---------------------------------------------------------
    def test_t71_scene_zones_bboxes_borders(self):
        m = self.mod
        want_pill = {
            1: (230, 6, 91, 23), 2: (240, 6, 80, 23), 3: (234, 6, 87, 23),
            4: (139, 6, 97, 19), 5: (105, 6, 132, 19), 6: (166, 6, 70, 19),
            7: (175, 6, 62, 19), 8: (149, 6, 87, 19), 9: (118, 6, 119, 19),
            10: (178, 6, 58, 19), 11: (170, 6, 67, 19),
            12: (405, 6, 84, 17), 13: (387, 6, 102, 17),
        }
        want_bbox = {
            "kyiv-hero": {"mall facade + navy roof band": (16, 34, 240, 44),
                          "roof burst": (160, 32, 64, 34),
                          "smoke": (96, 8, 64, 18)},
            "climate-gauge": {"sun with teal ring": (268, 40, 40, 40)},
            "delhi-bars": {"parliament dome building": (6, 24, 80, 44),
                           "flag": (44, 8, 30, 16),
                           "bar 177": (92, 44, 228, 24),
                           "bar 65": (92, 72, 84, 24),
                           "sun": (166, 8, 34, 34)},
            "kim-train": {"train with red stripe": (28, 30, 196, 18),
                          "station sign": (196, 28, 36, 20),
                          "rail band": (0, 48, 242, 6)},
            "nepal-flood": {"hill": (8, 28, 180, 8),
                            "composition bar": (8, 36, 226, 14)},
            "riyadh-tower": {"skyline band": (0, 44, 242, 10),
                             "tower": (96, 28, 50, 22),
                             "burst": (40, 30, 44, 18),
                             "moon": (32, 6, 30, 20)},
            "huang-chip": {"senate building": (28, 28, 152, 22),
                           "chip": (186, 30, 44, 20),
                           "circuit trace": (170, 44, 73, 8)},
            "clipper-earth": {"orbit arc": (28, 24, 170, 26),
                              "earth disc": (34, 32, 40, 18),
                              "spacecraft": (120, 30, 90, 16),
                              "jupiter": (206, 34, 30, 14)},
            "gaza-tents": {"tent row with brown doors": (28, 28, 186, 20),
                           "rain": (30, 8, 80, 18),
                           "water band": (0, 48, 243, 6)},
            "seoul-court": {"courthouse": (28, 28, 170, 22),
                            "flag": (104, 8, 34, 16)},
            "haiti-ship": {"ship": (28, 30, 150, 18),
                           "shore headquarters": (186, 28, 44, 22),
                           "sun": (32, 6, 30, 20),
                           "wave band": (0, 48, 243, 6)},
            "ecs-patrol": {"distant ship": (380, 26, 60, 10),
                           "wake band": (0, 36, 495, 4)},
            "mauritania-boat": {"boat": (40, 26, 300, 10),
                                "sail with green stripe": (150, 8, 60, 18),
                                "shore": (420, 26, 70, 14)},
        }
        img = self._render()
        for p in m.PANELS:
            tier = self._tier(p)
            sw, sh = self._scene_size(p)
            spec = m.SCENE_SPECS[p["scene"]]
            self.assertEqual(spec["pill_rect"], want_pill[p["n"]],
                             f"panel {p['n']} pill rect")
            by_name = {el["name"]: el["bbox"] for el in spec["elements"]}
            for name, bbox in want_bbox[p["scene"]].items():
                self.assertEqual(by_name.get(name), bbox,
                                 f"{p['scene']} {name} bbox")
            for el in spec["elements"]:
                dx, dy, w, h = el["bbox"]
                if el["band"]:
                    self.assertTrue(
                        dx == 0 or dx + w == sw or dy + h == sh,
                        f"{p['scene']} {el['name']} band edge")
                    continue
                self.assertGreaterEqual(dx, 4, f"{p['scene']} {el['name']}")
                self.assertGreaterEqual(dy, 4, f"{p['scene']} {el['name']}")
                self.assertLessEqual(dx + w, sw - 4,
                                     f"{p['scene']} {el['name']}")
                self.assertLessEqual(dy + h, sh - 4,
                                     f"{p['scene']} {el['name']}")
            layer = m.render_scene_layer(p["scene"], sw, sh)
            bg = set(spec["bg_colors"])
            for rect in (spec["pill_rect"], spec["circle_rect"]):
                px, py, pw, ph = rect
                for y in range(max(0, py - 2), min(sh, py + ph + 2)):
                    for x in range(max(0, px - 2), min(sw, px + pw + 2)):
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
            px, py, pw, ph = spec["pill_rect"]
            self.assertEqual(
                img.getpixel((sx0 + px + 5, sy0 + py + ph // 2)),
                m.WHITE, f"panel {p['n']} badge pill missing")

    # -- T72 strip combined ---------------------------------------------------------------------------
    def test_t72_strip_combined_label_src_timeline(self):
        m = self.mod
        self.assertEqual(len(m.STATS), 5)
        self.assertEqual([(s["x"], s["w"]) for s in m.STATS],
                         [(120, 139), (283, 131), (438, 149),
                          (611, 149), (784, 135)])
        self.assertEqual(m.STRIP_TITLE_X, 12)
        fnum = self._font(m.SANS_B, m.SIZE_NUM)
        fcomb = self._font(m.SANS_SB, m.SIZE_STAT_COMBINED)
        for s in m.STATS:
            combined = f"{s['label']} · {s['src']}"
            need = max(m.text_w(self.draw, s["num"], fnum),
                       m.text_w(self.draw, combined, fcomb))
            self.assertLessEqual(need, s["w"],
                                 f"stat {s['num']} needs {need:.0f}px")
            self.assertIn(s["src"], combined)
        ftl = self._font(m.SANS_SB, m.SIZE_TIMELINE)
        self.assertLessEqual(m.text_w(self.draw, m.TIMELINE, ftl), 1000)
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
        for region, count in EXPECTED_REGIONS.items():
            self.assertIn(f"{region} {count}", self.mod.REGION_LINE,
                          f"region line missing {region} {count}")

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
        self.assertEqual(p["badge"], "100+ FEARED")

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
                  self.mod.TIMELINE, self.mod.REGION_LINE,
                  self.mod.SUBLINE, self.mod.TITLE]
        texts += [t[0] for t in self.mod.TIER_LABELS]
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
                "Debris 01:59 Thu. Injuries light–moderate."),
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

    def test_t41_submit_title_exact_v14(self):
        want = ("31 stories · 10 regions · 13 panels · 3 heroes · "
                "Kyiv 5 Thu · Nov +2.05°C · Delhi 177–65 · 3 Dec 2026")
        self.assertEqual(self.mod.TITLE, want)
        self.assertEqual(len(self.mod.TITLE), 101)

    def test_t36_word_budgets_v14(self):
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(p["head"]), 34, f"hero {p['n']} head")
            self.assertLessEqual(len(p["facts"]), 64, f"hero {p['n']} facts")
            self.assertLessEqual(len(p["why"]), 46, f"hero {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(p["head"]), 36, f"panel {p['n']} head")
            self.assertLessEqual(len(p["facts"]), 54, f"panel {p['n']} facts")
        for r in m.ALSO:
            self.assertLessEqual(len(r["head"]), 35, f"ALSO {r['n']} head")

    def test_t38_badges_labelled_locked_widths(self):
        m = self.mod
        want = {1: "5 DEAD", 2: "+2.05°", 3: "177–65", 4: "VISIT ENDS",
                5: "3,915 DECLARED", 6: "4 HURT", 7: "CHIPS",
                8: "20:14 UTC", 9: "20,000+ TENTS", 10: "5 YRS",
                11: "BY SEA", 12: "ON ALERT", 13: "100+ FEARED"}
        want_w = {1: 91, 2: 80, 3: 87, 4: 97, 5: 132, 6: 70, 7: 62,
                  8: 87, 9: 119, 10: 58, 11: 67, 12: 84, 13: 102}
        for p in m.PANELS:
            self.assertEqual(p["badge"], want[p["n"]],
                             f"panel {p['n']} badge")
            self.assertEqual(
                m.SCENE_SPECS[p["scene"]]["pill_rect"][2], want_w[p["n"]],
                f"badge {p['n']} pill width")
            self.assertIsNone(
                re.fullmatch(r"[\d,\.]+", p["badge"]),
                f"badge {p['n']} is a bare number")
        hero_pil = self._render().getpixel(
            (m.HERO_X[0] + m.PAD + 2, m.HERO_Y + m.HERO_PIL_Y + 7))
        self.assertEqual(hero_pil, m.CREAM, "hero source pill missing")

    # -- legacy: charts honest ------------------------------------------------------
    def test_t55_charts_v14_geometry(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual((g["threshold"], g["value"], g["scale_max"]),
                         (2.00, 2.05, 2.5))
        self.assertEqual((g["plot_x"], g["plot_w"]), (12, 240))
        self.assertAlmostEqual(m.gauge_x(2.00, 240, 2.5), 192, delta=0.01)
        self.assertAlmostEqual(m.gauge_x(2.05, 240, 2.5), 196.8, delta=0.01)
        self.assertAlmostEqual(
            m.gauge_x(2.05, 240, 2.5) - m.gauge_x(2.00, 240, 2.5), 4.8,
            delta=0.01)
        self.assertEqual(g["rail"], (12, 54, 240, 16))
        self.assertEqual(g["fill"], (13, 55, 196, 14))
        self.assertEqual(g["plot_x"] + round(m.gauge_x(2.00, 240, 2.5)), 204)
        self.assertEqual(13 + 196, 209)
        bar = m.NEPAL_BAR
        self.assertEqual(bar["parts"], (3292, 623))
        self.assertEqual(bar["total"], 3915)
        self.assertEqual((bar["plot_x"], bar["plot_w"],
                          bar["bar_y"], bar["bar_h"]), (8, 226, 36, 14))
        widths = m.segment_widths((3292, 623), 226)
        self.assertEqual(widths, [190, 36])
        self.assertEqual(sum(widths), 226)
        fseg = self._font(m.SANS_B, m.SIZE_CHART_LABEL)
        self.assertLessEqual(m.text_w(self.draw, "623", fseg) + 4,
                             widths[1])
        self.assertLessEqual(m.text_w(self.draw, "3,292", fseg) + 4,
                             widths[0])
        with self.assertRaises(ValueError):
            m.gauge_x(2.6, 240, 2.5)
        with self.assertRaises(ValueError):
            m.gauge_x(-0.1, 240, 2.5)
        with self.assertRaises(ValueError):
            m.bar_w(-5, 177, 228)
        with self.assertRaises(ValueError):
            m.segment_widths((3292, -1), 226)
        with self.assertRaises(ValueError):
            m.validate_chart_labels(("", "65"))

    # -- legacy: anti-overflow ring -----------------------------------------------------
    def _ring_violations(self, img, box, border_w=1):
        m = self.mod
        x0, y0, x1, y1 = box
        bad = []
        for y in range(y0, y1):
            if img.getpixel((x0 - 1, y)) != m.PAPER:
                bad.append(("left", x0 - 1, y))
            if img.getpixel((x1, y)) != m.PAPER:
                bad.append(("right", x1, y))
        # Top/bottom ring rows exclude the card-border
        # columns (2px on heroes, 1px elsewhere), which are
        # border colour by design.
        for x in range(x0 + border_w, x1 - border_w):
            if img.getpixel((x, y0 - 1)) != m.PAPER:
                bad.append(("top", x, y0 - 1))
            if img.getpixel((x, y1)) != m.WHITE:
                bad.append(("bottom", x, y1))
        return bad

    def test_t56_scene_layers_clip_and_ring_clean(self):
        m = self.mod
        from PIL import Image
        for p in m.PANELS:
            sw, sh = self._scene_size(p)
            canvas = Image.new("RGB", (sw + 40, sh + 40), (1, 2, 3))
            layer = m.render_scene_layer(p["scene"], sw, sh)
            canvas.paste(layer, (20, 20))
            for xy in ((19, 30), (20 + sw, 30), (30, 19), (30, 20 + sh)):
                self.assertEqual(canvas.getpixel(xy), (1, 2, 3),
                                 f"{p['scene']} paste leaked at {xy}")
        img = self._render()
        for p in m.PANELS:
            bw = 2 if self._tier(p) == "hero" else 1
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
            segs = m.kicker_segments(p)
            self.assertEqual(segs[0], (f"{p['n']} {p['region']}",
                                       m.REGION_COLORS[p["region"]]))
            self.assertEqual(segs[1], (f"·{p['kicker_place']}", m.INK))
        for r in m.ALSO:
            segs = m.also_lead_segments(r)
            self.assertEqual(segs[0], (f"{r['n']} ",
                                       m.REGION_COLORS[r["region"]]))
            self.assertEqual(segs[1], (f"{r['place']}·{r['region']}",
                                       m.INK))
        self.assertEqual(len(set(m.PALETTE.values())), 29)
        self.assertNotIn("LIGHT_LINE", m.PALETTE)
        src = (ROOT / "render.py").read_text()
        map_fn = src.split("def draw_map")[1].split("def ")[0]
        self.assertIn("RED", map_fn)

    # -- legacy: measured widths ------------------------------------------------------------------
    def _pill_width(self, p):
        m = self.mod
        size = self._pill_size(p)
        f_src = self._font(m.SANS_SB, size)
        f_b = self._font(m.SANS_B, size)
        return (27 + m.text_w(self.draw, p["src"], f_src)
                + m.text_w(self.draw, p["chip"], f_b)
                + m.text_w(self.draw, p["peg"], f_b))

    def test_t59_all_widths_fit_measured(self):
        m = self.mod
        for p in m.PANELS:
            tw = self._text_w(p)
            sw, _sh = self._scene_size(p)
            fk = self._font(m.SANS_B, self._kicker_size(p))
            kw = sum(m.text_w(self.draw, t, fk)
                     for t, _c in m.kicker_segments(p))
            self.assertLessEqual(kw, tw, f"kicker {p['n']} {kw:.0f}px")
            self.assertLessEqual(self._pill_width(p), tw,
                                 f"pill {p['n']}")
            f_badge = self._font(m.SANS_B, self._badge_size(p))
            pill_w = round(m.text_w(self.draw, p["badge"], f_badge)) + 20
            self.assertLessEqual(pill_w, sw - 12, f"badge {p['n']}")
            self.assertEqual(pill_w, m.SCENE_SPECS[p["scene"]]["pill_rect"][2],
                             f"badge {p['n']} locked pill width")
            if self._tier(p) == "hero":
                lines = m.wrap_strict(
                    self.draw, p["why"],
                    self._font(m.SANS_SB, m.SIZE_WHY), tw, 1)
                self.assertEqual(len(lines), 1, f"WHY {p['n']}")
        fdate = self._font(m.SERIF_B, m.SIZE_DATE)
        self.assertLess(12 + m.text_w(self.draw, m.DATE_TEXT, fdate),
                        m.BADGE_X0)
        fsub = self._font(m.SANS_SB, m.SIZE_SUBLINE)
        self.assertLessEqual(m.text_w(self.draw, m.SUBLINE, fsub),
                             m.BADGE_X0 - 12)
        fmb = self._font(m.SANS_B, m.SIZE_MASTHEAD_BADGE)
        for line in m.MASTHEAD_BADGE_LINES:
            self.assertLessEqual(m.text_w(self.draw, line, fmb), 182)
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("kicker_segments", card_fn)
        self.assertIn("draw_source_pill", card_fn)
        self.assertIn("HEAD_1LINE_OFFSETS", card_fn)
        self.assertIn("FACT_1LINE_OFFSETS", card_fn)

    # -- legacy: number allowlist ---------------------------------------------------------------------
    def _printed_texts(self):
        m = self.mod
        texts = [m.DATE_TEXT, m.SUBLINE, m.TIMELINE, m.REGION_LINE,
                 m.DATE_CHECK, m.LEGEND1, m.LEGEND2, m.MAP_TITLE,
                 m.MAP_NOTE1, m.MAP_BADGE_TEXT, m.ALSO_HEADER, m.ALSO_NOTE,
                 m.TITLE]
        texts += list(m.MASTHEAD_BADGE_LINES)
        texts += list(m.STRIP_TITLE_LINES)
        texts += [t[0] for t in m.TIER_LABELS]
        for s in m.STATS:
            texts += [s["num"], f"{s['label']} · {s['src']}"]
        for p in m.PANELS:
            texts += [p["head"], p["facts"], p["why"], p["badge"],
                      f"{p['src']} {p['chip']} {p['peg']}"]
            texts += [t for t, _c in m.kicker_segments(p)]
        for r in m.ALSO:
            texts += [r["head"],
                      r["src"] + ("" if r["chip"] == "CONFIRMED"
                                  else f" {r['chip']}")]
            texts += [t for t, _c in m.also_lead_segments(r)]
        texts += list(m.CHART_TEXTS)
        for spec in m.SCENE_SPECS.values():
            texts += [t["text"] for t in spec["texts"]]
        return texts

    def test_t49_every_number_allowlisted_v14(self):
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
            toks = extract_numbers("".join(
                t for t, _c in m.kicker_segments(p)))
            self.assertEqual(toks[0], str(p["n"]),
                             f"panel {p['n']} kicker ordinal")
        for r in m.ALSO:
            toks = extract_numbers("".join(
                t for t, _c in m.also_lead_segments(r)))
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
                              f, 224, 2)
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertLessEqual(m.text_w(self.draw, line, f), 224)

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
                self.assertEqual(len(m.wrap_strict(
                    self.draw, p["why"],
                    self._font(m.SANS_SB, m.SIZE_WHY), tw, 1)), 1,
                    f"hero {p['n']} why")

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
