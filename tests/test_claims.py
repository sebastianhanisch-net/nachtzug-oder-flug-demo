"""Jede Zahl aus README und Preset-Hilfen, mit denselben Funktionen wie in der App nachgerechnet."""

from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import nzf_constants as C
import nzf_crowd as W
import nzf_evaluation as ev
import nzf_model as M

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
BASE = ev.Settings().params()


def _aufpreis(**kwargs):
    return M.aufpreis_grenze(replace(BASE, **kwargs))


def _readme_says(*teile):
    for t in teile:
        assert t in README, t


def test_default_ways():
    k = M.gesamtkosten(BASE)
    assert (round(k["NZ"]), round(k["FF"]), round(k["FV"]), round(k["TV"])) == (252, 333, 369, 458)
    assert BASE.d_km == 900 and M.flugpreis(900) == 150 and M.wege(BASE)["NZ"].preis == 150
    _readme_says("Nachtzug 252 €, Frühflug 333 €, Flug am Vortag 369 €, Tagzug am Vortag 458 €", "900 km, Zeitwert 30 Euro", "(150 Euro)")


def test_default_bound():
    value, bindend = M.hoechstpreis(BASE)
    assert value == pytest.approx(231) and _aufpreis() == pytest.approx(81) and bindend == ("FF",)
    _readme_says("Höchstens 231 € Fahrpreis, also 81 € mehr")


def test_bound_over_time_value():
    werte = {z: _aufpreis(z=float(z)) for z in (10, 20, 30, 45, 50, 70, 100)}
    assert werte == pytest.approx({10: 27, 20: 54, 30: 81, 45: 121.5, 50: 135, 70: 153, 100: 180})
    assert M.hoechstpreis(replace(BASE, z=50.0))[1] == ("FF", "FV")
    for z in (10, 20, 30, 45):
        assert M.hoechstpreis(replace(BASE, z=float(z)))[1] == ("FF",)
    for z in (70, 100):
        assert M.hoechstpreis(replace(BASE, z=float(z)))[1] == ("FV",)
    _readme_says("27 / 54 / 81 € bei 10 / 20 / 30 Euro", "121,5 € bei 45", "135 € bei 50", "153 € bei 70", "180 € bei 100")


def test_bound_over_train_sleep():
    erwartet = {(50, 0.5): 58.5, (50, 1.0): 33, (50, 2.0): -36, (70, 0.5): 82.5, (70, 1.0): 81, (70, 2.0): 60, (90, 0.5): 106.5, (90, 1.0): 129, (90, 2.0): 156}
    for (q, s), v in erwartet.items():
        assert _aufpreis(q_zug=q / 100, s=s) == pytest.approx(v), (q, s)
    assert _aufpreis(q_zug=0.5, s=2.0) < 0
    _readme_says("58,5 / 33 / −36 €", "82,5 / 81 / 60 €", "106,5 / 129 / 156 €")


def test_bound_over_bed_quality():
    for qb, v in ((100, 81), (90, 98.1), (70, 132.3), (50, 166.5)):
        assert _aufpreis(q_bett=qb / 100) == pytest.approx(v)
    for d, v100, v70 in ((690, 11, 65.45), (1035, 126, 175.275)):
        assert _aufpreis(d_km=float(d)) == pytest.approx(v100)
        assert _aufpreis(d_km=float(d), q_bett=0.7) == pytest.approx(v70, abs=0.01)
    _readme_says("81 € bei 100 %, 98 € bei 90 %, 132 € bei 70 %, 166,5 € bei 50 % (die App zeigt gerundet 166 €)", "690 km 65 € statt 11 €",
                 "1035 km 175 € statt 126 €")
    assert ev.aufpreis_anzeige(M.hoechstpreis(replace(BASE, q_bett=0.5))[0], 150.0) == "166 €"


