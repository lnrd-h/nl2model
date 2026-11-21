# Spot check of the judge

For each fact: is it in the model? yes, partial or no. Rate in `answers.yaml`.

## Model 1

```
## ActorsResourcesModel 'Actors MultiHeat'
1. OrganizationalUnit 'Marketing department'
2. OrganizationalUnit 'MultiHeat'
3. OrganizationalUnit 'Print media group'
4. OrganizationalUnit 'Product development department'
5. OrganizationalUnit 'Social media group'
6. Resource 'Printing press'
7. Role 'Product designer'
8. Role 'Product owner' (description: Product owner for the heat pump Smart-Heat)
9. BelongsTo: Resource 'Printing press' -> OrganizationalUnit 'Print media group'
10. PartOf: OrganizationalUnit 'Marketing department' -> OrganizationalUnit 'MultiHeat'
11. PartOf: OrganizationalUnit 'Print media group' -> OrganizationalUnit 'Marketing department'
12. PartOf: OrganizationalUnit 'Product development department' -> OrganizationalUnit 'MultiHeat'
13. PartOf: OrganizationalUnit 'Social media group' -> OrganizationalUnit 'Marketing department'
14. WorksIn: Role 'Product designer' -> OrganizationalUnit 'Product development department'
15. WorksIn: Role 'Product owner' -> OrganizationalUnit 'Product development department'

## BusinessProcessModel 'Product innovation and marketing campaign'
16. AndJoin #1
17. AndSplit #1
18. InformationSet 'Campaign plan'
19. InformationSet 'Campaign result document'
20. InformationSet 'Campaign statistics'
21. InformationSet 'Campaign target document'
22. InformationSet 'Customer survey'
23. InformationSet 'Design description'
24. InformationSet 'List of target features'
25. InformationSet 'Specification document'
26. Process 'Define product specification'
27. Process 'Plan marketing campaign'
28. Process 'Product design'
29. Process 'Run print media campaign'
30. Process 'Run social media campaign'
31. Process 'Supervise campaign results'
32. Process 'Target setting'
33. FlowIn: InformationSet 'Campaign plan' -> AndSplit #1
34. FlowIn: Process 'Run print media campaign' -> AndJoin #1
35. FlowIn: Process 'Run social media campaign' -> AndJoin #1
36. FlowOut: AndJoin #1 -> Process 'Supervise campaign results'
37. FlowOut: AndSplit #1 -> Process 'Run print media campaign'
38. FlowOut: AndSplit #1 -> Process 'Run social media campaign'
39. Input: InformationSet 'Campaign target document' -> Process 'Plan marketing campaign'
40. Input: InformationSet 'Customer survey' -> Process 'Target setting'
41. Input: InformationSet 'List of target features' -> Process 'Define product specification'
42. Input: InformationSet 'Specification document' -> Process 'Product design'
43. Output: Process 'Define product specification' -> InformationSet 'Specification document'
44. Output: Process 'Plan marketing campaign' -> InformationSet 'Campaign plan'
45. Output: Process 'Product design' -> InformationSet 'Design description'
46. Output: Process 'Run print media campaign' -> InformationSet 'Campaign statistics'
47. Output: Process 'Run social media campaign' -> InformationSet 'Campaign statistics'
48. Output: Process 'Supervise campaign results' -> InformationSet 'Campaign result document'
49. Output: Process 'Target setting' -> InformationSet 'List of target features'

## ConceptsModel 'Concepts'
50. Concept 'Campaign plan' (description: Describes what social media activities and print media products are part of the campaign)
51. Concept 'Campaign result document' (description: Summarizes the statistics and compares them with the attributes in the campaign target document)
52. Concept 'Campaign statistics' (description: Summarizes the response rates for the social media and print media activities)
53. Concept 'Campaign target document'
54. Concept 'Customer survey' (description: Summarizes what expectations the customers have regarding the next version of the company products)
55. Concept 'Design description' (description: Defines the main building blocks of a product, their interfaces and dependencies)
56. Concept 'Energy consumption' (description: Measured in kilowatt-hours (kWh) per year)
57. Concept 'Energy-efficiency' (description: Calculated as the energy output for heating divided by the energy consumption)
58. Concept 'Feature' (description: A characteristic of the product visible for the customer)
59. Concept 'Heat pump' (description: Extracts heat from water or the air, amplifies it and provides it to heat buildings)
60. Concept 'Specification document' (description: Defines the functional and non-functional characteristics to be achieved by a product)
61. Concept 'Target feature' (description: A feature to be implemented in the next version of the product)
62. Concept 'Zero-emission energy production' (description: Energy is produced without causing CO2 emissions)
63. ConceptAttribute 'Campaign budget' (data_type: Float)
64. ConceptAttribute 'Campaign end date' (data_type: String)
65. ConceptAttribute 'Campaign start date' (data_type: String)
66. ConceptAttribute 'Energy consumption (2)' (data_type: Float)
67. ConceptAttribute 'Energy-efficiency (2)' (data_type: Float)
68. ConceptAttribute 'List of features' (data_type: String)
69. ConceptAttribute 'Target group' (data_type: String)
70. Association: Concept 'Campaign result document' -> Concept 'Campaign statistics' (cardinality: 1:1)
71. Association: Concept 'Campaign result document' -> Concept 'Campaign target document' (cardinality: 1:1)
72. HasAttribute: Concept 'Campaign target document' -> ConceptAttribute 'Campaign budget'
73. HasAttribute: Concept 'Campaign target document' -> ConceptAttribute 'Campaign end date'
74. HasAttribute: Concept 'Campaign target document' -> ConceptAttribute 'Campaign start date'
75. HasAttribute: Concept 'Campaign target document' -> ConceptAttribute 'Target group'
76. HasAttribute: Concept 'Heat pump' -> ConceptAttribute 'Energy consumption (2)'
77. HasAttribute: Concept 'Heat pump' -> ConceptAttribute 'Energy-efficiency (2)'
78. HasAttribute: Concept 'Heat pump' -> ConceptAttribute 'List of features'

## GoalsModel 'Goals MultiHeat'
79. Constraint 'Maximum energy production of the photovoltaic module is 50 kWh'
80. Goal 'Develop a new heat extractor with very low energy consumption'
81. Goal 'Minimize the energy consumption of the heat pump'
82. Goal 'Produce the remaining energy required by the heat pump with the integrated photovoltaic module'
83. Goal 'Provide the most energy-efficient heating solution on the market'
84. Goal 'Re-design the existing heat extractor by adapting it for a new refrigerant'
85. GoalAnd #1
86. GoalOr #1
87. Problem 'Energy consumption of the current product version is too high' (kind: Problem)
88. Problem 'New refrigerants are very expensive' (kind: Problem)
89. Problem 'Short period available for the development' (kind: Problem)
90. Decomposes: GoalAnd #1 -> Goal 'Provide the most energy-efficient heating solution on the market'
91. Decomposes: GoalOr #1 -> Goal 'Minimize the energy consumption of the heat pump'
92. Hinders: Constraint 'Maximum energy production of the photovoltaic module is 50 kWh' -> Goal 'Produce the remaining energy required by the heat pump with the integrated photovoltaic module'
93. Hinders: Problem 'Energy consumption of the current product version is too high' -> Goal 'Provide the most energy-efficient heating solution on the market'
94. Hinders: Problem 'New refrigerants are very expensive' -> Goal 'Re-design the existing heat extractor by adapting it for a new refrigerant'
95. Hinders: Problem 'Short period available for the development' -> Goal 'Develop a new heat extractor with very low energy consumption'
96. Refines: Goal 'Develop a new heat extractor with very low energy consumption' -> GoalOr #1
97. Refines: Goal 'Minimize the energy consumption of the heat pump' -> GoalAnd #1
98. Refines: Goal 'Produce the remaining energy required by the heat pump with the integrated photovoltaic module' -> GoalAnd #1
99. Refines: Goal 'Re-design the existing heat extractor by adapting it for a new refrigerant' -> GoalOr #1

## ProductServiceModel 'Products and services'
100. ComposedOf #1
101. ComposedOf #2
102. ComposedOf #3
103. Feature 'Energy-efficient'
104. Feature 'Zero-emission energy production'
105. Product 'Maintenance and trouble-shooting' (description: Service product)
106. Product 'Service kit'
107. Product 'Smart-Heat' (description: Heat pump)
108. ProductComponent 'Annual service' (description: Service module)
109. ProductComponent 'Indoor module'
110. ProductComponent 'Outdoor air exchange unit'
111. ProductComponent 'Outdoor module'
112. ProductComponent 'Photovoltaic module'
113. ProductComponent 'Repair' (description: Service module)
114. Decomposes: ComposedOf #1 -> Product 'Smart-Heat'
115. Decomposes: ComposedOf #2 -> ProductComponent 'Outdoor module'
116. Decomposes: ComposedOf #3 -> Product 'Maintenance and trouble-shooting'
117. Refines: Product 'Service kit' -> ComposedOf #3
118. Refines: ProductComponent 'Annual service' -> ComposedOf #3
119. Refines: ProductComponent 'Indoor module' -> ComposedOf #1
120. Refines: ProductComponent 'Outdoor air exchange unit' -> ComposedOf #2
121. Refines: ProductComponent 'Outdoor module' -> ComposedOf #1
122. Refines: ProductComponent 'Photovoltaic module' -> ComposedOf #2
123. Refines: ProductComponent 'Repair' -> ComposedOf #3
124. Requires: Feature 'Energy-efficient' -> Product 'Smart-Heat'
125. Requires: Feature 'Zero-emission energy production' -> ProductComponent 'Photovoltaic module'

## TechnicalComponentsModel 'Technical components'
126. TechAnd #1
127. TechAnd #2
128. TechnicalComponent 'Database system'
129. TechnicalComponent 'Production system'
130. TechnicalComponent 'SM authoring system'
131. TechnicalComponent 'SM life system'
132. TechnicalComponent 'SM repository'
133. TechnicalComponent 'Social media studio'
134. TechnicalComponent 'Transaction middleware'
135. TechnicalComponent 'User interface component'
136. TechnicalComponent 'Version management system'
137. Decomposes: TechAnd #1 -> TechnicalComponent 'Production system'
138. Decomposes: TechAnd #2 -> TechnicalComponent 'Social media studio'
139. Refines: TechnicalComponent 'Database system' -> TechAnd #1
140. Refines: TechnicalComponent 'SM authoring system' -> TechAnd #2
141. Refines: TechnicalComponent 'SM life system' -> TechAnd #2
142. Refines: TechnicalComponent 'Transaction middleware' -> TechAnd #1
143. Refines: TechnicalComponent 'User interface component' -> TechAnd #1
144. Supports: TechnicalComponent 'SM repository' -> TechnicalComponent 'SM authoring system'
145. Supports: TechnicalComponent 'SM repository' -> TechnicalComponent 'SM life system'
146. Supports: TechnicalComponent 'Version management system' -> TechnicalComponent 'Production system'
```

