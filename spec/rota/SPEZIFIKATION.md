# rota: Spezifikation der Minisprache

Stand 02.11.2026, Fassung 1. Entworfen allein aus Zweck und Kriterien der Minisprache, ohne Kenntnis von
Sprachpaketformat und Prototyp.

**Zitierweise.** Belege stammen aus drei Quellen: Fill und Karagiannis 2013 (Heftseiten), Fill,
Redmond und Karagiannis 2012, kurz FDMM (Tagungsbandseiten), Karsai et al. 2009 (arXiv-Fassung ohne
Seitenzahlen, daher "PDF-S."). Die 26 Richtlinien von Karsai et
al. heißen dort R1 bis R26; hier werden sie **K1 bis K26** genannt, damit sie nicht mit den Regeln
R1 bis R17 dieser Sprache verwechselt werden. Was keine Quelle trägt, ist eigene Entwurfsentscheidung;
Aussagen über BPMN und 4EM in Abschnitt 2 stammen aus eigener Kenntnis.

---

## 1. Name, Dateiendung, Zweck

| | |
|---|---|
| Name | `rota` |
| Dateiendung | `.rota` |
| Kodierung | UTF-8 |
| Modellart | eine: `arrangement` (Absprache einer Gruppe über geteilte Pflichten) |

**Zweck der Sprache im Modell.** Eine `rota`-Datei beschreibt, wie eine kleine Gruppe (Wohngemeinschaft,
Verein, Hausgemeinschaft, Team, Fahrgemeinschaft) wiederkehrende Pflichten verteilt: welche Pflichten
es gibt, welche davon reihum gehen und in welcher Reihenfolge, welche fest bei einer Person liegen,
und was geschieht, wenn jemand abwesend ist. Aus dem Modell lässt sich für jedes Datum berechnen,
wer zuständig ist.

**Zweck der Sprache.** Sie prüft, ob sich eine Sprache, die das Rahmenwerk nicht
kennt, allein über ihre Beschreibung anbinden lässt. Deshalb verlangt sie dreierlei, was BPMN und
4EM nicht schon abdecken: ein eigenes Konstrukt (den Turnus mit Abwesenheitsregelung), eine eigene,
nicht-XML-Serialisierung und Regeln, die über Wohlgeformtheit hinaus rechnen müssen
(Kardinalitäten, Kalenderarithmetik).

---

## 2. Entwurfsentscheidungen je Kriterium

### 2.1 Kriterium 1: ein Konstrukt, das weder BPMN noch 4EM kennt

**Entscheidung: der Turnus (`rotation`) mit Abwesenheitsregelung (`absence`, `cover`).** Ein
Turnus bindet eine oder mehrere Pflichten an eine geordnete Liste von Mitgliedern und an einen
Takt. In jedem Takt ist genau ein Mitglied zuständig, im nächsten das nächste in der Liste, nach dem
letzten wieder das erste. Fällt ein Mitglied in einem Takt aus, übernimmt entweder eine benannte
Vertretung, oder der Takt geht an das nächste verfügbare Mitglied weiter (Überspringen). Die
Zuständigkeit ist damit keine feste Beziehung zwischen Person und Aufgabe, sondern eine Funktion
der Zeit, die sich aus Reihenfolge, Takt, Startdatum und Abwesenheiten berechnet.

Begründung:

- Aus eigener Kenntnis der beiden Sprachen: BPMN ordnet Aufgaben
  über Pools und Lanes festen Beteiligten zu und kennt Zeitereignisse, aber keine Zuständigkeit, die
  periodisch zwischen Beteiligten wechselt. 4EM beschreibt im Teilmodell der Akteure und Ressourcen
  Rollen und Verantwortungen als statische Beziehungen. Ein Wechsel der Zuständigkeit nach Takt und
  Reihenfolge samt Regel für Ausfälle ist in keiner der beiden Sprachen ein eigenes Konstrukt.
- Turnusse kommen in Alltagstexten häufig vor ("we take turns", "every week someone else"),
  sind also aus kurzen englischen Szenarien ableitbar (Randbedingung der Evaluation). Gleichzeitig
  gibt es kein verbreitetes Modellierungsformat dafür, das ein LLM aus dem Vortraining kennt; die
  Bedeutung muss es aus Abschnitt 3 dieser Spezifikation lernen, insbesondere die
  Überspringen-Regel und die Monatsarithmetik.
- Karsai et al. 2009, PDF-S. 2 (K1): Die vorgesehene Verwendung bestimmt die Konzepte. Die
  Verwendung ist hier das Erzeugen aus Alltagstext und das Prüfen; daher ein Konstrukt mit
  alltagsnaher Bedeutung und präziser, berechenbarer Semantik.

Verworfene Alternativen:

| Alternative | Warum nicht |
|---|---|
| Zusagen mit Frist und Folge bei Versäumnis (Verpflichtungen zwischen Parteien) | nahe an BPMN-Zeitereignissen und an bekannten Vertragssprachen; Regeln wären schwer entscheidbar, weil "erfüllt" im Text selten eindeutig steht |
| Anteile, die sich zu 100 % summieren (Aufteilung einer Ressource) | gute Zusatzregel, aber als Konstrukt dünn (eine Zahl je Kante); 4EM kennt Ressourcen und deren Zuordnung, die Abgrenzung wäre unscharf |
| Zustandsautomaten oder Lebenszyklen | aus UML und Prozesssprachen gut bekannt, also im Vortraining |
| Ziele mit Gewichten | 4EM hat ein Zielmodell |

### 2.2 Kriterium 2: Serialisierung, die nicht XML ist

**Entscheidung: eine eigene textuelle Blocksyntax** mit englischen Schlüsselwörtern am
Anweisungsanfang, geschweiften Klammern für Blöcke, Semikolon als Anweisungsende und `#`-Kommentaren.
Grammatik in EBNF, Abschnitt 4.

Begründung:

- Kriterium 2 (Abschnitt 1): Das Format darf nicht XML sein, damit der Generator nicht auf eine Formatfamilie
  zugeschnitten werden kann; verlangt sind eine eigene Grammatik und ein eigener Parser.
- JSON oder YAML erfüllten "nicht XML" formal, gehören aber wieder zu einer Familie
  generischer Baumformate, für die es fertige Parser und Schemasprachen gibt. Mit einer eigenen
  Syntax muss die Anbindung tatsächlich eine Grammatik umsetzen; das macht den Aufwand der Anbindung
  sichtbar.
