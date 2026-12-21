"""Orakel: ein anderer Rechenweg als `nzf_model`.

Die Nacht wird als Zeitleiste aus Intervallen in exakten Brüchen (Minuten seit 0:00 des Termintags) aufgebaut: ins Bett, Abfahrt, Ankunft, Termin. Wache Zeit und Schlaf
werden daraus gemessen, ohne die Formeln des Modells zu benutzen. Die Aufpreis-Obergrenze kommt aus einer Bisektion über den Nachtzugpreis, die nur den Vergleich
der Gesamtkosten fragt. Die Pareto-Front wird per Definition über alle Paare bestimmt. Alle Konstanten stehen hier noch einmal als eigene Zahlen."""

from fractions import Fraction as F

import pytest

import nzf_model as M
import nzf_pareto as P
from nzf_rng import SplitMix64

H = 60                       # Minuten je Stunde
TERMIN = F(9 * H)
INS_BETT = F(-1 * H)         # 23:00 am Vortag
NACHT_ENDE = F(7 * H)
BEDARF = F(15, 2) * H        # 7,5 h


def _schlaf(intervalle, qualitaet):
    """Wirksamer Schlaf in Minuten: Summe der Schlafintervalle mal Qualität, höchstens der Bedarf."""
    return min(BEDARF, qualitaet * sum((max(F(0), e - a) for a, e in intervalle), F(0)))


def _zeitleiste(d, p):
    """Je Weg (Preis, Hotel, wache Minuten, fehlende Schlafminuten) als exakte Brüche."""
    out = {}
    flugpreis = F(60) + F(d) / 10
    qz, qb = F(p["qz"], 100), F(p["qb"], 100)
    fahrt = F(d, 90) * H
    if F(15, 2) * H <= fahrt <= F(23, 2) * H:
        ankunft = F(15, 2) * H
        abfahrt = ankunft - fahrt
        im_zug = [(abfahrt + 60, ankunft - 60)]                        # je eine Stunde Einschlafen und Aufwachen
        out["NZ"] = (flugpreis * F(p["preis"], 100), F(0), TERMIN - ankunft, BEDARF - _schlaf(im_zug, qz))
    # Vortagswege: Schlaf im Hotel von 23:00 bis 7:00
    hotel_schlaf = _schlaf([(INS_BETT, NACHT_ENDE)], qb)
    tag_wach = (F(d, 110) + F(1, 2)) * H
    flug_wach = (F(2) + F(3, 10) + F(d, 600) + F(1, 2)) * H
    out["TV"] = (F(12, 100) * d, F(p["hotel"]), tag_wach, BEDARF - hotel_schlaf)
    aufbruch = min(TERMIN - flug_wach, NACHT_ENDE)
    out["FF"] = (flugpreis, F(0), flug_wach, BEDARF - _schlaf([(INS_BETT, aufbruch)], qb))
    out["FV"] = (flugpreis, F(p["hotel"]), flug_wach, BEDARF - hotel_schlaf)
    return out


def _gesamt(zeile, z, s):
    preis, hotel, wach, fehlt = zeile
    return preis + hotel + z * (wach + s * fehlt) / H


def _orakel(d, p):
    z, s = F(p["z"]), F(p["s4"], 4)
    return {k: _gesamt(v, z, s) for k, v in _zeitleiste(d, p).items()}


def _instanz(rng):
    """Zufällige Regler auf ihren Rastern (s4 = Schlafwert mal 4)."""
    d = 300 + 15 * rng.below(81)
    p = {"z": 5 + 5 * rng.below(20), "s4": rng.below(13), "qz": 30 + 5 * rng.below(15), "qb": 50 + 5 * rng.below(11),
         "preis": 50 + 5 * rng.below(31), "hotel": 40 + 10 * rng.below(17)}
    return d, p


def _modell(d, p) -> M.Params:
    return M.Params(d_km=float(d), z=float(p["z"]), s=p["s4"] / 4, q_zug=p["qz"] / 100, q_bett=p["qb"] / 100,
                    hotel=float(p["hotel"]), preisfaktor=p["preis"] / 100)


def test_oracle_by_hand():
    d, p = 900, {"z": 30, "s4": 4, "qz": 70, "qb": 100, "preis": 100, "hotel": 90}
    k = _orakel(d, p)
    assert k["NZ"] == 252 and k["FF"] == 333 and k["FV"] == 369
    assert k["TV"] == 108 + 90 + 30 * (F(900, 110) + F(1, 2))


def test_costs_and_winners_against_the_timeline_oracle():
    rng = SplitMix64(11)
    for i in range(400):
        d, p = _instanz(rng)
        erwartet = _orakel(d, p)
        modell = M.gesamtkosten(_modell(d, p))
        assert set(modell) == set(erwartet), (i, d, p)
        for k, v in erwartet.items():
            assert modell[k] == pytest.approx(float(v), abs=1e-8), (i, d, p, k)
        beste = min(erwartet.values())
        assert M.sieger(_modell(d, p)) == tuple(k for k in ("NZ", "TV", "FF", "FV") if erwartet.get(k) == beste), (i, d, p)


def test_bound_by_bisection_over_the_train_price():
    rng = SplitMix64(12)
    geprueft = 0
    for i in range(600):
        d, p = _instanz(rng)
        leiste = _zeitleiste(d, p)
        if "NZ" not in leiste:
            assert M.hoechstpreis(_modell(d, p)) is None
            continue
        z, s = F(p["z"]), F(p["s4"], 4)
        andere = min(_gesamt(v, z, s) for k, v in leiste.items() if k != "NZ")
        _, hotel, wach, fehlt = leiste["NZ"]
        lo, hi = F(-100000), F(100000)
        for _ in range(48):                                     # höchster Preis, bei dem der Nachtzug nicht teurer ist
            mitte = (lo + hi) / 2
            if _gesamt((mitte, hotel, wach, fehlt), z, s) <= andere:
                lo = mitte
            else:
                hi = mitte
        assert M.hoechstpreis(_modell(d, p))[0] == pytest.approx(float(lo), abs=1e-6), (i, d, p)
        geprueft += 1
    assert geprueft > 150


def test_pareto_front_by_definition():
    rng = SplitMix64(13)
    for i in range(300):
        d, p = _instanz(rng)
        leiste = _zeitleiste(d, p)
        krit = {k: (v[0] + v[1], v[2], v[3]) for k, v in leiste.items()}
        front = [a for a in krit if not any(all(x <= y for x, y in zip(krit[b], krit[a])) and krit[b] != krit[a] for b in krit)]
        assert P.pareto_front(M.wege(_modell(d, p))) == tuple(front), (i, d, p)
