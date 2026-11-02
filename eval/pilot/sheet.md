# Hand sample

For each fact: is it in the model? yes, partial or no. Rate in `answers.yaml`.

## Model 1

```
## ActorsResourcesModel 'Actors and resources Holmberg Kitchens'
1. Individual 'Ms Lindqvist'
2. OrganizationalUnit 'Holmberg Kitchens' (description: family business)
3. OrganizationalUnit 'Sales department'
4. OrganizationalUnit 'Workshop'
5. Resource 'CNC saw'
6. Resource 'Delivery van' (description: Nobody is responsible for its maintenance)
7. Role 'Kitchen planner'
8. Role 'Sales manager'
9. Role 'Workshop foreman'
10. BelongsTo: Resource 'CNC saw' -> OrganizationalUnit 'Workshop'
11. BelongsTo: Resource 'Delivery van' -> OrganizationalUnit 'Workshop'
12. PartOf: OrganizationalUnit 'Sales department' -> OrganizationalUnit 'Holmberg Kitchens'
13. PartOf: OrganizationalUnit 'Workshop' -> OrganizationalUnit 'Holmberg Kitchens'
14. Plays: Individual 'Ms Lindqvist' -> Role 'Sales manager'
15. WorksIn: Role 'Kitchen planner' -> OrganizationalUnit 'Sales department'
16. WorksIn: Role 'Sales manager' -> OrganizationalUnit 'Sales department'
17. WorksIn: Role 'Workshop foreman' -> OrganizationalUnit 'Workshop'

## BusinessProcessModel 'Order process Holmberg Kitchens'
18. ExternalProcess 'Customer'
19. InformationSet 'Finished kitchen'
20. InformationSet 'Installed kitchen'
21. InformationSet 'Kitchen plan'
22. InformationSet 'Paper form with measurements'
23. InformationSet 'Parts list in CNC control software'
24. Process 'Cut and assemble kitchen'
25. Process 'Deliver and install kitchen'
26. Process 'Type measurements into planning software and draw kitchen plan'
27. Process 'Type parts list into CNC control software'
28. Process 'Visit customer and write measurements on paper form'
29. Input: InformationSet 'Finished kitchen' -> Process 'Deliver and install kitchen'
30. Input: InformationSet 'Kitchen plan' -> Process 'Type parts list into CNC control software'
31. Input: InformationSet 'Paper form with measurements' -> Process 'Type measurements into planning software and draw kitchen plan'
32. Input: InformationSet 'Paper form with measurements' -> Process 'Visit customer and write measurements on paper form'
33. Input: InformationSet 'Parts list in CNC control software' -> Process 'Cut and assemble kitchen'
34. Output: ExternalProcess 'Customer' -> InformationSet 'Paper form with measurements'
35. Output: Process 'Cut and assemble kitchen' -> InformationSet 'Finished kitchen'
36. Output: Process 'Deliver and install kitchen' -> InformationSet 'Installed kitchen'
37. Output: Process 'Type measurements into planning software and draw kitchen plan' -> InformationSet 'Kitchen plan'
38. Output: Process 'Type parts list into CNC control software' -> InformationSet 'Parts list in CNC control software'
39. Output: Process 'Visit customer and write measurements on paper form' -> InformationSet 'Paper form with measurements'

## GoalsModel 'Goals Holmberg Kitchens'
40. Cause 'The workshop already works at full capacity'
41. Goal 'Deliver every kitchen on the promised date'
42. Goal 'Halve the number of customer complaints'
43. Goal 'Sell 20 percent more kitchens than last year'
44. Problem 'Complaints are not recorded anywhere and nobody deals with them in a fixed way' (kind: Problem)
45. Problem 'Kitchens are often delivered late' (kind: Problem)
46. Problem 'Measurement errors are only noticed during installation' (kind: Problem)
47. Causes: Cause 'The workshop already works at full capacity' -> Problem 'Kitchens are often delivered late'
48. Contradicts: Goal 'Sell 20 percent more kitchens than last year' -> Goal 'Deliver every kitchen on the promised date'
49. Hinders: Problem 'Complaints are not recorded anywhere and nobody deals with them in a fixed way' -> Goal 'Halve the number of customer complaints'
50. Hinders: Problem 'Kitchens are often delivered late' -> Goal 'Deliver every kitchen on the promised date'
51. Hinders: Problem 'Measurement errors are only noticed during installation' -> Goal 'Halve the number of customer complaints'
```

