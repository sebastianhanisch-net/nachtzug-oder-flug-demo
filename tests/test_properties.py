"""Eigenschaften, die für jede Einstellung gelten, und Zweig-Tests: jede Variante weicht auf mindestens einer Instanz ab."""

from dataclasses import replace

import pytest

import nzf_constants as C
import nzf_evaluation as ev
import nzf_model as M
import nzf_pareto as P
from nzf_rng import SplitMix64


def _zufall(rng, d=None):
    return M.Params(d_km=d if d is not None else rng.uniform(675, 1035), z=rng.uniform(5, 100), s=rng.uniform(0, 3), q_zug=rng.uniform(0.3, 1.0),
                    q_bett=rng.uniform(0.5, 1.0), hotel=rng.uniform(40, 200), preisfaktor=rng.uniform(0.5, 2.0))


def test_costs_grow_with_the_time_value():
    rng = SplitMix64(1)
    for _ in range(200):
        p = _zufall(rng)
        a, b = M.gesamtkosten(p), M.gesamtkosten(replace(p, z=p.z + 10))
        assert all(b[k] >= a[k] - 1e-9 for k in a)


def test_bound_is_concave_and_piecewise_linear_in_the_time_value():
    rng = SplitMix64(2)
    for _ in range(200):
        p = _zufall(rng)
        z1, z2 = rng.uniform(0, 100), rng.uniform(0, 100)
        werte = [M.hoechstpreis(replace(p, z=z))[0] for z in (z1, (z1 + z2) / 2, z2)]
        assert werte[1] >= (werte[0] + werte[2]) / 2 - 1e-9
    # das Minimum dreier Geraden: höchstens zwei Knicke, also in den ersten Differenzen höchstens drei verschiedene Steigungen
    p = M.Params()
    ys = [M.hoechstpreis(replace(p, z=float(z)))[0] for z in range(0, 101)]
    steigungen = {round(b - a, 6) for a, b in zip(ys, ys[1:])}
    assert len(steigungen) <= 3 and len(steigungen) >= 2


def test_price_at_the_bound_ties_and_one_euro_more_loses():
    rng = SplitMix64(3)
    for _ in range(200):
        p = _zufall(rng)
        h, bindend = M.hoechstpreis(p)
        if h <= 0:
            continue
        flug = M.flugpreis(p.d_km)
        genau = replace(p, preisfaktor=h / flug)
        assert "NZ" in M.sieger(genau) and any(k in M.sieger(genau) for k in bindend)
        teurer = replace(p, preisfaktor=(h + 1) / flug)
        assert "NZ" not in M.sieger(teurer)


def test_better_train_sleep_never_lowers_the_bound_and_better_bed_never_raises_it():
    rng = SplitMix64(4)
    for _ in range(200):
        p = _zufall(rng)
        assert M.hoechstpreis(replace(p, q_zug=min(1.0, p.q_zug + 0.1)))[0] >= M.hoechstpreis(p)[0] - 1e-9
        assert M.hoechstpreis(replace(p, q_bett=min(1.0, p.q_bett + 0.1)))[0] <= M.hoechstpreis(p)[0] + 1e-9


def test_sleep_need_cancels_while_both_nights_miss_sleep(monkeypatch):
    """Gleiche bindende Alternative und in beiden Nächten fehlt Schlaf: die Grenze hängt nicht am Schlafbedarf."""
    rng = SplitMix64(6)
    geprueft = 0
    for _ in range(600):
        p = _zufall(rng)
        ergebnisse = []
        for bedarf in (7.0, 8.0):
            monkeypatch.setattr(C, "SCHLAFBEDARF_H", bedarf)
            wert, bindend = M.hoechstpreis(p)
            wege = M.wege(p)
            ergebnisse.append((wert, bindend, wege["NZ"].defizit_h > 1e-9 and all(wege[k].defizit_h > 1e-9 for k in bindend)))
        if ergebnisse[0][2] and ergebnisse[1][2] and ergebnisse[0][1] == ergebnisse[1][1]:
            assert ergebnisse[0][0] == pytest.approx(ergebnisse[1][0])
            geprueft += 1
    assert geprueft > 100


def test_no_night_train_outside_the_window():
    rng = SplitMix64(5)
    for _ in range(200):
        d = rng.uniform(100, 3000)
        if 675 <= d <= 1035:
            continue
        assert "NZ" not in M.gesamtkosten(_zufall(rng, d=d))


def test_every_alternative_can_set_the_bound():
    setzt = set()
    for d in (675, 900, 1035):
        for z in (5, 30, 100):
            for s in (0.0, 1.0, 3.0):
                for hotel in (40, 90):
                    setzt.update(M.hoechstpreis(M.Params(d_km=d, z=z, s=s, hotel=hotel))[1])
    assert setzt == {"TV", "FF", "FV"}
    assert M.hoechstpreis(M.Params(d_km=675, z=5, s=3.0, hotel=40))[1] == ("TV",)


def test_every_way_can_win():
    siegt = {k for z in (5, 30, 100) for d in (300, 345, 900, 1500) for k in M.sieger(M.Params(d_km=d, z=z))}
    assert siegt == {"NZ", "TV", "FF", "FV"}


@pytest.mark.parametrize("feld,wert", [("q_zug", 0.4), ("q_bett", 0.6), ("hotel", 40.0), ("preisfaktor", 1.8), ("z", 100.0), ("s", 3.0), ("d_km", 750.0)])
def test_every_control_changes_the_result(feld, wert):
    p, q = M.Params(), replace(M.Params(), **{feld: wert})
    assert (M.gesamtkosten(p), M.hoechstpreis(p)) != (M.gesamtkosten(q), M.hoechstpreis(q))


def test_the_methods_disagree_somewhere():
    """Pareto lässt mehrere Wege übrig, die Schwellenregel wählt anders als die gewichtete Summe."""
    p = ev.Settings(qz=50, s=2.0).params()
    wege = M.wege(p)
    assert len(P.pareto_front(wege)) > 1
    assert P.schwellenregel(wege, 200) == "NZ" and M.sieger(p) == ("FV",)


def test_worst_case_map_and_curves_at_the_slider_maximum():
    p = ev.Settings(d=1500, z=100, s=3.0, qz=30, qb=50, hotel=200, preis=200).params()
    karte = ev.sieger_karte(p)
    assert len(karte) == 20 and len(karte[0]) == 81
    assert ev.grenze_ueber_zeitwert(p) == [] and ev.grenze_ueber_bettqualitaet(p) == []
