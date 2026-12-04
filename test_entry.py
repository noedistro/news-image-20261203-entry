#!/usr/bin/env python3
"""Gate + data tests for the news-image-20261203 entry (v12).

Run: python3 -m unittest test_entry -v

This suite encodes PLAN v12 sections F + I.5 as locked by
Session B: tests T31-T50 are new, T05/T06/T11/T16/T17 are
updated in place, and T13/T15/T21/T22/T23/T26 are replaced by
T36/T32/T39/T37/T40/T41 (the old numbers are kept only where
the principle is unchanged). ImageGateTest / ProgramTest keep
the program gate from RULES.txt: whole PNG with valid CRCs,
byte and pixel limits, two byte-identical runs, a mounted
output directory without EBUSY, no rmSync of the output dir,
and a standard-library-only entrypoint.

DataTestV12 encodes the v12 anti-density redesign: 9 panels
(3 heroes + 6 mediums) + 22 two-line ALSO entries = 31
stories in 10 regions, TODAY 16 / UPDATE 15, Kyiv's Wednesday
toll isolated to DATE CHECK with the corrected third-day WHY
(K-1), the Session B wording restorations (Nepal "Aug", Haiti
"Wed landing; Bukele: sites held Thu", Huang "Senate",
Clipper "arrival", Kim's headline restored), unit-labelled
scene badges, locked masthead/strip/bottom ink offsets,
honest charts at the locked plot widths (gauge 200, Delhi
190, Nepal 284), bright simple-strong scenes, pins 1-9, the
locked 1024px pixel budget, and the 102-character spec-sheet
title. Every printed number is allowlisted in NUMBER_SOURCES
with the v12 structural keys 10/19/20 (12/21/22 removed).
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
              f"self-fail > {m.SIZE_SELF_FAIL}, v11 89353)")
        self.assertEqual(m.SIZE_TARGET, 110000)
        self.assertEqual(m.SIZE_SELF_FAIL, 180000)
        self.assertLessEqual(size, m.SIZE_SELF_FAIL,
                             "over self-fail size: cut palette/scenes")
        self.assertLessEqual(size, m.SIZE_TARGET,
                             "over size target: requantize to 48")
        self.assertIn(m.QUANT_COLORS, (64, 48))

    def test_t04_downscale_dimensions(self):
        from PIL import Image
        img = Image.open(ENTRY)
        for width in (768, 480, 300):
            small = img.resize((width, width))
            self.assertEqual(small.size, (width, width))


class ProgramTest(unittest.TestCase):
    """T02/T30: the grader-facing program contract."""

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
PANEL_REGIONS_V12 = {"EUROPE", "GLOBAL", "S.ASIA", "E.ASIA",
                     "M.EAST", "N.AMERICA"}
DAY_TOKENS = ("Thu", "Wed", "28 Nov", "1-2 Dec", "1–2 Dec")


def extract_numbers(text):
    found = []
    for tok in re.findall(r"\d{1,2}:\d{2}|\d[\d,]*\.\d+|\d[\d,]*", text):
        found.append(tok.replace(",", ""))
    return found


class DataTestV12(unittest.TestCase):
    """PLAN v12 T05-T50: data honesty, measured fits, layout."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_render()
        from PIL import Image, ImageDraw
        cls.draw = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    def _font(self, path, size):
        from PIL import ImageFont
        return ImageFont.truetype(path, size)

    def _ink(self, xy, text, font):
        return self.draw.textbbox(xy, text, font=font)

    def _panel(self, n):
        return [p for p in self.mod.PANELS if p["n"] == n][0]

    def _also(self, n):
        return [r for r in self.mod.ALSO if r["n"] == n][0]

    # -- T05/T31 counts and numbering --------------------------------
    def test_t05_counts_31_stories(self):
        self.assertEqual(len(self.mod.PANELS) + len(self.mod.ALSO), 31)

    def test_t31_nine_panels_22_also_numbering_blocks(self):
        m = self.mod
        self.assertEqual(len(m.PANELS), 9)
        self.assertEqual(len(m.ALSO), 22)
        self.assertEqual([p["n"] for p in m.PANELS], list(range(1, 10)))
        self.assertEqual([r["n"] for r in m.ALSO], list(range(10, 32)))
        heroes = [p for p in m.PANELS if p["why"].strip()]
        self.assertEqual([p["n"] for p in heroes], [1, 2, 3])
        for r in m.ALSO:
            want = "TODAY" if r["n"] <= 19 else "UPDATE"
            self.assertEqual(r["peg"], want, f"ALSO {r['n']} block peg")

    def test_t05_panel_order_and_scenes(self):
        scenes = [p["scene"] for p in self.mod.PANELS]
        self.assertEqual(scenes, ["kyiv-hero", "climate-gauge",
                                  "delhi-bars", "kim-train",
                                  "nepal-flood", "riyadh-tower",
                                  "huang-chip", "clipper-earth",
                                  "gaza-tents"])
        for p in self.mod.PANELS[0:3]:
            self.assertTrue(p["why"].strip(), f"hero {p['n']} WHY empty")
        for p in self.mod.PANELS[3:]:
            self.assertEqual(p["why"], "", f"panel {p['n']} WHY must be empty")

    # -- T06 regions --------------------------------------------------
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

    def test_t06_panel_regions_cover_six(self):
        self.assertEqual({p["region"] for p in self.mod.PANELS},
                         PANEL_REGIONS_V12)

    # -- T07 pegs and day tokens ---------------------------------------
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

    def test_t07_update_panels_name_thu_development_or_wed(self):
        for p in self.mod.PANELS:
            if p["peg"] == "UPDATE":
                self.assertTrue(
                    "Thu" in p["head"] or "Thu" in p["facts"]
                    or "Wed" in p["head"],
                    f"UPDATE panel {p['n']} names no Thu development/Wed")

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

    def test_t09_claim_rows_attribute_in_headline(self):
        for r in self.mod.ALSO:
            if r["chip"] == "CLAIM":
                self.assertIn("says", r["head"], f"ALSO {r['n']} CLAIM")
        for p in self.mod.PANELS:
            if p["chip"] == "CLAIM":
                self.assertIn("says", p["head"], f"panel {p['n']} CLAIM")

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

    def test_t10_huang_headline_chip_computers(self):
        self.assertIn("chip computers", self._panel(7)["head"])

    # -- T11 locked rows (new numbering) ----------------------------------
    def test_t11_row19_sindarov_score_named(self):
        row = self._also(19)
        self.assertEqual(row["head"], "Game 8 draw Thu; Sindarov 5-3")

    def test_t11_row22_mauritania_wed_reported(self):
        row = self._also(22)
        self.assertEqual(row["src"], "IOM")
        self.assertEqual(row["chip"], "REPORTED")
        self.assertTrue(row["head"].startswith("Wed:"))
        self.assertIn("feared", row["head"])
        self.assertIn("28 Nov", row["head"])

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
                  self.mod.SUBLINE]
        for t in texts:
            for bad in ("TODO", "Lorem", "XXX", "TBD"):
                self.assertNotIn(bad, t)

    # -- T32 font floors (replaces T15) ------------------------------------
    def test_t32_font_size_floors_v12(self):
        m = self.mod
        floors = {
            "SIZE_DATE": 50, "SIZE_SUBLINE": 13.5,
            "SIZE_MASTHEAD_BADGE": 13, "SIZE_NUM": 25,
            "SIZE_STRIP_TITLE": 12, "SIZE_STAT_LABEL": 11,
            "SIZE_STAT_SRC": 10.5, "SIZE_KICKER": 12,
            "SIZE_HERO_HEAD": 27, "SIZE_PANEL_HEAD": 22,
            "SIZE_FACT_HERO": 15, "SIZE_FACT": 14.5,
            "SIZE_WHY": 14, "SIZE_BADGE": 20,
            "SIZE_PANEL_FOOTER": 11.5, "SIZE_ALSO_LEAD": 13,
            "SIZE_ALSO_HEAD": 13.5, "SIZE_ALSO_TAIL": 11.5,
            "SIZE_TIMELINE": 13, "SIZE_DATECHECK": 13.5,
            "SIZE_LEGEND": 12.5, "SIZE_REGION_LINE": 11,
            "SIZE_PIN": 11.5, "SIZE_MAP_TITLE": 12.5,
            "SIZE_MAP_NOTE": 11, "SIZE_CHART_LABEL": 11,
        }
        for name, floor in floors.items():
            self.assertGreaterEqual(getattr(m, name), floor, name)
        self.assertEqual(len([p for p in m.PANELS if p["why"]]), 3,
                         "exactly 3 heroes carry WHY")
        self.assertGreaterEqual(m.ALSO_PITCH_COL1, 30)
        self.assertGreaterEqual(m.ALSO_PITCH_COL23, 35)

    # -- T33 space between panels -------------------------------------------
    def test_t33_gutter_pad_card_text_widths(self):
        m = self.mod
        self.assertGreaterEqual(m.GUTTER_Y, 10)
        self.assertGreaterEqual(m.GUTTER_X, 10)
        self.assertGreaterEqual(m.PAD, 12)
        self.assertEqual(m.CARD_W, 324)
        self.assertEqual(m.TEXT_W, 300)
        self.assertEqual(m.CARD_W - 2 * m.PAD, m.TEXT_W)
        self.assertEqual(m.CARD_X, [16, 350, 684])
        self.assertEqual(16 + 3 * m.CARD_W + 2 * m.GUTTER_X, 1008)

    # -- T34 one-line strip ---------------------------------------------------
    def test_t34_strip_one_line_timeline_and_region_relocated(self):
        m = self.mod
        self.assertLessEqual(m.STRIP_H, 52)
        self.assertEqual(m.STRIP_H, 48)
        self.assertEqual(len(m.STATS), 5)
        src = (ROOT / "render.py").read_text()
        strip_fn = src.split("def draw_strip")[1].split("def ")[0]
        self.assertNotIn("TIMELINE", strip_fn,
                         "timeline must leave the top strip")
        self.assertNotIn("REGION_LINE", strip_fn,
                         "region counts must leave the top strip")
        frg = self._font(m.SANS_B, m.SIZE_REGION_LINE)
        self.assertLessEqual(m.text_w(self.draw, m.REGION_LINE, frg), 712)
        ftl = self._font(m.SANS_SB, m.SIZE_TIMELINE)
        self.assertLessEqual(m.text_w(self.draw, m.TIMELINE, ftl),
                             m.BOTTOM_TEXT_W)

    # -- T35 ALSO two-line entries ----------------------------------------------
    def _also_lead_tail(self, r):
        m = self.mod
        lead = f"{r['n']} {r['place']}"
        lead_w = m.text_w(self.draw, lead,
                          self._font(m.SANS_B, m.SIZE_ALSO_LEAD))
        tail_w = m.text_w(self.draw, r["src"],
                          self._font(m.SANS_SB, m.SIZE_ALSO_TAIL))
        if r["chip"] != "CONFIRMED":
            tail_w += m.text_w(self.draw, " " + r["chip"],
                               self._font(m.SANS_B, m.SIZE_ALSO_TAIL))
        return lead_w, tail_w

    def test_t35_also_two_line_entries_fit_measured(self):
        m = self.mod
        self.assertEqual(m.ALSO_COL_W, [238, 237, 237])
        self.assertEqual(m.ALSO_COL_X, [276, 524, 771])
        self.assertEqual(16 + m.MAP_W + 12 + 238 + 10 + 237 + 10 + 237,
                         1008)
        cols = {0: list(range(10, 18)), 1: list(range(18, 25)),
                2: list(range(25, 32))}
        for idx, nums in cols.items():
            self.assertEqual([r["n"] for r in m.ALSO
                              if m.also_column(r["n"]) == idx], nums)
        fhead = self._font(m.SANS_SB, m.SIZE_ALSO_HEAD)
        for r in m.ALSO:
            col_w = m.ALSO_COL_W[m.also_column(r["n"])]
            lead_w, tail_w = self._also_lead_tail(r)
            self.assertLessEqual(lead_w + 8 + tail_w, col_w,
                                 f"ALSO {r['n']} lead+tail overflows")
            lines = m.wrap_strict(self.draw, r["head"], fhead, col_w, 1)
            self.assertEqual(len(lines), 1, f"ALSO {r['n']} head wraps")
        self.assertEqual(m.ALSO_HEAD_DY, 14)
        for idx, pitch in ((0, m.ALSO_PITCH_COL1),
                           (1, m.ALSO_PITCH_COL23),
                           (2, m.ALSO_PITCH_COL23)):
            count = len(cols[idx])
            last_y = m.ALSO_ENTRY_DY0 + (count - 1) * pitch
            box = self._ink((0, last_y + m.ALSO_HEAD_DY),
                            "Wed landing; Bukele: sites held Thu", fhead)
            self.assertLessEqual(box[3], m.MAP_H,
                                 f"col {idx} last entry ink clipped")
            gap_box = self._ink((0, m.ALSO_ENTRY_DY0 + pitch),
                                "10 SEOUL",
                                self._font(m.SANS_B, m.SIZE_ALSO_LEAD))
            first_head = self._ink(
                (0, m.ALSO_ENTRY_DY0 + m.ALSO_HEAD_DY),
                "Wed landing; Bukele: sites held Thu", fhead)
            self.assertGreaterEqual(gap_box[1] - first_head[3], 2,
                                    f"col {idx} entry ink gap < 2px")

    # -- T36 word budgets (replaces T13) -----------------------------------------
    def test_t36_word_budgets_v12(self):
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(p["head"]), 34, f"hero {p['n']} head")
            self.assertLessEqual(len(p["facts"]), 64, f"hero {p['n']} facts")
            self.assertLessEqual(len(p["why"]), 46, f"hero {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(p["head"]), 34, f"panel {p['n']} head")
            self.assertLessEqual(len(p["facts"]), 56, f"panel {p['n']} facts")
        for r in m.ALSO:
            self.assertLessEqual(len(r["head"]), 35, f"ALSO {r['n']} head")

    # -- T37 pins = panels (replaces T22) ------------------------------------------
    def test_t37_pins_one_to_nine_spaced(self):
        m = self.mod
        self.assertEqual(sorted(m.PINS.keys()), list(range(1, 10)))
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PINS[8][:2], (0.40, 0.55))
        self.assertEqual(m.PINS[3][1], 0.63)
        self.assertEqual(m.PIN_R, 11)
        self.assertEqual((m.MAP_INNER_W, m.MAP_INNER_H), (220, 176))
        geo = {n: (fx * m.MAP_INNER_W, fy * m.MAP_INNER_H)
               for n, (fx, fy, kind) in m.PINS.items() if kind == "geo"}
        self.assertEqual(len(geo), 8)
        nums = sorted(geo)
        for i, a in enumerate(nums):
            for b in nums[i + 1:]:
                dx = geo[a][0] - geo[b][0]
                dy = geo[a][1] - geo[b][1]
                dist = (dx * dx + dy * dy) ** 0.5
                self.assertGreaterEqual(
                    dist, 24, f"pins {a}-{b} only {dist:.2f}px apart")
        for n, (cx, cy) in geo.items():
            self.assertGreaterEqual(cx, 12, f"pin {n} left edge")
            self.assertGreaterEqual(cy, 12, f"pin {n} top edge")
            self.assertLessEqual(cx, m.MAP_INNER_W - 12, f"pin {n} right")
            self.assertLessEqual(cy, m.MAP_INNER_H - 12, f"pin {n} bottom")
        self.assertIn("Pins 1–9", m.MAP_NOTE1)
        self.assertIn("8 = Clipper", m.MAP_NOTE1)

    # -- T38 badges + chrome ---------------------------------------------------------
    def test_t38_badges_labelled_and_no_navy_card_bar(self):
        m = self.mod
        want = {1: "5 DEAD", 2: "+2.05°", 3: "177–65", 4: "VISIT ENDS",
                5: "3,915 DECLARED", 6: "4 HURT", 7: "CHIPS",
                8: "20:14 UTC", 9: "20,000+ TENTS"}
        f_badge = self._font(m.SANS_B, m.SIZE_BADGE)
        for p in m.PANELS:
            self.assertEqual(p["badge"], want[p["n"]],
                             f"panel {p['n']} badge")
            pill_w = m.text_w(self.draw, p["badge"], f_badge) + 20
            self.assertLessEqual(pill_w, 190, f"badge {p['n']} pill")
            self.assertLessEqual(pill_w, m.BADGE_PILL_MAX_W)
        img = m.render()
        for (x, y) in [(m.CARD_X[0], m.HERO_Y), (m.CARD_X[1], m.MED1_Y)]:
            row = [img.getpixel((x + dx, y + 2)) for dx in range(m.CARD_W)]
            navy_frac = sum(1 for px in row if px == m.NAVY) / len(row)
            self.assertLess(navy_frac, 0.9,
                            "card top row is a solid navy bar")
        for p in m.PANELS:
            pill_text = f"{p['src']} · {p['chip']}"
            w = 10 + 4 + m.text_w(
                self.draw, p["src"] + " · ",
                self._font(m.SANS_SB, m.SIZE_PANEL_FOOTER)) + m.text_w(
                self.draw, p["chip"],
                self._font(m.SANS_B, m.SIZE_PANEL_FOOTER)) + 16
            self.assertLessEqual(w, 300, f"panel {p['n']} pil {pill_text}")
        hero_pil = img.getpixel((m.CARD_X[0] + m.PAD + 2,
                                 m.HERO_Y + m.HERO_PIL_Y + 8))
        self.assertEqual(hero_pil, m.CREAM, "hero source pil missing")

    # -- T39 scenes (replaces T21) ------------------------------------------------------
    def test_t39_scenes_simple_strong_bright(self):
        m = self.mod
        keys = [p["scene"] for p in m.PANELS]
        self.assertEqual(len(set(keys)), 9)
        self.assertEqual(set(m.SCENE_SPECS.keys()), set(keys))
        for key, elements in m.SCENE_SPECS.items():
            self.assertGreaterEqual(len(elements), 3, f"scene {key}")
            self.assertLessEqual(len(elements), 5, f"scene {key}")
            widest = 0
            for kind, a, b in elements:
                if kind == "shape":
                    self.assertGreaterEqual(a, 36, f"{key} shape w {a}")
                    self.assertGreaterEqual(b, 18, f"{key} shape h {b}")
                    widest = max(widest, a)
                else:
                    self.assertEqual(kind, "stroke")
                    self.assertGreaterEqual(a, 4, f"{key} stroke {a}")
                    self.assertGreaterEqual(b, 24, f"{key} stroke len {b}")
                    widest = max(widest, b)
            self.assertGreaterEqual(widest, 180, f"{key} silhouette")
        self.assertEqual((m.TEXT_W, m.HERO_SCENE_H), (300, 40))
        self.assertEqual((m.TEXT_W, m.MED_SCENE_H), (300, 35))
        img = m.render()
        bright = 0
        positions = [(m.CARD_X[i], m.HERO_Y, m.HERO_SCENE_DY,
                      m.HERO_SCENE_H) for i in range(3)] + \
                    [(m.CARD_X[i], m.MED1_Y, m.MED_SCENE_DY,
                      m.MED_SCENE_H) for i in range(3)] + \
                    [(m.CARD_X[i], m.MED2_Y, m.MED_SCENE_DY,
                      m.MED_SCENE_H) for i in range(3)]
        for (x, y, dy, h) in positions:
            total = 0
            count = 0
            for yy in range(y + dy, y + dy + h, 2):
                for xx in range(x + m.PAD, x + m.PAD + m.TEXT_W, 2):
                    total += sum(img.getpixel((xx, yy))) / 3
                    count += 1
            if total / count >= 100:
                bright += 1
        self.assertGreaterEqual(bright, 8,
                                f"only {bright}/9 scenes bright")

    # -- T40 pixel budget (replaces T23) --------------------------------------------------
    def test_t40_pixel_budget_and_internal_offsets(self):
        m = self.mod
        zones = (m.MASTHEAD_H + m.STRIP_H + m.HERO_H + m.MED_H
                 + m.MED_H + m.MAP_H + m.BOTTOM_H)
        gaps = 4 * m.GUTTER_Y + m.GUTTER_BOTTOM
        self.assertEqual(zones, 978)
        self.assertEqual(gaps, 46)
        self.assertEqual(zones + gaps, 1024)
        self.assertEqual((m.MASTHEAD_H, m.STRIP_H, m.HERO_H, m.MED_H,
                          m.MAP_H, m.BOTTOM_H),
                         (70, 48, 196, 160, 266, 78))
        self.assertEqual((m.HERO_Y, m.MED1_Y, m.MED2_Y, m.MAP_Y,
                          m.BOTTOM_Y), (128, 334, 504, 674, 946))
        self.assertEqual((m.HERO_SCENE_DY, m.HERO_KICKER_DY,
                          m.HERO_HEAD_DY, m.HERO_HEAD_STEP,
                          m.HERO_FACT_DY, m.HERO_FACT_STEP,
                          m.HERO_WHY_DY, m.HERO_PIL_Y),
                         (4, 44, 56, 31, 120, 18, 156, 176))
        self.assertEqual((m.MED_SCENE_DY, m.MED_KICKER_DY,
                          m.MED_HEAD_DY, m.MED_HEAD_STEP,
                          m.MED_FACT_DY, m.MED_FACT_STEP, m.MED_PIL_Y),
                         (6, 41, 53, 25, 105, 17, 142))
        self.assertLessEqual(m.HERO_PIL_Y + 16 + 4, m.HERO_H)
        self.assertLessEqual(m.MED_PIL_Y + 16 + 2, m.MED_H)

    # -- T41 title (replaces T26) ------------------------------------------------------------
    def test_t41_submit_title_exact_v12(self):
        want = ("31 stories · 10 regions · 9 panels · Kyiv 5 Thu · "
                "Nov +2.05°C · Delhi 177–65 · date-checked 3 Dec 2026")
        self.assertEqual(self.mod.TITLE, want)
        self.assertEqual(len(self.mod.TITLE), 102)

    # -- T42 down-panel rows + wording restorations ----------------------------------------------
    def test_t42_down_panel_rows_and_restorations(self):
        haiti = self._also(20)
        self.assertEqual(haiti["place"], "HAITI")
        self.assertEqual(haiti["region"], "LATAM")
        self.assertEqual(haiti["chip"], "REPORTED")
        self.assertEqual(haiti["head"],
                         "Wed landing; Bukele: sites held Thu")
        for token in ("Bukele", "Wed", "Thu"):
            self.assertIn(token, haiti["head"])
        ecs = self._also(21)
        self.assertEqual(ecs["place"], "EAST CHINA SEA")
        self.assertEqual(ecs["chip"], "CONFIRMED")
        self.assertIn("Wed", ecs["head"])
        self.assertIn("Thu", ecs["head"])
        self.assertIn("Aug", self._panel(5)["head"])
        self.assertIn("Senate", self._panel(7)["facts"])
        self.assertIn("arrival", self._panel(8)["facts"])
        self.assertEqual(self._panel(4)["head"],
                         "Kim's China visit ends Thu")
        self.assertEqual(self._panel(6)["head"],
                         "Houthi debris hits tower Thu")
        self.assertEqual(self._panel(6)["badge"], "4 HURT")
        self.assertIn("22:59 GMT Wed", self.mod.TIMELINE)

    # -- T43 masthead ink ---------------------------------------------------------------------------
    def test_t43_masthead_ink_locked(self):
        m = self.mod
        self.assertEqual(m.DATE_DY, -13)
        self.assertEqual(m.SUBLINE_DY, 48)
        box = self._ink((16, m.DATE_DY), m.DATE_TEXT,
                        self._font(m.SERIF_B, m.SIZE_DATE))
        self.assertGreaterEqual(box[1], 0)
        self.assertLessEqual(box[3], 49 + 1, f"date ink {box}")
        self.assertLess(box[2], m.BADGE_X0)
        self.assertLessEqual(box[2] - box[0], 790)
        sbox = self._ink((16, m.SUBLINE_DY), m.SUBLINE,
                         self._font(m.SANS_SB, m.SIZE_SUBLINE))
        self.assertLessEqual(sbox[3], 66 + 1, f"subline ink {sbox}")
        self.assertGreater(sbox[1], box[3], "subline overlaps date ink")
        self.assertLessEqual(sbox[2] - sbox[0], 790)
        self.assertEqual((m.BADGE_X0, m.BADGE_X1, m.BADGE_Y0, m.BADGE_Y1),
                         (818, 1008, 10, 54))
        for line, cy in zip(m.MASTHEAD_BADGE_LINES,
                            (m.BADGE_LINE1_Y, m.BADGE_LINE2_Y)):
            b = self._ink((0, 0), line,
                          self._font(m.SANS_B, m.SIZE_MASTHEAD_BADGE))
            self.assertLessEqual(b[2] - b[0], 190, f"badge line {line}")
            self.assertGreater(cy + b[1] - 0, m.BADGE_Y0)
        self.assertEqual(m.MASTHEAD_RULE_Y, 68)

    # -- T44 strip cells --------------------------------------------------------------------------------
    def test_t44_strip_cells_locked(self):
        m = self.mod
        self.assertEqual([(s["x"], s["w"]) for s in m.STATS],
                         [(150, 84), (319, 109), (513, 84),
                          (682, 95), (862, 120)])
        fnum = self._font(m.SANS_B, m.SIZE_NUM)
        flab = self._font(m.SANS_B, m.SIZE_STAT_LABEL)
        fsrc = self._font(m.SANS_SB, m.SIZE_STAT_SRC)
        for s in m.STATS:
            need = max(m.text_w(self.draw, s["num"], fnum),
                       m.text_w(self.draw, s["label"], flab),
                       m.text_w(self.draw, s["src"], fsrc))
            self.assertLessEqual(need, s["w"],
                                 f"stat {s['num']} needs {need:.0f}px")
        self.assertEqual((m.STAT_NUM_DY, m.STAT_LABEL_DY, m.STAT_SRC_DY),
                         (-6, 20, 31))
        nbox = self._ink((0, m.STAT_NUM_DY), "5", fnum)
        lbox = self._ink((0, m.STAT_LABEL_DY), "KYIV DEAD THU", flab)
        sbox = self._ink((0, m.STAT_SRC_DY), "REUTERS", fsrc)
        self.assertLessEqual(nbox[3], lbox[1], "num ink overlaps label")
        self.assertLessEqual(lbox[3], sbox[1], "label ink overlaps src")
        self.assertLessEqual(sbox[3], 48, "src ink past strip")

    # -- T45 kicker ---------------------------------------------------------------------------------------
    def test_t45_kicker_fits_and_peg_matches(self):
        m = self.mod
        fk = self._font(m.SANS_B, m.SIZE_KICKER)
        for p in m.PANELS:
            left = f"{p['n']} {p['region']}·{p['place']}"
            w = m.text_w(self.draw, left, fk) + 8 + \
                m.text_w(self.draw, p["peg"], fk)
            self.assertLessEqual(w, 300, f"kicker {p['n']} {w:.0f}px")
            self.assertIn(p["peg"], ("TODAY", "UPDATE"))
        kbox = self._ink((0, m.HERO_KICKER_DY), "1 EUROPE·KYIV", fk)
        hbox = self._ink((0, m.HERO_HEAD_DY), "Kyiv strikes",
                         self._font(m.SERIF_B, m.SIZE_HERO_HEAD))
        self.assertGreaterEqual(hbox[1] - kbox[3], 3)
        kbox2 = self._ink((0, m.MED_KICKER_DY), "7 N.AMERICA·WASHINGTON",
                          fk)
        hbox2 = self._ink((0, m.MED_HEAD_DY), "Huang Thu",
                          self._font(m.SERIF_B, m.SIZE_PANEL_HEAD))
        self.assertGreaterEqual(hbox2[1] - kbox2[3], 3)

    # -- T46 bottom strip -----------------------------------------------------------------------------------
    def test_t46_bottom_strip_locked(self):
        m = self.mod
        # Offsets shifted from the Session B draft (0, 16/31,
        # 47/62): descender-inclusive ink is 13-14px tall, so
        # uniform >=3px gaps would need 83px in the 78px zone;
        # these give every gap >=2px with no clipped ink.
        self.assertEqual(m.TIMELINE_DY, -3)
        self.assertEqual(m.DATECHECK_DYS, (13, 30))
        self.assertEqual(m.LEGEND_DYS, (46, 61))
        self.assertEqual(m.BOTTOM_TEXT_W, 968)
        self.assertEqual(m.BOTTOM_TEXT_X, 28)
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        lines = m.wrap_strict(self.draw, m.DATE_CHECK, fdc,
                              m.BOTTOM_TEXT_W, 2)
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertLessEqual(m.text_w(self.draw, line, fdc), 968)
        self.assertEqual(
            m.LEGEND1,
            "No mark = CONFIRMED (2+ outlets) · REPORTED = attributed · "
            "CLAIM = unverified · TODAY = Thu 3 Dec 2026 · "
            "UPDATE = older story, Thu step named.")
        self.assertEqual(
            m.LEGEND2,
            "Sources per story (Reuters · AP · BBC · NASA · IOM · "
            "UN News · ABS + others) · Pins 1–9 = panels · "
            "Scenes drawn, not photos.")
        fl = self._font(m.SANS_R, m.SIZE_LEGEND)
        for line in (m.LEGEND1, m.LEGEND2):
            self.assertLessEqual(m.text_w(self.draw, line, fl), 968)
        boxes = [
            self._ink((0, m.TIMELINE_DY), m.TIMELINE,
                      self._font(m.SANS_SB, m.SIZE_TIMELINE)),
            self._ink((0, m.DATECHECK_DYS[0]), lines[0], fdc),
            self._ink((0, m.DATECHECK_DYS[1]), lines[1], fdc),
            self._ink((0, m.LEGEND_DYS[0]), m.LEGEND1, fl),
            self._ink((0, m.LEGEND_DYS[1]), m.LEGEND2, fl),
        ]
        for a, b in zip(boxes, boxes[1:]):
            self.assertGreaterEqual(b[1] - a[3], 2,
                                    f"bottom ink gap {a} -> {b}")
        self.assertLessEqual(boxes[-1][3], 78)
        self.assertLessEqual(m.BOTTOM_Y + boxes[-1][3], 1024)

    # -- T47/T18-T20 honest charts ------------------------------------------------------
    def test_t18_climate_gauge_geometry_v12(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual(g["threshold"], 2.00)
        self.assertEqual(g["value"], 2.05)
        self.assertEqual(g["scale_max"], 2.5)
        self.assertEqual(g["plot_w"], 200)
        self.assertEqual(g["value_label"], "+2.05°C")
        self.assertEqual(g["threshold_label"], "2.00 threshold")
        self.assertEqual(g["baseline_label"], "°C vs 1850–1900")
        self.assertEqual(g["zero_label"], "0")
        self.assertEqual(g["max_label"], "2.5")
        with self.assertRaises(ValueError):
            m.gauge_x(2.6, 200, 2.5)
        with self.assertRaises(ValueError):
            m.gauge_x(-0.1, 200, 2.5)

    def test_t19_delhi_bars_proportional_v12(self):
        m = self.mod
        chart = m.DELHI_CHART
        self.assertEqual(chart["values"], (177, 65))
        self.assertEqual(chart["plot_w"], 190)
        self.assertEqual(chart["labels"], ("177", "65"))
        with self.assertRaises(ValueError):
            m.bar_w(-5, 177, 190)

    def test_t20_nepal_bar_sum_proportional_v12(self):
        m = self.mod
        bar = m.NEPAL_BAR
        self.assertEqual(bar["parts"], (3292, 623))
        self.assertEqual(3292 + 623, 3915)
        self.assertEqual(bar["total"], 3915)
        self.assertEqual(bar["plot_w"], 284)
        self.assertEqual(bar["labels"], ("3,292", "623"))
        with self.assertRaises(ValueError):
            m.segment_widths((3292, -1), 284)
        with self.assertRaises(ValueError):
            m.validate_chart_labels(("", "65"))

    def test_t47_chart_geometry_locked_positions(self):
        m = self.mod
        self.assertAlmostEqual(m.gauge_x(2.00, 200, 2.5), 160, delta=1)
        self.assertAlmostEqual(m.gauge_x(2.05, 200, 2.5), 164, delta=1)
        self.assertEqual(m.bar_w(177, 177, 190), 190)
        self.assertAlmostEqual(m.bar_w(65, 177, 190), 70, delta=1)
        widths = m.segment_widths((3292, 623), 284)
        self.assertAlmostEqual(widths[0], 239, delta=1)
        self.assertAlmostEqual(widths[1], 45, delta=1)
        self.assertAlmostEqual(sum(widths), 284, delta=1)
        fseg = self._font(m.SANS_B, m.SIZE_CHART_LABEL)
        self.assertGreaterEqual(widths[1],
                                m.text_w(self.draw, "623", fseg))
        self.assertGreaterEqual(widths[0],
                                m.text_w(self.draw, "3,292", fseg))

    # -- T48 one-line centering --------------------------------------------------------------
    def test_t48_one_line_centering_offsets(self):
        m = self.mod
        self.assertEqual(m.HEAD_1LINE_OFFSET, 12)
        self.assertEqual(m.FACT_1LINE_OFFSET, 8)
        src = (ROOT / "render.py").read_text()
        card_fn = src.split("def draw_card")[1].split("def ")[0]
        self.assertIn("HEAD_1LINE_OFFSET", card_fn)
        self.assertIn("FACT_1LINE_OFFSET", card_fn)
        kim = self._panel(4)
        self.assertEqual(len(m.wrap_strict(
            self.draw, kim["head"],
            self._font(m.SERIF_B, m.SIZE_PANEL_HEAD), m.TEXT_W, 2)), 1)
        riyadh = self._panel(6)
        self.assertEqual(len(m.wrap_strict(
            self.draw, riyadh["facts"],
            self._font(m.SANS_SB, m.SIZE_FACT), m.TEXT_W, 2)), 1)

    # -- T14/T49 number allowlist ----------------------------------------------------------------
    def _printed_texts(self):
        m = self.mod
        texts = [m.DATE_TEXT, m.SUBLINE, m.TIMELINE, m.REGION_LINE,
                 m.DATE_CHECK, m.LEGEND1, m.LEGEND2, m.MAP_TITLE,
                 m.MAP_NOTE1, m.MAP_BADGE_TEXT, m.ALSO_HEADER, m.ALSO_NOTE]
        texts += list(m.MASTHEAD_BADGE_LINES)
        texts += list(m.STRIP_TITLE_LINES)
        for s in m.STATS:
            texts += [s["num"], s["label"], s["src"]]
        for p in m.PANELS:
            texts += [p["head"], p["facts"], p["why"], p["badge"],
                      f"{p['region']}·{p['place']} {p['peg']}",
                      f"{p['src']} {p['chip']}"]
        texts += list(m.CHART_TEXTS)
        return texts

    def test_t14_every_number_allowlisted_with_source(self):
        m = self.mod
        allowed = m.NUMBER_SOURCES
        for text in self._printed_texts():
            for num in extract_numbers(text):
                self.assertIn(num, allowed,
                              f"number {num} in {text!r} not allowlisted")
                self.assertTrue(allowed[num],
                                f"number {num} has no source note")
        for r in m.ALSO:
            lead = f"{r['n']} {r['place']}"
            tail = r["src"] + ("" if r["chip"] == "CONFIRMED"
                               else f" {r['chip']}")
            toks = extract_numbers(lead)
            self.assertEqual(toks[0], str(r["n"]),
                             f"ALSO {r['n']} ordinal token")
            for num in extract_numbers(r["head"]) + extract_numbers(tail):
                self.assertIn(num, allowed,
                              f"number {num} in ALSO {r['n']}")
        for p in m.PANELS:
            toks = extract_numbers(f"{p['n']} {p['region']}·{p['place']}")
            self.assertEqual(toks, [str(p["n"])],
                             f"panel {p['n']} kicker ordinal")

    def test_t49_number_sources_v12_keys_and_notes(self):
        m = self.mod
        for key in ("19", "2029", "850", "0", "2.5", "2.00", "10", "20"):
            self.assertIn(key, m.NUMBER_SOURCES, f"missing key {key}")
            self.assertTrue(m.NUMBER_SOURCES[key])
        for key in ("12", "21", "22"):
            self.assertNotIn(key, m.NUMBER_SOURCES,
                             f"v11 structural key {key} must be gone")
        self.assertNotIn("Y-9", m.NUMBER_SOURCES["2"])
        self.assertNotIn("H-6", m.NUMBER_SOURCES["6"])
        self.assertIn("Game 9", m.NUMBER_SOURCES["9"])
        self.assertIn("Pins 1-9", m.NUMBER_SOURCES["9"])
        self.assertIn("11", m.NUMBER_SOURCES["11"])
        printed = [tok for t in self._printed_texts()
                   for tok in extract_numbers(t)]
        for r in m.ALSO:
            printed += extract_numbers(r["head"])
        self.assertNotIn("850", printed, "850 is sourced but never printed")
        self.assertIn("1850", printed)

    def test_t14_number_extraction_examples(self):
        self.assertEqual(
            extract_numbers("20,000+ tents, 3,915 declared"),
            ["20000", "3915"])
        self.assertEqual(extract_numbers("+2.05°C"), ["2.05"])
        self.assertEqual(extract_numbers("01:59"), ["01:59"])
        for num in ("20000", "3915", "2.05", "01:59"):
            self.assertIn(num, self.mod.NUMBER_SOURCES)

    # -- T16 measured fits + wrap_strict hard failures -------------------------------------------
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

    def test_t16_panel_text_fits_measured(self):
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_HERO_HEAD),
                m.TEXT_W, 2)), 2, f"hero {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"],
                self._font(m.SANS_SB, m.SIZE_FACT_HERO),
                m.TEXT_W, 2)), 2, f"hero {p['n']} facts")
            self.assertEqual(len(m.wrap_strict(
                self.draw, p["why"], self._font(m.SANS_SB, m.SIZE_WHY),
                m.TEXT_W, 1)), 1, f"hero {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_PANEL_HEAD),
                m.TEXT_W, 2)), 2, f"panel {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"], self._font(m.SANS_SB, m.SIZE_FACT),
                m.TEXT_W, 2)), 2, f"panel {p['n']} facts")

    def test_t16_strip_bottom_masthead_fit_measured(self):
        m = self.mod
        fdate = self._font(m.SERIF_B, m.SIZE_DATE)
        self.assertLess(m.text_w(self.draw, m.DATE_TEXT, fdate),
                        m.BADGE_X0 - 16)
        fsub = self._font(m.SANS_SB, m.SIZE_SUBLINE)
        self.assertLessEqual(m.text_w(self.draw, m.SUBLINE, fsub), 790)
        fmap = self._font(m.SANS_SB, m.SIZE_MAP_NOTE)
        self.assertLessEqual(m.text_w(self.draw, m.MAP_NOTE1, fmap), 220)
        self.assertLessEqual(
            m.text_w(self.draw, m.MAP_BADGE_TEXT, fmap), 202)
        fh = self._font(m.SANS_B, 13)
        fn = self._font(m.SANS_B, m.SIZE_ALSO_TAIL)
        self.assertLessEqual(
            m.text_w(self.draw, m.ALSO_HEADER, fh) + 8
            + m.text_w(self.draw, m.ALSO_NOTE, fn), 712)

    # -- T17 ink never clipped or overlapping ------------------------------------------------------
    def test_t17_card_ink_gaps_and_bounds(self):
        m = self.mod
        kbox = self._ink((0, m.HERO_KICKER_DY), "1 EUROPE·KYIV",
                         self._font(m.SANS_B, m.SIZE_KICKER))
        h1 = self._ink((0, m.HERO_HEAD_DY), "Kyiv strikes kill 5",
                       self._font(m.SERIF_B, m.SIZE_HERO_HEAD))
        h2 = self._ink((0, m.HERO_HEAD_DY + m.HERO_HEAD_STEP),
                       "Thu; 36 hurt",
                       self._font(m.SERIF_B, m.SIZE_HERO_HEAD))
        f1 = self._ink((0, m.HERO_FACT_DY), "City: Oasis mall",
                       self._font(m.SANS_SB, m.SIZE_FACT_HERO))
        f2 = self._ink((0, m.HERO_FACT_DY + m.HERO_FACT_STEP),
                       "Region: 1 dead",
                       self._font(m.SANS_SB, m.SIZE_FACT_HERO))
        wbox = self._ink((0, m.HERO_WHY_DY), "Third straight day",
                         self._font(m.SANS_SB, m.SIZE_WHY))
        pbox = self._ink((0, m.HERO_PIL_TEXT_DY), "Reuters CONFIRMED",
                         self._font(m.SANS_B, m.SIZE_PANEL_FOOTER))
        boxes = [kbox, h1, h2, f1, f2, wbox, pbox]
        for a, b in zip(boxes, boxes[1:]):
            self.assertGreaterEqual(b[1] - a[3], 0,
                                    f"hero ink overlap {a} -> {b}")
        self.assertGreaterEqual(wbox[1] - f2[3], 2, "fact->WHY gap")
        self.assertGreaterEqual(pbox[1] - wbox[3], 2, "WHY->pil gap")
        self.assertLessEqual(pbox[3], m.HERO_PIL_Y + 16)
        self.assertLessEqual(pbox[3], m.HERO_H)
        mk = self._ink((0, m.MED_KICKER_DY), "4 E.ASIA·TIANJIN",
                       self._font(m.SANS_B, m.SIZE_KICKER))
        mh = self._ink((0, m.MED_HEAD_DY), "Kim's China visit",
                       self._font(m.SERIF_B, m.SIZE_PANEL_HEAD))
        mf = self._ink((0, m.MED_FACT_DY), "Mao Ning Thu",
                       self._font(m.SANS_SB, m.SIZE_FACT))
        mp = self._ink((0, m.MED_PIL_TEXT_DY), "Reuters CONFIRMED",
                       self._font(m.SANS_B, m.SIZE_PANEL_FOOTER))
        for a, b in zip([mk, mh, mf, mp], [mh, mf, mp]):
            self.assertGreaterEqual(b[1] - a[3], 0,
                                    f"medium ink overlap {a} -> {b}")
        self.assertLessEqual(mp[3], m.MED_PIL_Y + 16)
        self.assertLessEqual(mp[3], m.MED_H)

    # -- T24/T25 edge cases ----------------------------------------------------------------------------
    def test_t24_unknown_scene_grey_no_crash(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (240, 80))
        d = ImageDraw.Draw(img)
        self.mod.draw_scene(d, "no-such-scene", 4, 4, 232, 72)
        self.assertEqual(img.getpixel((60, 40)), self.mod.GREY)

    def test_t25_missing_head_key_fails_hard(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (340, 210))
        d = ImageDraw.Draw(img)
        broken = dict(self.mod.PANELS[0])
        del broken["head"]
        with self.assertRaises(KeyError):
            self.mod.draw_card(d, broken, 0, 0, "hero")

    # -- T50 visual sheet statistics (human naming in build log) ----------------------------------------
    def test_t50_downscale_sheet_scene_contrast(self):
        m = self.mod
        img = m.render()
        for width in (768, 480, 300):
            small = img.resize((width, width))
            self.assertEqual(small.size, (width, width))
        scale = 300 / 1024
        positions = [(m.CARD_X[i], m.HERO_Y, m.HERO_SCENE_DY,
                      m.HERO_SCENE_H) for i in range(3)] + \
                    [(m.CARD_X[i], m.MED1_Y, m.MED_SCENE_DY,
                      m.MED_SCENE_H) for i in range(3)] + \
                    [(m.CARD_X[i], m.MED2_Y, m.MED_SCENE_DY,
                      m.MED_SCENE_H) for i in range(3)]
        small = img.resize((300, 300))
        for (x, y, dy, h) in positions:
            x0 = int((x + m.PAD) * scale)
            x1 = int((x + m.PAD + m.TEXT_W) * scale)
            y0 = int((y + dy) * scale)
            y1 = max(y0 + 2, int((y + dy + h) * scale))
            colours = set()
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    colours.add(small.getpixel((xx, yy)))
            self.assertGreaterEqual(len(colours), 3,
                                    "scene crop at 300px is blank")


if __name__ == "__main__":
    unittest.main()
