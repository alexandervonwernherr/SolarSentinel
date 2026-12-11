# Solar Sentinel Roadmap – einfach erklärt

*Geomagnetische Stürme eine Stunde im Voraus vorhersagen*

Vorlage: `Nooshin/Solar_Sentinel_Project_Roadmap.pdf` (4 Seiten). Gleicher Inhalt, kurze Sätze, mehr Erklärungen.
Die englische Kurzfassung (nur Seite 1) liegt daneben: `roadmap_plain.md`.

---

## Teil 1: Worum es geht

### Wo wir stehen

Die Daten sind gesichtet. Jetzt steht eine Frage im Mittelpunkt.

Im Sonnenwind fehlen manchmal Messwerte. Man könnte diese Lücken schätzen und auffüllen. Das kostet aber Aufwand: mehr Code, mehr Rechenzeit, mehr Fehlerquellen. Es lohnt sich nur, wenn die Sturmwarnungen dadurch **deutlich** besser werden.

Wir gehen in zwei Schritten vor.

**Schritt 1: Ein Datensatz nur mit echten Messwerten.**
Fehlt eine Minute, bleibt das Feld leer. Nichts wird geschätzt. Diese Tabelle ist die Basis. Alles andere wird mit ihr verglichen.

| Minute | gemessen | nur echte Werte | aufgefüllt |
|---|---|---|---|
| 08:00 | −3,1 | −3,1 | −3,1 |
| 08:01 | fehlt | *leer* | −3,3 (geschätzt) |
| 08:02 | −3,5 | −3,5 | −3,5 |

**Schritt 2: Vergleichen.**

- **Arten, Lücken zu behandeln:** leer lassen. Den letzten Wert ein paar Minuten weiterführen. Eine Linie zwischen dem Wert vor und nach der Lücke ziehen. Oder ein KI-Modell schätzen lassen.
- **Kennzahlen aus dem Magnetfeld:** Wie stark zeigt das Feld nach Süden? Wie lange schon am Stück? Wird es gerade stärker?

Wir ändern immer nur eine Sache. Alles andere bleibt gleich. So wissen wir, woher eine Verbesserung kommt.

### Was genau vorhergesagt wird

**Der Kp-Index** misst, wie stark das Magnetfeld der Erde gestört ist. Die Skala geht von 0 bis 9. **Ab Kp 5** spricht man von einem Sturm.

**Kp gibt es in Drei-Stunden-Blöcken.** Es gibt keinen Wert pro Minute. Es gibt einen Wert pro festem Block. Ein Tag hat acht Blöcke: 00–03, 03–06, 06–09, 09–12 und so weiter. Alle Zeiten sind in **UTC**. Das ist die Weltzeit, ohne Zeitzonen und ohne Sommerzeit. Deutschland liegt im Winter eine Stunde davor, im Sommer zwei.

**Die Regel:** Zum Zeitpunkt der Vorhersage schauen wir eine Stunde nach vorn. In welchem Block liegt dieser Zeitpunkt? Für diesen Block sagen wir Kp vorher.

- Um 08:00 → eine Stunde später ist 09:00 → Block 09:00–12:00.
- Um 10:30 → eine Stunde später ist 11:30 → auch Block 09:00–12:00. Der läuft dann aber schon.

Für die Tests mit alten Daten haben wir pro Block genau eine Vorhersage gemacht. Immer eine Stunde vor Blockbeginn.

**Sturmbeginn:** der erste Sturmblock nach einem ruhigen Block.

| Block | Kp | |
|---|---|---|
| 06–09 | 3 | ruhig |
| 09–12 | 4 | ruhig, Wert vorhanden |
| **12–15** | **6** | **Sturmbeginn** |
| 15–18 | 7 | Sturm läuft weiter, kein Beginn |
| 18–21 | 3 | ruhig |

Der ruhige Block davor braucht einen **echten Kp-Wert**. Fehlt er, wissen wir nicht, ob der Sturm schon früher angefangen hat. Dann zählt es nicht als Beginn.

