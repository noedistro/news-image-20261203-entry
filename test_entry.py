#!/usr/bin/env python3
"""Gate + data tests for the news-image-20261203 entry (v10).

Run: python3 -m unittest test_entry -v

ImageGateTest / ProgramTest keep the v8 program gate: whole PNG with
valid CRCs, byte and pixel limits, two byte-identical runs, a mounted
output directory without EBUSY, no rmSync of the output dir, and a
standard-library-only entrypoint.

DataTestV10 encodes PLAN v10 section 7 (Session A + Session B patch
K1-K12): 31 stories (11 panels + 20 ALSO), 10 regions with none over
30%, TODAY 16 / UPDATE 15 with day tokens in every headline, Kyiv's
Wednesday toll isolated to DATE CHECK, every number allowlisted
against freshness-v9 (plus the one new gauge key "2.00"), measured
text overflow as a hard failure, 11 semantic scenes, non-overlapping
map pins, and downscale dimensions. K11 disposition: 34 v9 tests
retained unchanged, 4 updated with written reasons (pin badge/floor,
lead font floor, lead text geometry, strip budgets), 11 new tests
for the v10 renumbering, honest charts, the token-based 850 ban,
scene element sizes, edge cases, and the pixel budget.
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
    def test_entry_exists_and_within_byte_limit(self):
        self.assertTrue(ENTRY.is_file(), "entry.png missing")
        self.assertLessEqual(ENTRY.stat().st_size, MAX_BYTES)

    def test_dimensions_are_1024_square(self):
        data = ENTRY.read_bytes()
        chunks = png_chunks(data)
        self.assertEqual(chunks[0][0], b"IHDR")
        width, height = struct.unpack(">II", chunks[0][1][:8])
        self.assertEqual((width, height), (1024, 1024))
        self.assertLessEqual(width, MAX_SIDE)
        self.assertLessEqual(height, MAX_SIDE)

    def test_png_is_whole_with_valid_crcs(self):
        data = ENTRY.read_bytes()
        chunks = png_chunks(data)
        self.assertEqual(chunks[-1][0], b"IEND")
        self.assertTrue(any(c[0] == b"IDAT" for c in chunks), "no IDAT chunk")
        for ctype, body, crc in chunks:
            self.assertEqual(zlib.crc32(ctype + body) & 0xFFFFFFFF, crc,
                             f"bad CRC in {ctype!r}")

    def test_render_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "again.png"
            subprocess.run(["python3", str(ROOT / "render.py"), str(out)],
                           check=True, capture_output=True, text=True)
            self.assertEqual(sha256(out), sha256(ENTRY))

    def test_file_size_target_reported(self):
        size = ENTRY.stat().st_size
        print(f"\nentry.png size: {size} bytes "
              f"(gate {MAX_BYTES}, v9 target < 91732)")
        self.assertLessEqual(size, MAX_BYTES)
        if size >= 150000:
            print("WARNING: >= 150000 bytes - cut palette/scenes, not fonts")

    def test_downscale_dimensions(self):
        from PIL import Image
        img = Image.open(ENTRY)
        for width in (768, 300):
            small = img.resize((width, width))
            self.assertEqual(small.size, (width, width))


class ProgramTest(unittest.TestCase):
    def run_main(self, out_dir):
        env = dict(os.environ, MAKEFUN_OUTPUT_DIR=str(out_dir))
        return subprocess.run(["node", str(MAIN)], env=env,
                              capture_output=True, text=True, timeout=60)

    def test_two_runs_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            r1 = self.run_main(first)
            r2 = self.run_main(second)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertEqual(sha256(first / "entry.png"), sha256(ENTRY))
            self.assertEqual(sha256(second / "entry.png"), sha256(ENTRY))

    def test_mounted_output_dir_does_not_error(self):
        # The grader mounts /output as a volume; removing the directory
        # itself would fail with EBUSY. Reproduce that mount here.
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

    def test_main_never_removes_output_dir(self):
        source = MAIN.read_text()
        self.assertNotIn("rmSync", source)
        self.assertNotIn("rmdir", source)

    def test_main_imports_only_node_stdlib(self):
        for line in MAIN.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith("import ") and " from " in stripped:
                module = stripped.split(" from ")[1].strip().strip('";')
                self.assertTrue(module.startswith("node:"),
                                f"non-stdlib import: {module}")


EXPECTED_REGIONS = {
    "EUROPE": 2, "E.ASIA": 3, "S.ASIA": 3, "LATAM": 1, "M.EAST": 4,
    "N.AMERICA": 7, "GLOBAL": 4, "AFRICA": 3, "SE.ASIA": 2, "OCEANIA": 2,
}
PANEL_REGIONS = {"EUROPE", "E.ASIA", "S.ASIA", "LATAM", "M.EAST",
                 "N.AMERICA", "GLOBAL"}
DAY_TOKENS = ("Thu", "Wed", "28 Nov", "1-2 Dec", "1–2 Dec")


def extract_numbers(text):
    found = []
    for tok in re.findall(r"\d{1,2}:\d{2}|\d[\d,]*\.\d+|\d[\d,]*", text):
        found.append(tok.replace(",", ""))
    return found


class DataTestV10(unittest.TestCase):
    """PLAN v10 section 7: 31 stories, 11 panels, 20 ALSO, 11 scenes."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_render()
        from PIL import Image, ImageDraw
        cls.draw = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    # -- counts and numbering -------------------------------------------
    def test_counts_31_stories(self):
        self.assertEqual(len(self.mod.PANELS), 11)
        self.assertEqual(len(self.mod.ALSO), 20)
        self.assertEqual(len(self.mod.PANELS) + len(self.mod.ALSO), 31)

    def test_numbering_panels_1_11_also_12_31(self):
        self.assertEqual([p["n"] for p in self.mod.PANELS],
                         list(range(1, 12)))
        self.assertEqual([r["n"] for r in self.mod.ALSO],
                         list(range(12, 32)))

    # -- regions ---------------------------------------------------------
    def test_ten_regions_counts_match_strip(self):
        counts = {}
        for p in self.mod.PANELS:
            counts[p["region"]] = counts.get(p["region"], 0) + 1
        for r in self.mod.ALSO:
            counts[r["region"]] = counts.get(r["region"], 0) + 1
        self.assertEqual(counts, EXPECTED_REGIONS)
        for region, count in EXPECTED_REGIONS.items():
            self.assertIn(f"{region} {count}", self.mod.STRIP_LINE1,
                          f"strip missing {region} {count}")

    def test_no_region_over_30_percent(self):
        total = len(self.mod.PANELS) + len(self.mod.ALSO)
        for region, count in EXPECTED_REGIONS.items():
            self.assertLessEqual(count / total, 0.30,
                                 f"{region} {count}/{total} over 30%")

    def test_panel_regions_cover_seven(self):
        self.assertEqual({p["region"] for p in self.mod.PANELS},
                         PANEL_REGIONS)

    # -- pegs and day tokens ---------------------------------------------
    def test_peg_counts_today16_update15(self):
        pegs = [p["peg"] for p in self.mod.PANELS] + \
               [r["peg"] for r in self.mod.ALSO]
        self.assertEqual(pegs.count("TODAY"), 16)
        self.assertEqual(pegs.count("UPDATE"), 15)

    def test_also_blocks_today_then_update(self):
        for r in self.mod.ALSO:
            want = "TODAY" if r["n"] <= 21 else "UPDATE"
            self.assertEqual(r["peg"], want, f"ALSO {r['n']} block peg")

    def test_every_headline_carries_a_day_token(self):
        for p in self.mod.PANELS:
            self.assertTrue(any(t in p["head"] for t in DAY_TOKENS),
                            f"panel {p['n']} head lacks day token")
        for r in self.mod.ALSO:
            self.assertTrue(any(t in r["head"] for t in DAY_TOKENS),
                            f"ALSO {r['n']} head lacks day token")

    def test_today_heads_name_thursday(self):
        for p in self.mod.PANELS:
            if p["peg"] == "TODAY":
                self.assertIn("Thu", p["head"], f"panel {p['n']}")
        for r in self.mod.ALSO:
            if r["peg"] == "TODAY":
                self.assertIn("Thu", r["head"], f"ALSO {r['n']}")

    def test_update_panels_name_thu_development_or_wed(self):
        for p in self.mod.PANELS:
            if p["peg"] == "UPDATE":
                self.assertTrue(
                    "Thu" in p["head"] or "Thu" in p["facts"]
                    or "Wed" in p["head"],
                    f"UPDATE panel {p['n']} names no Thu development/Wed")

    # -- Kyiv isolation ----------------------------------------------------
    def test_kyiv_wednesday_toll_only_in_date_check(self):
        kyiv = self.mod.PANELS[0]
        for field in ("head", "facts", "why"):
            self.assertNotIn("25", kyiv[field],
                             f"Wednesday 25 leaked into Kyiv {field}")
        self.assertIn("25", self.mod.DATE_CHECK)

    def test_kyiv_facts_label_city_and_region_scope(self):
        facts = self.mod.PANELS[0]["facts"]
        self.assertIn("City:", facts)
        self.assertIn("Region:", facts)

    # -- sources and status chips ------------------------------------------
    def test_every_story_has_src_and_valid_chip(self):
        allowed = {"CONFIRMED", "REPORTED", "CLAIM"}
        for p in self.mod.PANELS:
            self.assertTrue(p["src"], f"panel {p['n']} missing src")
            self.assertIn(p["chip"], allowed, f"panel {p['n']} chip")
            self.assertIn(p["peg"], {"TODAY", "UPDATE"})
        for r in self.mod.ALSO:
            self.assertTrue(r["src"], f"ALSO {r['n']} missing src")
            self.assertIn(r["chip"], allowed, f"ALSO {r['n']} chip")
            self.assertIn(r["peg"], {"TODAY", "UPDATE"})

    def test_claim_rows_attribute_in_headline(self):
        for r in self.mod.ALSO:
            if r["chip"] == "CLAIM":
                self.assertIn("says", r["head"], f"ALSO {r['n']} CLAIM")
        for p in self.mod.PANELS:
            if p["chip"] == "CLAIM":
                self.assertIn("says", p["head"], f"panel {p['n']} CLAIM")

    def test_november_is_preliminary_reported(self):
        nov = [p for p in self.mod.PANELS if p["scene"] == "november"][0]
        self.assertEqual(nov["chip"], "REPORTED")
        self.assertIn("Preliminary", nov["facts"])
        self.assertIn("(Wed data)", nov["head"])

    def test_mauritania_disputed_toll_attributed(self):
        row = [r for r in self.mod.ALSO if r["n"] == 22][0]
        self.assertEqual(row["src"], "IOM")
        self.assertIn("feared", row["head"])
        self.assertEqual(row["chip"], "REPORTED")

    def test_haiti_headline_attributes_bukele(self):
        haiti = [p for p in self.mod.PANELS if p["scene"] == "haiti"][0]
        self.assertEqual(haiti["chip"], "REPORTED")
        self.assertTrue(haiti["head"].startswith("Bukele Thu:"))

    # -- numbers allowlist ---------------------------------------------------
    def test_every_number_allowlisted_with_source(self):
        texts = []
        for p in self.mod.PANELS:
            texts += [p["head"], p["facts"], p["why"]]
        for r in self.mod.ALSO:
            texts.append(r["head"])
        texts += [self.mod.DATE_CHECK, self.mod.STRIP_LINE1,
                  self.mod.STRIP_LINE2, self.mod.SUBTITLE,
                  self.mod.FOOTER1, self.mod.FOOTER2,
                  self.mod.MAP_NOTE1, self.mod.MAP_NOTE2]
        texts += [f"{num} {label}" for num, label in self.mod.CHIPS]
        allowed = self.mod.NUMBER_SOURCES
        for text in texts:
            for num in extract_numbers(text):
                self.assertIn(num, allowed,
                              f"number {num} in {text!r} not allowlisted")
                self.assertTrue(allowed[num],
                                f"number {num} has no source note")

    # -- measured overflow (hard failure, no silent truncation) -------------
    def _font(self, path, size):
        from PIL import ImageFont
        return ImageFont.truetype(path, size)

    def test_font_size_targets(self):
        # v10 update (K11): the three lead cards are now equal width
        # (328px), so the Kyiv-only 30px headline floor is replaced by
        # one uniform lead floor of 26px, measured to fit two lines in
        # the 314px lead text width (PLAN section 3.1). All other
        # floors are unchanged from v9.
        m = self.mod
        self.assertGreaterEqual(m.SIZE_DATE, 48)
        self.assertGreaterEqual(m.SIZE_LEAD_HEAD, 26)
        self.assertGreaterEqual(m.SIZE_PANEL_HEAD, 21)
        self.assertGreaterEqual(m.SIZE_FACT, 13)
        self.assertGreaterEqual(m.SIZE_WHY, 12)
        self.assertGreaterEqual(m.SIZE_STRIP, 14)
        self.assertGreaterEqual(m.SIZE_ALSO, 13)
        self.assertGreaterEqual(m.SIZE_ALSO_TAIL, 11)
        self.assertGreaterEqual(m.SIZE_DATECHECK, 12)
        self.assertGreaterEqual(m.SIZE_FOOTER, 11)

    def test_wrap_strict_raises_on_overflow(self):
        f = self._font(self.mod.SERIF_B, 21)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "a very long headline indeed",
                                 f, 40, 1)
        lines = self.mod.wrap_strict(self.draw, "short head", f, 400, 2)
        self.assertEqual(lines, ["short head"])

    def test_panel_text_fits_measured(self):
        # v10 update (K11): all three leads share the 328px card and
        # its 314px text width (Kyiv's v9 496px card is gone); fact
        # and WHY geometry follows the locked 264px lead height
        # (PLAN section 3.1). Medium panels keep the 230px budget.
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_LEAD_HEAD), m.LEAD_TEXT_W, 2)), 2,
                f"lead {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"],
                self._font(m.SANS_SB, m.SIZE_FACT), m.LEAD_TEXT_W, 2)), 2,
                f"lead {p['n']} facts")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["why"],
                self._font(m.SANS_SB, m.SIZE_WHY), m.LEAD_TEXT_W, 1)), 1,
                f"lead {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_PANEL_HEAD), m.PANEL_TEXT_W, 2)), 2,
                f"panel {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"],
                self._font(m.SANS_SB, m.SIZE_FACT), m.PANEL_TEXT_W, 2)), 2,
                f"panel {p['n']} facts")

    def test_also_rows_fit_column_measured(self):
        m = self.mod
        fb = self._font(m.SANS_B, m.SIZE_ALSO)
        fs = self._font(m.SANS_SB, m.SIZE_ALSO)
        ft = self._font(m.SANS_SB, m.SIZE_ALSO_TAIL)
        ftb = self._font(m.SANS_B, m.SIZE_ALSO_TAIL)
        for r in m.ALSO:
            w = m.text_w(self.draw, f"{r['n']} {r['place']} ", fb)
            w += m.text_w(self.draw, r["head"], fs)
            w += m.text_w(self.draw, f" · {r['src']}", ft)
            if r["chip"] != "CONFIRMED":
                w += m.text_w(self.draw, f" {r['chip']}", ftb)
            self.assertLessEqual(w, m.ALSO_COL_W,
                                 f"ALSO {r['n']} row {w:.0f}px")

    def test_strips_footer_datecheck_fit_measured(self):
        m = self.mod
        fs = self._font(m.SANS_B, m.SIZE_STRIP)
        self.assertLessEqual(m.text_w(self.draw, m.STRIP_LINE1, fs), 1000)
        self.assertLessEqual(m.text_w(self.draw, m.STRIP_LINE2, fs), 1000)
        fdate = self._font(m.SERIF_B, m.SIZE_DATE)
        self.assertLessEqual(
            m.text_w(self.draw, "THURSDAY, 3 DECEMBER 2026", fdate), 1000)
        fsub = self._font(m.SANS_SB, m.SIZE_SUBTITLE)
        self.assertLessEqual(m.text_w(self.draw, m.SUBTITLE, fsub), 640)
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        self.assertLessEqual(len(m.wrap_strict(
            self.draw, m.DATE_CHECK, fdc, 976, 2)), 2)
        ff = self._font(m.SANS_R, m.SIZE_FOOTER)
        self.assertLessEqual(m.text_w(self.draw, m.FOOTER1, ff), 1000)
        self.assertLessEqual(m.text_w(self.draw, m.FOOTER2, ff), 1000)
        fnum = self._font(m.SANS_B, m.SIZE_CHIP_NUM)
        flab = self._font(m.SANS_B, m.SIZE_CHIP_LABEL)
        for num, label in m.CHIPS:
            w = m.text_w(self.draw, num, fnum) + 4 + \
                m.text_w(self.draw, label, flab)
            self.assertLessEqual(w, 158, f"chip {num} {label} {w:.0f}px")
        # v10 update (K11): strip budgets follow the new card widths
        # (lead 328px -> 314px strip budget, medium 244px -> 232px);
        # DATE CHECK stays two lines inside its 34px box.
        fstrip = self._font(m.SANS_B, m.SIZE_PANEL_STRIP)
        for p in m.PANELS:
            budget = 314 if p["n"] <= 3 else 232
            left = f"{p['n']} {p['region']}·{p['place']}"
            w = m.text_w(self.draw, left, fstrip) + 12 + \
                m.text_w(self.draw, p["peg"], fstrip)
            self.assertLessEqual(w, budget,
                                 f"panel strip {p['n']} {w:.0f}px")

    # -- scenes and pins ------------------------------------------------------
    def test_eleven_distinct_scenes(self):
        scenes = [p["scene"] for p in self.mod.PANELS]
        self.assertEqual(len(set(scenes)), 11, f"scenes: {scenes}")

    def test_pins_present_and_not_overlapping(self):
        # v10 update (K11/K8): renumbering moves the GLOBAL badge to
        # pin 2 and Clipper to geo pin 9 (0.40, 0.55); Gaza and Riyadh
        # shift slightly because the map inner area shrinks from
        # 236x150 to 236x122 and the pin radius from 11 to 10, so the
        # centre-distance floor moves 23px -> 21px (measured minimum
        # 21.57px, PLAN section 3.3).
        m = self.mod
        self.assertEqual(sorted(m.PINS.keys()), list(range(1, 12)))
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PINS[9], (0.40, 0.55, "geo"))
        self.assertEqual(m.PIN_R, 10)
        geo = {n: (fx * m.MAP_INNER_W, fy * m.MAP_INNER_H)
               for n, (fx, fy, kind) in m.PINS.items() if kind == "geo"}
        self.assertEqual(len(geo), 10)
        nums = sorted(geo)
        for i, a in enumerate(nums):
            for b in nums[i + 1:]:
                dx = geo[a][0] - geo[b][0]
                dy = geo[a][1] - geo[b][1]
                dist = (dx * dx + dy * dy) ** 0.5
                self.assertGreaterEqual(
                    dist, 21, f"pins {a}-{b} only {dist:.1f}px apart")

    # -- date check and layout --------------------------------------------------
    def test_date_check_contents(self):
        dc = self.mod.DATE_CHECK
        for needle in ("Wed 2 Dec", "Tue 1 Dec", "25", "Pope",
                       "Cape Town", "Paraguay", "UN Lebanon"):
            self.assertIn(needle, dc)
        self.assertNotIn("mourning", dc)

    def test_date_check_box_clear_of_footer(self):
        self.assertLessEqual(self.mod.DATECHECK_Y1, self.mod.FOOTER_Y0)

    # -- no placeholders ---------------------------------------------------------
    def test_no_placeholder_text(self):
        texts = []
        for p in self.mod.PANELS:
            texts += [p["head"], p["facts"], p["src"], p["place"]]
            self.assertTrue(p["head"].strip())
            self.assertTrue(p["facts"].strip())
        for r in self.mod.ALSO:
            texts += [r["head"], r["src"], r["place"]]
            self.assertTrue(r["head"].strip())
        texts += [self.mod.DATE_CHECK, self.mod.FOOTER1, self.mod.FOOTER2]
        for t in texts:
            for bad in ("TODO", "Lorem", "XXX", "TBD"):
                self.assertNotIn(bad, t)

    # -- v10 new tests (K11: 11 tests for renumbering, honest charts,
    #    scene legibility rules, edge cases, and the pixel budget) ------
    def test_panel_order_v10(self):
        # New prominence order: 1 Kyiv, 2 Climate, 3 Delhi, 4 Kim,
        # 5 Nepal, 6 Haiti, 7 Riyadh, 8 Huang, 9 Clipper, 10 Gaza,
        # 11 East China Sea. All three leads carry a WHY; the climate
        # WHY is the PLAN section 3.1 wording (v9 left it empty).
        scenes = [p["scene"] for p in self.mod.PANELS]
        self.assertEqual(scenes, ["kyiv", "november", "delhi", "kim",
                                  "nepal", "haiti", "riyadh", "nvidia",
                                  "clipper", "gaza", "eastchina"])
        for p in self.mod.PANELS[0:3]:
            self.assertTrue(p["why"].strip(), f"lead {p['n']} WHY empty")
        self.assertEqual(self.mod.PANELS[1]["why"],
                         "Preliminary Wed data; official bulletin pending.")

    def test_pins_match_panels_v10(self):
        m = self.mod
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PANELS[1]["scene"], "november")
        self.assertEqual(m.PINS[9], (0.40, 0.55, "geo"))
        self.assertEqual(m.PANELS[8]["scene"], "clipper")
        self.assertEqual(m.PINS[10][:2], (0.535, 0.345))
        self.assertEqual(m.PINS[7][:2], (0.60, 0.515))
        self.assertIn("9 = Clipper flyby", m.MAP_NOTE1)
        self.assertTrue(m.MAP_NOTE2.startswith("2 "),
                        f"MAP_NOTE2: {m.MAP_NOTE2!r}")

    def test_no_850_token(self):
        # Token-based ban (K4): the opponent's unsourced 850 must not
        # appear as a number token anywhere on the page; a substring
        # search would false-positive on the legitimate 1850.
        m = self.mod
        texts = []
        for p in m.PANELS:
            texts += [p["head"], p["facts"], p["why"]]
        texts += [r["head"] for r in m.ALSO]
        texts += [m.DATE_CHECK, m.STRIP_LINE1, m.STRIP_LINE2,
                  m.SUBTITLE, m.FOOTER1, m.FOOTER2,
                  m.MAP_NOTE1, m.MAP_NOTE2]
        texts += [f"{num} {label}" for num, label in m.CHIPS]
        texts += list(m.CHART_TEXTS)
        tokens = [tok for t in texts for tok in extract_numbers(t)]
        self.assertNotIn("850", tokens)
        self.assertNotIn("850", m.NUMBER_SOURCES)
        self.assertIn("1850", tokens)

    def test_chart_numbers_allowlisted(self):
        m = self.mod
        allowed_chart = {"2.00", "2.05", "177", "65", "3292", "623",
                         "3915", "1850", "1900"}
        for text in m.CHART_TEXTS:
            for num in extract_numbers(text):
                self.assertIn(num, allowed_chart,
                              f"chart number {num} in {text!r}")
                self.assertIn(num, m.NUMBER_SOURCES,
                              f"chart number {num} not allowlisted")
        self.assertIn("2.00", m.NUMBER_SOURCES)

    def test_climate_gauge_geometry(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual(g["threshold"], 2.00)
        self.assertEqual(g["value"], 2.05)
        self.assertEqual(g["scale_max"], 2.5)
        tick = m.gauge_y(g["threshold"], g["column_h"], g["scale_max"])
        fill = m.gauge_y(g["value"], g["column_h"], g["scale_max"])
        self.assertLess(fill, tick, "2.05 fill must sit above the tick")
        self.assertAlmostEqual(tick - fill, 1.8, delta=0.6)
        self.assertEqual(g["value_label"], "+2.05°C")
        self.assertEqual(g["threshold_label"], "2.00 threshold")
        self.assertEqual(g["baseline_label"], "°C vs 1850–1900")
        nov = m.PANELS[1]
        self.assertEqual(nov["src"], "AP")
        self.assertIn("Preliminary", nov["facts"])

    def test_delhi_bars_proportional(self):
        m = self.mod
        chart = m.DELHI_CHART
        self.assertEqual(chart["values"], (177, 65))
        h177 = m.bar_h(177, 177, chart["plot_h"])
        h65 = m.bar_h(65, 177, chart["plot_h"])
        self.assertEqual(h177, chart["plot_h"])
        self.assertAlmostEqual(h65, chart["plot_h"] * 65 / 177, delta=1)
        self.assertEqual(chart["labels"], ("177", "65"))
        self.assertEqual(chart["caption"], "Rajya Sabha Thu")

    def test_nepal_segments_sum_and_proportional(self):
        m = self.mod
        bar = m.NEPAL_BAR
        self.assertEqual(bar["parts"], (3292, 623))
        self.assertEqual(3292 + 623, 3915)
        self.assertEqual(bar["total"], 3915)
        widths = m.segment_widths(bar["parts"], 220)
        self.assertAlmostEqual(widths[0], 220 * 3292 / 3915, delta=1)
        self.assertAlmostEqual(widths[1], 220 * 623 / 3915, delta=1)
        self.assertEqual(bar["labels"], ("3,292", "623"))

    def test_chart_validation_fails_hard(self):
        m = self.mod
        with self.assertRaises(ValueError):
            m.bar_h(-5, 177, 78)
        with self.assertRaises(ValueError):
            m.segment_widths((3292, -1), 220)
        with self.assertRaises(ValueError):
            m.validate_chart_labels(("", "65"))
        with self.assertRaises(ValueError):
            m.gauge_y(3.0, 90, 2.5)

    def test_scene_heights_and_element_sizes(self):
        m = self.mod
        self.assertEqual(m.LEAD_SCENE_H, 118)
        self.assertGreaterEqual(m.LEAD_SCENE_H / m.LEAD_H, 0.44)
        self.assertEqual(m.MED_SCENE_H, 72)
        self.assertGreaterEqual(m.MED_SCENE_H / m.PANEL_H, 0.39)
        keys = {p["scene"] for p in m.PANELS}
        self.assertEqual(set(m.SCENE_SPECS.keys()), keys)
        for key, elements in m.SCENE_SPECS.items():
            self.assertTrue(elements, f"scene {key} has no spec")
            for kind, a, b in elements:
                if kind == "shape":
                    self.assertGreaterEqual(a, 12, f"{key} shape w {a}")
                    self.assertGreaterEqual(b, 12, f"{key} shape h {b}")
                else:
                    self.assertEqual(kind, "stroke")
                    self.assertGreaterEqual(a, 3, f"{key} stroke {a}")
                    self.assertGreaterEqual(b, 20, f"{key} stroke len {b}")

    def test_edge_cases_no_crash(self):
        from PIL import Image, ImageDraw
        m = self.mod
        f = self._font(m.SERIF_B, 21)
        with self.assertRaises(ValueError):
            m.wrap_strict(self.draw, "", f, 200, 2)
        with self.assertRaises(ValueError):
            m.wrap_strict(self.draw, "word " * 40, f, 200, 2)
        img = Image.new("RGB", (240, 80))
        d = ImageDraw.Draw(img)
        m.draw_scene(d, "no-such-scene", 4, 4, 232, 72)
        broken = dict(m.PANELS[0])
        del broken["head"]
        with self.assertRaises(KeyError):
            m.draw_card(d, broken, 0, 0, 328, 264, 26, 28, 118, True)
        nums = extract_numbers("20,000+ tents, 3,915 declared")
        self.assertEqual(nums, ["20000", "3915"])
        for num in nums:
            self.assertIn(num, m.NUMBER_SOURCES)

    def test_layout_budget_and_size_target(self):
        m = self.mod
        self.assertEqual(m.LEAD_Y, 124)
        self.assertEqual(m.LEAD_H, 264)
        self.assertEqual(m.PANEL_H, 184)
        self.assertEqual(m.MAP_Y, 768)
        self.assertEqual(m.MAP_H, 192)
        self.assertEqual(m.MAP_INNER_H, 122)
        self.assertEqual(m.DATECHECK_Y1 - m.DATECHECK_Y0, 34)
        self.assertEqual(m.FOOTER_Y1 - m.FOOTER_Y0, 26)
        total = (92 + 32 + 264 + 4 + 184 + 4 + 184 + 4 + 192 + 4
                 + 34 + 26)
        self.assertEqual(total, 1024)
        size = ENTRY.stat().st_size
        print(f"\nentry.png size: {size} bytes "
              f"(v10 target <= 90000, self-fail > 150000, v9 79480)")
        self.assertLessEqual(size, 150000,
                             "over v10 self-fail size: cut palette/scenes")


if __name__ == "__main__":
    unittest.main()