- Karsai et al. 2009, PDF-S. 3 (K4): textuelle Sprachen sind meist schneller entwickelt und
  werkzeugunabhängig. PDF-S. 4 (K15, K16): wenige, merkbare Schlüsselwörter, die die Elementarten
  trennen, an Stellen, die kein Zurückgehen beim Lesen erzwingen; deshalb steht das Schlüsselwort
  jeder Anweisung an ihrem Anfang. PDF-S. 6 (K24): Layout ohne Einfluss auf die abstrakte Syntax;
  deshalb keine bedeutungstragende Einrückung (ein Grund gegen YAML).
- PDF-S. 5 (K18): Kommentare zulassen.

Verworfene Alternativen: JSON oder YAML (siehe oben); zeilenweises Tabellenformat wie CSV
(kann Abwesenheiten mit mehreren Vertretungen nur über Verweisspalten ausdrücken, schlecht lesbar);
eine Syntax mit Pfeilen in der Art von Graphbeschreibungssprachen (für Graphen vertraut, aber ein
Turnus ist kein Graph, sondern eine geordnete Liste mit Takt).

### 2.3 Kriterium 3: Regeln, die sich nicht aus der Struktur ergeben

**Entscheidung: drei Gruppen von Zusatzregeln** (Abschnitt 5.3):

1. Kardinalitäten: Ein Turnus hat 2 bis 12 paarweise verschiedene Mitglieder (R10); jede Pflicht
   hat genau eine Zuständigkeit, entweder in genau einem Turnus oder in genau einer festen Zuweisung
   (R12).
2. Werteregeln: gültige Kalenderdaten (R8), Abwesenheitsbeginn nicht nach dem Ende (R9).
3. Zeitregeln mit Kalenderarithmetik: Vertretungen müssen passen und verfügbar sein (R13 bis R15),
   Abwesenheiten eines Mitglieds überschneiden sich nicht (R16), und jeder Takt eines Turnus hat
   mindestens ein anwesendes Mitglied (R17).

Begründung:

- Kriterium 3 (Abschnitt 1): Validierung soll mehr prüfen müssen als Wohlgeformtheit. R10 und R12 sind
  Kardinalitäten, die die Grammatik nicht ausdrückt (sie erlaubt beliebig lange Listen und
  beliebig viele Zuweisungen). R15 und R17 kann ein Programm nur entscheiden, wenn es die Takte
  eines Turnus ausrechnet; das geht deutlich über einen Strukturvergleich hinaus.
- FDMM, S. 135 und S. 137 (Gl. 7): Kardinalitäten sind in ADOxx und FDMM der vorgesehene Weg,
  die Anzahl beteiligter Instanzen zu begrenzen. R10 und R12 sind aber Kardinalitäten über
  *eingehende* Verweise und über zwei Attribute zugleich; das fasst FDMM nicht (Abschnitt 3.4).
- Karsai et al. 2009, PDF-S. 5 (K22): Konventionen wie die Schreibweise von Bezeichnern "can, but
  need not be enforced". Eine reine Benennungsvorschrift wurde als Zusatzregel verworfen,
  weil sie nur die Oberfläche prüft und keine Bedeutung trägt; die Schreibweise der Bezeichner ist
  stattdessen lexikalisch festgelegt (Abschnitt 4.2), also Teil der Wohlgeformtheit.
- Zur Obergrenze 12: Sie ist fachlich gewählt (größere Gruppen teilen sich in der Praxis in
  mehrere Turnusse) und macht R10 zu einer echten Kardinalität mit Unter- und Obergrenze, die ein
  Modell auch nach oben verletzen kann.

### 2.4 Weitere Entwurfsfragen

| Frage | Entscheidung | Grund |
|---|---|---|
| Layout (Koordinaten, Diagramm) | nein | Die Sprache ist textuell, ein Layout hätte nichts, worauf es sich bezieht; Karsai et al. 2009, PDF-S. 6 (K24) |
| mehrere Teilmodelle | nein, eine Modellart, ein Modell je Datei | Karsai et al. 2009, PDF-S. 6: bei kleinen Sprachen haben Organisationsstrukturen und Modularität (K19, K25) "nearly no validity"; ein Teilmodellverweis würde Kriterium 1 nicht stärken |
| werkzeuggebundene Schreibweisen | keine | ein Zielwerkzeug gibt es nicht; die Prüfinstanz ist der eigene Parser |
| grafische Notation | keine; abgeleitete Planansicht als Tabelle, nicht normativ | Abschnitt 6 |

---

## 3. Abstrakte Syntax

### 3.1 Übersicht

Eine Modellart, sieben Elementarten (die Modellart mitgezählt). Das liegt im vorgegebenen Rahmen
von 5 bis 10 (Karsai et al. 2009, PDF-S. 3 f., K9 bis K11).

| Elementart | Schlüsselwort | Rolle |
|---|---|---|
| Absprache | `arrangement` | das Modell selbst, genau eines je Datei |
| Mitglied | `member` | eine Person oder ein Haushalt, der Pflichten übernehmen kann |
| Pflicht | `duty` | eine wiederkehrende Tätigkeit |
| Turnus | `rotation` | **neues Konstrukt**: Pflichten gehen reihum in fester Reihenfolge und festem Takt |
| Feste Zuweisung | `assign` | eine Pflicht liegt dauerhaft bei einem Mitglied |
| Abwesenheit | `absence` | ein Mitglied fällt in einem Datumsbereich aus |
| Vertretung | `cover` | während einer Abwesenheit übernimmt ein benanntes Mitglied einen Turnus oder eine fest zugewiesene Pflicht |

### 3.2 Wertebereiche

| Datentyp | Werte |
|---|---|
| `Identifier` | `[a-z][a-z0-9_]*`, kein Schlüsselwort (Abschnitt 4.2); dient als Name eines Elements, nicht als Attributwert |
| `String` | nichtleere Zeichenkette aus Unicode-Zeichen ohne Zeilenumbruch |
| `PosInt` | ganze Zahl größer 0 |
| `Date` | gültiges Datum des gregorianischen Kalenders, geschrieben `JJJJ-MM-TT` |
| `Unit` | `day`, `week`, `month` (in der Datei auch als Plural `days`, `weeks`, `months`, gleichbedeutend) |
| `Weekday` | `monday`, `tuesday`, `wednesday`, `thursday`, `friday`, `saturday`, `sunday` |

### 3.3 Elementarten mit Bedeutung und Beispiel

Für jede Elementart: Attribute und Beziehungen mit Wertebereich und Kardinalität (als Paar aus
Unter- und Obergrenze, `*` für unbeschränkt), dann die Bedeutung in Prosa, dann ein Beispiel.

#### `arrangement` (Absprache)

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Name | Identifier | 1..1 |
| Bezeichnung | String | 1..1 |
| Inhalt | Mitglieder, Pflichten, Turnusse, Zuweisungen, Abwesenheiten | 0..* je Art |