Facts:

- F103: SM repository is a component of the SM authoring system
- F85: Technical component: production system
- F83: Marketing department is responsible for run print media campaign

## Model 2

```
## ActorsResourcesModel 'Actors Heat Pumps'
1. Individual 'I'
2. OrganizationalUnit 'Company'
3. OrganizationalUnit 'Product development department'
4. Role 'Product owner'
5. PartOf: OrganizationalUnit 'Product development department' -> OrganizationalUnit 'Company'
6. Plays: Individual 'I' -> Role 'Product owner'
7. WorksIn: Role 'Product owner' -> OrganizationalUnit 'Product development department'

## BusinessProcessModel 'Product innovation process'
8. InformationSet 'Customer survey' (description: Provides an overview of what our customers expect for the next version of our products.)
9. InformationSet 'Specification document' (description: Defines the functional and non-functional characteristics to be offered by the product.)
10. InformationSet 'Target feature list'
11. Process 'Define product specification'
12. Process 'Target setting'
13. Input: InformationSet 'Customer survey' -> Process 'Target setting'
14. Input: InformationSet 'Target feature list' -> Process 'Define product specification'
15. Output: Process 'Define product specification' -> InformationSet 'Specification document'
16. Output: Process 'Target setting' -> InformationSet 'Target feature list'

## GoalsModel 'Goals Heat Pumps'
17. Goal 'Provide the most energy-efficient heating solution on the market' (priority: High)
18. Problem 'Energy consumption of the current product version is too high' (kind: Problem)
19. Hinders: Problem 'Energy consumption of the current product version is too high' -> Goal 'Provide the most energy-efficient heating solution on the market'

## ProductServiceModel 'Smart-Heat product'
20. ComposedOf #1
21. Product 'Smart-Heat' (description: The next version we will offer on the market.)
22. ProductComponent 'Indoor module'
23. ProductComponent 'Outdoor module'
24. Decomposes: ComposedOf #1 -> Product 'Smart-Heat'
25. Refines: ProductComponent 'Indoor module' -> ComposedOf #1
26. Refines: ProductComponent 'Outdoor module' -> ComposedOf #1

## TechnicalComponentsModel 'IT systems'
27. TechnicalComponent 'Production system'
28. TechnicalComponent 'Version management system'
29. Supports: TechnicalComponent 'Version management system' -> TechnicalComponent 'Production system'
```

