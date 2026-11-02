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
| 02.11.2026 | 93f5b49 | `clarify.py`, `prompts/clarify.j2`, `ui.py`, `static/ui.html` neu; `__main__.py`, `batch.py` | Klärungsschritt, Oberfläche | nein | neue Module und Einstiegspunkte; Paketformat, Prompts der Wege A und B, Prüfung und Generator unverändert. Liest aus dem Paket nur, was es schon gab (Metamodell, Titel, Wege) |
