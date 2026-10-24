// Adds BPMNDI to a BPMN file. Usage: node layout.mjs <in> <out>
//
// bpmn-auto-layout 1.3.0 places the flow nodes of one process but draws
// neither lanes nor more than the first pool. So every process is laid out on
// its own, its nodes are moved into lane bands, and the pools are stacked.
import { readFile, writeFile } from 'node:fs/promises';
import { layoutProcess } from 'bpmn-auto-layout';
import { BpmnModdle } from 'bpmn-moddle';

const moddle = new BpmnModdle();
const POOL_HEADER = 30;
const LANE_HEADER = 30;
const ROW = 110;
const PAD = 40;
const POOL_GAP = 60;
const BLACKBOX_HEIGHT = 80;

async function autoLayout(process) {
  const defs = moddle.create('bpmn:Definitions', {
    id: 'tmp', targetNamespace: 'http://nl2model/tmp', rootElements: [process],
  });
  const { xml } = await moddle.toXML(defs);
  const { rootElement } = await moddle.fromXML(await layoutProcess(xml));
  const bounds = new Map();
  for (const el of rootElement.diagrams[0].plane.planeElement) {
    if (el.$type === 'bpmndi:BPMNShape') {
      const b = el.bounds;
      bounds.set(el.bpmnElement.id, { x: b.x, y: b.y, width: b.width, height: b.height });
    }
  }
  return bounds;
}

function laneOf(process) {
  const map = new Map();
  for (const set of process.laneSets || []) {
    for (const lane of set.lanes || []) {
      for (const node of lane.flowNodeRef || []) map.set(node.id, lane);
    }
  }
  return map;
}

// Places one process with its top left corner at (0, top); returns its shapes and size.
async function placeProcess(process, top) {
  const bounds = await autoLayout(process);
  const lanes = (process.laneSets || []).flatMap(s => s.lanes || []);
  const owner = laneOf(process);
  const left = POOL_HEADER + (lanes.length ? LANE_HEADER : 0) + PAD;
  const minX = Math.min(...[...bounds.values()].map(b => b.x), 0);
  const width = Math.max(...[...bounds.values()].map(b => b.x + b.width - minX), 200) + left + PAD;
  const shapes = new Map();
  const laneShapes = [];

  const bands = lanes.length ? lanes.map(l => [l, n => owner.get(n) === l]) : [[null, () => true]];
  const unassigned = n => !owner.has(n);
  let y = top;
  bands.forEach(([lane, member], i) => {
    const ids = [...bounds.keys()].filter(id => member(id) || (i === 0 && lane && unassigned(id)));
    const rows = [...new Set(ids.map(id => Math.round(bounds.get(id).y + bounds.get(id).height / 2)))].sort((a, b) => a - b);
    const height = Math.max(rows.length, 1) * ROW + PAD;
    for (const id of ids) {
      const b = bounds.get(id);
      const row = rows.indexOf(Math.round(b.y + b.height / 2));
      const cy = y + PAD / 2 + row * ROW + ROW / 2;
      shapes.set(id, { x: b.x - minX + left, y: cy - b.height / 2, width: b.width, height: b.height });
    }
    if (lane) laneShapes.push({ lane, bounds: { x: POOL_HEADER, y, width: width - POOL_HEADER, height } });
    y += height;
  });
  return { shapes, laneShapes, width, height: y - top };
}

function edgeWaypoints(s, t) {
  const sy = s.y + s.height / 2;
  const ty = t.y + t.height / 2;
  const sx = s.x + s.width;
  const tx = t.x;
  if (Math.abs(sy - ty) < 1) return [[sx, sy], [tx, ty]];
  if (tx > sx) {
    const mx = (sx + tx) / 2;
    return [[sx, sy], [mx, sy], [mx, ty], [tx, ty]];
  }
  const cx = s.x + s.width / 2;
  const below = Math.max(s.y + s.height, t.y + t.height) + 30;
  return [[cx, s.y + s.height], [cx, below], [t.x + t.width / 2, below], [t.x + t.width / 2, t.y + t.height]];
}

