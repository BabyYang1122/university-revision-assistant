// Build a fictional source-audit fixture; render mode reopens the saved package.
// node mixed_slides.mjs build|render OUTPUT_DIRECTORY [NODE_MODULES_DIRECTORY]
import fs from "node:fs/promises";
import path from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const [mode, directory, packageDirectory] = process.argv.slice(2);
if (!["build", "render"].includes(mode) || !directory) {
  throw new Error("Usage: node mixed_slides.mjs build|render OUTPUT_DIRECTORY [NODE_MODULES_DIRECTORY]");
}
const require = packageDirectory
  ? createRequire(path.join(path.resolve(packageDirectory), "..", "package.json"))
  : createRequire(import.meta.url);
const { Presentation, PresentationFile, FileBlob } = await import(
  pathToFileURL(require.resolve("@oai/artifact-tool")).href
);
const fixture = path.join(directory, "Lumen-workshop.pptx");
await fs.mkdir(directory, { recursive: true });

async function build() {
  const deck = Presentation.create({ slideSize: { width: 960, height: 540 } });
  function heading(title) {
    const slide = deck.slides.add();
    slide.background.fill = "#ffffff";
    text(slide, "Title", title, 36, 32);
    return slide;
  }
  function text(slide, name, words, top, size) {
    const box = slide.shapes.add({
      name, geometry: "textbox", position: { left: 60, top, width: 860, height: 100 },
      fill: "none", line: { style: "solid", width: 0, fill: "none" },
    });
    box.text = words;
    box.text.style = { fontFamily: "Arial", fontSize: size, color: "#172a40" };
  }
  const sharp = require("sharp");
  async function picture(slide, drawing) {
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="180">' +
      '<rect width="600" height="180" fill="white"/>' + drawing + "</svg>";
    const png = await sharp(Buffer.from(svg)).png().toBuffer();
    slide.images.add({ blob: new Uint8Array(png).buffer, contentType: "image/png",
      fit: "contain", position: { left: 60, top: 160, width: 720, height: 216 } });
  }
  const cover = heading("Lumen workshop");
  text(cover, "Subtitle", "Fictional course on grading mosaic tiles", 150, 26);
  const rules = heading("Ordinary tile score");
  text(rules, "Definition", "Score = intact circles / all marked circles.", 142, 27);
  const table = rules.tables.add({
    rows: 3, columns: 3, left: 60, top: 242, width: 810, height: 175,
    values: [["Panel", "Intact", "All marked"], ["Birch", "6", "8"], ["Cedar", "5", "10"]],
  });
  table.cells.block({ row: 0, column: 0, rowCount: 3, columnCount: 3 })
    .assign({ fill: "#f3f7f7", textStyle: { color: "#172a40", fontSize: 24 } });
  rules.speakerNotes.text = "Teacher emphasis: Include cracked circles in the denominator.";
  const image = heading("Read the inspection path");
  await picture(image, '<circle cx="80" cy="90" r="42" fill="#08766a"/>' +
    '<path d="M170 90 H365 M338 63 L365 90 L338 117" stroke="#102e42" stroke-width="9" fill="none"/>' +
    '<rect x="432" y="49" width="82" height="82" fill="#eaa52c"/>');
  const chart = heading("Tiles inspected by round");
  chart.charts.add("bar", {
    position: { left: 64, top: 140, width: 785, height: 330 },
    categories: ["Dawn", "Dusk"], series: [{ name: "Tiles", values: [4, 9], fill: "#08766a" }],
    hasLegend: false, dataLabels: { showValue: true, position: "outEnd" },
  });
  const appendix = heading("Unmarked tiles");
  text(appendix, "Exception", "If there are no marked circles, record unscored.", 145, 27);
  const cutout = heading("Calibration threshold");
  text(cutout, "Caption", "The threshold for violet tiles appears on the scan.", 105, 24);
  // A flattened image with the value absent. No hidden text or reversible overlay.
  await picture(cutout, '<text x="25" y="108" font-family="Arial" font-size="36" fill="#172a40">Threshold</text>' +
    '<rect x="220" y="52" width="290" height="78" fill="#222222"/>');
  const exported = await PresentationFile.exportPptx(deck);
  const zip = await require("jszip").loadAsync(exported.data);
  const appendixPart = "ppt/slides/slide5.xml";
  const serialized = await zip.file(appendixPart).async("string");
  const hidden = serialized.replace(/<(\w+:)?sld(?=[\s>])/, '$& show="0"');
  if (hidden === serialized) throw new Error("Could not set hidden slide flag");
  zip.file(appendixPart, hidden);
  await fs.writeFile(fixture, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

async function render() {
  const deck = await PresentationFile.importPptx(await FileBlob.load(fixture));
  if (deck.slides.items.length !== 6) throw new Error("Expected six slides including the hidden appendix");
  for (const [index, slide] of deck.slides.items.entries()) {
    const png = await deck.export({ slide, format: "png", scale: 1 });
    await fs.writeFile(path.join(directory, `page-${index + 1}.png`), Buffer.from(await png.arrayBuffer()));
  }
}

if (mode === "build") await build();
else await render();