Bedeutung: Die Absprache ist die Gesamtheit der Regeln, nach denen eine Gruppe ihre geteilten
Pflichten verteilt. Jede Datei enthält genau eine Absprache; alles andere steht in ihrem Block. Die
Reihenfolge der Anweisungen im Block ist bedeutungslos, Verweise dürfen auch auf später deklarierte
Elemente zeigen.

```
arrangement flat_leipzig "Shared flat in Leipzig" {
  # members, duties, rotations, assignments, absences
}
```

#### `member` (Mitglied)

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Name | Identifier | 1..1 |
| Bezeichnung | String | 1..1 |

Bedeutung: Ein Mitglied ist eine Person, ein Haushalt oder eine andere Einheit, die Pflichten
übernehmen kann. Ein Mitglied muss weder in einem Turnus noch in einer Zuweisung vorkommen; es kann
etwa nur als Vertretung auftreten. Die Bezeichnung ist der Name, wie er im Szenario steht.

```
member mia "Mia";
member flat_04 "Flat 4";
```

#### `duty` (Pflicht)

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Name | Identifier | 1..1 |
| Bezeichnung | String | 1..1 |
| Wochentage | Weekday | 0..7, paarweise verschieden (R11) |

Bedeutung: Eine Pflicht ist eine wiederkehrende Tätigkeit, die jemand übernehmen muss. Die
Bezeichnung beschreibt sie als Tätigkeit ("Clean the kitchen"). Wochentage geben an, an welchen
Tagen die Pflicht innerhalb eines Takts anfällt; ohne Wochentage ist offen, wann genau sie anfällt.
Wer zuständig ist, sagt die Pflicht selbst nicht, sondern genau ein Turnus oder genau eine feste
Zuweisung (R12).

```
duty kitchen "Clean the kitchen";
duty sink "Wipe the bathroom sink" on wednesday, saturday;
```

#### `rotation` (Turnus), das neue Konstrukt

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Name | Identifier | 1..1 |
| Bezeichnung | String | 0..1 |
| Pflichten (`duties`) | Verweis auf `duty` | 1..*, jede Pflicht höchstens einmal im ganzen Modell zuständig (R12) |
| Reihenfolge (`order`) | geordnete Liste von Verweisen auf `member` | 2..12, paarweise verschieden (R10) |
| Taktlänge (`every`) | PosInt und Unit | 1..1 |
| Beginn (`starting`) | Date | 1..1 |

Bedeutung: Ein Turnus legt fest, dass seine Pflichten reihum von den Mitgliedern in der
angegebenen Reihenfolge übernommen werden. Die Zeit ist in **Takte** geteilt; Takt 0 beginnt am
Beginndatum, jeder Takt dauert so lange wie die Taktlänge. In jedem Takt ist genau ein Mitglied für
**alle** Pflichten des Turnus zuständig. Ohne Abwesenheiten ist das in Takt *k* das Mitglied an
Position *k* modulo *n* der Reihenfolge (*n* = Anzahl der Mitglieder, Positionen ab 0). Der Turnus
hat kein Ende. Vor dem Beginndatum ist niemand über diesen Turnus zuständig.

Takte formal, mit *s* = Beginn, *c* = Zahl der Taktlänge:

- Einheit `day`: t_k = s + k·c Tage
- Einheit `week`: t_k = s + 7·k·c Tage
- Einheit `month`: t_k = das Datum k·c Monate nach s, immer **von s aus** gerechnet, nicht vom
  vorigen Takt; gibt es den Tag von s im Zielmonat nicht, gilt der letzte Tag des Zielmonats.
  Beispiel: s = 2027-01-31, c = 1 ergibt 2027-02-28, 2027-03-31, 2027-04-30.
- Takt k umfasst die Tage t_k bis e_k = t_{k+1} minus 1 Tag, beide eingeschlossen.

Abwesenheit in einem Takt: Mitglied m ist **in Takt k abwesend**, wenn eine Abwesenheit von m mit
Beginn f und Ende t existiert, für die f ≤ e_k und t ≥ t_k gilt (die Zeiträume überschneiden sich
um mindestens einen Tag).

Zuständigkeit im Turnus (Planfunktion). Ein Zeiger p zeigt auf eine Position der Reihenfolge,
anfangs p = 0. Für jeden Takt k = 0, 1, 2, ... in aufsteigender Folge:

1. Sei m das Mitglied an Position p.
2. Ist m in Takt k nicht abwesend: m ist zuständig; p wird auf die nächste Position gesetzt.
3. Ist m abwesend und gibt es zu einer Abwesenheit von m, die Takt k überschneidet, eine
   Vertretung für diesen Turnus: zuständig ist das vertretende Mitglied (bei mehreren solchen
   Abwesenheiten die mit dem frühesten Beginn); p wird auf die nächste Position nach m gesetzt.
   Die Reihenfolge läuft also weiter, als hätte m den Takt übernommen.
4. Sonst (Überspringen): zuständig ist das erste Mitglied nach m in der Reihenfolge (zyklisch), das
   in Takt k nicht abwesend ist; p wird auf die Position nach diesem Mitglied gesetzt. Das
   übersprungene Mitglied kommt erst bei seinem nächsten regulären Durchlauf wieder an die Reihe.
   R17 stellt sicher, dass es ein solches Mitglied gibt.

"Nächste Position" heißt immer zyklisch: nach der letzten Position folgt Position 0.

```
rotation kitchen_rota "Kitchen week" {
  duties kitchen, sink;
  order mia, jonas, lea;
  every 1 week starting 2026-11-09;
}
```

Gelesen: Ab Montag, 9. November 2026, ist jede Woche (Montag bis Sonntag) eine Person für Küche und
Waschbecken zuständig: Mia, dann Jonas, dann Lea, dann wieder Mia.

#### `assign` (feste Zuweisung)

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Pflicht | Verweis auf `duty` | 1..1 |
| Mitglied | Verweis auf `member` | 1..1 |

Bedeutung: Die Pflicht liegt dauerhaft und ohne Wechsel bei diesem Mitglied. Ist das Mitglied
abwesend, übernimmt eine Vertretung, wenn eine für diese Pflicht angegeben ist; sonst übernimmt
niemand, die Pflicht bleibt in dieser Zeit liegen. Eine feste Zuweisung hat keinen Namen.

```
assign rubbish to jonas;
```

#### `absence` (Abwesenheit)

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Mitglied | Verweis auf `member` | 1..1 |
| Beginn (`from`) | Date | 1..1 |
| Ende (`to`) | Date | 1..1, nicht vor dem Beginn (R9) |
| Vertretungen | `cover` | 0..* |

