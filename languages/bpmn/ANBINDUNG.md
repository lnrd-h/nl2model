# Anbindung BPMN

Protokoll nach dem Anbindungsverfahren (Schritte 1 bis 8). Eine Zeile je
Arbeitsgang, laufend geführt. Eine Zeitangabe je Schritt fehlt, weil mehrere Schritte zusammen liefen; belastbar sind Zeilen, Abnahmedurchläufe und
Änderungen an Kern und Format.

Zeilen: ohne Leer- und Kommentarzeilen, Stand nach dem Arbeitsgang.

| Datum | Schritt | Zeilen je Bestandteil | Abnahme | Änderung am Kern | Änderung am Format | Bemerkung |
|---|---|---|---|---|---|---|
| 24.10.2026 | 1 Sichten | Manifest 9 | | | | OMG BPMN 2.0.2, Abschnittsnummern aus dem Volltext; XSD von omg.org |
| 24.10.2026 | 2 Abgrenzen | | | | | Teilsprache; Datenobjekte, Subprozesse, Randereignisse zurückgestellt |
| 24.10.2026 | 3 Abstrakte Syntax | Metamodell 120 | | | F1 Schlüssel englisch; F2 Verweise zwischen Modellen als Relation mit `scope: any_model`, keine eigene Liste; F3 Enthaltensein über `in` und `containers` | Klassennamen nach der Spezifikation |
| 24.10.2026 | 4 Werkzeug | Werkzeug 9 | | | | XSD-Prüfung; Importprüfung in Camunda Modeler und bpmn.io steht aus |
| 24.10.2026 | 5 Konkrete Syntax | Beschreibung 24, Vorlage 73, Layout-Code 156 | | Generator: Vorlagen ohne StrictUndefined | F4 Layout als Befehl im Paket, mit eigenem Code | `bpmn-auto-layout` 1.3.0 zeichnet keine Lanes und nur den ersten Pool; eigenes Stapellayout. Prozess mit Lanes wird im Generator in einen Pool gelegt, weil Werkzeuge Lanes nur in Pools zeigen |
| 24.10.2026 | 6 Beispiele | Beispiele 97 (2 Fälle) | | | | Urlaubsantrag (ein Prozess, drei Lanes), Bestellung (zwei Pools, Nachrichtenflüsse) |
| 24.10.2026 | 7 Abnahme | | 1 Durchlauf mit Fehler (Lane-Bounds mit `id`, von der XSD-Prüfung gefunden), dann bestanden | | | Darstellung in bpmn-js geprüft: beide Beispiele lesbar; Nachrichtenflüsse als Schräge, kreuzen sich |
| 24.10.2026 | 5 Konkrete Syntax (Nachtrag) | Leser-Code 70 | bestanden | Kern: Rückleser | F6 Rückleser | Leser für Weg A nachgerüstet, damit Weg A dieselbe Metamodellprüfung durchläuft wie Weg B; Elemente außerhalb der Teilsprache meldet der Leser als Fehler |
| 02.11.2026 | 5 Konkrete Syntax (vor dem Einfrieren) | per Skript (`tools/count_lines.py`): Manifest 10, Metamodell 120, Werkzeug 11, Beschreibung 24, Vorlage 73, Vorlagen-Code 9, Leser-Code 70, Layout-Code 165, Beispiele 247 (Ziel- und IR-Dateien mitgezählt) | bestanden | Kern: XML-Filter `ncname` aus `generate.py` entfernt | Manifest trägt `format: 1` | `ncname` ist XML-spezifisch und gehört ins Paket, jetzt `syntax/generator/extension.py`. Die Handzählungen oben sind durch das Skript ersetzt |

Offen: Datenobjekte.