Facts:

- F2: Goal: deliver every kitchen on the date promised to the customer
- F30: Resource: CNC saw
- F23: Individual: Ms Lindqvist
- F60: Process: installation of the kitchen
- F37: Process: visit the customer and take the measurements

## Model 2

```
## Process 'Compliance Audit Process'
1. EndEvent #1
2. ExclusiveGateway 'All criteria met?'
3. StartEvent #1
4. Task 'Award certification'
5. Task 'Conduct self-assessment'
6. Task 'External audit: auditors review processes and identify gaps or issues'
7. Task 'Gather evidence'
8. Task 'Issue official documents'
9. Task 'Make necessary corrections or improvements'
10. Task 'Prepare documentation'
11. Task 'Schedule compliance audit'
12. Task 'Undergo final audit'
13. SequenceFlow: ExclusiveGateway 'All criteria met?' -> Task 'Award certification' (condition: All criteria met)
14. SequenceFlow: StartEvent #1 -> Task 'Schedule compliance audit'
15. SequenceFlow: Task 'Award certification' -> Task 'Issue official documents'
16. SequenceFlow: Task 'Conduct self-assessment' -> Task 'External audit: auditors review processes and identify gaps or issues'
17. SequenceFlow: Task 'External audit: auditors review processes and identify gaps or issues' -> Task 'Make necessary corrections or improvements'
18. SequenceFlow: Task 'Gather evidence' -> Task 'Conduct self-assessment'
19. SequenceFlow: Task 'Issue official documents' -> EndEvent #1
20. SequenceFlow: Task 'Make necessary corrections or improvements' -> Task 'Undergo final audit'
21. SequenceFlow: Task 'Prepare documentation' -> Task 'Gather evidence'
22. SequenceFlow: Task 'Schedule compliance audit' -> Task 'Prepare documentation'
23. SequenceFlow: Task 'Undergo final audit' -> ExclusiveGateway 'All criteria met?'
```

Facts:

- F18: Task: award certification
- F3: Task: gather evidence
- F14: Identify gaps or issues happens before Make corrections or improvements
- F21: Award certification happens before Issue official documents
- F20: Task: issue official documents

## Model 3

```
## Arrangement 'Community garden behind Linden Court'
1. Absence #1 (from: 2027-07-05; to: 2027-08-15)
2. Duty #1 (label: Water the vegetable beds)
3. Duty #2 (label: Mow the lawn; weekdays: saturday)
4. Duty #3 (label: Look after the compost)
5. Duty #4 (label: Order seeds)
6. Duty #5 (label: Repair the garden tools)
7. Duty #6 (label: Keep the shed key and open the shed for deliveries)
8. Member #1 (label: Rosa)
9. Member #2 (label: Kofi)
10. Member #3 (label: Ilse)
11. Member #4 (label: Marek)
12. Member #5 (label: Yuki)
13. Rotation #1 (every: 1; label: Watering; starting: 2027-05-03; unit: week)
14. AbsenceOf: Absence #1 -> Member #2
15. ResponsibleIs: Duty #1 -> Rotation #1
16. ResponsibleIs: Duty #2 -> Member #2
17. ResponsibleIs: Duty #3 -> Member #2
18. ResponsibleIs: Duty #4 -> Member #3
19. ResponsibleIs: Duty #5 -> Member #4
20. ResponsibleIs: Duty #6 -> Member #5
21. Turn: Rotation #1 -> Member #1 (position: 1)
22. Turn: Rotation #1 -> Member #2 (position: 2)
```

Facts:

- F8: A watering rotation
- F15: Rosa and Kofi were the first to volunteer when the garden opened
- F33: Nobody takes over the mowing during Kofi's absence
- F7: Duty: watering the vegetable beds
- F19: Duty: looking after the compost

## Model 4

