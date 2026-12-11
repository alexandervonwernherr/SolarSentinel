# Vergleich: Nooshins Roadmap vs. info.html

- **A** = `Nooshin/Solar_Sentinel_Project_Roadmap.pdf` (Forschungsplan, 4 Seiten)
- **B** = `_visuals/info.html` (Modelltabelle KW 48 + Hp30-Vorschlag vom 25.11., von Karl)
- Abgeglichen mit `ADR.md`.

Stand: 04.12.2026

---

## 1. Auf einen Blick

| Thema | A (Nooshin) | B (info.html) | Verhältnis |
|---|---|---|---|
| Ziel | Kp des 3-h-Blocks, der t + 1 h enthält | Vorschlag: Hp30 für t+30 und t+60 min (Modelltabelle: Ziel offen) | **beißt sich** |
| Zeitpunkt | 1 Vorhersage pro Block, 60 min vor Blockbeginn | alle 30 min | beißt sich (folgt aus dem Ziel) |
| Split | 1995–2015 / 2016–2020 / 2021–2025 | ADR-002 gleiche Jahre; Hp30-Plan: „Plan-PDF nennt keine Jahre“ | **passt**, A beantwortet die offene Frage aus B |
| Basis | Persistenz (letzter Kp) | Persistenz + Newell + GFZ-Vorhersage | A hat weniger |
| Modelle | Chronos-2, TCN | Persistenz, Newell, LightGBM, PatchTST, TFT, Chronos-2, TCN/GRU | **beißt sich** |
| Metrik | MAE, Precision, Recall, verpasste Beginne, Fehlalarme | RMSE (ADR-003 ✅ entschieden), Recall + F2 für Stürme | **beißt sich** mit entschiedener ADR |
| Lückenregel | ≥ 144/180 min gemeinsam (80 %) + Wert in den letzten 5 min | ADR-007-Vorschlag: 3 h ≥ 70 %, 30 min ≥ 50 % | andere Schwellen |
| Lücken füllen | Forward-Fill, Interpolation, SAITS (CDTI, BRITS optional) | kleine Lücken interpolieren, nur Vergangenheit | A geht viel weiter |
| Features | Bs-Mittel, Persistenz, Aktualität, V×Bs, Druck | Feature-Set v1 (`features.md`), Newell-Term, Fenster 30 min + 3 h | ähnlich, nicht abgeglichen |
| Notebooks | NB 02 Cleaning, NB 03 Features, NB 04 Modelle | ADR-010 ✅: ein Notebook pro Modell in `_models/` | **beißt sich** mit entschiedener ADR |
| Zuständigkeiten | keine Namen | jede Zeile mit Owner + Issue | B besser |
| Zeitplan | 4 Wochen mit Inhalten | Phasen 0–4 mit Checkboxen, ohne Wochen | ergänzen sich |

---

## 2. Wo sie zusammenpassen

