# Nachtzug oder Flug: Was ist die Nacht wert? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-nachtzug-oder-flug-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Ein Termin um 9:00 Uhr in einer anderen Stadt: Nachtzug,
Tagzug am Vortag mit Hotel, Frühflug am Terminmorgen oder Flug am Vortag mit Hotel? Die Demo rechnet für einen Reisenden alles in Euro um (Fahrpreis, Hotel, wache
Reisestunden, fehlender Schlaf) und bestimmt die **Aufpreis-Obergrenze**: wie viel der Nachtzug höchstens teurer sein darf als ein Flugticket, bevor ein anderer
Weg billiger wird. Alle Preise, Zeiten und Geschwindigkeiten sind Annahmen zum Ausprobieren, keine Messwerte.

Schwester-Demo: [Nachtzug: Wann soll er ankommen?](https://github.com/sebastianhanisch-net/nachtzug-ankunft-demo) Die Schlafgewichte hier (Euro) und dort
(Warteminuten) sind nicht ineinander umgerechnet.

## Warum dieses Problem

Die Nacht ist keine Reisezeit wie jede andere: Wer im Zug schläft, spart Hotel und den Tag davor, schläft aber womöglich schlechter als im Bett. Wie viel ist diese Nacht in
Euro wert? Die Antwort ist eine Zahl mit Bedingungen, und die Demo zeigt, an welchen sie hängt.

## Modell

Gesamtkosten eines Wegs = Fahrpreis + Hotel + Zeitwert · (wache Reisestunden + Schlafwert · fehlende Schlafstunden). Gewählt wird der Weg mit den kleinsten
Gesamtkosten; gleich teure Wege werden als Gleichstand gezeigt. Die Aufpreis-Obergrenze ist `min` über alle anderen Wege von (deren Gesamtkosten minus Zeit- und
Schlafkosten des Nachtzugs), minus Flugpreis. Das Minimum umfasst auch den Tagzug am Vortag. Formeln im 📐-Expander der App, Code in `nzf_model.py`.

## Methodik

1. **Gewichtete Summe** (die Primäransicht): Zeit und Schlaf in Euro, billigster Weg.
2. **Pareto-Filter** über Geld, wache Stunden und fehlenden Schlaf, ohne jedes Gewicht.
3. **Schwellenregel:** unter den Wegen mit Fahrpreis plus Hotel bis zu einem Budget den mit den wenigsten wachen Stunden.
4. **Viele Reisende:** 2000 Reisende mit gleichverteiltem Zeitwert (5 bis 100 Euro), Schlafwert (0,3 bis 2,0) und Schlafqualität im Zug (40 bis 95 %), aus
   SplitMix64. Einziger Zufallsteil der Demo.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind aus dem Code der Demo und in `tests/test_claims.py` nachgerechnet. Wenn nicht anders gesagt, gelten die Voreinstellungen: 900 km, Zeitwert 30 Euro,
Schlafwert 1, Schlaf im Zug 70 %, im Bett 100 %, Hotel 90 Euro, Nachtzugpreis gleich Flugpreis (150 Euro).

| Frage | Befund | Test |
|---|---|---|
| Was kosten die vier Wege? | Nachtzug 252 €, Frühflug 333 €, Flug am Vortag 369 €, Tagzug am Vortag 458 € Gesamtkosten. | `test_default_ways` |
| Wie teuer darf der Nachtzug sein? | Höchstens 231 € Fahrpreis, also 81 € mehr als ein Flugticket. Der Frühflug setzt die Grenze. | `test_default_bound` |
| Wie ändert sich die Grenze mit dem Zeitwert? | 27 / 54 / 81 € bei 10 / 20 / 30 Euro je Stunde, 121,5 € bei 45, 135 € bei 50 (Gleichstand Frühflug und Flug am Vortag), 153 € bei 70, 180 € bei 100. Bis 45 setzt der Frühflug die Grenze, ab 70 der Flug am Vortag. Dass die Grenze mit dem Zeitwert steigt, gilt für diese Einstellung, nicht allgemein. | `test_bound_over_time_value` |
| Wie sehr hängt sie an der Schlafqualität im Zug und am Schlafwert? | Zugschlaf 50 %: 58,5 / 33 / −36 € (Schlafwert 0,5 / 1 / 2). 70 %: 82,5 / 81 / 60 €. 90 %: 106,5 / 129 / 156 €. Bei 50 % und Schlafwert 2 verliert der Nachtzug selbst zum Preis eines Flugtickets. | `test_bound_over_train_sleep` |
| Wie sehr hängt sie am Bett zu Hause und im Hotel? | Stark: 81 € bei 100 %, 98 € bei 90 %, 132 € bei 70 %, 166,5 € bei 50 % (die App zeigt gerundet 166 €). Bei 70 %: 690 km 65 € statt 11 €, 1035 km 175 € statt 126 €. Wer daheim schlecht schläft, hat im Nachtzug weniger zu verlieren. | `test_bound_over_bed_quality` |
| Wie hängt sie an der Entfernung? | 6 € bei 675 km, 31 € bei 750, 81 € bei 900, 116 € bei 1005, 126 € bei 1035 km (jeweils Frühflug). Vom Zuwachs von 120 € zwischen 675 und 1035 km kommen 84 € aus mehr Schlaf im Zug und 36 € aus dem längeren Flugweg (wache Zeit und Schlaf). | `test_bound_over_distance` |
| Wo gibt es den Nachtzug? | Nur zwischen 675 und 1035 km (90 km/h, 7,5 bis 11,5 Stunden). Das folgt aus den Annahmen, nicht aus einer Messung. | `test_window` |
| Wer gewinnt im Fenster? | Bei gleichem Preis in 489 von 500 Rasterpunkten (675 bis 1035 km in 15-km-Schritten, Zeitwert 5 bis 100 Euro) der Nachtzug; die 11 Ausnahmen liegen bei 675 bis 705 km und Zeitwert ab 75 Euro (Flug am Vortag). Kostet der Nachtzug das 1,5-Fache des Flugtickets, sind es noch 257 von 500. | `test_map_in_the_window` |
| Wann gewinnt der Tagzug? | In der Karte bei den Voreinstellungen nur auf kurzen Strecken: 50 Rasterpunkte bei 300 bis 375 km und Zeitwert ab 45 Euro. Er kann auch die Grenze setzen, etwa bei Hotel 40 €, 675 km, Zeitwert 5, Schlafwert 3. | `test_day_train` |
| Wie viele Reisende nehmen den Nachtzug? | 84,2 % bei Zufalls-Seed 35 (Mittel über die Seeds 0 bis 19 999: 84,9 %, Spanne 82 bis 88 %). Bei Preis 50 / 150 / 200 % des Flugtickets: 94,0 / 51,2 / 27,1 %. Mit Bettqualität 70 %: 99,5 %. Diese Anteile sind Folgen der Annahmen, keine Aussage über die Wirklichkeit. | `test_crowd` |

## Ehrliche Grenzen

Die Grenzen stehen wortgleich in der App (Ausklapper „⚠️ Annahmen, Grenzen und bekannte Probleme“):

<!-- annahmen:start -->
**Annahmen** (keine Messwerte, nicht belegt)

- Ein Termin um 9:00 Uhr am Zielort. Schlafbedarf 7,5 Stunden, ins Bett um 23:00 Uhr, die Nacht endet um 7:00 Uhr.
- Nachtzug: 90 km/h, nur Fahrten von 7,5 bis 11,5 Stunden (675 bis 1035 km), Ankunft 7:30 Uhr. Als wache Reisezeit zählen nur die 1,5 Stunden
  von der Ankunft bis zum Termin; 2 Stunden Einschlafen und Aufwachen fehlen beim Schlaf. Abfahrt und Weg zum Bahnhof am Abend zählen nicht.
- Flug: 2 Stunden Anfahrt und Wartezeit, 0,3 Stunden Rollen und Steigen, 600 km/h, 0,5 Stunden in die Stadt. Ticket 60 Euro plus 10 Cent je km.
- Tagzug: 110 km/h plus 0,5 Stunden, Ticket 12 Cent je km. Nachtzugpreis: ein frei wählbarer Prozentsatz des Flugpreises (Voreinstellung 100 %).
- Frühflug: im eigenen Bett von 23:00 Uhr bis zum Aufbruch. Vortagswege: eine Hotelnacht von 23:00 bis 7:00 Uhr. Im Bett ohne Abzug fürs
  Einschlafen; die Schlafqualität zu Hause und im Hotel ist ein eigener Regler.
- Bei den Wegen am Vortag zählt die Zeit am Terminmorgen nicht als Reisezeit. Zug und Flug legen dieselbe Entfernung zurück. Der Nachtzug fährt
  je nach Entfernung zwischen 20:00 und 0:00 Uhr ab.
- Gesamtkosten = Fahrpreis + Hotel + Zeitwert · (wache Reisestunden + Schlafwert · fehlende Schlafstunden).

**Grenzen**

- Nur die Hinreise, keine Rückreise, ein Termin, keine Verspätungen, keine Anschlüsse, keine Zugausfälle.
- Keine echten Fahrpläne, Preise oder Betreiber. Kein CO₂: Für Emissionsfaktoren wurde keine Quelle gelesen.
- Die Preise hängen nur an der Entfernung; Bahncards, Frühbucher, Liegewagen oder Schlafwagen kommen nicht vor.

**Bekannte Probleme und Unsicherheiten**

- Die Obergrenze hängt stark an der Schlafqualität zu Hause und im Hotel und an der Einschlafzeit im Zug (bei den Voreinstellungen 1 Stunde
  statt 2 Stunden: 102 € statt 81 €).
- Der Schlafbedarf kürzt sich heraus, solange im Zug und beim grenzsetzenden Weg Schlaf fehlt (bei den Voreinstellungen ergeben 6 bis
  10 Stunden Bedarf immer 81 €). Er wirkt, wo eine der beiden Nächte den Bedarf erreicht, etwa wenn der Flug am Vortag mit voller Hotelnacht die
  Grenze setzt (Zeitwert 100: 7,0 statt 7,5 Stunden ergeben 50 € mehr).
- Wer im Nachtzug-Fenster gewinnt, hängt am Preis: Teurer als der Flug, verliert der Nachtzug in immer mehr Fällen.
- Dass sich die Grenze zwischen Schlafwert 0,5 und 1 bei den Voreinstellungen kaum ändert, liegt daran, dass Nachtzug und Frühflug dort
  ähnlich viel Schlaf fehlt (Zufall der Annahmen). Bei Schlafwert 2 setzt der Flug am Vortag die Grenze, und sie sinkt.
- Gleiche Kosten zweier Wege werden als Gleichstand gezeigt, nicht durch eine versteckte Regel entschieden.
<!-- annahmen:end -->

## Befunde und Korrekturen gegenüber dem Plan

- Der Nachtzug kostet in der Voreinstellung so viel wie der Flug (Regler „Nachtzugpreis in % des Flugpreises“) statt 40 + 0,10 € je km (130 € gegen 150 € bei
  900 km). Der Plan hatte den Nachtzug damit billiger gesetzt und so den Sieg vorweggenommen. Mit 13/15 des Flugpreises ergeben sich wieder die Gesamtkosten 232 €.
- Die Obergrenze ist das Minimum über **alle** Wege, auch den Tagzug am Vortag, nicht nur gegen den Frühflug.
- Ein eigener Regler für die Schlafqualität im Bett: Ohne ihn hätte nur der Zug eine schlechte Nacht.
- Das Siegerbild hängt am Preisvorsprung. Aussagen wie „innerhalb des Fensters gewinnt immer der Nachtzug“ stimmen nicht.
- Kein CO₂ (keine gelesene Quelle), keine Rückreise, kein Geschwindigkeitsregler: Fahr- und Flugzeiten sind feste Modellannahmen.
- Bei den Voreinstellungen ändert sich die Grenze zwischen Schlafwert 0,5 und 1 kaum (82,5 € und 81 €), weil Nachtzug (1,9 h) und Frühflug (1,8 h) fast gleich viel
  Schlaf fehlt. Das ist Zufall der Annahmen.

## Abgrenzung

[pareto-dominanz-demo](https://sebastianhanisch-pareto-dominanz-demo.streamlit.app/) zeigt Dominanz an einer neutralen, simulierten Entscheidungsmatrix und lässt die
gewichtete Summe dort bewusst weg. [multicriteria-demo](https://sebastianhanisch-multicriteria-demo.streamlit.app/) sucht Pareto-Routen (Zeit gegen CO₂) in einem
Straßennetz mit gewichteter Summe und Konvexhülle. Hier geht es um ein benanntes Entscheidungsproblem mit Schlafmodell und einer Preisgrenze; der Pareto-Filter ist
nur eine kleine Gegenprobe ohne Netz und ohne CO₂.

## Tests

114 Tests (`pytest --collect-only -q tests`).

- **Handrechnung:** die vier Wege bei 900 km, die Fensterkanten 675 und 1035 km, Gleichstände (`tests/test_model.py`).
- **Orakel:** die Gesamtkosten aus einer exakten Zeitleiste mit Brüchen (jede Nacht als Intervalle) statt der Formeln, die Obergrenze per Bisektion über den
  Nachtzugpreis und Brute-Force-Dominanz (`tests/test_oracle_nachtzug_oder_flug.py`).
- **Eigenschaften:** Monotonie im Zeitwert, konkave und stückweise lineare Grenze, Preis an der Grenze ergibt Gleichstand, jede Alternative setzt die Grenze
  in mindestens einem Fall (`tests/test_properties.py`).
- **Aussagen:** jede Zahl dieser README und der Preset-Hilfen (`tests/test_claims.py`); Verdikte (`tests/test_verdicts.py`); Oberfläche (AppTest), Layout, Presets.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `nzf_model.py` | die vier Wege und die Aufpreis-Obergrenze |
| `nzf_pareto.py` | Pareto-Filter und Schwellenregel |
| `nzf_crowd.py`, `nzf_rng.py` | viele Reisende, SplitMix64 |
| `nzf_evaluation.py` | Einstellungen, Karte, Kurven, Verdikte |
| `nzf_constants.py` | Annahmen, Regler-Grenzen, Presets |
| `nzf_presets.py`, `nzf_layout.py` | Permalink, Schnellstart, fester Kopf |
| `nzf_visualization.py`, `nzf_pdf_export.py` | Plotly-Abbildungen, PDF |
| `tests/` | siehe oben |
| `.github/workflows/tests.yml` | CI (Python 3.12), wöchentlicher Lauf |

## Bewusst nicht umgesetzt

Rückreise, Liege- und Schlafwagen, Bahncards und Frühbucherpreise, Verspätungen und Anschlüsse, CO₂, echte Fahrpläne.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Schienenverkehr optimieren](https://sebastianhanisch.net/schienenverkehr-optimierung.html).
