"""Viele Reisende: Zeitwert, Schlafwert und Schlafqualität im Zug streuen (gleichverteilt, Annahme). Der einzige Zufallsteil der Demo."""

from dataclasses import replace

import numpy as np

import nzf_constants as C
import nzf_model as M
from nzf_rng import SplitMix64


def reisende(seed: int, n: int = C.REISENDE):
    """(z, s, q_zug) als Arrays; je Reisendem drei Ziehungen in fester Reihenfolge."""
    rng = SplitMix64(seed)
    werte = [(rng.uniform(*C.REISENDE_Z), rng.uniform(*C.REISENDE_S), rng.uniform(*C.REISENDE_QZ)) for _ in range(n)]
    a = np.array(werte)
    return a[:, 0], a[:, 1], a[:, 2]


def kosten_matrix(p: M.Params, z, s, q_zug):
    """Gesamtkosten je Reisendem (Zeile) und Weg (Spalte in C.WEGE); ohne Nachtzug steht dort unendlich."""
    n = len(z)
    spalten = []
    for key in C.WEGE:
        if key == "NZ":
            if not M.nachtzug_gibt_es(p.d_km):
                spalten.append(np.full(n, np.inf))
                continue
            zeit_im_zug = M.nachtzug_dauer(p.d_km) - C.NZ_EINSCHLAFEN_H
            schlaf = np.minimum(C.SCHLAFBEDARF_H, q_zug * zeit_im_zug)
            preis = M.nachtzug_preis(p.d_km, p.preisfaktor)
            spalten.append(preis + z * ((C.TERMIN_H - C.NZ_ANKUNFT_H) + s * (C.SCHLAFBEDARF_H - schlaf)))
        else:
            w = M.wege(replace(p, preisfaktor=1.0))[key]   # hängt nicht am Reisenden
            spalten.append(w.geld + z * (w.wach_h + s * w.defizit_h))
    return np.stack(spalten, axis=1)


def anteile(p: M.Params, seed: int, n: int = C.REISENDE):
    """Anteil (0 bis 1) der Reisenden je Weg, für die er allein am billigsten ist, und Anteil mit Gleichstand unter Schlüssel '='."""
    z, s, q = reisende(seed, n)
    kosten = kosten_matrix(p, z, s, q)
    beste = kosten <= kosten.min(axis=1, keepdims=True) + M.TOL
    allein = beste.sum(axis=1) == 1
    out = {key: float(np.mean(allein & beste[:, i])) for i, key in enumerate(C.WEGE)}
    out["="] = float(np.mean(~allein))
    return out


def anteil_ueber_preis(p: M.Params, seed: int, preise=tuple(range(C.PREIS_MIN, C.PREIS_MAX + 1, C.PREIS_STEP)), n: int = C.REISENDE):
    """Anteil der Reisenden, für die der Nachtzug allein gewinnt, je Nachtzugpreis in Prozent des Flugpreises."""
    return [(pct, anteile(replace(p, preisfaktor=pct / 100), seed, n)["NZ"]) for pct in preise]