**Warum der Sturmbeginn so wichtig ist:** Einen laufenden Sturm vorherzusagen ist leicht. Man nimmt einfach den letzten Kp-Wert. Schwer ist es, einen Sturm kommen zu sehen, solange noch alles ruhig ist. Dann verrät nur der Sonnenwind etwas. Genau dafür bauen wir das Modell.

---

## Teil 2: Was die Datensichtung ergeben hat

### Archiv und Labels

Das Archiv hat eine Zeile pro Minute. Wir haben rund 24 Millionen Zeilen geprüft. Das sind etwa 46 Jahre.

59.040 Zeilen waren leer, weil sie in der Zukunft liegen. Die Datei hat schon Zeilen für Tage, die noch nicht passiert sind. Die haben wir entfernt.

Die Kp-Werte sind unsere **Labels**. Ein Label ist die richtige Antwort, die das Modell lernen soll. Wir haben 134.040 Blöcke mit gültigem Kp. Nur 5.457 davon sind Sturmblöcke. Das sind etwa 4 von 100.

**Warum das wichtig ist:** Stürme sind selten. Ein Modell, das immer „kein Sturm“ sagt, liegt in 96 % der Fälle richtig. Es ist trotzdem nutzlos. Wir müssen also prüfen, wie viele Stürme ein Modell wirklich erkennt.

### Lücken in den Daten

Es gibt zwei Arten, Lücken zu zählen. Das Ergebnis sieht erst widersprüchlich aus, ist es aber nicht.

- **Nach Anzahl:** Die meisten Lücken sind winzig. Fast 88 von 100 Lücken dauern nur 1 bis 4 Minuten.
- **Nach fehlenden Minuten:** Wenige lange Lücken fressen die meiste Zeit. Lücken ab drei Stunden machen etwa 58 % aller fehlenden Minuten aus.

Beispiel: Zehn Lücken zu je 2 Minuten kosten 20 Minuten. Eine Lücke von 3 Stunden kostet 180 Minuten.

**Warum das wichtig ist:** Kurze Lücken kann man leicht füllen. Lange Lücken nicht. Eine Lücke von drei Stunden deckt das ganze Eingabefenster einer Vorhersage ab.

### Wie oft eine Vorhersage überhaupt möglich war

Zwischen 1995 und 2025 gab es 1.198 sichere Sturmbeginne. Für jeden haben wir gefragt: Hätten wir genug Daten für eine Vorhersage gehabt?

Jede Vorhersage schaut auf die letzten 180 Minuten Sonnenwind. Dafür gelten zwei Regeln:

1. **Genug Daten:** Mindestens 144 von 180 Minuten (80 %) müssen **gemeinsam gemessen** sein. Das heißt: Magnetfeld, Windgeschwindigkeit und Dichte sind in derselben Minute vorhanden.
2. **Frische Daten:** Mindestens eine solche Minute muss in den letzten fünf Minuten vor der Vorhersage liegen.

815 Sturmbeginne erfüllen beide Regeln. Das sind etwa zwei Drittel. Beim restlichen Drittel hätten wir in Echtzeit nicht genug gute Daten gehabt.

### Der Paarvergleich

Frage: Wie sieht der Sonnenwind kurz vor einem Sturm aus? Dafür braucht man einen fairen Vergleichsfall.

Jeder der 815 Sturmbeginne bekam einen **Vergleichsfall**. Das ist ein Zeitpunkt ohne Sturmbeginn (vermutlich ein ruhiger). Er stammt aus demselben Jahr, demselben Monat und derselben Tagesstunde. So sind Sonnenzyklus, Jahreszeit und Tageszeit gleich. Nur der Sturm macht den Unterschied.

Verglichen wurden:

- **Dauer:** wie lange das Magnetfeld insgesamt nach Süden zeigte.
- **Persistenz:** die längste Strecke ohne Unterbrechung nach Süden.
- **Südstärke:** wie stark es nach Süden zeigte.
- **Mit Windgeschwindigkeit gewichtet:** Südstärke mal Geschwindigkeit. Schneller Wind mit Südfeld trifft die Erde härter.
- **Dynamischer Druck:** wie stark der Sonnenwind auf das Erdmagnetfeld drückt. Hängt von Geschwindigkeit und Dichte ab.

Es zählten nur Minuten, die in **beiden** Fällen gemessen wurden. Fehlt eine Minute auf einer Seite, wird sie auf der anderen auch weggelassen. Das hält den Vergleich fair.

### Wofür die Paare taugen – und wofür nicht

Die Paare helfen, die Physik zu verstehen: Was ist vor einem Sturm anders?

Aber die Paare sind halb Sturm, halb kein Sturm. In Wirklichkeit sind nur 4 % der Blöcke Stürme. Deshalb testen wir die Modelle auf **lückenlos aufeinanderfolgenden Blöcken**, so wie im echten Betrieb. Nur so kann man zählen:

- **Fehlalarme:** Das Modell warnt, aber es kommt kein Sturm.
- **Abdeckung:** Wie oft konnte das Modell überhaupt eine Vorhersage machen?

---

## Teil 3: Vom Archiv zur sauberen Tabelle

### Zeitpunkte und ihre Tücken

Im November haben wir die Live-Daten einmal mitgeschnitten. Von 180 Minuten waren 176 vollständig. Die Raumsonde SOLAR1 lieferte beide Datenströme: Magnetfeld und Plasma (Geschwindigkeit, Dichte).

**Das Zeitproblem:** Die Sonde misst weit vor der Erde. Der Sonnenwind braucht danach noch eine Weile bis zu uns.

- Im **Archiv (OMNI)** sind die Zeiten schon auf die Ankunft an der Erde umgerechnet.
- In den **Live-Daten** gibt es mehrere Zeiten: wann die Sonde gemessen hat, wann das Mittelungsfenster endete und wann die Daten bei uns ankamen.

Diese Zeiten müssen getrennt gespeichert werden. Sonst vergleicht man Äpfel mit Birnen.

**Ein Test vom 3. Oktober 2026:** Wir haben 1.406 Bz-Minuten aus Live-Daten und Archiv verglichen. Dabei haben wir die Live-Daten um 0, 15, 30 und 60 Minuten verschoben. Die Abweichung wurde mit mehr Verschiebung kleiner (von 1,45 auf 0,88 nT). Das deutet auf eine Verzögerung in dieser Größenordnung hin. Ein einziger Tag reicht aber nicht für eine feste Zahl. Die Frage bleibt offen.

Außerdem fehlten an diesem Tag die korrigierten Werte für Dichte und Geschwindigkeit komplett. Live-Daten sind also nicht immer vollständig.

### Notebook 02: Bereinigen und Lücken füllen

**Rohdaten aufheben.** Zu jeder Datei notieren: Quelle, Datum, Einheiten, Bezugssystem und die Codes für „kein Wert“ (z. B. 9999).

**Eine saubere Minutentabelle bauen.** Sie enthält pro Minute:

- die echten Messwerte,
- pro Messgröße eine **Maske** (Spalte mit ja/nein: war der Wert gemessen?),
- wie viele Minuten seit dem letzten echten Wert vergangen sind,
- ob alle Größen gemeinsam vorhanden sind.

Negative Bz-Werte bleiben erhalten. Sie sind genau das Signal für Stürme. Seltsame Werte werden markiert, nicht gelöscht. **Fehlende Kp-Werte werden nie aufgefüllt.** Sonst würde man die richtige Antwort erfinden.

**Zuerst eine Lückeninventur.** Wir zählen getrennt:

- Lücken nur im Magnetfeld,
- Lücken im Plasma (Geschwindigkeit und Dichte fehlen zusammen),
- Totalausfälle.

