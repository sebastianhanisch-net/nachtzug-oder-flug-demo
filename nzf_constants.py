"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

ALLE Zahlen in diesem Modul (Preise, Geschwindigkeiten, Zeiten, Schlafwerte) sind ANNAHMEN zum Ausprobieren, keine Messwerte und nicht
belegt. Fahr- und Flugzeiten entstehen nur aus den Geschwindigkeiten unten, nicht aus Fahrplänen."""

# --- Gemeinsame Festlegungen mit der Schwester-Demo nachtzug-ankunft-demo (gleiche Werte) -----------------------------------------
TERMIN_H = 9.0            # Termin am Zielort (Uhrzeit)
SCHLAFBEDARF_H = 7.5      # nötiger wirksamer Schlaf je Nacht (Annahme)
SCHLAFENDE_H = 7.0        # Ende der Nacht (Annahme); hier: Aufstehzeit im Hotel vor dem Termin

# --- Nacht und Wege (Annahmen) ------------------------------------------------------------------------------------------------
BETTRUHE_H = -1.0         # ins Bett um 23:00 (Stunden vor Mitternacht negativ)
NZ_ANKUNFT_H = 7.5        # planmäßige Ankunft des Nachtzugs: 7:30
NZ_EINSCHLAFEN_H = 2.0    # Einschlafen und Aufwachen im Zug zählen nicht als Schlaf
NZ_TEMPO_KMH = 90.0
NZ_DAUER_MIN_H = 7.5      # nur so lange Nachtfahrten gibt es im Modell
NZ_DAUER_MAX_H = 11.5
TAG_TEMPO_KMH = 110.0
TAG_ZUSCHLAG_H = 0.5      # Weg zum und vom Bahnhof
FLUG_TEMPO_KMH = 600.0
FLUG_ZUGANG_H = 2.0       # Anfahrt zum Flughafen und Wartezeit
FLUG_FIX_H = 0.3          # Rollen, Steigen, Sinken
FLUG_ABGANG_H = 0.5       # Weg vom Flughafen in die Stadt
FLUG_PREIS_FIX = 60.0     # Flugpreis in Euro: Grundbetrag
FLUG_PREIS_KM = 0.10      # plus je Kilometer
TAG_PREIS_KM = 0.12       # Tagzug je Kilometer

WEGE = ("NZ", "TV", "FF", "FV")
WEG_NAMEN = {
    "NZ": "Nachtzug",
    "TV": "Tagzug am Vortag mit Hotel",
    "FF": "Frühflug am Terminmorgen",
    "FV": "Flug am Vortag mit Hotel",
}

# --- Regler -------------------------------------------------------------------------------------------------------------------
D_MIN, D_MAX, D_STEP, DEFAULT_D = 300, 1500, 15, 900            # km; 675 und 1035 (Fensterkanten) liegen auf dem Raster
Z_MIN, Z_MAX, Z_STEP, DEFAULT_Z = 5, 100, 5, 30                 # Euro je wache Reisestunde
S_MIN, S_MAX, S_STEP, DEFAULT_S = 0.0, 3.0, 0.25, 1.0           # eine fehlende Schlafstunde in Vielfachen von Z
QZ_MIN, QZ_MAX, QZ_STEP, DEFAULT_QZ = 30, 100, 5, 70            # Schlafqualität im Zug in Prozent
QB_MIN, QB_MAX, QB_STEP, DEFAULT_QB = 50, 100, 5, 100           # Schlafqualität zu Hause und im Hotel in Prozent
HOTEL_MIN, HOTEL_MAX, HOTEL_STEP, DEFAULT_HOTEL = 40, 200, 10, 90
PREIS_MIN, PREIS_MAX, PREIS_STEP, DEFAULT_PREIS = 50, 200, 5, 100   # Nachtzugpreis in Prozent des Flugpreises
SEED_MAX, DEFAULT_SEED = 999999, 35

# --- Karte der Sieger und Kurven ----------------------------------------------------------------------------------------------
KARTE_D = tuple(range(D_MIN, D_MAX + 1, D_STEP))
KARTE_Z = tuple(range(Z_MIN, Z_MAX + 1, Z_STEP))

# --- Viele Reisende (einziger Zufallsteil) --------------------------------------------------------------------------------------
REISENDE = 2000
REISENDE_Z = (5.0, 100.0)    # Zeitwert, gleichverteilt (Annahme)
REISENDE_S = (0.3, 2.0)      # Schlafwert, gleichverteilt (Annahme)
REISENDE_QZ = (0.4, 0.95)    # Schlafqualität im Zug, gleichverteilt (Annahme)

BUDGET_MIN, BUDGET_MAX, BUDGET_STEP, DEFAULT_BUDGET = 100, 400, 10, 200   # Schwellenregel (Methodenvergleich)

# --- Farben ---------------------------------------------------------------------------------------------------------------------
FARBEN = {"NZ": "#2F6B65", "TV": "#8c6bb1", "FF": "#e07b39", "FV": "#4c78a8", "=": "#b8b8b8"}
GLEICHSTAND_NAME = "Gleichstand"
WEG_KURZ = {"NZ": "Nachtzug", "TV": "Tagzug Vortag", "FF": "Frühflug", "FV": "Flug Vortag"}

# --- Annahmen, Grenzen, bekannte Probleme: derselbe Text steht in der App und in der README (tests/test_claims.py vergleicht) ---
ANNAHMEN_MD = """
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
"""

# --- Presets ------------------------------------------------------------------------------------------------------------------
_BASIS = {"d": DEFAULT_D, "z": DEFAULT_Z, "s": DEFAULT_S, "qz": DEFAULT_QZ, "qb": DEFAULT_QB, "hotel": DEFAULT_HOTEL,
          "preis": DEFAULT_PREIS, "seed": DEFAULT_SEED}
PRESETS = {
    "Geschäftstermin 900 km": dict(_BASIS),
    "Zu kurz für den Nachtzug": dict(_BASIS, d=600),
    "Zu weit für den Nachtzug": dict(_BASIS, d=1200),
    "Schlecht schlafen im Zug": dict(_BASIS, qz=50, s=2.0),
    "Unruhiges Bett daheim": dict(_BASIS, qb=70),
}
PRESET_HELP = {
    "Geschäftstermin 900 km": "900 km, Zeitwert 30 Euro je Stunde, Nachtzug und Flug kosten gleich viel. Hier gewinnt der Nachtzug.",
    "Zu kurz für den Nachtzug": "600 km: Die Fahrt wäre kürzer als 7,5 Stunden, einen Nachtzug gibt es im Modell nicht.",
    "Zu weit für den Nachtzug": "1200 km: Die Fahrt wäre länger als 11,5 Stunden, einen Nachtzug gibt es im Modell nicht.",
    "Schlecht schlafen im Zug": "Schlafqualität im Zug 50 % und fehlender Schlaf zählt doppelt: Der Nachtzug verliert selbst zum gleichen Preis.",
    "Unruhiges Bett daheim": "Schlafqualität zu Hause und im Hotel 70 % statt 100 %: Der Nachtzug darf deutlich teurer sein.",
}
