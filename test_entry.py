#!/usr/bin/env python3
"""Gate tests for the news-image-20261203 entry.

Run: python3 -m unittest test_entry -v
Checks the image gate (whole PNG, byte and pixel limits), that main.ts
writes byte-identical output twice, that it survives a mounted output
directory, and that the entrypoint stays standard-library only.
"""

import hashlib
import os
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


class DataTest(unittest.TestCase):
    """v8 data gate: 33 stories, 13 pictured panels, 20 ALSO rows."""

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "render_data", ROOT / "render.py")
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def test_total_is_33_stories(self):
        self.assertEqual(len(self.mod.PANELS), 13)
        self.assertEqual(len(self.mod.ALSO), 20)
        self.assertEqual(len(self.mod.PANELS) + len(self.mod.ALSO), 33)

    def test_panel_numbers_1_to_13_and_also_14_to_33(self):
        self.assertEqual([p["n"] for p in self.mod.PANELS],
                         list(range(1, 14)))
        self.assertEqual([row[0] for row in self.mod.ALSO],
                         list(range(14, 34)))

    def test_every_panel_has_src_chip_badge_peg(self):
        allowed_chips = {"CONFIRMED", "REPORTED", "CLAIM", "OFFICIAL"}
        for p in self.mod.PANELS:
            self.assertTrue(p.get("src"), f"panel {p['n']} missing src")
            self.assertIn(p.get("chip"), allowed_chips,
                          f"panel {p['n']} bad chip")
            self.assertTrue(p.get("badge"), f"panel {p['n']} missing badge")
            self.assertIn(p.get("peg"), {"TODAY", "UPDATE"},
                          f"panel {p['n']} bad peg")
            self.assertTrue(p.get("head"), f"panel {p['n']} missing head")
            self.assertTrue(p.get("facts"), f"panel {p['n']} missing facts")

    def test_every_also_has_src_and_chip(self):
        allowed_chips = {"CONFIRMED", "REPORTED", "CLAIM", "OFFICIAL"}
        for row in self.mod.ALSO:
            n, head, region, peg, chip, src = row
            self.assertTrue(head, f"ALSO {n} missing headline")
            self.assertTrue(region, f"ALSO {n} missing region")
            self.assertIn(peg, {"TODAY", "UPDATE"}, f"ALSO {n} bad peg")
            self.assertIn(chip, allowed_chips, f"ALSO {n} bad chip")
            self.assertTrue(src, f"ALSO {n} missing src")

    def test_ten_regions_and_none_over_30_percent(self):
        counts = self.mod.region_counts()
        present = {r: c for r, c in counts.items() if c > 0}
        self.assertEqual(len(present), 10, f"regions: {present}")
        total = len(self.mod.PANELS) + len(self.mod.ALSO)
        for region, count in present.items():
            self.assertLessEqual(count / total, 0.30,
                                 f"{region} is {count}/{total} (>30%)")

    def test_thirteen_distinct_scenes(self):
        scenes = [p["scene"] for p in self.mod.PANELS]
        self.assertEqual(len(set(scenes)), 13, f"scenes: {scenes}")


if __name__ == "__main__":
    unittest.main()
