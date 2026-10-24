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

Type values: Supports, Hinders, Contradicts, Causes, requires, Input (Information Set to Process),
Output (Process to Information Set), plays (Individual to Role), works in (Role to Organizational Unit),
belongs to (Resource to Organizational Unit), responsible for (Role or Organizational Unit to Resource),
1:1, 1:n or n:m (between concepts). Leave the value empty (`""`) for links to and from AND, OR, split,
join and PartOF nodes, for a concept to its attribute, a feature of a product, and any other link.

Positions are placeholders; the layout is computed afterwards. Number the index values in order of appearance.