Bedeutung: Das Mitglied steht vom Beginn bis zum Ende einschließlich nicht zur Verfügung. Für jeden
Turnus, in dem es vorkommt, gilt in den betroffenen Takten die Planfunktion oben: Vertretung, wenn
eine angegeben ist, sonst Überspringen. Für fest zugewiesene Pflichten gilt: Vertretung, wenn
angegeben, sonst bleibt die Pflicht liegen. Eine Abwesenheit ohne Vertretung wird mit Semikolon
abgeschlossen, eine mit Vertretungen mit einem Block. Eine Abwesenheit hat keinen Namen.

```
absence lea from 2026-12-21 to 2027-01-03;
absence jonas from 2027-02-01 to 2027-02-14 {
  cover kitchen_rota by mia;
  cover rubbish by lea;
}
```

#### `cover` (Vertretung)

| Attribut | Wertebereich | Kard. |
|---|---|---|
| Abwesenheit | die umgebende `absence` | 1..1 (durch die Schachtelung gegeben) |
| Ziel | Verweis auf `rotation` oder auf `duty` | 1..1 |
| Vertretung (`by`) | Verweis auf `member` | 1..1 |

Bedeutung: Während der umgebenden Abwesenheit übernimmt das genannte Mitglied für das abwesende
Mitglied. Ist das Ziel ein Turnus, übernimmt die Vertretung jeden Takt, in dem das abwesende Mitglied
laut Planfunktion an der Reihe wäre und abwesend ist; die Reihenfolge des Turnus ändert sich nicht.
Ist das Ziel eine Pflicht, muss diese dem abwesenden Mitglied fest zugewiesen sein (R13); die
Vertretung übernimmt sie für die Dauer der Abwesenheit. Die Vertretung muss nicht selbst Mitglied
des Turnus sein.

```
cover kitchen_rota by mia;
```

### 3.4 Form in Anlehnung an FDMM, und wo FDMM nicht reicht

FDMM beschreibt ein Metamodell als Tupel `MM = ⟨MT, ⪯, domain, range, card⟩` (FDMM, S. 136, Gl. 1),
jeden Modelltyp als `⟨O^T, D^T, A⟩` aus Objekttypen, Datentypen und Attributen (S. 136, Gl. 3).
Beziehungen sind keine eigenen Konstrukte, sondern Objekttypen mit Attributen für die Enden (S. 136
f., S. 140, Gl. 39); dadurch sind auch mehrstellige Beziehungen darstellbar (S. 142). Aufzählungen
werden als eigene Datentypen geführt (S. 140, Gl. 32). `card` wird hier, wie im Beispiel und in der
Kardinalitätsbedingung des Aufsatzes, als ein Paar aus Unter- und Obergrenze gelesen (S. 139 f.),
obwohl Gl. 7 auf S. 137 card in die Potenzmenge solcher Paare abbildet.

**Metamodell von `rota`:**

```
MM_rota = ⟨ {MT_arr}, ⪯, domain, range, card ⟩
MT_arr  = ⟨ O^T, D^T, A ⟩

O^T = { Member, Duty, Rotation, Slot, Assignment, Absence, Cover }
D^T = { String, Date, PosInt, Enum_unit, Enum_weekday }
      Enum_unit    = { day, week, month }
      Enum_weekday = { monday, tuesday, wednesday, thursday, friday, saturday, sunday }
⪯   = nur reflexiv (keine Vererbung)

A = { label, on, rot-duty, slot-rotation, slot-member, slot-position,
      period-count, period-unit, start, assign-duty, assign-member,
      abs-member, abs-from, abs-to, cover-absence, cover-target, cover-by }
```

| Attribut a | domain(a) | range(a) | card |
|---|---|---|---|
| label | {Member, Duty, Rotation} | {String} | Member ⟨1,1⟩, Duty ⟨1,1⟩, Rotation ⟨0,1⟩ |
| on | {Duty} | {Enum_weekday} | ⟨0,7⟩ |
| rot-duty | {Rotation} | {(Duty, MT_arr)} | ⟨1,∞⟩ |
| slot-rotation | {Slot} | {(Rotation, MT_arr)} | ⟨1,1⟩ |
| slot-member | {Slot} | {(Member, MT_arr)} | ⟨1,1⟩ |
| slot-position | {Slot} | {PosInt} | ⟨1,1⟩ |
| period-count | {Rotation} | {PosInt} | ⟨1,1⟩ |
| period-unit | {Rotation} | {Enum_unit} | ⟨1,1⟩ |
| start | {Rotation} | {Date} | ⟨1,1⟩ |
| assign-duty | {Assignment} | {(Duty, MT_arr)} | ⟨1,1⟩ |
| assign-member | {Assignment} | {(Member, MT_arr)} | ⟨1,1⟩ |
| abs-member | {Absence} | {(Member, MT_arr)} | ⟨1,1⟩ |
| abs-from, abs-to | {Absence} | {Date} | je ⟨1,1⟩ |
| cover-absence | {Cover} | {(Absence, MT_arr)} | ⟨1,1⟩ |
| cover-target | {Cover} | {(Rotation, MT_arr), (Duty, MT_arr)} | ⟨1,1⟩ |
| cover-by | {Cover} | {(Member, MT_arr)} | ⟨1,1⟩ |

Die Namen der Elemente (Identifier) sind keine Attribute, sondern die Identität der Objekte; in der
Datei dienen sie nur dazu, Verweise aufzulösen. `Slot` ist ein Hilfsobjekttyp, der in der konkreten
Syntax nicht vorkommt: Jeder Eintrag der Liste `order` wird zu einem Slot mit Turnus, Mitglied und
Position (1 bis n). `Cover` steht in der Datei geschachtelt in `absence`; die Schachtelung wird zum
Attribut cover-absence, FDMM braucht dafür kein Enthaltensein.

**Was FDMM nicht fasst** (ausdrücklich benannt, statt die Sprache passend zu machen):