def test_bound_over_distance():
    werte = {d: _aufpreis(d_km=float(d)) for d in (675, 750, 900, 1005, 1035)}
    assert werte == pytest.approx({675: 6, 750: 31, 900: 81, 1005: 116, 1035: 126})
    for d in werte:
        assert M.hoechstpreis(replace(BASE, d_km=float(d)))[1] == ("FF",)
    # Zerlegung des Zuwachses: Zeit- und Schlafkosten des Nachtzugs sinken, die des Frühflugs steigen
    nz = {d: M.wege(replace(BASE, d_km=float(d)))["NZ"].zeitkosten(30, 1) for d in (675, 1035)}
    ff = {d: M.wege(replace(BASE, d_km=float(d)))["FF"].zeitkosten(30, 1) for d in (675, 1035)}
    assert nz[675] - nz[1035] == pytest.approx(84) and ff[1035] - ff[675] == pytest.approx(36) and werte[1035] - werte[675] == pytest.approx(120)
    _readme_says("6 € bei 675 km, 31 € bei 750, 81 € bei 900, 116 € bei 1005, 126 € bei 1035 km", "Vom Zuwachs von 120 €", "84 € aus mehr Schlaf", "36 € aus dem längeren")


def test_window():
    assert M.nachtzug_fenster_km() == (675, 1035)
    assert (C.NZ_TEMPO_KMH, C.NZ_DAUER_MIN_H, C.NZ_DAUER_MAX_H) == (90, 7.5, 11.5)
    _readme_says("zwischen 675 und 1035 km (90 km/h, 7,5 bis 11,5 Stunden)")


def _im_fenster(p):
    karte = ev.sieger_karte(p)
    return [(d, z, karte[j][i]) for j, z in enumerate(C.KARTE_Z) for i, d in enumerate(C.KARTE_D) if M.nachtzug_gibt_es(d)]


def test_map_in_the_window():
    zellen = _im_fenster(BASE)
    assert len(zellen) == 500 and Counter(w for _, _, w in zellen) == {"NZ": 489, "FV": 11}
    ausnahmen = [(d, z) for d, z, w in zellen if w != "NZ"]
    assert min(d for d, _ in ausnahmen) == 675 and max(d for d, _ in ausnahmen) == 705 and min(z for _, z in ausnahmen) == 75
    teuer = Counter(w for _, _, w in _im_fenster(replace(BASE, preisfaktor=1.5)))
    assert teuer["NZ"] == 257
    _readme_says("489 von 500", "die 11 Ausnahmen", "675 bis 705 km", "ab 75 Euro", "257 von 500")


def test_day_train():
    karte = ev.sieger_karte(BASE)
    zellen = [(d, z) for j, z in enumerate(C.KARTE_Z) for i, d in enumerate(C.KARTE_D) if karte[j][i] == "TV"]
    assert len(zellen) == 50 and min(d for d, _ in zellen) == 300 and max(d for d, _ in zellen) == 375 and min(z for _, z in zellen) == 45
    assert M.hoechstpreis(replace(BASE, hotel=40.0, d_km=675.0, z=5.0, s=3.0))[1] == ("TV",)
    _readme_says("50 Rasterpunkte bei 300 bis 375 km", "ab 45 Euro", "Hotel 40 €, 675 km, Zeitwert 5, Schlafwert 3")


def _reisende_block(seeds, n=C.REISENDE):
    """`W.reisende` für viele Seeds auf einmal (SplitMix64 mit uint64: der k-te Zustand ist Seed + k * Gamma)."""
    x = np.asarray(seeds, dtype=np.uint64)[:, None] + np.arange(1, 3 * n + 1, dtype=np.uint64)[None, :] * np.uint64(0x9E3779B97F4A7C15)
    x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    x = x ^ (x >> np.uint64(31))
    u = ((x >> np.uint64(11)).astype(np.float64) / float(1 << 53)).reshape(len(seeds), n, 3)
    return [lo + (hi - lo) * u[:, :, i] for i, (lo, hi) in enumerate((C.REISENDE_Z, C.REISENDE_S, C.REISENDE_QZ))]


def test_block_of_travellers_equals_the_demo_travellers():
    seeds = (0, 35, 19999)
    block = _reisende_block(seeds)
    for i, seed in enumerate(seeds):
        for einzeln, viele in zip(W.reisende(seed), block):
            assert np.array_equal(einzeln, viele[i])


