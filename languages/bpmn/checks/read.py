"""Reads a BPMN 2.0 file back into the intermediate representation. Usage: read.py <file>"""

import json
import sys
import xml.etree.ElementTree as ET

NS = {"bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL"}
B = "{" + NS["bpmn"] + "}"
CLASSES = {
    "task": "Task", "userTask": "UserTask", "serviceTask": "ServiceTask", "manualTask": "ManualTask",
    "startEvent": "StartEvent", "endEvent": "EndEvent",
    "intermediateCatchEvent": "IntermediateCatchEvent", "intermediateThrowEvent": "IntermediateThrowEvent",
    "exclusiveGateway": "ExclusiveGateway", "inclusiveGateway": "InclusiveGateway",
    "parallelGateway": "ParallelGateway", "eventBasedGateway": "EventBasedGateway",
}
TRIGGERS = {"messageEventDefinition": "message", "timerEventDefinition": "timer"}
SKIP = {"laneSet", "sequenceFlow", "documentation", "extensionElements"}


def local(tag):
    return tag.split("}", 1)[-1]


def attrs(**kv):
    return {k: v for k, v in kv.items() if v not in (None, "")}


def read(path):
    root = ET.parse(path).getroot()
    models, problems = [], []
    for proc in root.findall("bpmn:process", NS):
        lane_of = {}
        objects = []
        for lane in proc.iterfind(".//bpmn:lane", NS):
            objects.append({"id": lane.get("id"), "class": "Lane", "attributes": attrs(name=lane.get("name"))})
            for ref in lane.findall("bpmn:flowNodeRef", NS):
                lane_of[ref.text.strip()] = lane.get("id")
        for el in proc:
            tag = local(el.tag)
            if tag in SKIP:
                continue
            cls = CLASSES.get(tag)
            if cls is None:
                problems.append(f"element bpmn:{tag} ({el.get('id')}) is not part of this language package")
                continue
            trigger = None
            for child in el:
                if local(child.tag) in TRIGGERS:
                    trigger = TRIGGERS[local(child.tag)]
                elif local(child.tag).endswith("EventDefinition"):
                    problems.append(f"{local(child.tag)} on {el.get('id')} is not part of this language package")
            obj = {"id": el.get("id"), "class": cls, "attributes": attrs(name=el.get("name"), trigger=trigger)}
            if el.get("id") in lane_of:
                obj["in"] = lane_of[el.get("id")]
            objects.append(obj)
        relations = []
        for f in proc.findall("bpmn:sequenceFlow", NS):
            cond = f.find("bpmn:conditionExpression", NS)
            relations.append({"id": f.get("id"), "type": "SequenceFlow", "from": f.get("sourceRef"), "to": f.get("targetRef"),
                              "attributes": attrs(name=f.get("name"), condition=cond.text.strip() if cond is not None and cond.text else None)})
        models.append({"id": proc.get("id"), "type": "Process", "name": proc.get("name") or "", "objects": objects, "relations": relations})

    for collab in root.findall("bpmn:collaboration", NS):
        objects = [{"id": p.get("id"), "class": "Participant", "attributes": attrs(name=p.get("name"), process=p.get("processRef"))}
                   for p in collab.findall("bpmn:participant", NS)]
        relations = [{"id": f.get("id"), "type": "MessageFlow", "from": f.get("sourceRef"), "to": f.get("targetRef"),
                      "attributes": attrs(name=f.get("name"))} for f in collab.findall("bpmn:messageFlow", NS)]
        models.append({"id": collab.get("id"), "type": "Collaboration", "name": "", "objects": objects, "relations": relations})
    return {"models": models}, problems


if __name__ == "__main__":
    try:
        ir, problems = read(sys.argv[1])
    except ET.ParseError as exc:
        print(f"not well-formed XML: {exc}")
        sys.exit(1)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print(json.dumps(ir, ensure_ascii=False))