- **Ziel A = ADR-001 und ADR-005.** Nooshins Ziel ist genau der Vorschlag in der ADR. Sie schreibt den Vorschlag also fest, auch wenn er formal noch offen ist.
- **Split = ADR-002.** Gleiche Jahre. Damit ist die offene Frage im Hp30-Plan („welche Jahre?“) beantwortet.
- **Persistenz als Basis** (ADR-003, Issue #11) und **Chronos-2 zero-shot** stehen in beiden Plänen.
- **TCN** ist in B Nooshins Issue #15. A ist also ihre Ausarbeitung dieser Zeile.
- **Leakage-Regeln:** Beide nutzen nur Daten, die zum Zeitpunkt t verfügbar waren, und beide verbieten Interpolation mit späteren Werten (ADR-004, ADR-007).
- **Seltene Stürme:** Beide fordern eigene Werte nur für Stürme und nennen die Datenabdeckung neben jedem Ergebnis.
- **Live-Daten:** Beide sagen, dass das Archiv (OMNI) auf die Erde verschoben ist und die Live-Daten nicht. A misst das sogar (Test vom 3. Oktober), B nennt die richtigen NOAA-Endpunkte und den Filter `active = true` für SOLAR1.
- **Gleicher Code für Training und Live** (ADR-006) steht in beiden.
- **Dashboard:** Der Hinweis auf veraltete Daten (ADR-007) passt zu Woche 4 in A („stale-feed“).
- **Features:** V×Bs in A ist ein einfacher Verwandter der Newell-Kopplungsfunktion in B.

---

## 3. Wo sie sich beißen

### 3.1 Kp-Block oder Hp30 (der Hauptkonflikt)
A legt sich auf Kp fest und erwähnt Hp30 gar nicht. B schlägt Hp30 vor, mit einer guten Begründung: L1 warnt nur etwa 30–60 Minuten vorher.

**Daraus folgt eine Schwäche von A:** Die Vorhersage wird 60 Minuten vor Blockbeginn gemacht, der Block endet aber erst 4 Stunden nach der Vorhersage. Der größte Teil des Blocks liegt also außerhalb der Zeit, für die der Sonnenwind von L1 überhaupt etwas verrät. A spricht das nicht an.

Muss im Team entschieden werden: Kp, Hp30 oder Hp30 als zweite Spur.

### 3.2 Modellauswahl
A plant nur Chronos-2 und TCN. Dabei fehlen:
- **Newell**, obwohl Newell laut B Persistenz schon schlägt (RMSE 0,73 gegen 0,91 auf 2022).
- **PatchTST**, Alex' Issue #5.
- **LightGBM**, das einzige leichte Modell auf Tabellendaten (Argument „leichtes Modell“ vom 26.11.).
- **GFZ-Vorhersage** als externer Gegner.

Wird A so umgesetzt, fällt Alex' Arbeit heraus, und das Team hat keinen Vergleich gegen eine echte, öffentliche Vorhersage.

### 3.3 Metrik
ADR-003 hat **RMSE** als Vergleichsmetrik entschieden (✅). A nennt RMSE nicht und nimmt stattdessen MAE. F2 aus B fehlt in A ebenfalls. Einfache Lösung: beide Werte berichten.

### 3.4 Notebook-Struktur
ADR-010 (✅ entschieden) sagt: ein Notebook pro Modell, nummeriert 00–03 in `_models/`. A gliedert dagegen nach Themen (02 Cleaning, 03 Features, 04 Modelle). Beides geht zusammen, wenn 02 und 03 in `_data/` liegen und nur die Modelle der ADR-010 folgen. Das muss aber abgesprochen werden, sonst gibt es doppelte Nummern.

### 3.5 Lückenregel und Imputation
Die Schwellen sind verschieden: 80 % gemeinsam plus Frische-Regel (A) gegen 70 % / 50 % (ADR-007). Und A plant mit SAITS, CDTI und BRITS deutlich mehr Imputation als das, was im Team besprochen wurde (kleine Lücken interpolieren). Laut ADR sollte das am Montag, 30.11., entschieden werden. Ob das passiert ist, steht nicht in der ADR.

### 3.6 Feature-Set
ADR-008 (✅): alle Modelle nutzen dasselbe Feature-Set v1. A baut neue Features und testet sie schrittweise. Das ist kein Widerspruch, solange daraus ein gemeinsames **v2** wird. Sonst rechnet jeder mit anderen Spalten.

---

## 4. Was ist besser?

**Besser in A (Nooshin):**
- Sehr sauberes Bewertungsdesign: Sturmbeginn genau definiert, Regeln für ausreichende Daten, Paarvergleich, Entscheidungen einfrieren vor dem Test, ein zusätzlicher Prüfzeitraum in der Zukunft, Nenner immer angeben, Vergleich auf denselben Fällen.
- Strenge Regeln für die Datenbereinigung: Masken, Alter der Daten, und geschätzte Werte zählen nie als gemessen.
- Echte Zahlen aus der Datensichtung (815 / 1.198 Sturmbeginne, Lückenverteilung).
- Das Zeitproblem bei den Live-Daten ist gemessen, nicht nur benannt.
- Konkreter Wochenplan.

**Besser in B (info.html):**
- Hängt am Team: Owner, Issues, ADR-Verweise, Status.
- Breitere und realistischere Modellauswahl, inklusive Newell, das schon funktioniert.
- Externer Gegner (GFZ-Vorhersage).
- Ehrlich zur physikalischen Grenze: Mehr als etwa 1 Stunde Warnzeit gibt L1 nicht her.
- Konkrete Fallen aus dem eigenen Code (Leakage in `SolarSentinel.ipynb`).
- Für Laien lesbar.

**Schwächen:**
- **A:** keine Namen und keine Issues, ignoriert zwei entschiedene ADRs (003, 010), sehr dicht geschrieben, viel Imputationsaufwand für 4 Wochen.
- **B:** Hp30 ist nur ein Vorschlag, der Stand ist KW 48 und damit teils veraltet, und es gibt keine Wochenplanung.

---

## 5. Vorschlag zum Zusammenführen

1. **ADR-001 entscheiden:** Kp-Block (A) oder Hp30 (B), oder Kp als Hauptziel und Hp30 als zweite Spur.
2. **Bewertungsteil von A in die ADR übernehmen:** Sturmbeginn, Regeln für ausreichende Daten, Einfrieren vor dem Test, Nenner.
3. **Modellvergleich in A erweitern:** Persistenz, Newell, GFZ, Chronos-2, TCN, PatchTST.
4. **Metriken:** RMSE (ADR-003) plus MAE plus Precision, Recall und Fehlalarme.
5. **ADR-007 mit den Schwellen aus A abschließen.** Imputation zuerst nur einfach (Forward-Fill, Interpolation). SAITS nur, wenn die Lückeninventur zeigt, dass es sich lohnt.
6. **Notebooks:** 02 und 03 nach `_data/`, Modelle nach ADR-010 in `_models/`.
7. **Feature-Set v2** aus den Features von A in `features.md` festhalten.