```
## ActorsResourcesModel 'Actors and Resources Model'
1. OrganizationalUnit 'Company'
2. OrganizationalUnit 'Product development department'
3. Role 'Product owner' (description: Product owner for the heat pump Smart-Heat)
4. PartOf: OrganizationalUnit 'Product development department' -> OrganizationalUnit 'Company'
5. WorksIn: Role 'Product owner' -> OrganizationalUnit 'Product development department'

## BusinessProcessModel 'Product innovation process'
6. InformationSet 'Customer survey'
7. InformationSet 'List of target features'
8. InformationSet 'Specification document'
9. Process 'Define product specification'
10. Process 'Target setting'
11. Input: InformationSet 'Customer survey' -> Process 'Target setting'
12. Input: InformationSet 'List of target features' -> Process 'Define product specification'
13. Output: Process 'Define product specification' -> InformationSet 'Specification document'
14. Output: Process 'Target setting' -> InformationSet 'List of target features'

## ConceptsModel 'Concepts Model'
15. Concept 'Customer survey' (description: Summarizes what expectations the customers have regarding the next version of the company products)
16. Concept 'Energy consumption' (description: Measured in kilowatt-hours (kWh) per year)
17. Concept 'Energy-efficiency' (description: Calculated as the energy output for heating divided by the energy consumption)
18. Concept 'Feature' (description: A characteristic of the product visible for the customer)
19. Concept 'Specification document' (description: Defines the functional and non-functional characteristics to be achieved by a product)
20. Concept 'Target feature' (description: A feature to be implemented in the next version of the product)

## GoalsModel 'Goals Model'
21. Goal 'Most energy-efficient heating solution on the market'
22. Problem 'Energy consumption of the current product version is too high' (kind: Problem)
23. Hinders: Problem 'Energy consumption of the current product version is too high' -> Goal 'Most energy-efficient heating solution on the market'

## ProductServiceModel 'Product Model'
24. ComposedOf #1
25. Feature 'Energy-efficient'
26. Product 'Smart-Heat'
27. ProductComponent 'Indoor module'
28. ProductComponent 'Outdoor module'
29. Decomposes: ComposedOf #1 -> Product 'Smart-Heat'
30. Refines: ProductComponent 'Indoor module' -> ComposedOf #1
31. Refines: ProductComponent 'Outdoor module' -> ComposedOf #1
32. Requires: Feature 'Energy-efficient' -> Product 'Smart-Heat'

## TechnicalComponentsModel 'Technical Components Model'
33. TechnicalComponent 'Production system'
34. TechnicalComponent 'Version management system'
35. Supports: TechnicalComponent 'Version management system' -> TechnicalComponent 'Production system'
```

Facts:

- F37: Smart-Heat consists of the outdoor module
- F34: Component: indoor module
- F35: Component: outdoor module
- F28: Technical component: version management system
- F51: Specification document defines the functional and non-functional characteristics to be achieved by a product

## Model 5

