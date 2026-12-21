"""Die vier Wege und die Aufpreis-Obergrenze (nur Standardbibliothek).

Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben. Uhrzeiten sind Stunden seit Mitternacht des Termintags
(23:00 am Vortag ist -1). Gesamtkosten eines Wegs: Preis + Hotel + Z * (wache Reisestunden + S * Schlafdefizit)."""

from dataclasses import dataclass

import nzf_constants as C

TOL = 1e-9   # Gleichstand: Kosten, die sich um weniger als einen Milliardstel Euro unterscheiden


@dataclass(frozen=True)
class Params:
    d_km: float = C.DEFAULT_D
    z: float = C.DEFAULT_Z              # Euro je wache Reisestunde
    s: float = C.DEFAULT_S              # eine fehlende Schlafstunde in Vielfachen von z
    q_zug: float = C.DEFAULT_QZ / 100   # Schlafqualität im Zug (1 = jede Stunde nach dem Einschlafen zählt voll)
    q_bett: float = C.DEFAULT_QB / 100  # Schlafqualität zu Hause und im Hotel
    hotel: float = C.DEFAULT_HOTEL
    preisfaktor: float = C.DEFAULT_PREIS / 100  # Nachtzugpreis durch Flugpreis


@dataclass(frozen=True)
class Weg:
    key: str
    preis: float      # Fahrpreis in Euro
    hotel: float      # Hotel in Euro (0 ohne Übernachtung)
    wach_h: float     # wache Reisestunden
    schlaf_h: float   # wirksamer Schlaf in dieser Nacht
    defizit_h: float  # fehlender Schlaf gegen den Bedarf

    @property
    def geld(self) -> float:
        return self.preis + self.hotel

    def zeitkosten(self, z: float, s: float) -> float:
        return z * (self.wach_h + s * self.defizit_h)

    def gesamt(self, z: float, s: float) -> float:
        return self.geld + self.zeitkosten(z, s)


def schlaf_wirksam(bett_h: float, qualitaet: float) -> float:
    """Wirksamer Schlaf: Qualität mal Zeit im Bett (oder im Zug ohne Einschlafen), höchstens der Bedarf."""
    return min(C.SCHLAFBEDARF_H, qualitaet * max(0.0, bett_h))


def defizit(schlaf_h: float) -> float:
    return C.SCHLAFBEDARF_H - schlaf_h


def nachtzug_dauer(d_km: float) -> float:
    return d_km / C.NZ_TEMPO_KMH


def nachtzug_gibt_es(d_km: float) -> bool:
    """Nur Nachtfahrten zwischen NZ_DAUER_MIN_H und NZ_DAUER_MAX_H (Grenzen eingeschlossen)."""
    return C.NZ_DAUER_MIN_H - TOL <= nachtzug_dauer(d_km) <= C.NZ_DAUER_MAX_H + TOL


def nachtzug_fenster_km() -> tuple[float, float]:
    return C.NZ_DAUER_MIN_H * C.NZ_TEMPO_KMH, C.NZ_DAUER_MAX_H * C.NZ_TEMPO_KMH


def flugzeit(d_km: float) -> float:
    """Tür-zu-Tür-Zeit des Flugs in Stunden."""
    return C.FLUG_ZUGANG_H + C.FLUG_FIX_H + d_km / C.FLUG_TEMPO_KMH + C.FLUG_ABGANG_H


def flugpreis(d_km: float) -> float:
    return C.FLUG_PREIS_FIX + C.FLUG_PREIS_KM * d_km


def nachtzug_preis(d_km: float, preisfaktor: float) -> float:
    return preisfaktor * flugpreis(d_km)


def hotelnacht_schlaf(q_bett: float) -> float:
    """Hotelnacht am Zielort: im Bett von 23:00 bis SCHLAFENDE."""
    return schlaf_wirksam(C.SCHLAFENDE_H - C.BETTRUHE_H, q_bett)