Facts:

- F7: Smart-Heat is the next version the company will offer on the market
- F22: Product owner is in charge of target setting (one of 'its two steps')
- F15: Product owner is responsible for solving the problem 'energy consumption too high'

## Model 3

```
## Collaboration (no name)
1. Participant 'Room Service' (process: Process 'Room Service')

## Process 'Room Service'
2. EndEvent 'Order completed', inside Lane 'Waiter'
3. Lane 'Kitchen'
4. Lane 'Room-Service Manager'
5. Lane 'Sommelier'
6. Lane 'Waiter'
7. ParallelGateway #1, inside Lane 'Room-Service Manager'
8. ParallelGateway #2, inside Lane 'Waiter'
9. StartEvent 'Guest calls room service', inside Lane 'Room-Service Manager'
10. Task 'Assign order to waiter', inside Lane 'Room-Service Manager'
11. Task 'Debit guest's account', inside Lane 'Waiter'
12. Task 'Deliver order to guest's room', inside Lane 'Waiter'
13. Task 'Fetch wine and prepare alcoholic beverages', inside Lane 'Sommelier'
14. Task 'Give order to sommelier', inside Lane 'Room-Service Manager'
15. Task 'Prepare food', inside Lane 'Kitchen'
16. Task 'Ready cart and prepare nonalcoholic drinks', inside Lane 'Waiter'
17. Task 'Submit order ticket to kitchen', inside Lane 'Room-Service Manager'
18. Task 'Take down order', inside Lane 'Room-Service Manager'
19. SequenceFlow: ParallelGateway #1 -> Task 'Fetch wine and prepare alcoholic beverages'
20. SequenceFlow: ParallelGateway #1 -> Task 'Prepare food'
21. SequenceFlow: ParallelGateway #1 -> Task 'Ready cart and prepare nonalcoholic drinks'
22. SequenceFlow: ParallelGateway #2 -> Task 'Deliver order to guest's room'
23. SequenceFlow: StartEvent 'Guest calls room service' -> Task 'Take down order'
24. SequenceFlow: Task 'Assign order to waiter' -> ParallelGateway #1
25. SequenceFlow: Task 'Debit guest's account' -> EndEvent 'Order completed'
26. SequenceFlow: Task 'Deliver order to guest's room' -> Task 'Debit guest's account'
27. SequenceFlow: Task 'Fetch wine and prepare alcoholic beverages' -> ParallelGateway #2
28. SequenceFlow: Task 'Give order to sommelier' -> Task 'Assign order to waiter'
29. SequenceFlow: Task 'Prepare food' -> ParallelGateway #2
30. SequenceFlow: Task 'Ready cart and prepare nonalcoholic drinks' -> ParallelGateway #2
31. SequenceFlow: Task 'Submit order ticket to kitchen' -> Task 'Give order to sommelier'
32. SequenceFlow: Task 'Take down order' -> Task 'Submit order ticket to kitchen'
```