| Nr. | Was `rota` verlangt | Warum FDMM es nicht fasst | Wo es stattdessen steht |
|---|---|---|---|
| F1 | Reihenfolge der Mitglieder im Turnus | Der Modellinhalt ist eine *Menge* von Tripeln (FDMM, S. 138); Reihenfolge und Wiederholung gehen verloren. Die Hilfslösung Slot mit Position bildet die Reihenfolge ab, verlangt aber, dass die Positionen lückenlos 1 bis n sind, und das ist keine Kardinalität | Regel R10, Konstruktion der Slots aus der Grammatik |
| F2 | 2 bis 12 verschiedene Mitglieder je Turnus (R10) | card begrenzt die Werte, die ein Objekt für ein Attribut hat (S. 139, Kardinalitätsbedingung). Mit Slots zeigen die Verweise *auf* den Turnus, die Anzahl ist also eine eingehende Kardinalität. Die Alternative, ein Attribut `order` am Turnus mit card ⟨2,12⟩, verlöre Reihenfolge und Unterscheidbarkeit doppelter Einträge (F1) | R10 |
| F3 | genau eine Zuständigkeit je Pflicht (R12) | eingehende Kardinalität über zwei verschiedene Attribute (rot-duty und assign-duty) zugleich | R12 |
| F4 | gültige Daten, Beginn nicht nach Ende (R8, R9) | FDMM legt Datentypen inhaltlich nicht fest (S. 138) | R8, R9 |
| F5 | Zeitregeln und Planfunktion (R13 bis R17, Abschnitt 3.3) | FDMM hat keine Constraint-Sprache über domain, range und card hinaus (S. 142, Tab. 1 S. 143) | R13 bis R17, Prosa und Formeln in 3.3 |
| F6 | Bezeichnung der Absprache selbst | Tripel haben ein Objekt als Subjekt (S. 138), Modellinstanzen tragen keine Attribute | Kopf der Datei; als Metadaten außerhalb von FDMM geführt |
| F7 | Semantik | FDMM will ausdrücklich keine Semantik einer Sprache geben (S. 143) | Bedeutung in Prosa, Abschnitt 3.3; nach Fill und Karagiannis 2013, S. 5 (gestützt auf Karagiannis und Kühn 2002) darf das semantische Schema eine informelle textuelle Beschreibung sein |

---

## 4. Konkrete Syntax

### 4.1 Grammatik (EBNF nach ISO/IEC 14977)

Terminale in doppelten Anführungszeichen, `{ }` beliebig oft, `[ ]` optional, `|` Alternative,
`,` Verkettung. Zwischen zwei Token darf beliebiger Leerraum und dürfen Kommentare stehen
(Abschnitt 4.2); innerhalb eines Tokens nicht. Die Lexik steht in 4.2.

```ebnf
model          = "arrangement" , IDENT , STRING , "{" , { statement } , "}" ;

statement      = member | duty | rotation | assignment | absence ;

member         = "member" , IDENT , STRING , ";" ;

duty           = "duty" , IDENT , STRING ,
                 [ "on" , weekday , { "," , weekday } ] , ";" ;

rotation       = "rotation" , IDENT , [ STRING ] , "{" ,
                     duties_clause , order_clause , period_clause ,
                 "}" ;
duties_clause  = "duties" , ident_list , ";" ;
order_clause   = "order" , ident_list , ";" ;
period_clause  = "every" , POSINT , unit , "starting" , DATE , ";" ;

assignment     = "assign" , IDENT , "to" , IDENT , ";" ;

absence        = "absence" , IDENT , "from" , DATE , "to" , DATE ,
                 ( ";" | "{" , { cover } , "}" ) ;
cover          = "cover" , IDENT , "by" , IDENT , ";" ;

ident_list     = IDENT , { "," , IDENT } ;

unit           = "day" | "days" | "week" | "weeks" | "month" | "months" ;
weekday        = "monday" | "tuesday" | "wednesday" | "thursday"
               | "friday" | "saturday" | "sunday" ;
```

Die Datei als Ganzes ist: optionale Byte-Order-Mark, dann Leerraum und Kommentare, dann genau ein
`model`, dann nur noch Leerraum und Kommentare bis zum Dateiende.

Die drei Klauseln eines Turnus stehen in fester Reihenfolge `duties`, `order`, `every`. Die
Anweisungen im Block der Absprache stehen in beliebiger Reihenfolge. Empfohlen, aber nicht geprüft
(Konvention im Sinn von Karsai et al. 2009, PDF-S. 5, K22): erst Mitglieder, dann Pflichten, dann
Turnusse, dann Zuweisungen, dann Abwesenheiten.

### 4.2 Lexikalische Regeln

**Kodierung.** Die Datei ist UTF-8. Eine Byte-Order-Mark (EF BB BF) am Dateianfang ist erlaubt und
wird ignoriert. Zeichen außerhalb von ASCII dürfen nur in Zeichenketten und Kommentaren stehen.

**Leerraum.** Leerzeichen (U+0020), Tabulator (U+0009), Wagenrücklauf (U+000D) und Zeilenvorschub
(U+000A). Leerraum trennt Token und hat sonst keine Bedeutung; Einrückung und Zeilenumbrüche sind
frei.

**Zeilenenden.** LF oder CRLF, gemischt erlaubt. Zeilenenden sind nur für das Ende eines Kommentars
und für das Verbot von Umbrüchen in Zeichenketten von Belang.

**Kommentare.** Ein `#` außerhalb einer Zeichenkette beginnt einen Kommentar bis zum nächsten LF
oder zum Dateiende. Kommentare gelten als Leerraum.

**Schlüsselwörter.** Kleingeschrieben, Groß- und Kleinschreibung wird unterschieden. Reserviert:

```
arrangement member duty rotation duties order every starting
assign to absence from cover by on
day days week weeks month months
monday tuesday wednesday thursday friday saturday sunday
```

**Bezeichner (IDENT).** `[a-z][a-z0-9_]*`, also ein Kleinbuchstabe, gefolgt von Kleinbuchstaben,
Ziffern oder Unterstrichen. Ein Wort, das einem Schlüsselwort gleicht, ist das Schlüsselwort und
kein Bezeichner. Großbuchstaben, Bindestriche und Umlaute sind in Bezeichnern nicht erlaubt.

**Zeichenketten (STRING).** In doppelten Anführungszeichen, mindestens ein Zeichen. Innen sind alle
Zeichen außer `"`, `\`, CR und LF erlaubt; `\"` steht für ein Anführungszeichen, `\\` für einen
Backslash. Andere Escape-Folgen sind Fehler.

**Ganzzahlen (POSINT).** `[1-9][0-9]*`.

**Daten (DATE).** Genau vier Ziffern, `-`, zwei Ziffern, `-`, zwei Ziffern (`2027-01-31`). Ob das
Datum im Kalender existiert, prüft R8, nicht die Lexik.

**Satzzeichen.** `{` `}` `;` `,`.

**Token-Erkennung.** Längste Übereinstimmung. Eine Ziffernfolge, auf die `-` folgt, wird als DATE
gelesen, sonst als POSINT.

---

## 5. Regeln

Ein Modell ist **gültig**, wenn es alle Regeln R1 bis R17 erfüllt. Jede Regel ist entscheidbar; zu
jeder steht, wie ein Programm sie prüft und was eine Verletzung ist. Die Regeln R4 bis R17 setzen
voraus, dass R1 bis R3 erfüllt sind und ein Syntaxbaum vorliegt.

Notation in den Prüfanweisungen: `members`, `duties`, `rotations` sind die deklarierten Elemente
nach Namen; `assigns` die Liste der festen Zuweisungen; `absences` die Liste der Abwesenheiten.
`absent(m, k, r)` heißt: Mitglied m ist in Takt k des Turnus r abwesend (Definition in 3.3).