```
## Collaboration (no name)
1. Participant 'Auditoren' (process: Process 'Audit durchführen')
2. Participant 'Unternehmen' (process: Process 'Compliance-Audit durchlaufen')
3. MessageFlow: EndEvent 'Offizielle Dokumente ausgestellt' [in Process 'Audit durchführen'] -> EndEvent 'Zertifizierung erhalten' [in Process 'Compliance-Audit durchlaufen']
4. MessageFlow: IntermediateThrowEvent 'Abschlussaudit gemeldet' [in Process 'Audit durchführen'] -> IntermediateCatchEvent 'Abschlussaudit durchlaufen' [in Process 'Compliance-Audit durchlaufen']
5. MessageFlow: IntermediateThrowEvent 'Befunde mitgeteilt' [in Process 'Audit durchführen'] -> IntermediateCatchEvent 'Befunde erhalten' [in Process 'Compliance-Audit durchlaufen']
6. MessageFlow: IntermediateThrowEvent 'Unterlagen für externes Audit übergeben' [in Process 'Compliance-Audit durchlaufen'] -> Task 'Prozesse des Unternehmens prüfen' [in Process 'Audit durchführen']

## Process 'Audit durchführen'
7. EndEvent 'Offizielle Dokumente ausgestellt' (trigger: message)
8. ExclusiveGateway 'Alle Kriterien erfüllt?'
9. IntermediateThrowEvent 'Abschlussaudit gemeldet' (trigger: message)
10. IntermediateThrowEvent 'Befunde mitgeteilt' (trigger: message)
11. StartEvent 'Unterlagen erhalten' (trigger: message)
12. Task 'Abschlussaudit durchführen'
13. Task 'Lücken und Mängel identifizieren'
14. Task 'Prozesse des Unternehmens prüfen'
15. Task 'Zertifizierung erteilen'
16. SequenceFlow: ExclusiveGateway 'Alle Kriterien erfüllt?' -> IntermediateThrowEvent 'Abschlussaudit gemeldet' (condition: Alle Kriterien erfüllt)
17. SequenceFlow: IntermediateThrowEvent 'Abschlussaudit gemeldet' -> Task 'Zertifizierung erteilen'
18. SequenceFlow: IntermediateThrowEvent 'Befunde mitgeteilt' -> Task 'Abschlussaudit durchführen'
19. SequenceFlow: StartEvent 'Unterlagen erhalten' -> Task 'Prozesse des Unternehmens prüfen'
20. SequenceFlow: Task 'Abschlussaudit durchführen' -> ExclusiveGateway 'Alle Kriterien erfüllt?'
21. SequenceFlow: Task 'Lücken und Mängel identifizieren' -> IntermediateThrowEvent 'Befunde mitgeteilt'
22. SequenceFlow: Task 'Prozesse des Unternehmens prüfen' -> Task 'Lücken und Mängel identifizieren'
23. SequenceFlow: Task 'Zertifizierung erteilen' -> EndEvent 'Offizielle Dokumente ausgestellt'

## Process 'Compliance-Audit durchlaufen'
24. EndEvent 'Zertifizierung erhalten' (trigger: message), inside Lane 'Interne Teams'
25. IntermediateCatchEvent 'Abschlussaudit durchlaufen' (trigger: message), inside Lane 'Interne Teams'
26. IntermediateCatchEvent 'Befunde erhalten' (trigger: message), inside Lane 'Interne Teams'
27. IntermediateThrowEvent 'Unterlagen für externes Audit übergeben' (trigger: message), inside Lane 'Interne Teams'
28. Lane 'Interne Teams'
29. StartEvent 'Compliance-Audit angesetzt', inside Lane 'Interne Teams'
30. Task 'Dokumentation vorbereiten', inside Lane 'Interne Teams'
31. Task 'Korrekturen und Verbesserungen umsetzen', inside Lane 'Interne Teams'
32. Task 'Nachweise sammeln', inside Lane 'Interne Teams'
33. Task 'Selbstbewertung durchführen', inside Lane 'Interne Teams'
34. SequenceFlow: IntermediateCatchEvent 'Abschlussaudit durchlaufen' -> EndEvent 'Zertifizierung erhalten'
35. SequenceFlow: IntermediateCatchEvent 'Befunde erhalten' -> Task 'Korrekturen und Verbesserungen umsetzen'
36. SequenceFlow: IntermediateThrowEvent 'Unterlagen für externes Audit übergeben' -> IntermediateCatchEvent 'Befunde erhalten'
37. SequenceFlow: StartEvent 'Compliance-Audit angesetzt' -> Task 'Dokumentation vorbereiten'
38. SequenceFlow: Task 'Dokumentation vorbereiten' -> Task 'Nachweise sammeln'
39. SequenceFlow: Task 'Korrekturen und Verbesserungen umsetzen' -> IntermediateCatchEvent 'Abschlussaudit durchlaufen'
40. SequenceFlow: Task 'Nachweise sammeln' -> Task 'Selbstbewertung durchführen'
41. SequenceFlow: Task 'Selbstbewertung durchführen' -> IntermediateThrowEvent 'Unterlagen für externes Audit übergeben'
```

Facts:

- F4: Task: conduct a self-assessment
- F10: Task: identify gaps or issues
- F21: Award certification happens before Issue official documents
- F19: If all criteria are met, Award certification follows the final audit
- F6: Internal teams perform Gather evidence

## Model 6

```
## Arrangement 'Kitchen rota'
1. Duty #1 (label: Clean the kitchen)
2. Duty #2 (label: Wipe the bathroom sink; weekdays: wednesday, saturday)
3. Duty #3 (label: Take out the rubbish)
4. Duty #4 (label: Buy shared supplies)
5. Member #1 (label: Mia)
6. Member #2 (label: Jonas)
7. Member #3 (label: Lea)
8. Rotation #1 (every: 1; label: Kitchen week; starting: 2026-11-09; unit: week)
9. ResponsibleIs: Duty #1 -> Rotation #1
10. ResponsibleIs: Duty #2 -> Rotation #1
11. ResponsibleIs: Duty #3 -> Member #2
12. ResponsibleIs: Duty #4 -> Member #3
13. Turn: Rotation #1 -> Member #1 (position: 1)
14. Turn: Rotation #1 -> Member #2 (position: 2)
15. Turn: Rotation #1 -> Member #3 (position: 3)
```

Facts:

- F9: The rotation starts in the week beginning Monday 9 November 2026
- F11: Jonas is second in the kitchen rotation
- F4: Lea is a member of the flat
- F16: Wiping the bathroom sink happens on Wednesdays and Saturdays
- F23: Lea does the shopping because she is the only one with a car

## Model 7

```
## ActorsResourcesModel 'Actors Heat Pumps'
1. OrganizationalUnit 'Company'
2. OrganizationalUnit 'Product development department'
3. Role 'Product owner Smart-Heat'
4. PartOf: OrganizationalUnit 'Product development department' -> OrganizationalUnit 'Company'
5. WorksIn: Role 'Product owner Smart-Heat' -> OrganizationalUnit 'Product development department'

## BusinessProcessModel 'Product Innovation'
6. InformationSet 'Customer survey'
7. InformationSet 'List of target features'
8. InformationSet 'Specification document'
9. Process 'Define product specification'
10. Process 'Target setting'
11. Input: InformationSet 'Customer survey' -> Process 'Target setting'
12. Input: InformationSet 'List of target features' -> Process 'Define product specification'
13. Output: Process 'Define product specification' -> InformationSet 'Specification document'
14. Output: Process 'Target setting' -> InformationSet 'List of target features'

## ConceptsModel 'Concepts Heat Pumps'
15. Concept 'Customer survey' (description: summarizes what expectations the customers have regarding the next version of the company products)
16. Concept 'Energy consumption' (description: is measured in kilowatt-hours (kWh) per year)
17. Concept 'Energy-efficiency' (description: is calculated as the energy output for heating divided by the energy consumption)
18. Concept 'Feature' (description: is a characteristic of the product visible for the customer)
19. Concept 'Specification document' (description: defines the functional and non-functional characteristics to be achieved by a product)
20. Concept 'Target feature' (description: is a feature to be implemented in the next version of the product)

## GoalsModel 'Goals Heat Pumps'
21. Goal 'Provide the most energy-efficient heating solution on the market'
22. Problem 'Energy consumption of the current product version is too high'
23. Hinders: Problem 'Energy consumption of the current product version is too high' -> Goal 'Provide the most energy-efficient heating solution on the market'

## ProductServiceModel 'Products Heat Pumps'
24. Feature 'Energy-efficient'
25. Product 'Smart-Heat'
26. ProductComponent 'Indoor module'
27. ProductComponent 'Outdoor module'
28. PartOf: ProductComponent 'Indoor module' -> Product 'Smart-Heat'
29. PartOf: ProductComponent 'Outdoor module' -> Product 'Smart-Heat'
30. Requires: Feature 'Energy-efficient' -> Product 'Smart-Heat'

## TechnicalComponentsModel 'Technical Components Heat Pumps'
31. TechnicalComponent 'Production system'
32. TechnicalComponent 'Version management system'
33. Supports: TechnicalComponent 'Version management system' -> TechnicalComponent 'Production system'
```

Facts:

- F2: Problem: the energy consumption of the current product version is too high
- F32: Product: Smart-Heat
- F11: Product owner role is for the product Smart-Heat
- F44: Concept: customer survey
- F46: Concept: feature

## Model 8

```
## Process 'Compliance Audit Process'
1. EndEvent 'Certification issued', inside Lane 'Company'
2. ExclusiveGateway 'All criteria met?', inside Lane 'Company'
3. Lane 'Auditors'
4. Lane 'Company'
5. StartEvent 'Compliance audit scheduled', inside Lane 'Company'
6. Task 'Award certification', inside Lane 'Company'
7. Task 'Conduct self-assessment', inside Lane 'Company'
8. Task 'Gather evidence', inside Lane 'Company'
9. Task 'Identify gaps or issues', inside Lane 'Auditors'
10. Task 'Issue official documents', inside Lane 'Company'
11. Task 'Make necessary corrections or improvements', inside Lane 'Company'
12. Task 'Prepare documentation', inside Lane 'Company'
13. Task 'Review company's processes', inside Lane 'Auditors'
14. Task 'Schedule compliance audit', inside Lane 'Company'
15. Task 'Undergo final audit', inside Lane 'Company'
16. SequenceFlow: ExclusiveGateway 'All criteria met?' -> Task 'Award certification' (condition: All criteria met)
17. SequenceFlow: ExclusiveGateway 'All criteria met?' -> Task 'Make necessary corrections or improvements' (condition: Criteria not met)
18. SequenceFlow: StartEvent 'Compliance audit scheduled' -> Task 'Schedule compliance audit'
19. SequenceFlow: Task 'Award certification' -> Task 'Issue official documents'
20. SequenceFlow: Task 'Conduct self-assessment' -> Task 'Review company's processes'
21. SequenceFlow: Task 'Gather evidence' -> Task 'Conduct self-assessment'
22. SequenceFlow: Task 'Identify gaps or issues' -> Task 'Make necessary corrections or improvements'
23. SequenceFlow: Task 'Issue official documents' -> EndEvent 'Certification issued'
24. SequenceFlow: Task 'Make necessary corrections or improvements' -> Task 'Undergo final audit'
25. SequenceFlow: Task 'Prepare documentation' -> Task 'Gather evidence'
26. SequenceFlow: Task 'Review company's processes' -> Task 'Identify gaps or issues'
27. SequenceFlow: Task 'Schedule compliance audit' -> Task 'Prepare documentation'
28. SequenceFlow: Task 'Undergo final audit' -> ExclusiveGateway 'All criteria met?'
```

Facts:

- F12: Auditors perform Identify gaps or issues
- F11: Auditors perform Review the company's processes
- F17: Decision after the final audit: whether all criteria are met
- F14: Identify gaps or issues happens before Make corrections or improvements
- F5: Internal teams perform Prepare documentation

## Model 9

```
## Arrangement 'Flat share duties Leipzig'
1. Duty #1 (label: Clean the kitchen)
2. Duty #2 (label: Wipe the bathroom sink; weekdays: wednesday, saturday)
3. Duty #3 (label: Take out the rubbish)
4. Duty #4 (label: Buy shared supplies)
5. Member #1 (label: Mia)
6. Member #2 (label: Jonas)
7. Member #3 (label: Lea)
8. Rotation #1 (every: 1; label: Kitchen week; starting: 2026-11-09; unit: week)
9. ResponsibleIs: Duty #1 -> Rotation #1
10. ResponsibleIs: Duty #2 -> Rotation #1
11. ResponsibleIs: Duty #3 -> Member #2
12. ResponsibleIs: Duty #4 -> Member #3
13. Turn: Rotation #1 -> Member #1 (position: 1)
14. Turn: Rotation #1 -> Member #2 (position: 2)
15. Turn: Rotation #1 -> Member #3 (position: 3)
```

Facts:

- F13: After Lea, Mia is on again
- F3: Jonas is a member of the flat
- F8: The turn changes every week
- F15: Wiping the bathroom sink belongs to the kitchen rotation (whoever has the kitchen week does it)
- F14: Duty: wiping the bathroom sink