Facts:

- F24: Assign the order to the waiter happens before Ready a cart
- F33: Deliver the order happens before Return to the room-service station
- F36: Return to the room-service station happens before Debit the guest's account

## Model 4

```
## Process 'Annual Audit Process'
1. EndEvent 'Audit closed', inside Lane 'Central Audit Team'
2. ExclusiveGateway 'Approved?', inside Lane 'Audit Director'
3. ExclusiveGateway 'Discrepancies found?', inside Lane 'Central Audit Team'
4. ExclusiveGateway 'High risk identified?', inside Lane 'Central Audit Team'
5. InclusiveGateway #1, inside Lane 'Central Audit Team'
6. InclusiveGateway 'Site visits required?', inside Lane 'Central Audit Team'
7. Lane 'Audit Coordinator'
8. Lane 'Audit Director'
9. Lane 'Central Audit Team'
10. Lane 'Compliance Team'
11. Lane 'Regional Office'
12. ParallelGateway #1
13. ParallelGateway #2, inside Lane 'Central Audit Team'
14. ParallelGateway #3, inside Lane 'Central Audit Team'
15. ParallelGateway #4, inside Lane 'Central Audit Team'
16. ParallelGateway #5, inside Lane 'Central Audit Team'
17. ParallelGateway #6, inside Lane 'Central Audit Team'
18. ParallelGateway 'Detailed investigation', inside Lane 'Central Audit Team'
19. ParallelGateway 'Risk assessment', inside Lane 'Central Audit Team'
20. StartEvent 'Audit initiated', inside Lane 'Audit Coordinator'
21. Task 'Archive report', inside Lane 'Central Audit Team'
22. Task 'Check regulatory updates', inside Lane 'Compliance Team'
23. Task 'Close audit process', inside Lane 'Central Audit Team'
24. Task 'Compile audit report', inside Lane 'Central Audit Team'
25. Task 'Conduct data analysis', inside Lane 'Central Audit Team'
26. Task 'Conduct interviews', inside Lane 'Central Audit Team'
27. Task 'Conduct site visits', inside Lane 'Central Audit Team'
28. Task 'Distribute final report to executive board', inside Lane 'Central Audit Team'
29. Task 'Evaluate compliance risks', inside Lane 'Central Audit Team'
30. Task 'Evaluate financial risks', inside Lane 'Central Audit Team'
31. Task 'Evaluate operational risks', inside Lane 'Central Audit Team'
32. Task 'Gather necessary documents', inside Lane 'Regional Office'
33. Task 'Prepare financial statements', inside Lane 'Regional Office'
34. Task 'Provide clarifications', inside Lane 'Regional Office'
35. Task 'Request clarifications from regional office', inside Lane 'Central Audit Team'
36. Task 'Review audit report', inside Lane 'Audit Director'
37. Task 'Review submission', inside Lane 'Central Audit Team'
38. Task 'Send notification to regional office', inside Lane 'Audit Coordinator'
39. Task 'Submit documents to central audit team', inside Lane 'Regional Office'
40. Task 'Update report and resubmit', inside Lane 'Central Audit Team'
41. SequenceFlow: ExclusiveGateway 'Approved?' -> ParallelGateway #5
42. SequenceFlow: ExclusiveGateway 'Approved?' -> Task 'Update report and resubmit'
43. SequenceFlow: ExclusiveGateway 'Discrepancies found?' -> ParallelGateway 'Risk assessment'
44. SequenceFlow: ExclusiveGateway 'Discrepancies found?' -> Task 'Request clarifications from regional office'
45. SequenceFlow: ExclusiveGateway 'High risk identified?' -> ParallelGateway 'Detailed investigation'
46. SequenceFlow: ExclusiveGateway 'High risk identified?' -> Task 'Compile audit report'
47. SequenceFlow: InclusiveGateway #1 -> ParallelGateway #4
48. SequenceFlow: InclusiveGateway 'Site visits required?' -> InclusiveGateway #1
49. SequenceFlow: InclusiveGateway 'Site visits required?' -> Task 'Conduct site visits'
50. SequenceFlow: ParallelGateway #1 -> Task 'Check regulatory updates'
51. SequenceFlow: ParallelGateway #1 -> Task 'Prepare financial statements'
52. SequenceFlow: ParallelGateway #2 -> Task 'Submit documents to central audit team'
53. SequenceFlow: ParallelGateway #3 -> ExclusiveGateway 'High risk identified?'
54. SequenceFlow: ParallelGateway #4 -> Task 'Compile audit report'
55. SequenceFlow: ParallelGateway #5 -> Task 'Archive report'
56. SequenceFlow: ParallelGateway #5 -> Task 'Distribute final report to executive board'
57. SequenceFlow: ParallelGateway #6 -> Task 'Close audit process'
58. SequenceFlow: ParallelGateway 'Detailed investigation' -> InclusiveGateway 'Site visits required?'
59. SequenceFlow: ParallelGateway 'Detailed investigation' -> Task 'Conduct data analysis'
60. SequenceFlow: ParallelGateway 'Detailed investigation' -> Task 'Conduct interviews'
61. SequenceFlow: ParallelGateway 'Risk assessment' -> Task 'Evaluate compliance risks'
62. SequenceFlow: ParallelGateway 'Risk assessment' -> Task 'Evaluate financial risks'
63. SequenceFlow: ParallelGateway 'Risk assessment' -> Task 'Evaluate operational risks'
64. SequenceFlow: StartEvent 'Audit initiated' -> Task 'Send notification to regional office'
65. SequenceFlow: Task 'Archive report' -> ParallelGateway #6
66. SequenceFlow: Task 'Check regulatory updates' -> ParallelGateway #2
67. SequenceFlow: Task 'Close audit process' -> EndEvent 'Audit closed'
68. SequenceFlow: Task 'Compile audit report' -> Task 'Review audit report'
69. SequenceFlow: Task 'Conduct data analysis' -> ParallelGateway #4
70. SequenceFlow: Task 'Conduct interviews' -> ParallelGateway #4
71. SequenceFlow: Task 'Conduct site visits' -> InclusiveGateway #1
72. SequenceFlow: Task 'Distribute final report to executive board' -> ParallelGateway #6
73. SequenceFlow: Task 'Evaluate compliance risks' -> ParallelGateway #3
74. SequenceFlow: Task 'Evaluate financial risks' -> ParallelGateway #3
75. SequenceFlow: Task 'Evaluate operational risks' -> ParallelGateway #3
76. SequenceFlow: Task 'Gather necessary documents' -> ParallelGateway #2
77. SequenceFlow: Task 'Prepare financial statements' -> Task 'Gather necessary documents'
78. SequenceFlow: Task 'Provide clarifications' -> Task 'Review submission'
79. SequenceFlow: Task 'Request clarifications from regional office' -> Task 'Provide clarifications'
80. SequenceFlow: Task 'Review audit report' -> ExclusiveGateway 'Approved?'
81. SequenceFlow: Task 'Review submission' -> ExclusiveGateway 'Discrepancies found?'
82. SequenceFlow: Task 'Send notification to regional office' -> ParallelGateway #1
83. SequenceFlow: Task 'Submit documents to central audit team' -> Task 'Review submission'
84. SequenceFlow: Task 'Update report and resubmit' -> Task 'Review audit report'
```

