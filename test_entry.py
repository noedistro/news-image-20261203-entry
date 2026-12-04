#!/usr/bin/env python3
"""Gate + data tests for the news-image-20261203 entry (v13).

Run: python3 -m unittest test_entry -v

This suite encodes PLAN v13 section 7 as locked by Session B:
T51-T60 are new, T05/T06/T10/T11/T16/T32-T50 are updated to the
v13 numbers, and T01-T04/T07-T09/T12/T14/T24/T25 keep their
principles. ImageGateTest / ProgramTest keep the program gate
from RULES.txt: whole PNG with valid CRCs, byte and pixel
limits, two byte-identical runs, a mounted output directory
without EBUSY, no rmSync of the output dir, and a
standard-library-only entrypoint.

DataTestV13 encodes the v13 redesign answering the v12 duel
loss (0 wins, 4 losses, margin 3 on every answered call):
13 pictured panels (3 heroes + 10 mediums 5x2) with full-bleed
scenes drawn on separate layers and pasted (the v12 divider
smear is impossible by construction and T56 proves the ring
test catches it on a synthetic overflow and on the v12
fixture geometry), one card border drawn after the scene,
region colours coordinated across kickers, scene accents and
ALSO lead numbers, 18 two-line ALSO entries, pins 1-13, the
locked 1024px pixel budget, and the 103-character spec-sheet
title. Every printed number is allowlisted in NUMBER_SOURCES
with the v13 structural keys 22/23; the only sourced-but-
unprinted key is 850 (correction K-16). Fact corrections
K-1..K-18 are kept in full.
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
              f"self-fail > {m.SIZE_SELF_FAIL}, v12 91905)")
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
PANEL_REGIONS_V13 = {"EUROPE", "GLOBAL", "S.ASIA", "E.ASIA",
                     "M.EAST", "N.AMERICA", "LATAM", "AFRICA"}
DAY_TOKENS = ("Thu", "Wed", "28 Nov", "1-2 Dec", "1–2 Dec")
TOKEN_RE = re.compile(r"\d{1,2}:\d{2}|\d[\d,]*\.?\d*")


def extract_numbers(text):
    return [tok.replace(",", "").rstrip(".")
            for tok in TOKEN_RE.findall(text)]


class DataTestV13(unittest.TestCase):
    """PLAN v13 T51-T60 + updated T05-T50: data, fits, pixels."""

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

    def _scene_box(self, p):
        """(x0, y0, x1, y1) exclusive-end scene box of a panel."""
        m = self.mod
        n = p["n"]
        if n <= 3:
            x = m.HERO_X[n - 1]
            return (x, m.HERO_Y + m.HERO_SCENE_DY,
                    x + m.HERO_CARD_W,
                    m.HERO_Y + m.HERO_SCENE_DY + m.HERO_SCENE_H)
        row = 0 if n <= 8 else 1
        col = (n - 4) % 5
        y = m.MED1_Y if row == 0 else m.MED2_Y
        x = m.MED_X[col]
        return (x, y + m.MED_SCENE_DY, x + m.MED_CARD_W,
                y + m.MED_SCENE_DY + m.MED_SCENE_H)

    def _card_box(self, p):
        m = self.mod
        n = p["n"]
        if n <= 3:
            return (m.HERO_X[n - 1], m.HERO_Y, m.HERO_CARD_W, m.HERO_H)
        row = 0 if n <= 8 else 1
        col = (n - 4) % 5
        y = m.MED1_Y if row == 0 else m.MED2_Y
        return (m.MED_X[col], y, m.MED_CARD_W, m.MED_H)

    # -- T51 counts, numbering, blocks --------------------------------
    def test_t51_thirteen_panels_18_also_blocks(self):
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

    # -- T06 regions ---------------------------------------------------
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
                         PANEL_REGIONS_V13)

    # -- T07 pegs and day tokens ----------------------------------------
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

    # -- T08 Kyiv isolation + corrections K-1/K-2 ------------------------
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

    # -- T09 sources and status chips -------------------------------------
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

    # -- T10 lead wording corrections -------------------------------------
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

    # -- T11 locked rows (v13 numbering) -----------------------------------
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

    # -- T12 DATE CHECK + placeholders ---------------------------------------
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
        for t in texts:
            for bad in ("TODO", "Lorem", "XXX", "TBD"):
                self.assertNotIn(bad, t)

    # -- T52 exact type sizes ------------------------------------------------
    def test_t52_type_sizes_exact_v13(self):
        m = self.mod
        want = {
            "SIZE_DATE": 46, "SIZE_SUBLINE": 12,
            "SIZE_MASTHEAD_BADGE": 13, "SIZE_NUM": 25,
            "SIZE_STRIP_TITLE": 12, "SIZE_STAT_LABEL": 11,
            "SIZE_STAT_SRC": 10.5, "SIZE_KICKER": 12,
            "SIZE_HERO_HEAD": 25, "SIZE_PANEL_HEAD": 20,
            "SIZE_FACT_HERO": 14, "SIZE_FACT": 13,
            "SIZE_WHY": 14, "SIZE_BADGE_HERO": 20,
            "SIZE_BADGE_MED": 15, "SIZE_PILL_HERO": 11.5,
            "SIZE_PILL_MED": 10.5, "SIZE_ALSO_HEADER": 12.5,
            "SIZE_ALSO_LEAD": 12, "SIZE_ALSO_HEAD": 13,
            "SIZE_ALSO_TAIL": 11, "SIZE_TIMELINE": 13,
            "SIZE_DATECHECK": 13.5, "SIZE_LEGEND": 12.5,
            "SIZE_REGION_LINE": 11, "SIZE_PIN": 10.5,
            "SIZE_MAP_TITLE": 12.5, "SIZE_MAP_NOTE": 11,
            "SIZE_CHART_LABEL": 11, "SIZE_CHART_VALUE": 22,
            "SIZE_SCENE_LABEL": 11,
        }
        for name, size in want.items():
            self.assertEqual(getattr(m, name), size, name)

    # -- T53 pins 1-13 ---------------------------------------------------------
    def test_t53_pins_one_to_thirteen_spaced(self):
        m = self.mod
        self.assertEqual(sorted(m.PINS.keys()), list(range(1, 14)))
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PINS[3][:2], (0.675, 0.47))
        self.assertEqual(m.PINS[5][:2], (0.75, 0.36))
        self.assertEqual(m.PINS[6][:2], (0.585, 0.54))
        self.assertEqual(m.PINS[12][:2], (0.83, 0.46))
        self.assertEqual(m.PIN_R, 9)
        self.assertEqual((m.MAP_INNER_W, m.MAP_INNER_H), (220, 128))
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
                    dist, 19, f"pins {a}-{b} only {dist:.2f}px apart")
        self.assertAlmostEqual(min_dist, 20.4, delta=0.6)
        for n, (cx, cy) in geo.items():
            self.assertGreaterEqual(cx, 11, f"pin {n} left edge")
            self.assertGreaterEqual(cy, 11, f"pin {n} top edge")
            self.assertLessEqual(cx, m.MAP_INNER_W - 11, f"pin {n} right")
            self.assertLessEqual(cy, m.MAP_INNER_H - 11, f"pin {n} bottom")
        fpin = self._font(m.SANS_B, m.SIZE_PIN)
        box = self._ink((0, 0), "13", fpin)
        self.assertLessEqual(box[2] - box[0], 12, "pin 13 width")
        self.assertLessEqual(box[3] - box[1], 9, "pin 13 height")
        self.assertIn("Pins 1–13", m.MAP_NOTE1)
        self.assertIn("8 = Clipper", m.MAP_NOTE1)

    # -- T54 scenes ---------------------------------------------------------------
    def test_t54_scenes_v13_specs_and_layers(self):
        m = self.mod
        keys = [p["scene"] for p in m.PANELS]
        self.assertEqual(len(set(keys)), 13)
        self.assertEqual(set(m.SCENE_SPECS.keys()), set(keys))
        self.assertEqual((m.HERO_CARD_W, m.HERO_SCENE_H), (324, 100))
        self.assertEqual((m.MED_CARD_W, m.MED_SCENE_H), (192, 72))
        chart_keys = {"climate-gauge", "delhi-bars", "nepal-flood"}
        for p in m.PANELS:
            spec = m.SCENE_SPECS[p["scene"]]
            hero = p["n"] <= 3
            sw = m.HERO_CARD_W if hero else m.MED_CARD_W
            sh = m.HERO_SCENE_H if hero else m.MED_SCENE_H
            elements = spec["elements"]
            if p["scene"] in chart_keys:
                self.assertTrue(3 <= len(elements) <= 4,
                                f"{p['scene']} chart count")
            else:
                self.assertTrue(4 <= len(elements) <= 5,
                                f"{p['scene']} pictorial count")
            widest = 0
            accents = 0
            for el in elements:
                dx, dy, w, h = el["bbox"]
                self.assertGreaterEqual(w, 30, f"{p['scene']} {el['name']} w")
                self.assertGreaterEqual(h, 16, f"{p['scene']} {el['name']} h")
                self.assertGreaterEqual(el["stroke"], 4,
                                        f"{p['scene']} {el['name']} stroke")
                widest = max(widest, w)
                if el["accent"]:
                    accents += 1
                    self.assertEqual(el["color"],
                                     m.REGION_COLORS[p["region"]],
                                     f"{p['scene']} accent colour")
            self.assertGreaterEqual(widest, 200 if hero else 120,
                                    f"{p['scene']} silhouette")
            self.assertGreaterEqual(accents, 1, f"{p['scene']} accent")
            for t in spec["texts"]:
                self.assertGreaterEqual(t["size"], 11, f"{p['scene']} text")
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

    # -- T55 charts + pill zone -----------------------------------------------------
    def test_t55_charts_v13_geometry_and_pill_zone(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual((g["threshold"], g["value"], g["scale_max"]),
                         (2.00, 2.05, 2.5))
        self.assertEqual(g["plot_w"], 200)
        self.assertAlmostEqual(m.gauge_x(2.00, 200, 2.5), 160, delta=0.01)
        self.assertAlmostEqual(m.gauge_x(2.05, 200, 2.5), 164, delta=0.01)
        self.assertAlmostEqual(
            m.gauge_x(2.05, 200, 2.5) - m.gauge_x(2.00, 200, 2.5), 4,
            delta=0.01)
        chart = m.DELHI_CHART
        self.assertEqual(chart["values"], (177, 65))
        self.assertEqual(chart["plot_w"], 200)
        self.assertEqual(m.bar_w(177, 177, 200), 200)
        self.assertEqual(m.bar_w(65, 177, 200), 73)
        bar = m.NEPAL_BAR
        self.assertEqual(bar["parts"], (3292, 623))
        self.assertEqual(bar["total"], 3915)
        self.assertEqual(bar["plot_w"], 176)
        widths = m.segment_widths((3292, 623), 176)
        self.assertEqual(widths, [148, 28])
        self.assertEqual(sum(widths), 176)
        fseg = self._font(m.SANS_B, m.SIZE_CHART_LABEL)
        self.assertLessEqual(m.text_w(self.draw, "623", fseg) + 4,
                             widths[1])
        self.assertLessEqual(m.text_w(self.draw, "3,292", fseg) + 4,
                             widths[0])
        # Pill-zone separation from chart constants.
        self.assertEqual(g["plot_x"] + g["plot_w"], 212)
        self.assertLess(212, 238)
        self.assertEqual(chart["bar177_y"], 46)
        self.assertGreater(chart["bar177_y"], 29)
        self.assertEqual(bar["bar_y"], 52)
        self.assertGreater(bar["bar_y"], 25)
        label65_x = chart["plot_x"] + m.bar_w(65, 177, 200) + 4
        self.assertGreater(label65_x,
                           chart["plot_x"] + m.bar_w(65, 177, 200))
        with self.assertRaises(ValueError):
            m.gauge_x(2.6, 200, 2.5)
        with self.assertRaises(ValueError):
            m.gauge_x(-0.1, 200, 2.5)
        with self.assertRaises(ValueError):
            m.bar_w(-5, 177, 200)
        with self.assertRaises(ValueError):
            m.segment_widths((3292, -1), 176)
        with self.assertRaises(ValueError):
            m.validate_chart_labels(("", "65"))

    # -- T56 anti-overflow pixels ------------------------------------------------------
    def _ring_violations(self, img, box):
        m = self.mod
        x0, y0, x1, y1 = box
        bad = []
        for y in range(y0, y1):
            if img.getpixel((x0 - 1, y)) != m.PAPER:
                bad.append(("left", x0 - 1, y))
            if img.getpixel((x1, y)) != m.PAPER:
                bad.append(("right", x1, y))
        # Top/bottom ring rows exclude the two card-border
        # columns (x0 and x1-1), which are RULE by design.
        for x in range(x0 + 1, x1 - 1):
            if img.getpixel((x, y0 - 1)) != m.WHITE:
                bad.append(("top", x, y0 - 1))
            if img.getpixel((x, y1)) != m.WHITE:
                bad.append(("bottom", x, y1))
        return bad

    def test_t56_scene_layers_clip_and_ring_clean(self):
        m = self.mod
        from PIL import Image, ImageDraw
        for p in m.PANELS:
            hero = p["n"] <= 3
            sw = m.HERO_CARD_W if hero else m.MED_CARD_W
            sh = m.HERO_SCENE_H if hero else m.MED_SCENE_H
            canvas = Image.new("RGB", (sw + 40, sh + 40), (1, 2, 3))
            layer = m.render_scene_layer(p["scene"], sw, sh)
            canvas.paste(layer, (20, 20))
            for xy in ((19, 30), (20 + sw, 30), (30, 19), (30, 20 + sh)):
                self.assertEqual(canvas.getpixel(xy), (1, 2, 3),
                                 f"{p['scene']} paste leaked at {xy}")
        img = self._render()
        for p in m.PANELS:
            bad = self._ring_violations(img, self._scene_box(p))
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
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=m.SKY)
        d.rectangle([322, 527, 729, 545], fill=m.SEA)
        bad = self._ring_violations(img, (x0, y0, x1, y1))
        self.assertTrue(bad, "ring test must catch the v12 smear")

    # -- T57 region colours ---------------------------------------------------------------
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

    # -- T58 edge rule, pill pixels, single border -------------------------------------------
    def test_t58_edge_rule_pill_pixels_single_border(self):
        m = self.mod
        img = self._render()
        for p in m.PANELS:
            hero = p["n"] <= 3
            sw = m.HERO_CARD_W if hero else m.MED_CARD_W
            sh = m.HERO_SCENE_H if hero else m.MED_SCENE_H
            spec = m.SCENE_SPECS[p["scene"]]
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
            px, py, pw, ph = spec["pill_rect"]
            bg = set(spec["bg_colors"])
            for y in range(max(0, py - 2), min(sh, py + ph + 2)):
                for x in range(max(0, px - 2), min(sw, px + pw + 2)):
                    self.assertIn(layer.getpixel((x, y)), bg,
                                  f"{p['scene']} pill ink at {(x, y)}")
            cx, cy, cw, ch = self._card_box(p)
            for x in range(cx, cx + cw, 16):
                self.assertEqual(img.getpixel((x, cy)), m.RULE,
                                 f"panel {p['n']} top border")
                self.assertEqual(img.getpixel((x, cy + ch - 1)), m.RULE,
                                 f"panel {p['n']} bottom border")
            for y in range(cy, cy + ch, 16):
                self.assertEqual(img.getpixel((cx, y)), m.RULE,
                                 f"panel {p['n']} left border")
                self.assertEqual(img.getpixel((cx + cw - 1, y)), m.RULE,
                                 f"panel {p['n']} right border")
            sx0, sy0, sx1, sy1 = self._scene_box(p)
            row = [img.getpixel((x, sy0)) for x in range(sx0 + 8, sx1 - 8)]
            rule_frac = sum(1 for pxv in row if pxv == m.RULE) / len(row)
            self.assertLess(rule_frac, 0.5,
                            f"panel {p['n']} scene top is a second border")

    # -- T59 measured widths everywhere -------------------------------------------------
    def _pill_width(self, p, hero):
        m = self.mod
        size = m.SIZE_PILL_HERO if hero else m.SIZE_PILL_MED
        f_src = self._font(m.SANS_SB, size)
        f_b = self._font(m.SANS_B, size)
        return (27 + m.text_w(self.draw, p["src"], f_src)
                + m.text_w(self.draw, p["chip"], f_b)
                + m.text_w(self.draw, p["peg"], f_b))

    def test_t59_all_widths_fit_measured(self):
        m = self.mod
        fk = self._font(m.SANS_B, m.SIZE_KICKER)
        for p in m.PANELS:
            hero = p["n"] <= 3
            tw = m.HERO_TEXT_W if hero else m.MED_TEXT_W
            sw = m.HERO_CARD_W if hero else m.MED_CARD_W
            kw = sum(m.text_w(self.draw, t, fk)
                     for t, _c in m.kicker_segments(p))
            self.assertLessEqual(kw, tw, f"kicker {p['n']} {kw:.0f}px")
            self.assertLessEqual(self._pill_width(p, hero), tw,
                                 f"pill {p['n']}")
            f_badge = self._font(m.SANS_B, m.SIZE_BADGE_HERO if hero
                                 else m.SIZE_BADGE_MED)
            pill_w = round(m.text_w(self.draw, p["badge"], f_badge)) + 20
            self.assertLessEqual(pill_w, sw - 12, f"badge {p['n']}")
            self.assertEqual(pill_w, m.SCENE_SPECS[p["scene"]]["pill_rect"][2],
                             f"badge {p['n']} locked pill width")
            if hero:
                lines = m.wrap_strict(
                    self.draw, p["why"],
                    self._font(m.SANS_SB, m.SIZE_WHY), tw, 1)
                self.assertEqual(len(lines), 1, f"WHY {p['n']}")
        fdate = self._font(m.SERIF_B, m.SIZE_DATE)
        self.assertLess(16 + m.text_w(self.draw, m.DATE_TEXT, fdate),
                        m.BADGE_X0)
        fsub = self._font(m.SANS_SB, m.SIZE_SUBLINE)
        self.assertLessEqual(m.text_w(self.draw, m.SUBLINE, fsub),
                             m.BADGE_X0 - 16)
        fmb = self._font(m.SANS_B, m.SIZE_MASTHEAD_BADGE)
        for line in m.MASTHEAD_BADGE_LINES:
            self.assertLessEqual(m.text_w(self.draw, line, fmb), 182)
        fnum = self._font(m.SANS_B, m.SIZE_NUM)
        flab = self._font(m.SANS_B, m.SIZE_STAT_LABEL)
        fsrc = self._font(m.SANS_SB, m.SIZE_STAT_SRC)
        for s in m.STATS:
            need = max(m.text_w(self.draw, s["num"], fnum),
                       m.text_w(self.draw, s["label"], flab),
                       m.text_w(self.draw, s["src"], fsrc))
            self.assertLessEqual(need, s["w"], f"stat {s['num']}")
        flead = self._font(m.SANS_B, m.SIZE_ALSO_LEAD)
        fhead = self._font(m.SANS_SB, m.SIZE_ALSO_HEAD)
        ftail = self._font(m.SANS_SB, m.SIZE_ALSO_TAIL)
        ftail_b = self._font(m.SANS_B, m.SIZE_ALSO_TAIL)
        for r in m.ALSO:
            col_w = m.ALSO_COL_W[m.also_column(r["n"])]
            lead_w = sum(m.text_w(self.draw, t, flead)
                         for t, _c in m.also_lead_segments(r))
            tail_w = m.text_w(self.draw, r["src"], ftail)
            if r["chip"] != "CONFIRMED":
                tail_w += m.text_w(self.draw, " " + r["chip"], ftail_b)
            self.assertLessEqual(lead_w + 8 + tail_w, col_w,
                                 f"ALSO {r['n']} lead+tail")
            lines = m.wrap_strict(self.draw, r["head"], fhead, col_w, 1)
            self.assertEqual(len(lines), 1, f"ALSO {r['n']} head")
        fh = self._font(m.SANS_B, m.SIZE_ALSO_HEADER)
        fn = self._font(m.SANS_B, m.SIZE_ALSO_TAIL)
        self.assertLessEqual(
            m.text_w(self.draw, m.ALSO_HEADER, fh) + 8
            + m.text_w(self.draw, m.ALSO_NOTE, fn), m.ALSO_W)
        frg = self._font(m.SANS_B, m.SIZE_REGION_LINE)
        self.assertLessEqual(m.text_w(self.draw, m.REGION_LINE, frg),
                             m.ALSO_W)
        ftl = self._font(m.SANS_SB, m.SIZE_TIMELINE)
        self.assertLessEqual(m.text_w(self.draw, m.TIMELINE, ftl),
                             m.BOTTOM_TEXT_W)
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        self.assertEqual(len(m.wrap_strict(
            self.draw, m.DATE_CHECK, fdc, m.BOTTOM_TEXT_W, 2)), 2)
        fl = self._font(m.SANS_R, m.SIZE_LEGEND)
        for line in (m.LEGEND1, m.LEGEND2):
            self.assertLessEqual(m.text_w(self.draw, line, fl),
                                 m.BOTTOM_TEXT_W)
        fmap = self._font(m.SANS_SB, m.SIZE_MAP_NOTE)
        self.assertLessEqual(m.text_w(self.draw, m.MAP_NOTE1, fmap), 220)
        self.assertLessEqual(m.text_w(self.draw, m.MAP_BADGE_TEXT, fmap),
                             202)

    # -- T60 ink stacks + zone sum ----------------------------------------------------------
    def test_t60_zones_sum_and_ink_gaps(self):
        m = self.mod
        zones = (m.MASTHEAD_H + m.STRIP_H + m.HERO_H + m.MED_H
                 + m.MED_H + m.MAP_H + m.BOTTOM_H)
        self.assertEqual(zones + sum(m.GAPS), 1024)
        self.assertEqual((m.MASTHEAD_H, m.STRIP_H, m.HERO_H, m.MED_H,
                          m.MAP_H, m.BOTTOM_H),
                         (62, 46, 250, 186, 186, 79))
        self.assertEqual(m.GAPS, (6, 6, 6, 6, 5))
        self.assertEqual((m.HERO_Y, m.MED1_Y, m.MED2_Y, m.MAP_Y,
                          m.BOTTOM_Y), (114, 370, 562, 754, 945))
        self.assertEqual((m.HERO_KICKER_DY, m.HERO_SCENE_DY,
                          m.HERO_HEAD_DY, m.HERO_HEAD_STEP,
                          m.HERO_FACT_DY, m.HERO_FACT_STEP,
                          m.HERO_WHY_DY, m.HERO_PIL_Y),
                         (1, 16, 117, 28, 178, 16, 213, 233))
        self.assertEqual((m.MED_KICKER_DY, m.MED_SCENE_DY,
                          m.MED_HEAD_DY, m.MED_HEAD_STEP,
                          m.MED_FACT_DY, m.MED_FACT_STEP, m.MED_PIL_Y),
                         (-1, 17, 89, 22, 136, 15, 170))
        fk = self._font(m.SANS_B, m.SIZE_KICKER)
        for p in m.PANELS:
            hero = p["n"] <= 3
            tw = m.HERO_TEXT_W if hero else m.MED_TEXT_W
            k_dy = m.HERO_KICKER_DY if hero else m.MED_KICKER_DY
            h_dy = m.HERO_HEAD_DY if hero else m.MED_HEAD_DY
            h_step = m.HERO_HEAD_STEP if hero else m.MED_HEAD_STEP
            f_dy = m.HERO_FACT_DY if hero else m.MED_FACT_DY
            f_step = m.HERO_FACT_STEP if hero else m.MED_FACT_STEP
            pil_y = m.HERO_PIL_Y if hero else m.MED_PIL_Y
            card_h = m.HERO_H if hero else m.MED_H
            kicker_text = "".join(t for t, _c in m.kicker_segments(p))
            boxes = [self._ink((0, k_dy), kicker_text, fk)]
            fh = self._font(m.SERIF_B, m.SIZE_HERO_HEAD if hero
                            else m.SIZE_PANEL_HEAD)
            for i, line in enumerate(
                    m.wrap_strict(self.draw, p["head"], fh, tw, 2)):
                boxes.append(self._ink((0, h_dy + i * h_step), line, fh))
            ff = self._font(m.SANS_SB, m.SIZE_FACT_HERO if hero
                            else m.SIZE_FACT)
            for i, line in enumerate(
                    m.wrap_strict(self.draw, p["facts"], ff, tw, 2)):
                boxes.append(self._ink((0, f_dy + i * f_step), line, ff))
            if p["why"]:
                boxes.append(self._ink(
                    (0, m.HERO_WHY_DY), p["why"],
                    self._font(m.SANS_SB, m.SIZE_WHY)))
            fp = self._font(m.SANS_B, m.SIZE_PILL_HERO if hero
                            else m.SIZE_PILL_MED)
            boxes.append(self._ink((0, pil_y),
                                   f"{p['src']} {p['chip']} {p['peg']}",
                                   fp))
            for a, b in zip(boxes, boxes[1:]):
                self.assertGreaterEqual(
                    b[1] - a[3], 1,
                    f"panel {p['n']} ink gap {a} -> {b}")
            self.assertLessEqual(boxes[-1][3], pil_y + 15)
            self.assertLessEqual(boxes[-1][3], card_h)
            self.assertLessEqual(pil_y + 15, card_h)
        dbox = self._ink((16, m.DATE_DY), m.DATE_TEXT,
                         self._font(m.SERIF_B, m.SIZE_DATE))
        sbox = self._ink((16, m.SUBLINE_DY), m.SUBLINE,
                         self._font(m.SANS_SB, m.SIZE_SUBLINE))
        self.assertGreaterEqual(dbox[1], 0)
        self.assertGreaterEqual(sbox[1] - dbox[3], 1)
        self.assertLessEqual(sbox[3], m.MASTHEAD_RULE_Y)
        nbox = self._ink((0, m.STAT_NUM_DY), "5",
                         self._font(m.SANS_B, m.SIZE_NUM))
        lbox = self._ink((0, m.STAT_LABEL_DY), "KYIV DEAD THU",
                         self._font(m.SANS_B, m.SIZE_STAT_LABEL))
        srcbox = self._ink((0, m.STAT_SRC_DY), "REUTERS",
                           self._font(m.SANS_SB, m.SIZE_STAT_SRC))
        self.assertGreaterEqual(lbox[1] - nbox[3], 1)
        self.assertGreaterEqual(srcbox[1] - lbox[3], 1)
        self.assertLessEqual(srcbox[3], 45)
        flead = self._font(m.SANS_B, m.SIZE_ALSO_LEAD)
        fhead = self._font(m.SANS_SB, m.SIZE_ALSO_HEAD)
        first_lead = self._ink((0, m.ALSO_ENTRY_DY0), "14 TEHRAN·M.EAST",
                               flead)
        first_head = self._ink(
            (0, m.ALSO_ENTRY_DY0 + m.ALSO_HEAD_DY),
            "Bukele Thu: sites held; Wed by sea", fhead)
        next_lead = self._ink((0, m.ALSO_ENTRY_DY0 + m.ALSO_PITCH),
                              "19 BANJUL·AFRICA", flead)
        self.assertGreaterEqual(first_head[1] - first_lead[3], 0)
        self.assertGreaterEqual(next_lead[1] - first_head[3], 1)
        last_head = self._ink(
            (0, m.ALSO_ENTRY_DY0 + 5 * m.ALSO_PITCH + m.ALSO_HEAD_DY),
            "Wed GDP +1.9%; yields up Thu", fhead)
        self.assertLessEqual(last_head[3], m.MAP_H)
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        dc_lines = m.wrap_strict(self.draw, m.DATE_CHECK, fdc,
                                 m.BOTTOM_TEXT_W, 2)
        bottom_boxes = [
            self._ink((0, m.TIMELINE_DY), m.TIMELINE,
                      self._font(m.SANS_SB, m.SIZE_TIMELINE)),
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
        self.assertLessEqual(bottom_boxes[-1][3], m.BOTTOM_H)
        self.assertLessEqual(m.BOTTOM_Y + bottom_boxes[-1][3], 1024)

    # -- T33/T34/T35/T36/T38 geometry, strip, ALSO, budgets, badges --------------------------
    def test_t33_card_geometry_v13(self):
        m = self.mod
        self.assertEqual(m.PAD, 8)
        self.assertEqual((m.HERO_CARD_W, m.HERO_TEXT_W), (324, 308))
        self.assertEqual((m.MED_CARD_W, m.MED_TEXT_W), (192, 176))
        self.assertEqual(m.HERO_CARD_W - 2 * m.PAD, m.HERO_TEXT_W)
        self.assertEqual(m.MED_CARD_W - 2 * m.PAD, m.MED_TEXT_W)
        self.assertEqual(m.HERO_X, [16, 350, 684])
        self.assertEqual(m.MED_X, [16, 216, 416, 616, 816])
        self.assertEqual(16 + 3 * 324 + 2 * 10, 1008)
        self.assertEqual(16 + 5 * 192 + 4 * 8, 1008)

    def test_t34_strip_46px_cells_locked(self):
        m = self.mod
        self.assertEqual(m.STRIP_H, 46)
        self.assertEqual(len(m.STATS), 5)
        self.assertEqual([(s["x"], s["w"]) for s in m.STATS],
                         [(150, 84), (319, 109), (513, 84),
                          (682, 95), (862, 120)])
        self.assertEqual((m.STAT_NUM_DY, m.STAT_LABEL_DY, m.STAT_SRC_DY),
                         (-6, 20, 31))
        src = (ROOT / "render.py").read_text()
        strip_fn = src.split("def draw_strip")[1].split("def ")[0]
        self.assertNotIn("TIMELINE", strip_fn)
        self.assertNotIn("REGION_LINE", strip_fn)

    def test_t35_also_18_entries_pitch27(self):
        m = self.mod
        self.assertEqual(m.ALSO_COL_W, [238, 238, 240])
        self.assertEqual(m.ALSO_COL_X, [276, 522, 768])
        self.assertEqual(m.ALSO_PITCH, 27)
        self.assertEqual(m.ALSO_ENTRY_DY0, 21)
        self.assertEqual(m.ALSO_HEAD_DY, 13)
        self.assertEqual(m.ALSO_HEADER_DY, -3)
        self.assertEqual(m.ALSO_NOTE, "14–22 TODAY · 23–31 UPDATE")
        cols = {0: list(range(14, 20)), 1: list(range(20, 26)),
                2: list(range(26, 32))}
        for idx, nums in cols.items():
            self.assertEqual([r["n"] for r in m.ALSO
                              if m.also_column(r["n"]) == idx], nums)

    def test_t36_word_budgets_v13(self):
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
        want_w = {1: 91, 2: 80, 3: 87, 4: 102, 5: 140, 6: 74, 7: 65,
                  8: 92, 9: 126, 10: 60, 11: 71, 12: 94, 13: 115}
        for p in m.PANELS:
            self.assertEqual(p["badge"], want[p["n"]],
                             f"panel {p['n']} badge")
            self.assertEqual(
                m.SCENE_SPECS[p["scene"]]["pill_rect"][2], want_w[p["n"]],
                f"badge {p['n']} pill width")
            self.assertIsNone(
                re.fullmatch(r"[\d,\.]+", p["badge"]),
                f"badge {p['n']} is a bare number")
        img = self._render()
        for p in m.PANELS:
            hero = p["n"] <= 3
            sx0, sy0, sx1, sy1 = self._scene_box(p)
            px, py, pw, ph = m.SCENE_SPECS[p["scene"]]["pill_rect"]
            self.assertEqual(
                img.getpixel((sx0 + px + 5, sy0 + py + ph // 2)),
                m.WHITE, f"panel {p['n']} badge pill missing")
        hero_pil = img.getpixel((m.HERO_X[0] + m.PAD + 2,
                                 m.HERO_Y + m.HERO_PIL_Y + 7))
        self.assertEqual(hero_pil, m.CREAM, "hero source pill missing")

    # -- T41/T42 title + locked strings -------------------------------------------------------
    def test_t41_submit_title_exact_v13(self):
        want = ("31 stories · 10 regions · 13 panels · Kyiv 5 Thu · "
                "Nov +2.05°C · Delhi 177–65 · date-checked 3 Dec 2026")
        self.assertEqual(self.mod.TITLE, want)
        self.assertEqual(len(self.mod.TITLE), 103)

    def test_t42_locked_strings_v13(self):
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
        self.assertEqual(ecs["kicker_place"], "E.CHINA SEA")
        haiti = self._panel(11)
        self.assertEqual((haiti["region"], haiti["chip"],
                          haiti["src"], haiti["peg"]),
                         ("LATAM", "REPORTED", "Reuters", "UPDATE"))
        seoul = self._panel(10)
        self.assertEqual((seoul["region"], seoul["chip"], seoul["peg"]),
                         ("E.ASIA", "CONFIRMED", "TODAY"))
        self.assertIn("22:59 GMT Wed", m.TIMELINE)

    # -- T43/T44/T45/T46 chrome offsets -----------------------------------------------------------
    def test_t43_masthead_62_locked(self):
        m = self.mod
        self.assertEqual(m.DATE_DY, -14)
        self.assertEqual(m.SUBLINE_DY, 42)
        self.assertEqual((m.BADGE_X0, m.BADGE_X1, m.BADGE_Y0, m.BADGE_Y1),
                         (818, 1008, 7, 51))
        self.assertEqual(m.MASTHEAD_RULE_Y, 60)
        box = self._ink((16, m.DATE_DY), m.DATE_TEXT,
                        self._font(m.SERIF_B, m.SIZE_DATE))
        self.assertGreaterEqual(box[1], 0)
        self.assertLess(box[2], m.BADGE_X0)
        sbox = self._ink((16, m.SUBLINE_DY), m.SUBLINE,
                         self._font(m.SANS_SB, m.SIZE_SUBLINE))
        self.assertGreater(sbox[1], box[3], "subline overlaps date ink")

    def test_t45_kicker_segments_and_peg_in_pill(self):
        m = self.mod
        fk = self._font(m.SANS_B, m.SIZE_KICKER)
        for p in m.PANELS:
            hero = p["n"] <= 3
            tw = m.HERO_TEXT_W if hero else m.MED_TEXT_W
            w = sum(m.text_w(self.draw, t, fk)
                    for t, _c in m.kicker_segments(p))
            self.assertLessEqual(w, tw, f"kicker {p['n']} {w:.0f}px")
            self.assertIn(p["peg"], ("TODAY", "UPDATE"))
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("kicker_segments", card_fn)
        self.assertIn("draw_source_pill", card_fn)

    def test_t46_bottom_strip_79_locked(self):
        m = self.mod
        self.assertEqual(m.TIMELINE_DY, -2)
        self.assertEqual(m.DATECHECK_DYS, (14, 30))
        self.assertEqual(m.LEGEND_DYS, (46, 61))
        self.assertEqual(m.BOTTOM_TEXT_W, 968)
        self.assertEqual(m.BOTTOM_TEXT_X, 28)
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

    # -- T48 one-line centering ---------------------------------------------------------------------
    def test_t48_one_line_centering_offsets(self):
        m = self.mod
        self.assertEqual(m.HEAD_1LINE_OFFSETS,
                         {"hero": m.HERO_HEAD_STEP // 2,
                          "medium": m.MED_HEAD_STEP // 2})
        self.assertEqual(m.FACT_1LINE_OFFSETS,
                         {"hero": m.HERO_FACT_STEP // 2,
                          "medium": m.MED_FACT_STEP // 2})
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("HEAD_1LINE_OFFSETS", card_fn)
        self.assertIn("FACT_1LINE_OFFSETS", card_fn)

    # -- T49 number allowlist --------------------------------------------------------------------------
    def _printed_texts(self):
        m = self.mod
        texts = [m.DATE_TEXT, m.SUBLINE, m.TIMELINE, m.REGION_LINE,
                 m.DATE_CHECK, m.LEGEND1, m.LEGEND2, m.MAP_TITLE,
                 m.MAP_NOTE1, m.MAP_BADGE_TEXT, m.ALSO_HEADER, m.ALSO_NOTE,
                 m.TITLE]
        texts += list(m.MASTHEAD_BADGE_LINES)
        texts += list(m.STRIP_TITLE_LINES)
        for s in m.STATS:
            texts += [s["num"], s["label"], s["src"]]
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

    def test_t49_every_number_allowlisted_v13(self):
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

    # -- T16 measured fits + wrap_strict hard failures ---------------------------------------------------
    def test_t16_wrap_strict_raises_on_overflow(self):
        f = self._font(self.mod.SERIF_B, 20)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "a very long headline indeed",
                                 f, 40, 1)
        lines = self.mod.wrap_strict(self.draw, "short head", f, 400, 2)
        self.assertEqual(lines, ["short head"])

    def test_t16_wrap_strict_extremes(self):
        f = self._font(self.mod.SERIF_B, 20)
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
                self.draw, "Nepal declares 3,915 Aug dead Thu", f, 176, 2)

    def test_t16_wrap_strict_finds_balanced_split(self):
        m = self.mod
        f = self._font(m.SERIF_B, m.SIZE_PANEL_HEAD)
        lines = m.wrap_strict(self.draw, "Declares 3,915 Aug dead Thu",
                              f, 176, 2)
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertLessEqual(m.text_w(self.draw, line, f), 176)

    def test_t16_panel_text_fits_measured(self):
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_HERO_HEAD),
                m.HERO_TEXT_W, 2)), 2, f"hero {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"],
                self._font(m.SANS_SB, m.SIZE_FACT_HERO),
                m.HERO_TEXT_W, 2)), 2, f"hero {p['n']} facts")
            self.assertEqual(len(m.wrap_strict(
                self.draw, p["why"], self._font(m.SANS_SB, m.SIZE_WHY),
                m.HERO_TEXT_W, 1)), 1, f"hero {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_PANEL_HEAD),
                m.MED_TEXT_W, 2)), 2, f"panel {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"], self._font(m.SANS_SB, m.SIZE_FACT),
                m.MED_TEXT_W, 2)), 2, f"panel {p['n']} facts")

    # -- T24/T25 edge cases --------------------------------------------------------------------------------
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

    # -- T50 downscale sheet statistics ---------------------------------------------------------------------
    def test_t50_downscale_sheet_scene_contrast(self):
        m = self.mod
        img = self._render()
        for width in (768, 480, 300):
            small = img.resize((width, width))
            self.assertEqual(small.size, (width, width))
        self.assertGreaterEqual(m.MED_SCENE_H * 300 / 1024, 20)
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
