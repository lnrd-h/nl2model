# Änderungen an Kern und Format nach dem Einfrieren

Format, Anbindungsverfahren und Kern sind mit dem Tag `freeze-1` eingefroren (02.11.2026,
Paketformat `format: 1`), bevor die Minisprache angebunden wird.
Jede spätere Änderung an `src/nl2model/` oder am Paketformat steht hier, mit Anlass. Ist
der Anlass die Anbindung der Minisprache, steht die Änderung zusätzlich in deren `ANBINDUNG.md`. Änderungen aus anderem Anlass (neue
Funktionen wie Klärungsschritt oder Oberfläche, Auswertung) sind getrennt ausgewiesen, damit der
Diff gegen `freeze-1` auswertbar bleibt.

Prüfen: `git diff freeze-1 -- src/nl2model languages/*/package.yaml`

| Datum | Commit | Dateien | Anlass | wegen Minisprache | Bemerkung |
|---|---|---|---|---|---|
| 02.11.2026 | 6ab183b | `schema.py`, `run.py`, `judge.py`, `acceptance.py`, `prompts/route_b.j2` | Weg B verliert optionale Attribute, die im Schema alphabetisch vor dem zuerst geschriebenen Schlüssel stehen; bei rota ein Pflichtattribut, daher ungültig | **ja** | Befund, Einzelheiten in `languages/rota/ANBINDUNG.md`; betrifft auch BPMN und 4EM, vor allen Evaluationsläufen behoben. `judge.py` erhält im selben Commit `out` für die Judge-Varianten im Pilot |
| 02.11.2026 | 93f5b49 | `clarify.py`, `prompts/clarify.j2`, `ui.py`, `static/ui.html` neu; `__main__.py`, `batch.py` | Klärungsschritt, Oberfläche | nein | neue Module und Einstiegspunkte; Paketformat, Prompts der Wege A und B, Prüfung und Generator unverändert. Liest aus dem Paket nur, was es schon gab (Metamodell, Titel, Wege) |
| 02.11.2026 | (dieser Commit) | `llm.py` | Pilot: 3 von 34 GLM-Aufrufen mit 429 abgewiesen (Routing nur über einen Anbieter, ohne Ausweichen) | nein | Wiederholung nach 30, 60, 120 s bei 429 und 5xx; `seconds` misst nur den erfolgreichen Versuch, Wiederholungen stehen in `usage.retries` |
