# BPMN import check

Measures the validity level "importable" for BPMN: opens every file with bpmn-js in a headless Chrome and counts which
objects and relations of the file were drawn. It is a measuring tool, not part of the framework.

```
npm ci
node check.mjs ../../runs/main/bpmn_A_glm ... --out result.json --summary ../../eval/results/import_bpmn.md
```

A missing shape or edge counts as a failure even when the import reports nothing: bpmn-js leaves elements without
diagram data out without a warning.
