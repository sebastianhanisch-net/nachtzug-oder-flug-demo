"""Einstellungen, Kennzahlen, Karte der Sieger, Kurven und Verdikt-Texte (reine Funktionen: die App ruft st.<Art>(Text))."""

from dataclasses import dataclass, replace

import nzf_constants as C
import nzf_model as M


@dataclass(frozen=True)
class Settings:
    d: int = C.DEFAULT_D
    z: int = C.DEFAULT_Z
    s: float = C.DEFAULT_S
    qz: int = C.DEFAULT_QZ
    qb: int = C.DEFAULT_QB
    hotel: int = C.DEFAULT_HOTEL
    preis: int = C.DEFAULT_PREIS
    seed: int = C.DEFAULT_SEED

    def params(self) -> M.Params:
        return M.Params(d_km=float(self.d), z=float(self.z), s=float(self.s), q_zug=self.qz / 100, q_bett=self.qb / 100,
                        hotel=float(self.hotel), preisfaktor=self.preis / 100)


@dataclass(frozen=True)
class Analysis:
    p: M.Params
    wege: dict
    kosten: dict
    sieger: tuple
    nz_preis: float | None      # aktueller Nachtzugpreis
    hoechstpreis: float | None  # höchster Preis, bei dem der Nachtzug nicht teurer ist als jede Alternative
    aufpreis: float | None      # Höchstpreis minus Flugpreis
    bindend: tuple              # Alternativen, die die Grenze setzen


def analyse(settings: Settings) -> Analysis:
    p = settings.params()
    wege = M.wege(p)
    h = M.hoechstpreis(p)
    nz_preis = wege["NZ"].preis if "NZ" in wege else None
    return Analysis(p, wege, M.gesamtkosten(p), M.sieger(p), nz_preis, None if h is None else h[0], M.aufpreis_grenze(p),
                    () if h is None else h[1])


# --- Zahlen im deutschen Format ------------------------------------------------------------------------------------------------

def zahl(x: float, stellen: int = 0) -> str:
    """Zahl mit Dezimalkomma; kein "-0"."""
    text = f"{x:.{stellen}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace(".", ",")


def euro(x: float) -> str:
    return f"{zahl(x)} €"


def namen(keys) -> str:
    return " und ".join(C.WEG_NAMEN[k] for k in keys)


# --- Karte und Kurven ----------------------------------------------------------------------------------------------------------

def sieger_karte(p: M.Params, ds=C.KARTE_D, zs=C.KARTE_Z):
    """Zeile je Zeitwert, Spalte je Entfernung: Schlüssel des einzigen Siegers oder '=' bei Gleichstand."""
    karte = []
    for z in zs:
        zeile = []
        for d in ds:
            s = M.sieger(replace(p, d_km=float(d), z=float(z)))
            zeile.append(s[0] if len(s) == 1 else "=")
        karte.append(zeile)
    return karte


def grenze_ueber_zeitwert(p: M.Params, zs=tuple(range(0, C.Z_MAX + 1, 1))):
    """Je Zeitwert: Aufpreis-Grenze gegen jede Alternative und das Minimum (None ohne Nachtzug)."""
    zeilen = []
    for z in zs:
        q = replace(p, z=float(z))
        grenzen = M.obergrenzen(q)
        if grenzen is None:
            return []
        flug = M.flugpreis(q.d_km)
        alle = {k: v - flug for k, v in grenzen.items()}
        zeilen.append({"z": z, "min": min(alle.values()), **alle})
    return zeilen


def grenze_ueber_bettqualitaet(p: M.Params, werte=tuple(range(C.QB_MIN, C.QB_MAX + 1, C.QB_STEP))):
    """Aufpreis-Grenze je Schlafqualität im Bett (Prozent) samt bindender Alternative."""
    zeilen = []
    for qb in werte:
        q = replace(p, q_bett=qb / 100)
        h = M.hoechstpreis(q)
        if h is None:
            return []
        zeilen.append({"qb": qb, "aufpreis": h[0] - M.flugpreis(q.d_km), "bindend": h[1]})
    return zeilen


# --- Verdikte -----------------------------------------------------------------------------------------------------------------

def rundungsnah(x: float, y: float) -> bool:
    """Liegen zwei Beträge so nah, dass „0 €“ Unterschied irreführend wäre? (unter 50 Cent oder auf denselben Euro gerundet)"""
    return abs(x - y) < 0.5 or round(x) == round(y)


def differenz(x: float, y: float) -> str:
    """Unterschied aus den GERUNDETEN Beträgen, damit er zu den angezeigten Zahlen passt."""
    return "weniger als 1 €" if rundungsnah(x, y) else euro(abs(round(x) - round(y)))


def aufpreis_anzeige(hoechstpreis: float, flug: float) -> str:
    """Aufpreis als Differenz der gerundeten Beträge (Höchstpreis und Flugticket)."""
    return euro(round(hoechstpreis) - round(flug))