### 5.1 Wohlgeformtheit (folgt aus Grammatik und Lexik)

**R1 Kodierung.** Prüfung: Die Datei als UTF-8 dekodieren; Nicht-ASCII-Zeichen nur innerhalb von
STRING oder Kommentar zulassen. Verletzung: ungültige UTF-8-Bytefolge oder Nicht-ASCII-Zeichen
außerhalb von Zeichenkette und Kommentar.

**R2 Lexik.** Prüfung: Die Datei vollständig in Token nach 4.2 zerlegen. Verletzung: eine Stelle,
an der kein Token beginnt (etwa ein Großbuchstabe, `-` außerhalb eines Datums, eine unbekannte
Escape-Folge, eine Zeichenkette ohne schließendes Anführungszeichen oder mit Zeilenumbruch, eine
leere Zeichenkette `""`).

**R3 Grammatik.** Prüfung: Die Tokenfolge mit der Grammatik in 4.1 ab `model` vollständig ableiten,
etwa mit einem rekursiven Abstiegsparser (die Grammatik ist LL(1)). Verletzung: unerwartetes Token,
fehlendes Token, zweites `arrangement` oder weitere Token nach der schließenden Klammer, ein
Schlüsselwort an der Stelle eines Bezeichners.

### 5.2 Verweise

**R4 Eindeutige Namen.** Die Namen der Absprache, aller Mitglieder, Pflichten und Turnusse bilden
einen gemeinsamen Namensraum. Prüfung: alle deklarierten Namen sammeln, Duplikate suchen.
Verletzung: ein Name wird mehr als einmal deklariert, auch über Elementarten hinweg (ein Mitglied
und eine Pflicht namens `kitchen`).

**R5 Verweise auf Mitglieder.** Jeder Bezeichner in `order`, nach `to` in `assign`, direkt nach
`absence` und nach `by` in `cover` ist der Name eines deklarierten `member`. Prüfung: Nachschlagen in
`members`. Verletzung: Name nicht deklariert oder Name eines Elements anderer Art.

**R6 Verweise auf Pflichten.** Jeder Bezeichner in `duties` und direkt nach `assign` ist der Name
eines deklarierten `duty`. Prüfung und Verletzung wie R5.

**R7 Ziel einer Vertretung.** Der Bezeichner direkt nach `cover` ist der Name eines deklarierten
`rotation` oder `duty`. Prüfung: Nachschlagen in `rotations` und `duties`. Verletzung: nicht
deklariert oder Name eines Mitglieds oder der Absprache.

### 5.3 Zusatzregeln (folgen nicht aus der Struktur)

**R8 Gültige Daten.** Jedes DATE bezeichnet ein existierendes Datum des gregorianischen Kalenders.
Prüfung: Monat 1 bis 12, Tag 1 bis Monatslänge, Februar mit 29 Tagen genau in Schaltjahren (durch 4
teilbar, außer durch 100 teilbar, außer durch 400 teilbar). Verletzung: etwa `2027-02-29`,
`2026-13-01`, `2026-04-31`.

**R9 Abwesenheit nicht rückwärts.** Für jede Abwesenheit gilt Beginn ≤ Ende. Prüfung: Datumsvergleich.
Verletzung: Ende vor Beginn. Beginn gleich Ende (ein Tag) ist erlaubt.

**R10 Größe des Turnus (Kardinalität).** Die Liste `order` jedes Turnus hat mindestens 2 und
höchstens 12 Einträge, und kein Mitglied kommt darin zweimal vor. Prüfung: Länge der Liste und Zahl
der verschiedenen Einträge vergleichen. Verletzung: ein Eintrag, mehr als zwölf Einträge, oder ein
Mitglied mehrfach (`order anna, ben, anna;`). Ungleiche Anteile lassen sich also nicht durch
Wiederholung ausdrücken (siehe Abschnitt 9).

**R11 Wochentage verschieden.** In der `on`-Liste einer Pflicht kommt kein Wochentag zweimal vor.
Prüfung: Duplikatsuche. Verletzung: `on monday, monday`.

**R12 Genau eine Zuständigkeit (Kardinalität).** Für jede deklarierte Pflicht d ist die Zahl der
Vorkommen von d in allen `duties`-Listen aller Turnusse plus die Zahl der `assign d to ...` genau 1.
Prüfung: Zähler je Pflicht über alle Turnusse und Zuweisungen. Verletzung: Zahl 0 (Pflicht ohne
Zuständigkeit), oder größer 1 (Pflicht in zwei Turnussen, zweimal in derselben Liste, in einem
Turnus und zusätzlich fest zugewiesen, oder zwei Personen fest zugewiesen).

**R13 Vertretung passt.** Für jede Vertretung `cover x by c` in einer Abwesenheit von m gilt:
(a) ist x ein Turnus, dann steht m in dessen `order`; (b) ist x eine Pflicht, dann gibt es
`assign x to m`; (c) c ≠ m. Prüfung: Nachschlagen. Verletzung: Vertretung für einen Turnus, in dem
das abwesende Mitglied nicht vorkommt; Vertretung für eine Pflicht, die nicht diesem Mitglied fest
zugewiesen ist (auch für eine Pflicht, die in einem Turnus liegt: dafür ist der Turnus das Ziel);
ein Mitglied vertritt sich selbst.

**R14 Eine Vertretung je Ziel.** Innerhalb einer Abwesenheit kommt jedes Ziel höchstens einmal nach
`cover` vor. Prüfung: Duplikatsuche je Abwesenheit. Verletzung: zwei `cover` mit demselben Ziel in
derselben Abwesenheit.

**R15 Vertretung verfügbar.** Sei A eine Abwesenheit von m mit Beginn f und Ende t, und
`cover x by c` eine ihrer Vertretungen.
(a) Ist x ein Turnus r: Für jeden Takt k von r mit t_k ≤ t und e_k ≥ f ist c in Takt k nicht
abwesend.
(b) Ist x eine Pflicht: Keine Abwesenheit von c überschneidet [f, t].
Prüfung (a): Takte von r ab k = 0 berechnen (3.3), solange t_k ≤ t; für jeden Takt, der [f, t]
überschneidet, alle Abwesenheiten von c auf Überschneidung mit [t_k, e_k] prüfen. Endlich, weil t
endlich ist. Prüfung (b): Intervallvergleich. Verletzung: die Vertretung ist selbst in einem
betroffenen Takt (a) bzw. im Abwesenheitszeitraum (b) abwesend. Grenzfall: Beginnt die Abwesenheit
von c an dem Tag nach e_k des letzten betroffenen Takts, ist das keine Verletzung.

