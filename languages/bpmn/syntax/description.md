Write BPMN 2.0 XML that validates against the OMG schema BPMN20.xsd.

- Root element `bpmn:definitions` with
  `xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"`,
  `xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"`, an `id` and a `targetNamespace`.
- Each Process model is a `bpmn:process` with `id`, `name` and `isExecutable="false"`.
- Element names: Task `bpmn:task`, UserTask `bpmn:userTask`, ServiceTask `bpmn:serviceTask`,
  ManualTask `bpmn:manualTask`, StartEvent `bpmn:startEvent`, EndEvent `bpmn:endEvent`,
  IntermediateCatchEvent `bpmn:intermediateCatchEvent`, IntermediateThrowEvent `bpmn:intermediateThrowEvent`,
  ExclusiveGateway `bpmn:exclusiveGateway`, InclusiveGateway `bpmn:inclusiveGateway`,
  ParallelGateway `bpmn:parallelGateway`, EventBasedGateway `bpmn:eventBasedGateway`.
  The label goes into the `name` attribute.
- A sequence flow is `bpmn:sequenceFlow` with `sourceRef` and `targetRef`. Inside a flow node,
  list its flows as `bpmn:incoming` and `bpmn:outgoing` (the flow ids), incoming first.
- A condition is a child `<bpmn:conditionExpression xsi:type="bpmn:tFormalExpression">text</bpmn:conditionExpression>`.
- Event triggers are child elements after incoming and outgoing:
  message `<bpmn:messageEventDefinition id="..."/>`, timer `<bpmn:timerEventDefinition id="..."/>`.
  An event without a trigger has none.
- Lanes: one `bpmn:laneSet` at the start of the process, each `bpmn:lane` lists its nodes as
  `<bpmn:flowNodeRef>id</bpmn:flowNodeRef>`.
- Several pools: one `bpmn:collaboration` before the processes, with a `bpmn:participant`
  per pool (`name`, and `processRef` pointing to its process) and `bpmn:messageFlow`
  elements with `sourceRef` and `targetRef`.
- Every `id` is unique in the file, starts with a letter and contains only letters, digits, `_`, `-` and `.`.
- Do not write diagram information (`bpmndi`); the layout is added afterwards.
