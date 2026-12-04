#!/usr/bin/env python3
"""Gate + data tests for the news-image-20261203 entry (v11).

Run: python3 -m unittest test_entry -v

This suite encodes PLAN v11 section 6 (T01-T26) as locked by
Session B. ImageGateTest / ProgramTest keep the program gate from
RULES.txt: whole PNG with valid CRCs, byte and pixel limits, two
byte-identical runs, a mounted output directory without EBUSY, no
rmSync of the output dir, and a standard-library-only entrypoint.

DataTestV11 encodes the v11 decisions: 31 stories (11 panels + 20
ALSO), 10 regions with the Session B counts (GLOBAL 3, AFRICA 4
after correction K-9), TODAY 16 / UPDATE 15 with day tokens in
every headline, Kyiv's Wednesday toll isolated to DATE CHECK with
the corrected third-day WHY (K-1) and no "(Fastiv)" (K-2), the
locked Session B rows 21/22/25/28/29 (K-12..K-15, K-18), a number
allowlist covering every printed text (new keys 19, 2029, 850, 0,
2.5, 12, 21, 22; 850 sourced but never printed, K-16), measured
text fits and ink bounds that fail hard instead of truncating,
honest horizontal charts (climate gauge, Delhi bars, Nepal
composition bar), 11 semantic scenes with at least five elements
each above the size floor, non-colliding map pins on the 228x112
inner area, the locked 1024px pixel budget, and the exact
spec-sheet submit title (103 characters).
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
              f"(gate {MAX_BYTES}, v11 target <= {m.SIZE_TARGET}, "
              f"self-fail > {m.SIZE_SELF_FAIL}, v10 83467)")
        self.assertEqual(m.SIZE_TARGET, 110000)
        self.assertEqual(m.SIZE_SELF_FAIL, 180000)
        self.assertLessEqual(size, m.SIZE_SELF_FAIL,
                             "over v11 self-fail size: cut palette/scenes")
        self.assertLessEqual(size, m.SIZE_TARGET,
                             "over v11 size target: requantize to 48")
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
PANEL_REGIONS = {"EUROPE", "E.ASIA", "S.ASIA", "LATAM", "M.EAST",
                 "N.AMERICA", "GLOBAL"}
DAY_TOKENS = ("Thu", "Wed", "28 Nov", "1-2 Dec", "1–2 Dec")


def extract_numbers(text):
    found = []
    for tok in re.findall(r"\d{1,2}:\d{2}|\d[\d,]*\.\d+|\d[\d,]*", text):
        found.append(tok.replace(",", ""))
    return found


class DataTestV11(unittest.TestCase):
    """PLAN v11 T05-T26: data honesty, measured fits, charts, layout."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_render()
        from PIL import Image, ImageDraw
        cls.draw = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    def _font(self, path, size):
        from PIL import ImageFont
        return ImageFont.truetype(path, size)

    # -- T05 counts and numbering ---------------------------------------
    def test_t05_counts_31_stories(self):
        self.assertEqual(len(self.mod.PANELS), 11)
        self.assertEqual(len(self.mod.ALSO), 20)
        self.assertEqual(len(self.mod.PANELS) + len(self.mod.ALSO), 31)

    def test_t05_numbering_panels_1_11_also_12_31(self):
        self.assertEqual([p["n"] for p in self.mod.PANELS],
                         list(range(1, 12)))
        self.assertEqual([r["n"] for r in self.mod.ALSO],
                         list(range(12, 32)))

    def test_t05_panel_order_and_scenes(self):
        scenes = [p["scene"] for p in self.mod.PANELS]
        self.assertEqual(scenes, ["kyiv-hero", "climate-gauge",
                                  "delhi-bars", "kim-train",
                                  "nepal-flood", "haiti-ship",
                                  "riyadh-tower", "huang-chip",
                                  "clipper-earth", "gaza-tents",
                                  "eastchina-patrol"])
        for p in self.mod.PANELS[0:3]:
            self.assertTrue(p["why"].strip(), f"lead {p['n']} WHY empty")
        for p in self.mod.PANELS[3:]:
            self.assertEqual(p["why"], "", f"panel {p['n']} WHY must be empty")

    # -- T06 regions ------------------------------------------------------
    def test_t06_ten_regions_counts_match_strip(self):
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

    def test_t06_panel_regions_cover_seven(self):
        self.assertEqual({p["region"] for p in self.mod.PANELS},
                         PANEL_REGIONS)

    # -- T07 pegs and day tokens -------------------------------------------
    def test_t07_peg_counts_today16_update15(self):
        pegs = [p["peg"] for p in self.mod.PANELS] + \
               [r["peg"] for r in self.mod.ALSO]
        self.assertEqual(pegs.count("TODAY"), 16)
        self.assertEqual(pegs.count("UPDATE"), 15)

    def test_t07_also_blocks_today_then_update(self):
        for r in self.mod.ALSO:
            want = "TODAY" if r["n"] <= 21 else "UPDATE"
            self.assertEqual(r["peg"], want, f"ALSO {r['n']} block peg")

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

    # -- T08 Kyiv isolation + corrections K-1/K-2 ----------------------------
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

    # -- T09 sources and status chips -----------------------------------------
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

    # -- T10 lead wording corrections -----------------------------------------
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
        self.assertIn("19 countries", self.mod.PANELS[4]["facts"])

    def test_t10_huang_headline_chip_computers(self):
        self.assertIn("chip computers", self.mod.PANELS[7]["head"])

    # -- T11 Session B locked rows ---------------------------------------------
    def test_t11_row22_mauritania_wed_reported(self):
        row = [r for r in self.mod.ALSO if r["n"] == 22][0]
        self.assertEqual(row["src"], "IOM")
        self.assertEqual(row["chip"], "REPORTED")
        self.assertTrue(row["head"].startswith("Wed:"))
        self.assertIn("feared", row["head"])
        self.assertIn("28 Nov", row["head"])

    def test_t11_row25_horn_of_africa_un_wed(self):
        row = [r for r in self.mod.ALSO if r["n"] == 25][0]
        self.assertEqual(row["region"], "AFRICA")
        self.assertEqual(row["place"], "HORN OF AFRICA")
        self.assertTrue(row["head"].startswith("UN Wed:"))
        self.assertEqual(row["src"], "UN News")

    def test_t11_row28_kremlin_confrontational(self):
        row = [r for r in self.mod.ALSO if r["n"] == 28][0]
        self.assertEqual(row["chip"], "REPORTED")
        self.assertEqual(row["head"], "Kremlin Thu confrontational")

    def test_t11_row29_nigeria_reported_chip(self):
        row = [r for r in self.mod.ALSO if r["n"] == 29][0]
        self.assertEqual(row["chip"], "REPORTED", "K-18 chip correction")

    def test_t11_row21_sindarov_score_named(self):
        row = [r for r in self.mod.ALSO if r["n"] == 21][0]
        self.assertEqual(row["head"], "Game 8 draw Thu; Sindarov 5-3")

    def test_t11_haiti_headline_attributes_bukele(self):
        haiti = self.mod.PANELS[5]
        self.assertEqual(haiti["chip"], "REPORTED")
        self.assertTrue(haiti["head"].startswith("Bukele Thu:"))
        self.assertIn("Bukele:", haiti["facts"])

    # -- T12 DATE CHECK + placeholders -------------------------------------------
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
            texts += [p["head"], p["facts"], p["why"], p["src"], p["place"]]
            self.assertTrue(p["head"].strip())
            self.assertTrue(p["facts"].strip())
        for r in self.mod.ALSO:
            texts += [r["head"], r["src"], r["place"]]
            self.assertTrue(r["head"].strip())
        texts += [self.mod.DATE_CHECK, self.mod.FOOTER1, self.mod.FOOTER2,
                  self.mod.TIMELINE, self.mod.REGION_LINE]
        for t in texts:
            for bad in ("TODO", "Lorem", "XXX", "TBD"):
                self.assertNotIn(bad, t)

    # -- T13 word budgets ---------------------------------------------------------
    def test_t13_word_budgets(self):
        m = self.mod
        for p in m.PANELS[0:3]:
            self.assertLessEqual(len(p["head"]), 34, f"lead {p['n']} head")
            self.assertLessEqual(len(p["facts"]), 64, f"lead {p['n']} facts")
            self.assertLessEqual(len(p["why"]), 46, f"lead {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(p["head"]), 36, f"panel {p['n']} head")
            self.assertLessEqual(len(p["facts"]), 62, f"panel {p['n']} facts")
        for r in m.ALSO:
            self.assertLessEqual(len(r["head"]), 31, f"ALSO {r['n']} head")

    # -- T14 number allowlist over every printed text ------------------------------
    def _printed_texts(self):
        m = self.mod
        texts = [m.DATE_TEXT, m.BADGE_TEXT, m.TIMELINE, m.REGION_LINE,
                 m.DATE_CHECK, m.FOOTER1, m.FOOTER2, m.MAP_TITLE,
                 m.MAP_NOTE1, m.MAP_BADGE_TEXT, m.ALSO_HEADER, m.ALSO_NOTE]
        texts += list(m.STRIP_TITLE_LINES)
        for s in m.STATS:
            texts += [s["num"], s["label"], s["src"]]
        for p in m.PANELS:
            texts += [p["head"], p["facts"], p["why"],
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
        # ALSO rows: first token is the structural story ordinal,
        # verified against the story number; the rest is allowlisted.
        for r in m.ALSO:
            row = f"{r['n']} {r['place']} {r['head']} · {r['src']}"
            if r["chip"] != "CONFIRMED":
                row += f" {r['chip']}"
            toks = extract_numbers(row)
            self.assertEqual(toks[0], str(r["n"]),
                             f"ALSO {r['n']} ordinal token")
            for num in toks[1:]:
                self.assertIn(num, allowed,
                              f"number {num} in ALSO {r['n']} row")
        # Panel strip ordinals are structural too.
        for p in m.PANELS:
            toks = extract_numbers(f"{p['n']} {p['region']}·{p['place']}")
            self.assertEqual(toks, [str(p["n"])],
                             f"panel {p['n']} strip ordinal")

    def test_t14_required_keys_and_850_sourced_not_printed(self):
        m = self.mod
        for key in ("19", "2029", "850", "0", "2.5", "2.00", "12", "21", "22"):
            self.assertIn(key, m.NUMBER_SOURCES, f"missing key {key}")
            self.assertTrue(m.NUMBER_SOURCES[key])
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
        self.assertEqual(extract_numbers("H-6"), ["6"])
        for num in ("20000", "3915", "2.05", "01:59", "6"):
            self.assertIn(num, self.mod.NUMBER_SOURCES)

    # -- T15 font floors ------------------------------------------------------------
    def test_t15_font_size_floors(self):
        m = self.mod
        floors = {
            "SIZE_DATE": 48, "SIZE_BADGE": 14, "SIZE_NUM": 25,
            "SIZE_STRIP_TITLE": 12, "SIZE_STAT_LABEL": 11,
            "SIZE_STAT_SRC": 10.5, "SIZE_HERO_HEAD": 31,
            "SIZE_STACK_HEAD": 24, "SIZE_PANEL_HEAD": 21,
            "SIZE_FACT_HERO": 16, "SIZE_FACT_STACK": 14,
            "SIZE_FACT": 13.5, "SIZE_WHY_HERO": 15, "SIZE_WHY": 14,
            "SIZE_PANEL_STRIP": 12, "SIZE_ALSO": 13,
            "SIZE_TIMELINE": 12.5, "SIZE_REGION_LINE": 12,
            "SIZE_DATECHECK": 13, "SIZE_FOOTER": 12,
            "SIZE_ALSO_TAIL": 11, "SIZE_PANEL_FOOTER": 11.5,
            "SIZE_PIN": 11, "SIZE_MAP_TITLE": 12, "SIZE_MAP_NOTE": 11.5,
            "SIZE_CHART_LABEL": 11, "SIZE_CHART_VALUE": 20,
        }
        for name, floor in floors.items():
            self.assertGreaterEqual(getattr(m, name), floor, name)

    # -- T16 measured fits + wrap_strict hard failures --------------------------------
    def test_t16_wrap_strict_raises_on_overflow(self):
        f = self._font(self.mod.SERIF_B, 21)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "a very long headline indeed",
                                 f, 40, 1)
        lines = self.mod.wrap_strict(self.draw, "short head", f, 400, 2)
        self.assertEqual(lines, ["short head"])

    def test_t16_wrap_strict_extremes(self):
        f = self._font(self.mod.SERIF_B, 21)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "", f, 200, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "   ", f, 200, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "Supercalifragilisticword",
                                 f, 60, 2)
        with self.assertRaises(ValueError):
            self.mod.wrap_strict(self.draw, "word " * 40, f, 226, 2)

    def test_t16_panel_text_fits_measured(self):
        m = self.mod
        hero = m.PANELS[0]
        self.assertEqual(len(m.wrap_strict(
            self.draw, hero["head"], self._font(m.SERIF_B, m.SIZE_HERO_HEAD),
            m.HERO_TEXT_W, 1)), 1)
        self.assertEqual(len(m.wrap_strict(
            self.draw, hero["facts"], self._font(m.SANS_SB, m.SIZE_FACT_HERO),
            m.HERO_TEXT_W, 1)), 1)
        self.assertEqual(len(m.wrap_strict(
            self.draw, hero["why"], self._font(m.SANS_SB, m.SIZE_WHY_HERO),
            m.HERO_TEXT_W, 1)), 1)
        for p in m.PANELS[1:3]:
            self.assertEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_STACK_HEAD),
                m.STACK_TEXT_W, 1)), 1, f"stack {p['n']} head")
            self.assertEqual(len(m.wrap_strict(
                self.draw, p["facts"],
                self._font(m.SANS_SB, m.SIZE_FACT_STACK),
                m.STACK_TEXT_W, 1)), 1, f"stack {p['n']} facts")
            self.assertEqual(len(m.wrap_strict(
                self.draw, p["why"], self._font(m.SANS_SB, m.SIZE_WHY),
                m.STACK_TEXT_W, 1)), 1, f"stack {p['n']} why")
        for p in m.PANELS[3:]:
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["head"],
                self._font(m.SERIF_B, m.SIZE_PANEL_HEAD),
                m.PANEL_TEXT_W, 2)), 2, f"panel {p['n']} head")
            self.assertLessEqual(len(m.wrap_strict(
                self.draw, p["facts"], self._font(m.SANS_SB, m.SIZE_FACT),
                m.PANEL_TEXT_W, 2)), 2, f"panel {p['n']} facts")

    def _also_row_width(self, r):
        m = self.mod
        fb = self._font(m.SANS_B, m.SIZE_ALSO)
        fs = self._font(m.SANS_SB, m.SIZE_ALSO)
        ft = self._font(m.SANS_SB, m.SIZE_ALSO_TAIL)
        ftb = self._font(m.SANS_B, m.SIZE_ALSO_TAIL)
        w = m.text_w(self.draw, f"{r['n']} {r['place']} ", fb)
        w += m.text_w(self.draw, r["head"], fs)
        w += m.text_w(self.draw, f" · {r['src']}", ft)
        if r["chip"] != "CONFIRMED":
            w += m.text_w(self.draw, f" {r['chip']}", ftb)
        return w

    def test_t16_also_rows_fit_columns_measured(self):
        m = self.mod
        for r in m.ALSO:
            budget = m.ALSO_COL1_W if r["n"] <= 21 else m.ALSO_COL2_W
            w = self._also_row_width(r)
            self.assertLessEqual(w, budget,
                                 f"ALSO {r['n']} row {w:.0f}px > {budget}")

    def test_t16_strip_datecheck_footer_fit_measured(self):
        m = self.mod
        fnum = self._font(m.SANS_B, m.SIZE_NUM)
        flab = self._font(m.SANS_B, m.SIZE_STAT_LABEL)
        fsrc = self._font(m.SANS_SB, m.SIZE_STAT_SRC)
        for s in m.STATS:
            need = m.text_w(self.draw, s["num"], fnum) + 6 + max(
                m.text_w(self.draw, s["label"], flab),
                m.text_w(self.draw, s["src"], fsrc))
            self.assertLessEqual(need, s["w"],
                                 f"stat {s['num']} needs {need:.0f}px")
        last = m.STATS[-1]
        self.assertLessEqual(last["x"] + last["w"], 1008)
        ftl = self._font(m.SANS_SB, m.SIZE_TIMELINE)
        self.assertLessEqual(m.text_w(self.draw, m.TIMELINE, ftl), 992)
        frg = self._font(m.SANS_B, m.SIZE_REGION_LINE)
        self.assertLessEqual(m.text_w(self.draw, m.REGION_LINE, frg), 992)
        fdate = self._font(m.SERIF_B, m.SIZE_DATE)
        self.assertLessEqual(
            m.text_w(self.draw, m.DATE_TEXT, fdate), m.BADGE_X0 - 16)
        fbadge = self._font(m.SANS_B, m.SIZE_BADGE)
        self.assertLessEqual(m.text_w(self.draw, m.BADGE_TEXT, fbadge), 190)
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        self.assertEqual(len(m.wrap_strict(
            self.draw, m.DATE_CHECK, fdc, 976, 2)), 2)
        ff = self._font(m.SANS_R, m.SIZE_FOOTER)
        self.assertLessEqual(m.text_w(self.draw, m.FOOTER1, ff), 1000)
        self.assertLessEqual(m.text_w(self.draw, m.FOOTER2, ff), 1000)

    def test_t16_panel_strip_fits_measured(self):
        m = self.mod
        fstrip = self._font(m.SANS_B, m.SIZE_PANEL_STRIP)
        for p in m.PANELS:
            budget = 230 if p["n"] >= 4 else 480
            left = f"{p['n']} {p['region']}·{p['place']}"
            w = m.text_w(self.draw, left, fstrip) + 12 + \
                m.text_w(self.draw, p["peg"], fstrip)
            self.assertLessEqual(w, budget,
                                 f"panel strip {p['n']} {w:.0f}px")

    # -- T17 ink never clipped or overlapping -------------------------------------------
    def _ink(self, xy, text, font):
        return self.draw.textbbox(xy, text, font=font)

    def test_t17_masthead_date_ink_within_60(self):
        m = self.mod
        box = self._ink((16, 0), m.DATE_TEXT,
                        self._font(m.SERIF_B, m.SIZE_DATE))
        self.assertLessEqual(box[3], 60, f"date ink ends {box[3]}")

    def test_t17_strip_ink_rows_do_not_overlap(self):
        m = self.mod
        y0 = m.STRIP_Y
        s1 = self._ink((m.STATS[0]["x"], y0 + m.NUM_DY), m.STATS[0]["num"],
                       self._font(m.SANS_B, m.SIZE_NUM))
        s2 = self._ink((16, y0 + m.TIMELINE_DY), m.TIMELINE,
                       self._font(m.SANS_SB, m.SIZE_TIMELINE))
        s3 = self._ink((16, y0 + m.REGION_DY), m.REGION_LINE,
                       self._font(m.SANS_B, m.SIZE_REGION_LINE))
        self.assertLessEqual(s1[3], s2[1], "S1 ink overlaps timeline")
        self.assertLessEqual(s2[3], s3[1], "timeline ink overlaps region")
        self.assertLessEqual(s3[3] - y0, 70, "region ink past strip")

    def test_t17_datecheck_and_footer_ink_within_zones(self):
        m = self.mod
        fdc = self._font(m.SANS_SB, m.SIZE_DATECHECK)
        lines = m.wrap_strict(self.draw, m.DATE_CHECK, fdc, 976, 2)
        box = self._ink((28, m.DATECHECK_Y0 + m.DATECHECK_DYS[1]),
                        lines[1], fdc)
        self.assertLessEqual(box[3] - m.DATECHECK_Y0, 35,
                             "DATE CHECK ink clipped")
        ff = self._font(m.SANS_R, m.SIZE_FOOTER)
        fbox = self._ink((16, m.FOOTER_Y0 + m.FOOTER_DYS[1]), m.FOOTER2, ff)
        self.assertLessEqual(fbox[3] - m.FOOTER_Y0, 32,
                             "footer ink past page edge")

    def test_t17_also_last_row_and_panel_footer_ink(self):
        m = self.mod
        fb = self._font(m.SANS_B, m.SIZE_ALSO)
        y_last = m.MAP_Y + m.ALSO_ROW_DY0 + 9 * m.ALSO_PITCH
        box = self._ink((m.ALSO_X, y_last), "21 GLOBAL ", fb)
        self.assertLessEqual(box[3] - m.MAP_Y, 177,
                             "last ALSO row ink clipped")
        ffoot = self._font(m.SANS_B, m.SIZE_PANEL_FOOTER)
        for h in (m.LEAD_H, m.STACK_H, m.PANEL_H):
            box = self._ink((0, h - m.PANEL_FOOTER_DY), "CONFIRMED", ffoot)
            self.assertLessEqual(box[3], h, f"panel footer ink past {h}")

    # -- T18-T20 honest charts -------------------------------------------------------------
    def test_t18_climate_gauge_horizontal_geometry(self):
        m = self.mod
        g = m.CLIMATE_GAUGE
        self.assertEqual(g["threshold"], 2.00)
        self.assertEqual(g["value"], 2.05)
        self.assertEqual(g["scale_max"], 2.5)
        self.assertEqual(g["plot_w"], 330)
        self.assertGreater(m.gauge_x(2.05, 330, 2.5), m.gauge_x(2.00, 330, 2.5))
        self.assertAlmostEqual(
            m.gauge_x(2.05, 330, 2.5) - m.gauge_x(2.00, 330, 2.5),
            330 * 0.05 / 2.5, delta=1)
        self.assertEqual(g["value_label"], "+2.05°C")
        self.assertEqual(g["threshold_label"], "2.00 threshold")
        self.assertEqual(g["baseline_label"], "°C vs 1850–1900")
        self.assertEqual(g["zero_label"], "0")
        self.assertEqual(g["max_label"], "2.5")
        with self.assertRaises(ValueError):
            m.gauge_x(2.6, 330, 2.5)
        with self.assertRaises(ValueError):
            m.gauge_x(-0.1, 330, 2.5)

    def test_t19_delhi_bars_horizontal_proportional(self):
        m = self.mod
        chart = m.DELHI_CHART
        self.assertEqual(chart["values"], (177, 65))
        self.assertEqual(chart["plot_w"], 270)
        self.assertEqual(m.bar_w(177, 177, 270), 270)
        self.assertAlmostEqual(m.bar_w(65, 177, 270), 270 * 65 / 177,
                               delta=1)
        self.assertEqual(chart["labels"], ("177", "65"))
        self.assertFalse(chart.get("caption"), "caption was dropped in v11")
        with self.assertRaises(ValueError):
            m.bar_w(-5, 177, 270)

    def test_t20_nepal_bar_sum_proportional_label_fits(self):
        m = self.mod
        bar = m.NEPAL_BAR
        self.assertEqual(bar["parts"], (3292, 623))
        self.assertEqual(3292 + 623, 3915)
        self.assertEqual(bar["total"], 3915)
        self.assertEqual(bar["plot_w"], 214)
        widths = m.segment_widths(bar["parts"], 214)
        self.assertAlmostEqual(widths[0], 214 * 3292 / 3915, delta=1)
        self.assertAlmostEqual(widths[1], 214 * 623 / 3915, delta=1)
        self.assertEqual(bar["labels"], ("3,292", "623"))
        fseg = self._font(m.SANS_B, m.SIZE_CHART_LABEL)
        self.assertGreaterEqual(widths[1],
                                m.text_w(self.draw, "623", fseg),
                                "623 segment narrower than its label")
        with self.assertRaises(ValueError):
            m.segment_widths((3292, -1), 214)
        with self.assertRaises(ValueError):
            m.validate_chart_labels(("", "65"))

    # -- T21 scenes -------------------------------------------------------------------------
    def test_t21_eleven_scenes_five_elements_each(self):
        m = self.mod
        keys = [p["scene"] for p in m.PANELS]
        self.assertEqual(len(set(keys)), 11)
        self.assertEqual(set(m.SCENE_SPECS.keys()), set(keys))
        for key, elements in m.SCENE_SPECS.items():
            self.assertGreaterEqual(len(elements), 5,
                                    f"scene {key} has {len(elements)}")
            for kind, a, b in elements:
                if kind == "shape":
                    self.assertGreaterEqual(a, 14, f"{key} shape w {a}")
                    self.assertGreaterEqual(b, 12, f"{key} shape h {b}")
                else:
                    self.assertEqual(kind, "stroke")
                    self.assertGreaterEqual(a, 3, f"{key} stroke {a}")
                    self.assertGreaterEqual(b, 24, f"{key} stroke len {b}")

    def test_t21_scene_areas(self):
        m = self.mod
        self.assertEqual((m.HERO_TEXT_W, m.HERO_SCENE_H), (476, 158))
        self.assertGreaterEqual(m.HERO_TEXT_W * m.HERO_SCENE_H, 75000)
        self.assertEqual((m.STACK_TEXT_W, m.STACK_CHART_H), (476, 36))
        self.assertEqual((m.PANEL_TEXT_W, m.MED_SCENE_H), (226, 58))

    # -- T22 pins ------------------------------------------------------------------------------
    def test_t22_pins_present_spaced_and_inside(self):
        m = self.mod
        self.assertEqual(sorted(m.PINS.keys()), list(range(1, 12)))
        self.assertEqual(m.PINS[2][2], "badge")
        self.assertEqual(m.PINS[9], (0.40, 0.55, "geo"))
        self.assertEqual(m.PINS[1][:2], (0.555, 0.15))
        self.assertEqual(m.PINS[3][:2], (0.685, 0.60))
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
                    dist, 21, f"pins {a}-{b} only {dist:.2f}px apart")
        for n, (cx, cy) in geo.items():
            self.assertGreaterEqual(cx, 10, f"pin {n} left edge")
            self.assertGreaterEqual(cy, 10, f"pin {n} top edge")
            self.assertLessEqual(cx, m.MAP_INNER_W - 10, f"pin {n} right")
            self.assertLessEqual(cy, m.MAP_INNER_H - 10, f"pin {n} bottom")
        self.assertIn("9 = Clipper flyby", m.MAP_NOTE1)

    # -- T23 pixel budget ------------------------------------------------------------------------
    def test_t23_pixel_budget_sums_to_1024(self):
        m = self.mod
        total = (m.MASTHEAD_H + m.STRIP_H + m.GAP_H + m.LEAD_H + m.GAP_H
                 + m.PANEL_H + m.GAP_H + m.PANEL_H + m.GAP_H + m.MAP_H
                 + m.GAP_H + m.DATECHECK_H + m.FOOTER_H)
        self.assertEqual(total, 1024)
        self.assertEqual((m.MASTHEAD_H, m.STRIP_H, m.LEAD_H, m.PANEL_H,
                          m.MAP_H, m.DATECHECK_H, m.FOOTER_H),
                         (62, 70, 272, 172, 178, 36, 32))
        self.assertLessEqual(m.DATECHECK_Y1, m.FOOTER_Y0)
        self.assertEqual(16 + m.HERO_W + 8 + m.STACK_W, 1008)
        self.assertEqual(16 + 4 * m.COL_W + 3 * 8, 1008)
        self.assertEqual(16 + m.MAP_W + 8 + m.ALSO_COL1_W + 8
                         + m.ALSO_COL2_W, 1008)
        self.assertEqual(m.COL_X, [16, 266, 516, 766])
        hero = (m.HERO_STRIP_H + m.HERO_SCENE_H + m.HERO_GAP1
                + m.HERO_HEAD_STEP + m.HERO_GAP2 + m.HERO_FACT_STEP
                + m.HERO_WHY_STEP + m.HERO_FOOTER_H + m.HERO_PAD_B)
        self.assertEqual(hero, m.LEAD_H)
        stack = (m.STACK_STRIP_H + m.STACK_CHART_H + m.STACK_GAP1
                 + m.STACK_HEAD_STEP + m.STACK_GAP2 + m.STACK_FACT_STEP
                 + m.STACK_WHY_STEP + m.STACK_FOOTER_H)
        self.assertEqual(stack, m.STACK_H)
        med = (m.MED_STRIP_H + m.MED_SCENE_H + m.MED_GAP1
               + 2 * m.MED_HEAD_STEP + m.MED_GAP2 + 2 * m.MED_FACT_STEP
               + m.MED_FOOTER_H)
        self.assertEqual(med, m.PANEL_H)

    # -- T24/T25 edge cases -------------------------------------------------------------------------
    def test_t24_unknown_scene_grey_no_crash(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (240, 80))
        d = ImageDraw.Draw(img)
        self.mod.draw_scene(d, "no-such-scene", 4, 4, 232, 72)
        self.assertEqual(img.getpixel((60, 40)), self.mod.GREY)

    def test_t25_missing_head_key_fails_hard(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (520, 300))
        d = ImageDraw.Draw(img)
        broken = dict(self.mod.PANELS[0])
        del broken["head"]
        with self.assertRaises(KeyError):
            self.mod.draw_card(d, broken, 0, 0, "hero")

    # -- T26 submit title --------------------------------------------------------------------------------
    def test_t26_submit_title_exact(self):
        want = ("31 stories · 10 regions · 11 scenes · Kyiv 5 · "
                "Nov +2.05°C · Delhi 177–65 · date-checked Thu 3 Dec 2026")
        self.assertEqual(self.mod.TITLE, want)
        self.assertEqual(len(self.mod.TITLE), 103)


if __name__ == "__main__":
    unittest.main()
