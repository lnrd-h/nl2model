// Imports BPMN files into bpmn-js (the library behind demo.bpmn.io) in a headless browser and compares
// what arrived on the canvas with what the file holds.
//
//   node check.mjs <file or folder>... [--out result.json] [--summary result.md] [--channel chrome]
//
// Run folders are searched for model.bpmn. Exit code 0 whatever the outcome; the result is the JSON.

import { readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join, relative } from "node:path";
import { chromium } from "playwright-core";

const require = createRequire(import.meta.url);
const args = process.argv.slice(2);
const option = (name, fallback) => {
  const i = args.indexOf(name);
  return i < 0 ? fallback : args.splice(i, 2)[1];
};
const out = option("--out", null);
const summary = option("--summary", null);
const channel = option("--channel", "chrome");

function* files(path) {
  if (statSync(path).isFile()) yield path;
  else for (const name of readdirSync(path).sort()) {
    const child = join(path, name);
    if (statSync(child).isDirectory()) yield* files(child);
    else if (name.endsWith(".bpmn")) yield child;
  }
}

// runs in the page: what the file declares, what the canvas shows, what bpmn-js complained about
async function importOne(xml) {
  const MODEL = "http://www.omg.org/spec/BPMN/20100524/MODEL";
  const DI = "http://www.omg.org/spec/BPMN/20100524/DI";
  const NODES = ["task", "userTask", "serviceTask", "manualTask", "scriptTask", "sendTask", "receiveTask", "businessRuleTask",
    "subProcess", "transaction", "adHocSubProcess", "callActivity", "startEvent", "endEvent", "intermediateCatchEvent",
    "intermediateThrowEvent", "boundaryEvent", "exclusiveGateway", "parallelGateway", "inclusiveGateway", "complexGateway",
    "eventBasedGateway", "participant", "lane", "dataObjectReference", "dataStoreReference", "textAnnotation", "group"];
  const EDGES = ["sequenceFlow", "messageFlow", "association", "dataInputAssociation", "dataOutputAssociation"];

  const doc = new DOMParser().parseFromString(xml, "application/xml");
  const parseError = doc.getElementsByTagName("parsererror").length > 0;
  const expected = { objects: {}, relations: {} };
  let unknown = [];
  if (!parseError) {
    for (const el of doc.getElementsByTagNameNS(MODEL, "*")) {
      const kind = el.localName, id = el.getAttribute("id");
      const group = NODES.includes(kind) ? "objects" : EDGES.includes(kind) ? "relations" : null;
      if (group && id) expected[group][id] = kind;
      else if (group) unknown.push(`${kind} without id`);
    }
  }
  const drawn = parseError ? 0 : doc.getElementsByTagNameNS(DI, "BPMNShape").length + doc.getElementsByTagNameNS(DI, "BPMNEdge").length;

  const host = document.createElement("div");
  host.style.cssText = "width:2000px;height:1500px";
  document.body.replaceChildren(host);
  const modeler = new window.BpmnJS({ container: host });
  const result = { parse_error: parseError, expected, unknown, drawn_in_file: drawn, warnings: [], error: null, arrived: [] };
  try {
    const { warnings } = await modeler.importXML(xml);
    result.warnings = warnings.map((w) => String(w.message || w).split("\n")[0].slice(0, 200));
  } catch (err) {
    result.error = String(err.message || err).split("\n")[0].slice(0, 300);
    result.warnings = (err.warnings || []).map((w) => String(w.message || w).split("\n")[0].slice(0, 200));
  }
  // elements on every root, each only if it has a graphic
  const registry = modeler.get("elementRegistry");
  registry.forEach((element, gfx) => {
    if (gfx && element.businessObject && element.businessObject.id && !element.labelTarget) result.arrived.push(element.businessObject.id);
  });
  modeler.destroy();
  return result;
}

const browser = await chromium.launch({ channel, headless: true });
const page = await browser.newPage();
await page.setContent("<!doctype html><html><body></body></html>");
await page.addScriptTag({ path: require.resolve("bpmn-js/dist/bpmn-modeler.production.min.js") });
const version = require("bpmn-js/package.json").version;

const rows = [];
for (const path of args.flatMap((a) => [...files(a)])) {
  const r = await page.evaluate(importOne, readFileSync(path, "utf8"));
  const arrived = new Set(r.arrived);
  const missing = (group) => Object.entries(r.expected[group]).filter(([id]) => !arrived.has(id)).map(([id, kind]) => `${kind} ${id}`);
  const row = {
    file: relative(process.cwd(), path).replaceAll("\\", "/"),
    parse_error: r.parse_error, error: r.error, warnings: r.warnings, drawn_in_file: r.drawn_in_file, unidentified: r.unknown,
    objects: Object.keys(r.expected.objects).length, relations: Object.keys(r.expected.relations).length,
    missing_objects: missing("objects"), missing_relations: missing("relations"),
  };
  row.importable = !r.parse_error && !r.error && r.warnings.length === 0 && r.unknown.length === 0
    && row.missing_objects.length === 0 && row.missing_relations.length === 0;
  rows.push(row);
}
await browser.close();

const report = { tool: `bpmn-js ${version} (modeler), ${channel} headless`, files: rows.length, importable: rows.filter((r) => r.importable).length, rows };
const text = JSON.stringify(report, null, 1);
if (out) writeFileSync(out, text); else console.log(text);
if (summary) {
  // run folders are <root>/<cell>/<scenario>/<rep>/model.bpmn
  const cells = {};
  for (const r of rows) (cells[r.file.split("/").slice(-4)[0]] ??= []).push(r);
  const lines = ["# Import of the BPMN files into bpmn-js", "", `${report.tool}. Importable: no error, no warning, every object and relation`
    + " of the file drawn (flow nodes, participants, lanes, data, annotations, sequence and message flows, associations).", "",
    "| cell | files | importable | error or warning | only lanes not drawn | other elements not drawn |", "|---|---|---|---|---|---|"];
  const lanesOnly = (r) => r.missing_relations.length === 0 && r.missing_objects.length > 0 && r.missing_objects.every((m) => m.startsWith("lane "));
  for (const [cell, rs] of Object.entries(cells).sort())
    lines.push(`| ${cell} | ${rs.length} | ${rs.filter((r) => r.importable).length} | ${rs.filter((r) => r.error || r.warnings.length || r.parse_error).length} | `
      + `${rs.filter((r) => !r.error && !r.warnings.length && lanesOnly(r)).length} | `
      + `${rs.filter((r) => !lanesOnly(r) && (r.missing_objects.length || r.missing_relations.length) && !r.error).length} |`);
  lines.push("", "## Files that fail", "", "| file | error or warning | not drawn |", "|---|---|---|");
  for (const r of rows.filter((x) => !x.importable))
    lines.push(`| ${r.file.split("/").slice(-4, -1).join("/")} | ${[r.error, ...r.warnings].filter(Boolean).join("; ").replaceAll("|", "/")} | ${[...r.missing_objects, ...r.missing_relations].length} |`);
  writeFileSync(summary, lines.join("\n") + "\n");
}
console.error(`${report.importable} of ${report.files} importable`);