def weg_nachtzug(p: Params):
    """Nachtzug, Ankunft 7:30. None, wenn es auf dieser Strecke keinen gibt. Als wache Reisezeit zählt nur die Zeit von der Ankunft bis
    zum Termin; Einschlafen und Aufwachen im Zug fehlen beim Schlaf."""
    if not nachtzug_gibt_es(p.d_km):
        return None
    schlaf = schlaf_wirksam(nachtzug_dauer(p.d_km) - C.NZ_EINSCHLAFEN_H, p.q_zug)
    return Weg("NZ", nachtzug_preis(p.d_km, p.preisfaktor), 0.0, C.TERMIN_H - C.NZ_ANKUNFT_H, schlaf, defizit(schlaf))


def weg_tagzug(p: Params) -> Weg:
    """Tagzug am Vortag, Hotelnacht am Ziel."""
    schlaf = hotelnacht_schlaf(p.q_bett)
    wach = p.d_km / C.TAG_TEMPO_KMH + C.TAG_ZUSCHLAG_H
    return Weg("TV", C.TAG_PREIS_KM * p.d_km, p.hotel, wach, schlaf, defizit(schlaf))


def weg_fruehflug(p: Params) -> Weg:
    """Flug am Terminmorgen, Ankunft zum Termin; im eigenen Bett von 23:00 bis zum Aufbruch."""
    t = flugzeit(p.d_km)
    aufbruch = min(C.TERMIN_H - t, C.SCHLAFENDE_H)
    schlaf = schlaf_wirksam(aufbruch - C.BETTRUHE_H, p.q_bett)
    return Weg("FF", flugpreis(p.d_km), 0.0, t, schlaf, defizit(schlaf))


def weg_flug_vortag(p: Params) -> Weg:
    """Flug am Vortag, Hotelnacht am Ziel."""
    schlaf = hotelnacht_schlaf(p.q_bett)
    return Weg("FV", flugpreis(p.d_km), p.hotel, flugzeit(p.d_km), schlaf, defizit(schlaf))


def wege(p: Params) -> dict:
    """Alle Wege, die es auf dieser Strecke gibt, in der Reihenfolge von C.WEGE."""
    alle = (weg_nachtzug(p), weg_tagzug(p), weg_fruehflug(p), weg_flug_vortag(p))
    return {w.key: w for w in alle if w is not None}


def gesamtkosten(p: Params) -> dict:
    return {k: w.gesamt(p.z, p.s) for k, w in wege(p).items()}


def sieger(p: Params) -> tuple:
    """Alle Wege mit den kleinsten Gesamtkosten; mehr als ein Eintrag heißt Gleichstand (kein stiller Tie-Break)."""
    kosten = gesamtkosten(p)
    bestes = min(kosten.values())
    return tuple(k for k, v in kosten.items() if v <= bestes + TOL)


def obergrenzen(p: Params):
    """Je Alternative: Höchstpreis des Nachtzugs, bis zu dem er nicht teurer in den Gesamtkosten ist. None ohne Nachtzug."""
    alle = wege(p)
    nz = alle.get("NZ")
    if nz is None:
        return None
    zeit_nz = nz.zeitkosten(p.z, p.s)
    return {k: w.gesamt(p.z, p.s) - zeit_nz for k, w in alle.items() if k != "NZ"}


def hoechstpreis(p: Params):
    """(Höchstpreis, bindende Alternativen) als Minimum über ALLE Alternativen; None ohne Nachtzug."""
    grenzen = obergrenzen(p)
    if grenzen is None:
        return None
    kleinste = min(grenzen.values())
    return kleinste, tuple(k for k, v in grenzen.items() if v <= kleinste + TOL)


def aufpreis_grenze(p: Params):
    """Höchstpreis des Nachtzugs minus Flugpreis: wie viel teurer als ein Flugticket er höchstens sein darf; None ohne Nachtzug."""
    h = hoechstpreis(p)
    return None if h is None else h[0] - flugpreis(p.d_km)
