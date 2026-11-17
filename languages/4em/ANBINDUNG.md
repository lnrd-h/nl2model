# Anbindung 4EM

Protokoll nach dem Anbindungsverfahren (Schritte 1 bis 8). Eine Zeitangabe je Schritt fehlt, weil mehrere Schritte zusammen liefen; belastbar sind Zeilen,
Abnahmedurchläufe und Änderungen an Kern und Format. Zeilen ohne Leer- und
Kommentarzeilen, Stand nach dem Arbeitsgang.

| Datum | Schritt | Zeilen je Bestandteil | Abnahme | Änderung am Kern | Änderung am Format | Bemerkung |
|---|---|---|---|---|---|---|
| 24.10.2026 | 1 Sichten | Manifest 8 | | | | Sandkuhl et al. 2014 (Teilmodelle, Komponententypen, S. 77 bis 145); Export `models.adl` aus dem Datensatz von Kolev et al. 2026 (606 Modelle, Klassen, Attribute und Beziehungslabels ausgezählt). Zusätzlich: Liste der zulässigen Beziehungen der 4EM-Bibliothek |
| 24.10.2026 | 2 Abgrenzen | | | | | sechs Teilmodelle des Toolkits (Product-Service-Model statt Business Rule Model); zurückgestellt: ISA/PartOF-Knoten im Concepts Model, Hilfskomponenten, Capability Model, **Verweise zwischen Teilmodellen** (im Export nicht enthalten: `Intermodel-Relations` überall leer, `IR` in allen 6765 Beziehungen "False") |
| 24.10.2026 | 3 Abstrakte Syntax | Metamodell 184 | | | | Klassen in Sprachbegriffen (Goal, Role, InformationSet), Toolkit-Schreibweisen in `tool.yaml`. Prozess zu Prozess bewusst nicht erlaubt (Datenfluss über Informationsmengen, Sandkuhl S. 77; in der Bibliothek nicht vorgesehen) |
| 24.10.2026 | 4 Werkzeug | Werkzeug 64 | | Kern: Kodierung der Zieldatei aus dem Paket | F7 Kodierung als Werkzeugangabe | Export ist nicht UTF-8 (0xF6 für "ö"), deshalb cp1252. Alle Beziehungen sind `4EM_Relation`, die Art steht im Attribut `Type` |
| 24.10.2026 | 5 Konkrete Syntax | Beschreibung 51, Vorlage 35, Vorlagen-Code 16, Prüfer/Leser/Layout-Code 179 | | Kern: Rückleser (Zieldatei nach Zwischenrepräsentation), Weg A damit gleich streng geprüft wie Weg B | F6 Rückleser als Paketbestandteil | Anlass: Weg A lief ohne Metamodellprüfung (bemerkt am 24.10.). Für ADL gibt es keine öffentliche Prüfinstanz; Prüfer, Leser und Rasterlayout in einem Skript |
| 24.10.2026 | 6 Beispiele | Beispiele 72 (1 Fall) | | | | Fahrradwerkstatt: Ziel-, Akteurs- und Prozessmodell; bewusst nicht aus der Domäne der Kolev-Szenarien |
| 24.10.2026 | 7 Abnahme | | im ersten Durchlauf bestanden | | | Import ins 4EM-Toolkit steht aus (von Hand) |
| 26.10.2026 | - (Auswertungswerkzeug, nicht Teil der Anbindung) | Sammelskript 66 | bestanden | Kern: Unterprozesse der Pakete geben UTF-8 aus, unabhängig von der Konsolen-Codepage | | `collect.py` fasst die ADL-Dateien einer Zelle zu einer Datei für einen Import zusammen: Kopf einmal, Modellnamen mit Lauf-ID, cp1252, Ergebnis mit `checks/adl.py` geprüft. Import der Sammeldatei ins Toolkit noch nicht erprobt |
| 28.10.2026 | 3 Abstrakte Syntax | Metamodell 190 (+44/-34), Werkzeug 69 (+11/-2), Beschreibung 67 (+24/-5), Vorlage 41 (+2/-1), Prüfer/Leser-Code 186 (+8/-3), Beispiele +1/-1 | im ersten Durchlauf bestanden | keine | keine (`relation_labels_by_model` in `tool.yaml` liest nur das Paket) | Abgleich mit der Liste der zulässigen Beziehungen der 4EM-Bibliothek. Anlass: unbeschriftete Ziel-Ziel-Beziehung im GLM-Lauf vom 24.10. (`Refines` war direkt Goal zu Goal erlaubt). `Refines` geteilt in `Refines` (Element zu AND/OR- oder PartOF-Knoten) und `Decomposes` (Knoten zu Element), `Flow` in `FlowIn` und `FlowOut`; Supports, Hinders, Causes, Requires auf die Paare der Liste; `HasFeature` entfällt; `PartOf` auch Component/Product zu Product; Kardinalität der Association Pflicht; im Technical Components Model `supports` und `hinders` klein. Der Kern prüft Quelle und Ziel einzeln, Paare lassen sich nur über getrennte Beziehungsarten ausdrücken |
| 17.11.2026 | Fehlerbehebung während der Hauptläufe | Prüfer/Leser-Code +3/-2 (`checks/adl.py`, `_set_position`) | 4 Tests bestanden; alle bis dahin gültigen Weg-A-Läufe nach dem Layout inhaltlich gleich | nein | nein | **Fehler im Layout des Pakets**: Fehlte einer Beziehung in Weg A das Attribut `Positions`, fügte das Layout es direkt unter der RELATION-Zeile ein, vor FROM und TO; der eigene Prüfer verwirft das. In den Hauptläufen brachen dadurch 8 Weg-A-Läufe mit Sonnet ab (4EM k-c3, k-c4, k-o3, k-o4), obwohl die Ausgabe des LLM gültig war; Weg B ist nicht betroffen, weil der Generator immer Positionen schreibt. Jetzt steht das Attribut nach TO, wie im Export. Die Abbrüche bleiben im Protokoll, die Läufe werden als neue Läufe wiederholt |

Erste LLM-Läufe (Testszenario Bäckerei, nicht aus dem Korpus): GLM Weg B und
Sonnet Weg A je im ersten Aufruf gültig. GLM ließ die Beziehung zwischen den
beiden Zielen weg, Sonnet nicht.

Offen: Import ins Toolkit (von Hand), Format der Verweise zwischen
Teilmodellen (zwei Möglichkeiten: Attribut `Intermodel-Relations` mit
`interref`, oder ein 4EM General Model, das alle Perspektiven in einem Modell
vereint), ob der Import Beziehungspaare außerhalb der Bibliotheksliste annimmt
(der Export enthält solche, etwa unbeschriftete Role zu Resource).