Für jede Lücke notieren wir: wie lang, wo sie relativ zum Vorhersagezeitpunkt liegt, und ob sie am Rand des Fensters abgeschnitten ist. Alles, was „gelernt“ wird, lernen wir **nur aus den Trainingsjahren**. Sonst schummeln wir.

**Dann die Verfahren testen:**

1. **Nur echte Werte** – die Basis.
2. **Kurz weiterführen** (Forward-Fill) bei kurzen Lücken.
3. **Linie ziehen** (Interpolation) – aber nur, wenn der Wert *nach* der Lücke zum Vorhersagezeitpunkt schon da ist.
4. **SAITS** – ein KI-Modell zum Schätzen von Lücken.
5. Optional **CDTI** (sehr neu, aufwendig) oder **BRITS** (älter, langsamer).

Lange Lücken bleiben leer.

**Kurz zu den drei KI-Verfahren:**

| | Arbeitsweise | Einschätzung |
|---|---|---|
| **BRITS** (2018) | liest die Daten vorwärts und rückwärts, Schritt für Schritt | bewährt, aber langsam |
| **SAITS** (2022) | schaut alle Minuten gleichzeitig an | schneller, meist genauer |
| **CDTI** (2026) | sehr neu, vermutlich Diffusionsmodell (nicht nachgelesen) | wohl teuer; nur wenn Zeit bleibt |

Vorsicht: Alle drei nutzen auch Werte *nach* einer Lücke. Zum Vorhersagezeitpunkt gibt es die noch nicht. Man darf ihnen nur Daten bis „jetzt“ geben.

**Wie man prüft, ob das Auffüllen gut ist:** Man nimmt echte Werte und versteckt sie absichtlich, mit Lückenmustern wie in den Trainingsdaten. Dann lässt man das Verfahren raten und vergleicht mit dem echten Wert. Bewertet wird:

- wie weit daneben (in nT, km/s usw.),
- ob das Vorzeichen von Bz stimmt (Süd oder Nord),
- ob Südphasen verfälscht werden.

Getrennt geprüft werden Lücken in der Mitte, Lücken am Ende des Fensters und Sensorausfälle.

**Wichtige Regel:** Geschätzte Minuten zählen nie als gemessen. Sie erhöhen nicht die Abdeckung. Und sie setzen den Zähler „Minuten seit dem letzten echten Wert“ nicht zurück.

**Ergebnis von Notebook 02:** eine saubere Minutentabelle, eine Tabelle mit der Datenlage pro Vorhersagezeitpunkt und ein Bericht, welche Lückenverfahren es wert sind, in den Vorhersagen getestet zu werden.

---

## Teil 4: Kennzahlen und Modelle

### Notebook 03: Kennzahlen berechnen

Jede Kennzahl wird aus den **letzten 180 Minuten** berechnet. Es zählen nur Werte, die zum Vorhersagezeitpunkt wirklich schon da waren. Ist ein Minutenwert ein Mittel über eine Minute, muss diese Minute schon vorbei sein.

Für alte Daten und für das Live-Dashboard werden **dieselben Funktionen** benutzt. Zu jeder Kennzahl wird gespeichert, auf wie vielen echten Minuten sie beruht.

| Kennzahl | Was sie misst |
|---|---|
| **Mittlere Südstärke (Bs)** | Bs ist der nach Süden zeigende Teil von Bz. Zeigt das Feld nach Norden, ist Bs = 0. Davon der Durchschnitt. Vor Stürmen lag er im Mittel 1,14 nT höher als im Vergleichsfall. Das ist unsere Grundkennzahl. |
| **Persistenz** | Die längste Strecke, in der Bz ununterbrochen nach Süden zeigte. Eine Minute nach Norden oder eine fehlende Minute beendet die Strecke. Vor Stürmen: im Mittel 43 Minuten, im Vergleich 34. |
| **Aktualität (neu)** | Südstärke der letzten 30 Minuten minus Südstärke der 150 Minuten davor. Ist sie positiv, wird es gerade stärker. Fehlen in einem Teil alle Werte, bleibt die Zahl leer. Wie viele Werte mindestens nötig sind, wird auf den Validierungsdaten entschieden. |
| **Weitere Größen** | Windgeschwindigkeit und Dichte. Dazu Geschwindigkeit × Südstärke und der dynamische Druck. Beide werden erst minütlich berechnet, dann gemittelt. Werte begrenzen oder skalieren nur nach einer festen, dokumentierten Regel aus den Trainingsdaten. |