function messageWaypoints(s, t) {
  const sx = s.x + s.width / 2;
  const tx = t.x + t.width / 2;
  const down = t.y > s.y;
  return [[sx, down ? s.y + s.height : s.y], [tx, down ? t.y : t.y + t.height]];
}

const shape = (element, b, extra = {}) => moddle.create('bpmndi:BPMNShape', {
  id: `${element.id}_di`, bpmnElement: element,
  bounds: moddle.create('dc:Bounds', b), ...extra,
});
const edge = (element, points) => moddle.create('bpmndi:BPMNEdge', {
  id: `${element.id}_di`, bpmnElement: element,
  waypoint: points.map(([x, y]) => moddle.create('dc:Point', { x, y })),
});

async function main(input, output) {
  const { rootElement: defs, elementsById } = await moddle.fromXML(await readFile(input, 'utf8'));
  const processes = defs.rootElements.filter(e => e.$type === 'bpmn:Process');
  const collaboration = defs.rootElements.find(e => e.$type === 'bpmn:Collaboration');
  const elements = [];
  const bounds = new Map();

  const add = (id, b) => bounds.set(id, b);
  if (collaboration) {
    const placed = [];
    let top = 0;
    for (const p of collaboration.participants || []) {
      const r = p.processRef ? await placeProcess(p.processRef, top) : null;
      placed.push([p, r, top]);
      top += (r ? r.height : BLACKBOX_HEIGHT) + POOL_GAP;
    }
    const width = Math.max(...placed.map(([, r]) => (r ? r.width : 0)), 600);
    for (const [p, r, y] of placed) {
      add(p.id, { x: 0, y, width, height: r ? r.height : BLACKBOX_HEIGHT });
      elements.push(shape(p, bounds.get(p.id), { isHorizontal: true }));
      if (!r) continue;
      for (const { lane, bounds: b } of r.laneShapes) {
        add(lane.id, { ...b, width: width - POOL_HEADER });
        elements.push(shape(lane, bounds.get(lane.id), { isHorizontal: true }));
      }
      for (const [id, b] of r.shapes) add(id, b);
    }
  } else {
    // the generator wraps a process with lanes in a pool, so here there are none
    let top = 0;
    for (const p of processes) {
      const r = await placeProcess(p, top);
      for (const [id, b] of r.shapes) add(id, b);
      top += r.height + POOL_GAP;
    }
  }

  for (const p of processes) {
    for (const el of p.flowElements || []) {
      if (el.$type === 'bpmn:SequenceFlow') continue;
      if (bounds.has(el.id)) {
        const extra = el.$type === 'bpmn:ExclusiveGateway' ? { isMarkerVisible: true } : {};
        elements.push(shape(el, bounds.get(el.id), extra));
      }
    }
    for (const el of p.flowElements || []) {
      if (el.$type !== 'bpmn:SequenceFlow') continue;
      const s = bounds.get(el.sourceRef.id);
      const t = bounds.get(el.targetRef.id);
      if (s && t) elements.push(edge(el, edgeWaypoints(s, t)));
    }
  }
  for (const f of collaboration?.messageFlows || []) {
    const s = bounds.get(f.sourceRef.id);
    const t = bounds.get(f.targetRef.id);
    if (s && t) elements.push(edge(f, messageWaypoints(s, t)));
  }

  const subject = collaboration || processes[0];
  const plane = moddle.create('bpmndi:BPMNPlane', { id: `${subject.id}_plane`, bpmnElement: subject, planeElement: elements });
  defs.diagrams = [moddle.create('bpmndi:BPMNDiagram', { id: 'diagram', plane })];
  const { xml } = await moddle.toXML(defs, { format: true });
  await writeFile(output, xml, 'utf8');
}

const [, , input, output] = process.argv;
try {
  await main(input, output);
} catch (err) {
  console.error(err && err.stack || err);
  process.exitCode = 1;
}