def test_crowd():
    anteil = W.anteile(BASE, C.DEFAULT_SEED)["NZ"]
    assert anteil == 1685 / 2000 and ev.zahl(100 * anteil, 1) == "84,2" and C.DEFAULT_SEED == 35 and C.REISENDE == 2000
    for preis, v in ((50, 0.940), (150, 0.512), (200, 0.271)):
        assert W.anteile(replace(BASE, preisfaktor=preis / 100), C.DEFAULT_SEED)["NZ"] == pytest.approx(v, abs=0.0005)
    assert W.anteile(replace(BASE, q_bett=0.7), C.DEFAULT_SEED)["NZ"] == pytest.approx(0.995, abs=0.0005)
    _readme_says("84,2 %", "94,0 / 51,2 / 27,1 %", "99,5 %")


def test_crowd_over_the_seeds_0_to_19999():
    anteile = []
    for start in range(0, 20000, 500):
        z, s, q = _reisende_block(range(start, start + 500))
        kosten = W.kosten_matrix(BASE, z.ravel(), s.ravel(), q.ravel())
        beste = kosten <= kosten.min(axis=1, keepdims=True) + M.TOL
        allein = beste[:, C.WEGE.index("NZ")] & (beste.sum(axis=1) == 1)
        anteile.extend(allein.reshape(500, C.REISENDE).mean(axis=1))
    assert len(anteile) == 20000 and anteile[C.DEFAULT_SEED] == 1685 / 2000
    assert ev.zahl(100 * np.mean(anteile), 1) == "84,9" and min(anteile) == 1637 / 2000 and max(anteile) == 1760 / 2000
    assert [ev.zahl(100 * f(anteile)) for f in (np.min, np.max)] == ["82", "88"]
    _readme_says("Mittel über die Seeds 0 bis 19 999: 84,9 %, Spanne 82 bis 88 %")


def test_sleep_value_hardly_matters_by_default_because_both_nights_miss_similar_sleep():
    w = M.wege(BASE)
    assert w["NZ"].defizit_h == pytest.approx(1.9) and w["FF"].defizit_h == pytest.approx(1.8)
    assert _aufpreis(s=0.5) == pytest.approx(82.5)
    _readme_says("(82,5 € und 81 €)", "Nachtzug (1,9 h) und Frühflug (1,8 h)")
    assert _aufpreis(s=2.0) == pytest.approx(60) and M.hoechstpreis(replace(BASE, s=2.0))[1] == ("FV",)


def test_onset_time_moves_the_bound(monkeypatch):
    assert C.NZ_EINSCHLAFEN_H == 2.0 and _aufpreis() == pytest.approx(81)
    monkeypatch.setattr(C, "NZ_EINSCHLAFEN_H", 1.0)
    assert _aufpreis() == pytest.approx(102)
    _readme_says("1 Stunde\n  statt 2 Stunden: 102 € statt 81 €")


def test_sleep_need_cancels_at_the_defaults_and_moves_the_bound_when_a_night_is_full(monkeypatch):
    for bedarf in (6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0):
        monkeypatch.setattr(C, "SCHLAFBEDARF_H", bedarf)
        assert _aufpreis() == pytest.approx(81), bedarf
    werte = {}
    for bedarf in (7.0, 7.5):
        monkeypatch.setattr(C, "SCHLAFBEDARF_H", bedarf)
        assert M.hoechstpreis(replace(BASE, z=100.0))[1] == ("FV",)
        werte[bedarf] = _aufpreis(z=100.0)
    assert werte[7.0] - werte[7.5] == pytest.approx(50)
    _readme_says("6 bis\n  10 Stunden Bedarf immer 81 €", "Zeitwert 100: 7,0 statt 7,5 Stunden ergeben 50 € mehr")