Optionale Grafik: die aufsummierte Südstärke über die 180 Minuten. Man sieht daran, ob der Süd-Druck früh oder spät im Fenster kam.

### Notebook 04: Basis und Modellvergleich

**Die Basis (Persistenz):** Man sagt einfach den letzten Kp-Wert vorher, der zum Vorhersagezeitpunkt bekannt war. Jedes Modell muss besser sein als das. Sonst taugt es nichts.

*Achtung, gleiches Wort, andere Bedeutung:* „Persistenz“ heißt hier „letzten Kp-Wert wiederholen“. In Notebook 03 hieß es „wie lange Bz am Stück nach Süden zeigt“.

**Modell 1: Chronos-2.** Ein von Amazon vortrainiertes Modell für Zeitreihen. Es bekommt die Kp-Werte im Drei-Stunden-Takt und dazu die Sonnenwind-Kennzahlen. Zuerst testen wir es **zero-shot**, also ohne es auf unsere Daten nachzutrainieren.

**Modell 2: TCN.** Ein Netz, das nur in die Vergangenheit schaut („kausal“). Es bekommt die Minutenwerte der letzten drei Stunden, die Masken und die Angabe, wie alt jeder Wert ist. Es wird nur auf den Trainingsjahren trainiert.

Beide Modelle sagen dieselben Blöcke vorher. So sind sie fair vergleichbar.

**Kennzahlen Schritt für Schritt testen:**

1. nur mittlere Südstärke
2. + Persistenz
3. + Aktualität
4. + beides

Lückenverfahren, Zeitpunkte und Testfälle bleiben dabei gleich. Die Lückenverfahren werden vorher separat verglichen. Eine Kennzahl bleibt nur drin, wenn sie die Vorhersage so verbessert, dass sich der Aufwand lohnt.

---

## Teil 5: Bewertung und Zeitplan

### Aufteilung der Jahre

| Zeitraum | Zweck | Blöcke | Sturmblöcke | Sturmbeginne (nutzbar / gesamt) |
|---|---|---|---|---|
| 1995–2015 | Training: daraus lernt das Modell | 61.360 | 1.870 | 680 / 884 |
| 2016–2020 | Validierung: hier werden Einstellungen gewählt | 14.616 | 201 | 59 / 118 |
| 2021–2025 | Rückblick-Test: Endprüfung | 14.608 | 414 | 76 / 196 |

„Nutzbar“ heißt: Die beiden Datenregeln von oben (80 % gemessen, frischer Wert) sind erfüllt.

Die Jahre 2021–2025 wurden bei der Datensichtung schon angeschaut. Deshalb gilt: **Alle Entscheidungen einfrieren, bevor diese Jahre bewertet werden.** Sonst passt man das Modell unbewusst an den Test an. Für eine wirklich ehrliche Prüfung wird zusätzlich ein Zeitraum **in der Zukunft** mitgeschrieben und erst danach bewertet.

(Die drei Zeiträume ergeben zusammen nicht die 134.040 Blöcke von oben. Der Rest stammt vermutlich aus der Zeit vor 1995. Das steht nicht in der Roadmap.)

### Woran wir Erfolg messen

- **MAE:** Wie weit liegt die Kp-Vorhersage im Schnitt daneben? Einmal über alle Blöcke, einmal nur über Sturmblöcke.
- **Precision (Treffergenauigkeit):** Wenn das Modell warnt, wie oft kommt wirklich ein Sturm?
- **Recall (Trefferquote):** Von allen Stürmen, wie viele hat das Modell erkannt?
- **Verpasste Sturmbeginne** und **Fehlalarme** als einfache Zahlen.