**R16 Keine überlappenden Abwesenheiten.** Zwei Abwesenheiten desselben Mitglieds überschneiden sich
nicht (auch nicht um einen Tag). Prüfung: je Mitglied alle Paare vergleichen, Überschneidung heißt
f1 ≤ t2 und f2 ≤ t1. Verletzung: Überschneidung. (Zusammenhängende Abwesenheiten werden als eine
geschrieben; aneinandergrenzende, etwa bis 2027-03-14 und ab 2027-03-15, sind erlaubt.)

**R17 Turnus durchführbar.** Für jeden Turnus r mit Mitgliedern M sei E das späteste Ende einer
Abwesenheit eines Mitglieds aus M (gibt es keine, ist R17 erfüllt). Für jeden Takt k ≥ 0 mit
t_k ≤ E gibt es ein Mitglied in M, das in Takt k nicht abwesend ist. Prüfung: Takte ab k = 0
berechnen bis t_k > E; je Takt alle Mitglieder auf Abwesenheit prüfen. Verletzung: ein Takt, in
dem alle Mitglieder des Turnus abwesend sind. (Eine Vertretung hebt die Verletzung nicht auf; die
Regel prüft die Reihenfolge selbst. Das hält die Prüfung einfach und vermeidet, dass ein Turnus nur
durch Außenstehende getragen wird.)

### 5.4 Übersicht

| Regel | Art | braucht Kalenderrechnung |
|---|---|---|
| R1 bis R3 | Wohlgeformtheit | nein |
| R4 bis R7 | Verweise | nein |
| R8, R9 | Werte | ja (Kalender, Vergleich) |
| R10, R11, R12 | Kardinalität | nein |
| R13, R14 | Zusatz, strukturell über Verweise | nein |
| R15, R16, R17 | Zusatz, zeitlich | ja (Takte, Monatsarithmetik, Intervalle) |

---

## 6. Notation und Darstellung

Fill und Karagiannis 2013 rechnen die Notation, also die Visualisierung, zur Sprache, statisch oder
dynamisch (S. 5 f., gestützt auf Karagiannis und Kühn 2002); FDMM behandelt sie getrennt von der
Syntax (FDMM, S. 134).

**Entscheidung: Die Textform ist die einzige normative Darstellung; es gibt keine grafische
Notation.** Begründung: Karsai et al. 2009, PDF-S. 3 (K4), textuelle Sprachen sind schneller
entwickelt und werkzeugunabhängig. Ein Zielwerkzeug gibt es nicht, und eine grafische
Notation würde zum Aufwand der Anbindung nichts beitragen, weil das Rahmenwerk Dateien erzeugt, keine
Bilder.

**Abgeleitete Planansicht (nicht normativ).** Für das Gegenlesen eines Modells empfiehlt sich eine
Tabelle, die aus der Planfunktion (3.3) für die ersten Takte jedes Turnus Datum und zuständiges
Mitglied ausgibt, mit Vermerk "Vertretung" oder "übersprungen". Sie ist eine Sicht auf das Modell,
kein Teil der Datei, und wird nicht geprüft. Beispiel in Abschnitt 7.

---

## 7. Vollständiges Beispiel

**Szenario** (nicht eines der sechs Testszenarien):

> Three siblings, Anna, Ben and Clara, look after their father, who lives alone. Visiting him on
> Sundays rotates weekly in the order Ben, Clara, Anna, starting on Sunday 7 March 2027. Anna lives
> closest and always collects his medication from the pharmacy; Clara does his laundry. While Anna
> is in hospital from 15 to 28 March 2027, Ben collects the medication for her, and her Sunday
> visit simply passes to the next sibling in line.

**Modell** (`siblings.rota`):

```
# Care arrangement for the siblings' father
arrangement father_care "Caring for our father" {
  member anna "Anna";
  member ben "Ben";
  member clara "Clara";

  duty visit "Visit father" on sunday;
  duty medication "Collect medication from the pharmacy";
  duty laundry "Do father's laundry";

  rotation visit_rota "Sunday visits" {
    duties visit;
    order ben, clara, anna;
    every 1 week starting 2027-03-07;
  }

  assign medication to anna;
  assign laundry to clara;

  absence anna from 2027-03-15 to 2027-03-28 {
    cover medication by ben;   # her visit is skipped, no cover for visit_rota
  }
}
```

Prüfung von Hand: R10 (3 verschiedene Mitglieder), R12 (visit im Turnus, medication und laundry je
einmal fest zugewiesen), R13 (medication ist Anna fest zugewiesen, Ben ≠ Anna), R15 b (Ben hat keine
Abwesenheit), R17 (in jedem Takt sind Ben und Clara anwesend). Das Modell ist gültig.

**Abgeleitete Planansicht** für `visit_rota`, Takte 0 bis 4:

| Takt | Zeitraum | regulär | zuständig | Vermerk |
|---|---|---|---|---|
| 0 | 2027-03-07 bis 03-13 | Ben | Ben | |
| 1 | 2027-03-14 bis 03-20 | Clara | Clara | |
| 2 | 2027-03-21 bis 03-27 | Anna | Ben | Anna abwesend, übersprungen; Zeiger auf Clara |
| 3 | 2027-03-28 bis 04-03 | Clara | Clara | Anna noch abwesend, aber nicht an der Reihe |
| 4 | 2027-04-04 bis 04-10 | Anna | Anna | |

---

## 8. Abgleich mit Karsai et al. 2009

Seiten als PDF-S. der arXiv-Fassung. Karsai et al. betonen, dass die Richtlinien je nach Sprache
verschieden zu gewichten sind und manchmal "ignored, altered, or enforced" werden müssen (PDF-S. 1);
bei kleinen Sprachen sollen aufwendige Richtlinien eher ignoriert werden (PDF-S. 6).

