"""Verdikte: jede Art, jede Schwelle und jede Zahl im Text an handgesetzten Werten."""

import nzf_evaluation as ev
import nzf_model as M


def _a(preis=150.0, hoechst=231.0, d=900.0, bindend=("FF",)):
    aufpreis = None if hoechst is None else hoechst - 150.0
    return ev.Analysis(M.Params(d_km=d), {}, {}, ("NZ",), preis, hoechst, aufpreis, bindend if hoechst is not None else ())


def test_night_train_wins():
    kind, text = ev.verdict_nacht(_a())
    assert kind == "success"
    assert "**231 €** darf er kosten" in text and "das sind **81 € mehr** als ein Flugticket" in text and "Er kostet 150 €, also 81 € weniger" in text
    assert "Grenzsetzend: Frühflug am Terminmorgen." in text


def test_night_train_too_expensive_and_negative_premium():
    kind, text = ev.verdict_nacht(_a(hoechst=114.0, bindend=("FV",)))
    assert kind == "info" and "zu teuer" in text and "**36 € weniger** als ein Flugticket" in text and "also 36 € mehr" in text
    assert "Flug am Vortag mit Hotel" in text


def test_exactly_at_the_bound():
    kind, text = ev.verdict_nacht(_a(preis=231.0))
    assert kind == "info" and "Genau an der Grenze" in text and "231 €" in text


def test_loses_even_for_free():
    kind, text = ev.verdict_nacht(_a(hoechst=-1010.0, bindend=("FV",)))
    assert kind == "error" and "rechnerische Grenze -1010 €" in text and "selbst bei einem Preis von 0 €" in text
    for knapp in (-0.3, -0.7):
        text = ev.verdict_nacht(_a(hoechst=knapp, bindend=("FV",)))[1]
        assert "(rechnerische Grenze knapp unter 0 €)" in text and "Grenze 0 €" not in text and "Grenze -1 €" not in text


def test_nearly_at_the_bound_never_says_zero_euro():
    kind, text = ev.verdict_nacht(_a(preis=231.0, hoechst=231.3))
    assert kind == "success" and "weniger als 1 € unter der Grenze" in text and "0 € weniger" not in text
    kind, text = ev.verdict_nacht(_a(preis=231.3, hoechst=231.0))
    assert kind == "info" and "zu teuer" in text and "weniger als 1 € über der Grenze" in text


def test_differences_match_the_rounded_amounts():
    # 289,4 und 247,6 werden als 289 und 248 gezeigt: die Differenz ist 41, nicht 42 (41,8)
    text = ev.verdict_nacht(_a(preis=247.6, hoechst=289.4))[1]
    assert "**289 €**" in text and "Er kostet 248 €, also 41 € weniger" in text
    assert ev.differenz(247.6, 289.4) == "41 €" and ev.aufpreis_anzeige(316.5, 150.0) == "166 €"


def test_delta_of_the_price_metric():
    assert ev.delta_zur_grenze(150.0, 231.0) == ("-81 € zur Grenze", "inverse")
    assert ev.delta_zur_grenze(150.0, 114.0) == ("+36 € zur Grenze", "inverse")
    assert ev.delta_zur_grenze(150.0, 150.0) == ("0 € zur Grenze", "off")
    assert ev.delta_zur_grenze(150.0, 150.2) == ("-<1 € zur Grenze", "inverse")
    assert ev.delta_zur_grenze(150.2, 150.0) == ("+<1 € zur Grenze", "inverse")


def test_two_binding_ways_read_well():
    text = ev.verdict_nacht(_a(bindend=("FF", "FV")))[1]
    assert "Grenzsetzend: Frühflug am Terminmorgen und Flug am Vortag mit Hotel." in text and "Die Grenze setzt" not in text


def test_outside_the_window():
    kind, text = ev.verdict_nacht(_a(preis=None, hoechst=None, d=600.0))
    assert kind == "warning" and "kürzer als 7,5 Stunden" in text and "675 und 1035 km" in text
    assert "länger als 11,5 Stunden" in ev.verdict_nacht(_a(preis=None, hoechst=None, d=1200.0))[1]


def test_premium_words():
    assert ev.vergleich_flugticket(155.0, 150.0) == "das sind **5 € mehr** als ein Flugticket"
    assert ev.vergleich_flugticket(145.0, 150.0) == "das sind **5 € weniger** als ein Flugticket"
    assert ev.vergleich_flugticket(150.0, 150.0) == "das ist genau so viel wie ein Flugticket"
    assert ev.vergleich_flugticket(150.3, 150.0) == "das ist **weniger als 1 € mehr** als ein Flugticket"


def test_bed_verdict():
    zeilen = [{"qb": 50, "aufpreis": 166.5, "bindend": ("FF",)}, {"qb": 70, "aufpreis": 132.3, "bindend": ("FF",)},
              {"qb": 100, "aufpreis": 81.0, "bindend": ("FF",)}]
    kind, text = ev.verdict_bett(zeilen, 70)
    assert kind == "warning" and "81 € bei 100 %" in text and "bei 50 %" in text and "eingestellt: 70 %, dort 132 €" in text
    flach = [{"qb": 50, "aufpreis": 84.0, "bindend": ("FF",)}, {"qb": 100, "aufpreis": 84.0, "bindend": ("FF",)}]
    assert ev.verdict_bett(flach, 100)[0] == "info"
    assert ev.verdict_bett([], 100)[0] == "info"


def test_crowd_verdict():
    kind, text = ev.verdict_crowd({"NZ": 0.995}, 130)
    assert kind == "info" and "**99,5 %**" in text and "130 %" in text


def test_number_format():
    assert ev.zahl(-0.2) == "0" and ev.zahl(121.5, 1) == "121,5" and ev.euro(-36.0) == "-36 €"