def delta_zur_grenze(preis: float, hoechstpreis: float) -> tuple[str, str]:
    """(Delta-Text, delta_color) der Metrik „Nachtzugpreis“: negativ heißt unter der Grenze."""
    if abs(preis - hoechstpreis) <= M.TOL:
        return "0 € zur Grenze", "off"
    zeichen = "+" if preis > hoechstpreis else "-"
    betrag = "<1 €" if rundungsnah(preis, hoechstpreis) else differenz(preis, hoechstpreis)
    return f"{zeichen}{betrag} zur Grenze", "inverse"


def verdict_nacht(a: Analysis) -> tuple[str, str]:
    """Kernfrage: Darf der Nachtzug so teuer sein, wie er ist?"""
    if a.hoechstpreis is None:
        lo, hi = M.nachtzug_fenster_km()
        grund = "kürzer als 7,5 Stunden" if a.p.d_km < lo else "länger als 11,5 Stunden"
        return "warning", (f"Bei {zahl(a.p.d_km)} km gibt es keinen Nachtzug: Die Fahrt wäre {grund}. "
                           f"Im Modell fährt er nur zwischen {zahl(lo)} und {zahl(hi)} km.")
    bindend = namen(a.bindend)
    if a.hoechstpreis < -M.TOL:
        grenze = "knapp unter 0 €" if a.hoechstpreis > -1 else euro(a.hoechstpreis)
        return "error", (f"Der Nachtzug verliert selbst bei einem Preis von 0 €: Seine Zeit- und Schlafkosten allein sind höher als die "
                         f"Gesamtkosten von {bindend} (rechnerische Grenze {grenze}).")
    teile = f"Höchstens **{euro(a.hoechstpreis)}** darf er kosten, {vergleich_flugticket(a.hoechstpreis, M.flugpreis(a.p.d_km))}"
    abstand = a.hoechstpreis - a.nz_preis
    if abs(abstand) <= M.TOL:
        return "info", f"Genau an der Grenze: Der Nachtzug kostet insgesamt so viel wie {bindend}. {teile}, und genau {euro(a.nz_preis)} kostet er."
    art, kopf = ("success", "Der Nachtzug gewinnt.") if abstand > 0 else ("info", "Der Nachtzug ist zu teuer.")
    if rundungsnah(a.hoechstpreis, a.nz_preis):
        preis = f"Er kostet {euro(a.nz_preis)} und liegt damit weniger als 1 € {'unter' if abstand > 0 else 'über'} der Grenze."
    else:
        preis = f"Er kostet {euro(a.nz_preis)}, also {differenz(a.nz_preis, a.hoechstpreis)} {'weniger' if abstand > 0 else 'mehr'}."
    return art, f"{kopf} {teile}. {preis} Grenzsetzend: {bindend}."


def vergleich_flugticket(hoechstpreis: float, flug: float) -> str:
    """Höchstpreis gegen das Flugticket in Worten (weniger: der Nachtzug muss billiger sein als der Flug)."""
    if abs(hoechstpreis - flug) <= M.TOL:
        return "das ist genau so viel wie ein Flugticket"
    richtung = "mehr" if hoechstpreis > flug else "weniger"
    verb = "das ist" if rundungsnah(hoechstpreis, flug) else "das sind"
    return f"{verb} **{differenz(hoechstpreis, flug)} {richtung}** als ein Flugticket"


def verdict_bett(zeilen: list, qb_jetzt: int) -> tuple[str, str]:
    """Wie stark die Grenze an der Schlafqualität zu Hause und im Hotel hängt."""
    if not zeilen:
        return "info", "Ohne Nachtzug gibt es keine Grenze, die vom Bett abhängen könnte."
    bei = {r["qb"]: r["aufpreis"] for r in zeilen}
    unten, oben = min(bei), max(bei)
    if bei[unten] - bei[oben] <= M.TOL:
        return "info", f"Hier ändert die Bettqualität die Grenze nicht: {euro(bei[oben])} bei {oben} % wie bei {unten} %."
    return "warning", (f"Die Grenze hängt an der Bettqualität: {euro(bei[oben])} bei {oben} %, {euro(bei[unten])} bei {unten} % "
                       f"(eingestellt: {qb_jetzt} %, dort {euro(bei[qb_jetzt])}). Wer im Bett schlechter schläft, hat im Nachtzug weniger zu verlieren.")


def verdict_crowd(anteile: dict, preis_pct: int) -> tuple[str, str]:
    return "info", (f"Für **{zahl(100 * anteile['NZ'], 1)} %** der Reisenden ist der Nachtzug allein am billigsten, wenn er {preis_pct} % "
                    "eines Flugtickets kostet. Diese Zahl hängt an der Preisannahme (Kurve darunter) und ist keine Aussage über die Wirklichkeit.")