| Richtlinie | angewendet? | Grund |
|---|---|---|
| K1 Verwendung früh bestimmen (PDF-S. 2) | ja | Verwendung: Erzeugung durch ein LLM aus Alltagstext, Prüfung durch Parser; daraus Konstrukt und Regeln (2.1, 2.3) |
| K2 Fragen stellen (PDF-S. 2) | ja | modelliert wird vom LLM, geprüft vom eigenen Parser, genutzt in der Evaluation; daraus folgt: jede Regel entscheidbar, jede Elementart mit Prosa und Beispiel |
| K3 Sprache konsistent, jedes Merkmal dient dem Zweck (PDF-S. 2) | ja | jede Elementart trägt das neue Konstrukt oder ist für Szenarien nötig; Wochentage an Pflichten sind das einzige Merkmal ohne Regelbezug außer R11, bleiben aber, weil Szenarien sie fast immer nennen |
| K4 grafisch oder textuell entscheiden (PDF-S. 3) | ja, textuell | 2.2, 6 |
| K5 vorhandene Sprachen komponieren (PDF-S. 3) | bewusst nicht | das Konstrukt soll nicht aus dem Vortraining bekannt sein (Kriterium 1) |
| K6 Sprachdefinitionen wiederverwenden (PDF-S. 3) | bewusst nicht | wie K5; Karsai et al. lassen Eigenentwicklung zu, wenn die Nachteile der Wiederverwendung sie verbieten (PDF-S. 3) |
| K7 Typsysteme wiederverwenden (PDF-S. 3) | teilweise | Datumsformat JJJJ-MM-TT und gregorianischer Kalender übernommen, Wochentage englisch; das Format entspricht ISO 8601 |
| K8 nur nötige Fachkonzepte, früh Beispielmodelle (PDF-S. 3) | ja | sieben Elementarten; Beispielmodelle in 3.3, 7 und sechs Szenarien |
| K9 einfach halten (PDF-S. 3) | ja | eine Modellart, keine Vererbung, keine Ausdrücke |
| K10 unnötige Allgemeinheit vermeiden (PDF-S. 3) | ja | keine frei definierbaren Attribute, kein Ende eines Turnus, keine gewichteten Anteile (Abschnitt 9) |
| K11 Zahl der Sprachelemente begrenzen (PDF-S. 4) | ja | sieben Elementarten, 28 Schlüsselwörter, davon 13 für Einheiten und Wochentage |
| K12 begriffliche Redundanz vermeiden (PDF-S. 4) | ja, mit einer Ausnahme | jede Pflicht hat genau einen Weg zur Zuständigkeit (R12); Ausnahme: Singular und Plural der Einheiten, siehe K17 |
| K13 ineffiziente Elemente vermeiden (PDF-S. 4) | nicht einschlägig | nur bei ausführbaren Sprachen relevant (PDF-S. 4, 6); `rota` wird nicht ausgeführt, die Planfunktion ist linear in der Zahl der Takte |
| K14 bekannte Notationen übernehmen (PDF-S. 4) | teilweise | Blockklammern und Semikolon wie in verbreiteten Programmiersprachen, Datumsformat; das Konstrukt selbst bewusst neu (Konflikt mit Kriterium 1) |
| K15 beschreibende Notation, wenige merkbare Schlüsselwörter (PDF-S. 4) | ja | Schlüsselwörter sind englische Alltagswörter, die Anweisungen lesen sich als Satz (`assign rubbish to jonas`) |
| K16 Elemente unterscheidbar (PDF-S. 4) | ja | jede Anweisung beginnt mit ihrem Schlüsselwort; Grammatik LL(1) |
| K17 syntaktischer Zucker sparsam (PDF-S. 5) | ja, eine Stelle | Singular und Plural der Einheiten (`every 1 week`, `every 2 weeks`), weil ein LLM die natürliche Form schreiben wird |
| K18 Kommentare zulassen (PDF-S. 5) | ja | `#` bis Zeilenende |
| K19 Organisationsstrukturen, Pakete, Importe (PDF-S. 5) | bewusst nicht | bei kleinen Sprachen "nearly no validity" (PDF-S. 6) |
| K20 Kompaktheit gegen Verständlichkeit (PDF-S. 5) | zugunsten der Verständlichkeit | ausgeschriebene Schlüsselwörter, Bezeichnungen als Zeichenketten neben den Namen |
| K21 überall derselbe Stil (PDF-S. 5) | ja | jede Anweisung endet mit `;` oder einem Block; Listen immer mit Komma |
| K22 Konventionen bestimmen, nicht alles erzwingen (PDF-S. 5) | ja | Reihenfolge der Anweisungen ist Konvention, nicht Regel (4.1); Schreibweise der Bezeichner ist lexikalisch festgelegt, weil ein freier Bezeichner dem Parser nichts bringt |
| K23 abstrakte und konkrete Syntax ausrichten (PDF-S. 5) | ja, mit Vermerk | jede Elementart hat genau ein Schlüsselwort; einzige Abweichung ist der Hilfstyp Slot in der FDMM-Fassung (3.4, F1), der nur die formale Darstellung betrifft |
| K24 Layout ohne Einfluss (PDF-S. 6) | ja | Leerraum und Einrückung bedeutungslos (4.2) |
| K25 Modularität (PDF-S. 6) | bewusst nicht | wie K19 |
| K26 Schnittstellen (PDF-S. 6) | bewusst nicht | wie K19 |

---

## 9. Was die Sprache nicht ausdrücken kann

Wer ein Szenario mit einem dieser Inhalte modelliert, muss den Inhalt weglassen; er darf ihn nicht
durch eine andere Konstruktion annähern, die etwas anderes bedeutet.

1. **Mehrere Personen je Takt** (Paare, Teams). Ein Takt hat genau ein zuständiges Mitglied.
2. **Ungleiche Anteile** ("Anna does it twice as often"). R10 verbietet Wiederholungen in `order`.
3. **Pausen eines Turnus oder einer einzelnen Pflicht** ("no cleaning in August", "during the
   renovation only the laundry room"). Ein Turnus läuft ohne Unterbrechung, und alle Pflichten
   eines Turnus gehen gemeinsam reihum.
4. **Ende eines Turnus** oder Wechsel der Reihenfolge ab einem Datum.
5. **Einmalige Tausche** ("Ben and Clara swap their weeks in May").
6. **Uhrzeiten, Dauern, Häufigkeiten innerhalb eines Takts** außer den Wochentagen ("every
   morning", "twice a week" ohne genannte Tage, "takes two hours").
7. **Einmalige Aufgaben und Fristen** ("by the end of March").
8. **Bedingungen und Qualifikationen** ("only those with a car", "whoever is at home"). Der Grund,
   warum jemand im Turnus ist oder nicht, wird nicht modelliert; nur das Ergebnis.
9. **Wunschregeln und Fairnessziele** ("ideally nobody twice in a row").
10. **Teilvertretungen** (eine Vertretung nur für einen Teil der Abwesenheit oder nur für eine der
    Pflichten eines Turnus) und **Vertretungsketten** (wer vertritt die Vertretung).
11. **Abwesenheit der ganzen Gruppe** oder eines ganzen Turnus (verletzt R17).
12. **Mitglieder, die zu mehreren Gruppen gehören**, und mehrere Absprachen in einer Datei.
13. **Fester Wechsel zwischen Pflichten statt Personen** (Person bleibt, Pflicht wechselt).
14. **Ist- gegen Soll-Zustand.** Ein Modell beschreibt die Absprache, wie sie im Text steht, nicht,
    was tatsächlich geschieht oder geschehen sollte.