def test_departure_times_of_the_night_train():
    abfahrt = [(C.NZ_ANKUNFT_H - M.nachtzug_dauer(d)) % 24 for d in M.nachtzug_fenster_km()]
    assert abfahrt == [0.0, 20.0]
    _readme_says("zwischen 20:00 und 0:00 Uhr ab")


def test_old_plan_price_gives_232():
    assert M.gesamtkosten(replace(BASE, preisfaktor=13 / 15))["NZ"] == pytest.approx(232)
    _readme_says("13/15 des Flugpreises", "232 €")


def test_crowd_ranges_in_readme_match_the_constants():
    assert C.REISENDE_Z == (5, 100) and C.REISENDE_S == (0.3, 2.0) and C.REISENDE_QZ == (0.4, 0.95)
    _readme_says("5 bis 100 Euro", "0,3 bis 2,0", "40 bis 95 %")


def test_the_day_train_line_is_above_the_bound_and_leaves_the_picture():
    zeilen = ev.grenze_ueber_zeitwert(BASE)
    assert all(r["TV"] > r["min"] for r in zeilen)
    oben = max(r["min"] for r in zeilen)
    assert zeilen[-1]["TV"] > oben + max(30.0, 0.5 * (oben - min(r["min"] for r in zeilen)))


def test_preset_helps():
    ergebnisse = {name: ev.analyse(ev.Settings(**pr)) for name, pr in C.PRESETS.items()}
    standard = ergebnisse["Geschäftstermin 900 km"]
    assert standard.sieger == ("NZ",) and standard.p.d_km == 900 and standard.p.z == 30 and standard.p.preisfaktor == 1.0
    for name, grund in (("Zu kurz für den Nachtzug", "kürzer als 7,5 Stunden"), ("Zu weit für den Nachtzug", "länger als 11,5 Stunden")):
        a = ergebnisse[name]
        assert a.hoechstpreis is None and grund in C.PRESET_HELP[name]
        assert (a.p.d_km < 675) if "kürzer" in grund else (a.p.d_km > 1035)
        assert f"{a.p.d_km:.0f} km" in C.PRESET_HELP[name]
    schlecht = ergebnisse["Schlecht schlafen im Zug"]
    assert schlecht.aufpreis == pytest.approx(-36) and schlecht.nz_preis == 150 and "NZ" not in schlecht.sieger
    assert schlecht.p.q_zug == 0.5 and schlecht.p.s == 2.0
    bett = ergebnisse["Unruhiges Bett daheim"]
    assert bett.p.q_bett == 0.7 and bett.aufpreis == pytest.approx(132.3) and bett.aufpreis > standard.aufpreis + 30


def test_assumptions_are_the_same_in_app_and_readme():
    teil = README.split("<!-- annahmen:start -->")[1].split("<!-- annahmen:end -->")[0]
    assert teil.strip() == C.ANNAHMEN_MD.strip()


def test_assumption_text_names_the_constants():
    text = C.ANNAHMEN_MD
    for stueck in ("9:00", "7,5 Stunden", "23:00", "7:00", "90 km/h", "11,5", "675 bis 1035", "7:30", "1,5 Stunden", "2 Stunden Einschlafen", "0,3 Stunden",
                   "600 km/h", "0,5 Stunden", "60 Euro", "10 Cent", "110 km/h", "12 Cent", "100 %"):
        assert stueck in text, stueck
    assert (C.TERMIN_H, C.SCHLAFBEDARF_H, C.SCHLAFENDE_H, C.BETTRUHE_H) == (9.0, 7.5, 7.0, -1.0)
    assert (C.NZ_ANKUNFT_H, C.NZ_EINSCHLAFEN_H) == (7.5, 2.0)
    assert (C.FLUG_ZUGANG_H, C.FLUG_FIX_H, C.FLUG_TEMPO_KMH, C.FLUG_ABGANG_H) == (2.0, 0.3, 600.0, 0.5)
    assert (C.FLUG_PREIS_FIX, C.FLUG_PREIS_KM, C.TAG_PREIS_KM, C.TAG_TEMPO_KMH, C.TAG_ZUSCHLAG_H) == (60.0, 0.10, 0.12, 110.0, 0.5)
