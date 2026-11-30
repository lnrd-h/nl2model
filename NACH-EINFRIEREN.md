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
| 02.11.2026 | d10a21d | `schema.py`, `run.py`, `judge.py`, `acceptance.py`, `prompts/route_b.j2` | Weg B verliert optionale Attribute, die im Schema alphabetisch vor dem zuerst geschriebenen Schlüssel stehen; bei rota ein Pflichtattribut, daher ungültig | **ja** | Befund, Einzelheiten in `languages/rota/ANBINDUNG.md`; betrifft auch BPMN und 4EM, vor allen Evaluationsläufen behoben. `judge.py` erhält im selben Commit `out` für die Judge-Varianten im Pilot |
| 02.11.2026 | 8d026c6 | `clarify.py`, `prompts/clarify.j2`, `ui.py`, `static/ui.html` neu; `__main__.py`, `batch.py` | Klärungsschritt, Oberfläche | nein | neue Module und Einstiegspunkte; Paketformat, Prompts der Wege A und B, Prüfung und Generator unverändert. Liest aus dem Paket nur, was es schon gab (Metamodell, Titel, Wege) |
| 02.11.2026 | f8709a5 | `llm.py` | Pilot: 3 von 34 GLM-Aufrufen mit 429 abgewiesen (Routing nur über einen Anbieter, ohne Ausweichen) | nein | Wiederholung nach 30, 60, 120 s bei 429 und 5xx; `seconds` misst nur den erfolgreichen Versuch, Wiederholungen stehen in `usage.retries` |
| 17.11.2026 | b2aaa29 | `run.py` | Weg B brach ab, wenn die Prüfinstanz die aus dem JSON erzeugte Datei ablehnte; Weg A repariert denselben Fehler in einer weiteren Runde. Bei rota prüft allein der Parser Kalenderdaten und Zeitregeln (R8, R9, R11, R13 bis R17), ein ungültiges Datum wie 2027-02-29 hätte den Vergleich der Wege zulasten von Weg B verzerrt | **ja** | Befund, Einzelheiten in `languages/rota/ANBINDUNG.md`. Jetzt gehen die Meldungen samt erzeugter Datei als Reparaturrunde an das LLM (`Round.stage = "generated"` im Protokoll); Abbruch nur noch nach dem Layout. Im Pilot nicht aufgetreten; vor allen Hauptläufen. Test `test_route_b_repairs_a_date_only_the_parser_rejects` |
| 20.11.2026 | d04ef82 | `llm.py`, `models.yaml` | Bewerter: Denkstufe an DeepSeek übergeben, Eintrag `judge_flash_low` (Auswahl nach der Handstichprobe) | nein | nach den Haupt- und Ablationsläufen, vor dem Bewerten aller Läufe; Erzeugung, Prüfung und Pakete unberührt |
| 20.11.2026 | e6a896a | `__main__.py` | Bewerter für den Stapellauf wählbar (`--judge-model`) | nein | nach den Haupt- und Ablationsläufen, vor dem Bewerten; Erzeugung, Prüfung und Pakete unberührt |