Ab welchem Wert das Modell warnt, wird auf den Validierungsjahren festgelegt und danach nicht mehr geändert.

Außerdem:

- Immer angeben, **von wie vielen** Fällen die Rede ist.
- Angeben, wie oft überhaupt eine Vorhersage möglich war.
- Modelle nur auf **denselben Fällen** vergleichen. Fälle, die nur ein Ersatzverfahren (Fallback) retten konnte, getrennt ausweisen.
- Die Unsicherheit der Ergebnisse durch **Resampling** abschätzen: Man zieht viele Male zufällig ganze Stürme oder Zeitblöcke neu und schaut, wie stark das Ergebnis schwankt.

### Zeitplan (Vorschlag)

| Woche | Inhalt |
|---|---|
| 1 | Archiv gesichtet, Live-Daten einmal mitgeschnitten |
| 2 | Lückeninventur, Lücken-Tests, Kennzahlen bauen, Basis aufstellen |
| 3 | Chronos-2 gegen TCN, Warnschwelle festlegen, Pipeline zusammenbauen |
| 4 | Einen alten Sturm nachspielen, Verhalten bei veralteten Daten testen, online stellen, Teambericht |

Ob wirklich online gestellt und weiter mitgeschrieben wird, ist noch nicht bestätigt.

### Das Dashboard

Es soll drei Dinge klar trennen:

1. den **offiziellen Kp-Wert** des Blocks,
2. unsere **Vorhersage eine Stunde voraus**,
3. eine eventuelle **experimentelle, laufende Schätzung**.

Angezeigt werden außerdem: wann die Vorhersage gemacht wurde, für welchen Block sie gilt, wie alt die Daten sind und ob ein Ersatzverfahren eingesprungen ist. Rohdaten und Abrufzeiten werden gespeichert. Bewertet wird immer gegen den offiziellen Kp-Wert.

### Quellen

- Projekt-Notebook: `Nooshin/01_data_overview.ipynb`
- NASA OMNI: omniweb.gsfc.nasa.gov/html/HROdocum.html
- NOAA SWFO: www.ncei.noaa.gov/products/space-weather/swfo
- SAITS: arxiv.org/abs/2202.08516 · BRITS: arxiv.org/abs/1805.10572
- CDTI: doi.org/10.1109/ICDE65706.2026.00191
- Chronos-2: huggingface.co/amazon/chronos-2 · TCN: arxiv.org/abs/1803.01271

---

## Spickzettel: Begriffe

| Begriff | Bedeutung |
|---|---|
| **Bz** | Nord-Süd-Richtung des Magnetfelds im Sonnenwind. Negativ = Süd = gefährlich. |
| **Bs** | Nur der Südanteil von Bz. Zeigt Bz nach Norden, ist Bs = 0. |
| **Kp** | Störungsindex des Erdmagnetfelds, 0 bis 9, alle drei Stunden. Ab 5 = Sturm. |
| **UTC** | Weltzeit ohne Zeitzonen. |
| **Label** | Die richtige Antwort, die das Modell lernen soll (hier: Kp). |
| **Maske** | Ja/Nein-Spalte: Wurde dieser Wert wirklich gemessen? |
| **Imputation** | Fehlende Werte schätzen und auffüllen. |
| **Forward-Fill** | Den letzten Wert einfach weiterführen. |
| **Interpolation** | Eine Linie zwischen Wert vor und nach der Lücke ziehen. |
| **Training / Validierung / Test** | Lernen / Einstellungen wählen / Endprüfung. |
| **Zero-shot** | Ein fertiges Modell ohne eigenes Nachtrainieren benutzen. |
| **Fallback** | Ersatzverfahren, wenn das Hauptmodell nicht rechnen kann. |
| **nT** | Nanotesla, Einheit der Magnetfeldstärke. |
