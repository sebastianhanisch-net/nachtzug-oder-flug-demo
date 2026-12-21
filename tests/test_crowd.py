"""Viele Reisende: vektorisierte Rechnung gegen die Schleife über das skalare Modell, Reproduzierbarkeit, Anteile."""

from dataclasses import replace

import numpy as np
import pytest

import nzf_constants as C
import nzf_crowd as W
import nzf_model as M


def test_travellers_are_reproducible_and_in_range():
    z, s, q = W.reisende(7, 500)
    z2, s2, q2 = W.reisende(7, 500)
    assert np.array_equal(z, z2) and np.array_equal(s, s2) and np.array_equal(q, q2)
    assert z.min() >= 5 and z.max() < 100 and s.min() >= 0.3 and s.max() < 2.0 and q.min() >= 0.4 and q.max() < 0.95
    assert not np.array_equal(z, W.reisende(8, 500)[0])


@pytest.mark.parametrize("p", [M.Params(), M.Params(d_km=675, q_bett=0.6, hotel=40, preisfaktor=1.7), M.Params(d_km=1200)])
def test_vectorised_costs_equal_the_loop_over_the_model(p):
    z, s, q = W.reisende(3, 200)
    matrix = W.kosten_matrix(p, z, s, q)
    for i in range(200):
        einzeln = M.gesamtkosten(replace(p, z=float(z[i]), s=float(s[i]), q_zug=float(q[i])))
        for j, key in enumerate(C.WEGE):
            if key in einzeln:
                assert matrix[i, j] == pytest.approx(einzeln[key], rel=1e-12)
            else:
                assert np.isinf(matrix[i, j])


def test_shares_add_up_and_ignore_the_settings_of_the_single_traveller():
    p = M.Params()
    a = W.anteile(p, 35)
    assert sum(a.values()) == pytest.approx(1.0)
    assert a == W.anteile(replace(p, z=99.0, s=2.5, q_zug=0.3), 35)


def test_share_of_the_night_train_falls_with_its_price():
    kurve = W.anteil_ueber_preis(M.Params(), 35, preise=(50, 100, 150, 200), n=400)
    werte = [v for _, v in kurve]
    assert werte == sorted(werte, reverse=True) and werte[0] > werte[-1]


def test_without_night_train_nobody_takes_it():
    assert W.anteile(M.Params(d_km=1200), 35, n=100)["NZ"] == 0.0