Facts:

- F21: Task: conduct a risk assessment
- F36: The audit director performs Review the report
- F28: Task: detailed investigation

## Model 5

```
## Arrangement 'Kitchen rota'
1. Duty #1 (label: Clean the kitchen)
2. Duty #2 (label: Wipe the bathroom sink; weekdays: wednesday, saturday)
3. Duty #3 (label: Take out the rubbish)
4. Duty #4 (label: Buy shared supplies)
5. Member #1 (label: Mia)
6. Member #2 (label: Jonas)
7. Member #3 (label: Lea)
8. Rotation #1 (every: 1; starting: 2026-11-09; unit: week)
9. ResponsibleIs: Duty #1 -> Rotation #1
10. ResponsibleIs: Duty #2 -> Rotation #1
11. ResponsibleIs: Duty #3 -> Member #2
12. ResponsibleIs: Duty #4 -> Member #3
13. Turn: Rotation #1 -> Member #1 (position: 1)
14. Turn: Rotation #1 -> Member #2 (position: 2)
15. Turn: Rotation #1 -> Member #3 (position: 3)
```

Facts:

- F22: Buying shared supplies is always Lea's job
- F1: Mia, Jonas and Lea share a flat in Leipzig
- F20: Jonas leaves the house earliest (reason for the rubbish duty)

