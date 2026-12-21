"""Einheiten gegen Handrechnung: jeder Weg, die Grenze, das Fenster, die Gleichstände, Pareto und Schwellenregel."""

from dataclasses import replace

import pytest

import nzf_model as M
import nzf_pareto as P


def test_hand_calculation_of_the_four_ways(mini):
    w = M.wege(mini)
    assert list(w) == ["NZ", "TV", "FF", "FV"]
    # Nachtzug: Fahrzeit 900/90 = 10 h, Schlaf 0,7 * (10 - 2) = 5,6 h, Defizit 1,9 h, wach 9:00 - 7:30 = 1,5 h
    assert w["NZ"].schlaf_h == pytest.approx(5.6) and w["NZ"].defizit_h == pytest.approx(1.9) and w["NZ"].wach_h == 1.5
    assert w["NZ"].preis == pytest.approx(150.0)
    # Flug: 2 + 0,3 + 900/600 + 0,5 = 4,3 h; Frühflug: Aufbruch 9 - 4,3 = 4,7 Uhr, Schlaf von 23:00 an 5,7 h, Defizit 1,8 h
    assert w["FF"].wach_h == pytest.approx(4.3) and w["FF"].schlaf_h == pytest.approx(5.7) and w["FF"].defizit_h == pytest.approx(1.8)
    assert w["FF"].preis == pytest.approx(150.0) and w["FF"].hotel == 0
    # Vortag: 8 h im Hotelbett, kein Defizit
    assert w["FV"].defizit_h == 0 and w["FV"].hotel == 90 and w["TV"].defizit_h == 0
    assert w["TV"].preis == pytest.approx(108.0) and w["TV"].wach_h == pytest.approx(900 / 110 + 0.5)
    k = M.gesamtkosten(mini)
    assert k["NZ"] == pytest.approx(150 + 30 * (1.5 + 1.9))
    assert k["FF"] == pytest.approx(150 + 30 * (4.3 + 1.8))
    assert k["FV"] == pytest.approx(150 + 90 + 30 * 4.3)
    assert k["TV"] == pytest.approx(108 + 90 + 30 * (900 / 110 + 0.5))


def test_the_plan_numbers_with_the_old_price_of_the_night_train(mini):
    """Plan: Nachtzugpreis 130 € (40 + 0,1 * 900) = 13/15 des Flugpreises; Gesamtkosten 232."""
    k = M.gesamtkosten(replace(mini, preisfaktor=13 / 15))
    assert k["NZ"] == pytest.approx(232.0)


def test_bound_by_hand(mini):
    g = M.obergrenzen(mini)
    assert g["FF"] == pytest.approx(333 - 102) and g["FV"] == pytest.approx(369 - 102) and g["TV"] == pytest.approx(458.4545454545 - 102)
    value, bindend = M.hoechstpreis(mini)
    assert value == pytest.approx(231.0) and bindend == ("FF",)
    assert M.aufpreis_grenze(mini) == pytest.approx(81.0)
    # Flug am Vortag allein hätte 117 € Aufpreis erlaubt, die Grenze ist aber das Minimum
    assert g["FV"] - 150 == pytest.approx(117.0)


def test_winner_and_ties(mini):
    assert M.sieger(mini) == ("NZ",)
    teuer = replace(mini, preisfaktor=1.6)
    assert M.sieger(teuer) == ("FF",)
    grenz = replace(mini, preisfaktor=231 / 150)
    assert M.sieger(grenz) == ("NZ", "FF")          # Gleichstand, kein stiller Tie-Break
    assert M.sieger(replace(mini, preisfaktor=232 / 150)) == ("FF",)


def test_tie_between_two_flights_binds_both(mini):
    p = replace(mini, z=50.0)
    value, bindend = M.hoechstpreis(p)
    assert bindend == ("FF", "FV") and value - 150 == pytest.approx(135.0)


def test_window_edges_are_inclusive(mini):
    assert M.nachtzug_fenster_km() == (675.0, 1035.0)
    for d in (675, 1035):
        assert M.nachtzug_gibt_es(d) and "NZ" in M.wege(replace(mini, d_km=d))
    for d in (674.9, 1035.1, 0.0, 3000.0):
        assert not M.nachtzug_gibt_es(d)
        p = replace(mini, d_km=d)
        assert "NZ" not in M.wege(p) and M.hoechstpreis(p) is None and M.aufpreis_grenze(p) is None


def test_sleep_is_capped_at_the_need_and_never_negative():
    assert M.schlaf_wirksam(20.0, 1.0) == 7.5
    assert M.schlaf_wirksam(-3.0, 1.0) == 0.0
    assert M.defizit(M.schlaf_wirksam(8.0, 0.5)) == pytest.approx(3.5)


def test_bed_quality_affects_hotel_night_and_home_night(mini):
    w = M.wege(replace(mini, q_bett=0.7))
    assert w["FF"].defizit_h == pytest.approx(7.5 - 0.7 * 5.7)
    assert w["FV"].defizit_h == w["TV"].defizit_h == pytest.approx(7.5 - 0.7 * 8)
    assert w["NZ"].defizit_h == pytest.approx(1.9)


def test_very_short_flight_does_not_sleep_past_the_night(mini):
    """Kommt man sehr spät los, endet der Schlaf zu Hause spätestens um 7:00."""
    w = M.weg_fruehflug(replace(mini, d_km=0.0, q_bett=0.5))
    assert w.wach_h == pytest.approx(2.8) and w.schlaf_h == pytest.approx(0.5 * (9 - 2.8 + 1))   # Aufbruch 6,2 Uhr, noch vor 7:00


def test_pareto_on_hand_built_ways():
    a = M.Weg("A", 100, 0, 2.0, 7.5, 0.0)
    b = M.Weg("B", 100, 0, 3.0, 7.5, 0.0)     # von A dominiert
    c = M.Weg("C", 80, 0, 5.0, 7.5, 0.0)      # billiger, aber länger wach
    d = M.Weg("D", 100, 0, 2.0, 7.5, 0.0)     # identisch zu A: dominieren sich nicht
    wege = {"A": a, "B": b, "C": c, "D": d}
    assert P.pareto_front(wege) == ("A", "C", "D")
    assert P.dominatoren(wege, "B") == ("A", "D") and P.dominatoren(wege, "A") == ()


def test_threshold_rule(mini):
    wege = M.wege(mini)
    assert P.schwellenregel(wege, 100) is None
    assert P.schwellenregel(wege, 150) == "NZ"       # 150 € liegt noch im Budget (einschließlich)
    ohne = {k: w for k, w in wege.items() if k != "NZ"}
    assert P.schwellenregel(ohne, 250) == "FF"       # FF und FV gleich lang wach: der billigere
    assert P.schwellenregel(ohne, 149) is None
