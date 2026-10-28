Write an ADL file that the 4EM Modelling Toolkit (ADOxx) can import. Several models go into one file.

The file starts with a comment block and the version line:

```
//////////////////////////////////////////////////////////////
VERSION <4.0>
```

Each model:

```
BUSINESS PROCESS MODEL <model name> : <4EM current>
VERSION <>
TYPE <Goal Model>
```

The TYPE line must be one of exactly: `Goal Model`, `Concepts Model`, `Business Process Model`,
`Actors and Resources Model`, `Technical Components and Requirements Model`, `Product-Service-Model`.
(The keyword `BUSINESS PROCESS MODEL` is used for every model type.)

Each element is an INSTANCE with its toolkit class name, a placeholder position and its attributes,
all values in double quotes, a tab before ATTRIBUTE and VALUE, an empty line between attributes:

```
INSTANCE <Increase sales> : <Goal>

	ATTRIBUTE <Position>
	VALUE "NODE x:0cm y:0cm w:4cm h:2cm index:1"

	ATTRIBUTE <Description>
	VALUE "Sales should grow by ten percent."

	ATTRIBUTE <Priority>
	VALUE "High"
```

The instance name is the label of the element and must be unique within its model.
Toolkit class names: Goal, Problem, Cause, Constraint, Opportunity, AND (AND node in goal models),
AND/OR (OR node in goal models), Concept, Attribute (attribute of a concept), Process, External Process,
Information Set, Split (AND), Join (AND), Split (OR), Individual, Organizational Unit, Role, Resource,
IS Requirement, IS Technical Component, AND and OR (nodes in the technical components model),
Unspecific/Product/Service, Component, Feature, PartOF (AND).
Attribute names: Description; for Goal also Priority and Criticality (Low, Medium, High);
for Problem `type` (Problem, Weakness, Threat); for Attribute `Data Type` (String, Integer, Float, Boolean);
for IS Requirement `Type` (Functional, Nonfunctional).

Every relation is a `4EM_Relation` between two instances of the same model, written after the instances.
Its kind goes into the Type attribute:

```
RELATION <4EM_Relation>
	FROM <Late deliveries> : <Problem>
	TO <Increase sales> : <Goal>

	ATTRIBUTE <Positions>
	VALUE "EDGE 0 index:5"

	ATTRIBUTE <Type>
	VALUE "Hinders"
```

Type values per model type, exactly as written (case matters); no other pairs are allowed:

- Goal Model: Supports (Goal or Opportunity to Goal), Hinders (Problem, Constraint or Goal to Goal),
  Contradicts (Goal to Goal), Causes (Cause to Problem or Opportunity)
- Technical Components and Requirements Model, lower case: supports (IS Technical Component to
  IS Technical Component or IS Requirement), hinders (IS Technical Component to IS Technical Component)
- Product-Service-Model: requires (Feature to Unspecific/Product/Service or Component)
- Concepts Model: 1:1, 1:n or n:m (Concept to Concept, always one of the three)
- Business Process Model: Input (Information Set to Process or External Process),
  Output (Process or External Process to Information Set)
- Actors and Resources Model: plays (Individual to Role), works in (Role to Organizational Unit),
  belongs to (Resource to Organizational Unit), responsible for (Role or Organizational Unit to Resource)

Leave the value empty (`""`) for:

- a link between an AND, AND/OR, OR or PartOF (AND) node and an element, in either direction:
  Goal, Problem, Opportunity; IS Technical Component, IS Requirement; Unspecific/Product/Service,
  Component, Feature
- a link between a split or join node and a Process, External Process or Information Set, in either direction
- Concept to Attribute; Component or Unspecific/Product/Service to Unspecific/Product/Service (part of)
- any other link between two elements of an Actors and Resources Model

A sub-element is never linked to its parent directly: sub-goal to AND node, AND node to parent goal.
Two processes are linked through an Information Set (Output, then Input), not directly.

Positions are placeholders and may be left out; the layout is computed afterwards and fills them in.