## Model 6

```
## Arrangement 'Riverside Community Choir organisation'
1. Absence #1 (from: 2027-06-01; to: 2027-07-31)
2. Duty #1 (label: Prepare tea and biscuits; weekdays: thursday)
3. Duty #2 (label: Set up the chairs; weekdays: thursday)
4. Duty #3 (label: Bring the music stands to the concert hall and back)
5. Duty #4 (label: Keep the membership list up to date)
6. Member #1 (label: Agnes)
7. Member #2 (label: Bill)
8. Member #3 (label: Chen)
9. Member #4 (label: Dorota)
10. Member #5 (label: Emeka)
11. Rotation #1 (every: 1; label: Refreshments and chairs; starting: 2027-02-01; unit: month)
12. Rotation #2 (every: 3; label: Music stands transport; starting: 2027-01-01; unit: month)
13. AbsenceOf: Absence #1 -> Member #1
14. ResponsibleIs: Duty #1 -> Rotation #1
15. ResponsibleIs: Duty #2 -> Rotation #1
16. ResponsibleIs: Duty #3 -> Rotation #2
17. ResponsibleIs: Duty #4 -> Member #4
18. Turn: Rotation #1 -> Member #1 (position: 1)
19. Turn: Rotation #1 -> Member #2 (position: 2)
20. Turn: Rotation #1 -> Member #3 (position: 3)
21. Turn: Rotation #1 -> Member #4 (position: 4)
22. Turn: Rotation #1 -> Member #5 (position: 5)
23. Turn: Rotation #2 -> Member #2 (position: 1)
24. Turn: Rotation #2 -> Member #3 (position: 3)
25. Turn: Rotation #2 -> Member #5 (position: 2)
```

Facts:

- F32: Keeping the membership list up to date is Dorota's
- F18: Emeka is fifth in the monthly rotation (alphabetical order of first names)
- F31: The treasurer role is Dorota's
