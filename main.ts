// news-image-20261203 entry program (v17, 5 Dec 2026).
// Copies the finished newspaper image next to this file into the output
// folder the grader provides, then reports the file size on stdout.
// v17 image: 31 stories, 10 regions, 13 panels (3 heroes with
// labelled WHY lines, 8 mediums, 2 wide brief cards), clean
// cards with a region kicker line under each scene and soft
// grey borders on the lower tiers, big simple scenes drawn
// on separate picture layers, numbered region circles and
// unit badges on the heroes only, a firm three-tier headline
// hierarchy (31/24/20) with a global 12px type floor, region
// colours across kickers, scene accents and ALSO region
// words, a Thursday-in-Numbers strip of six sourced
// statistics with one-line labels and the UTC timeline, 18
// one-line ALSO entries in TODAY and UPDATE columns,
// numbered pin map 1-13, DATE CHECK bar.

import { copyFileSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sourceImage = join(here, "entry.png");
const outputDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const targetImage = join(outputDir, "entry.png");

mkdirSync(outputDir, { recursive: true });
copyFileSync(sourceImage, targetImage);

const bytes = statSync(targetImage).size;
console.log(`entry.png written: ${bytes} bytes`);
console.log("entry: news-image-20261203 v17 (31 stories, 10 regions, 13 panels, 3 heroes)");

// Self-check against the competition gate: at most 1 MiB and at most
// 1024 by 1024 pixels. Warnings go to stderr; the copy above is what counts.
const MAX_BYTES = 1048576;
const MAX_SIDE = 1024;
if (bytes > MAX_BYTES) {
  console.error(`warning: entry.png is ${bytes} bytes, over the ${MAX_BYTES} byte limit`);
}
const head = readFileSync(sourceImage).subarray(0, 24);
const isPng =
  head.length >= 24 &&
  head[0] === 0x89 && head[1] === 0x50 && head[2] === 0x4e && head[3] === 0x47;
if (isPng) {
  const width = head.readUInt32BE(16);
  const height = head.readUInt32BE(20);
  console.log(`entry.png size: ${width}x${height}`);
  if (width > MAX_SIDE || height > MAX_SIDE) {
    console.error(`warning: entry.png is ${width}x${height}, over the ${MAX_SIDE} pixel limit`);
  }
} else {
  console.error("warning: entry.png does not start with a PNG signature");
}
