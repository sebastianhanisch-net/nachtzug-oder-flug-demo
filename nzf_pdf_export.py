"""PDF-Export des aktuellen Vergleichs (fpdf2). Die Kernschriften sind latin-1: Umlaute gehen, Gedankenstriche und das Euro-Zeichen nicht."""

from fpdf import FPDF

import nzf_constants as C
from nzf_evaluation import Analysis, namen, verdict_nacht, zahl

_REPLACE = {"€": "EUR", "–": "-", "—": "-", "−": "-", "**": "", "≥": ">="}


def _s(text) -> str:
    out = str(text)
    for alt, neu in _REPLACE.items():
        out = out.replace(alt, neu)
    return out.encode("latin-1", "replace").decode("latin-1")


def build_pdf(a: Analysis) -> bytes:
    p = a.p
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, _s("Nachtzug oder Flug: Was ist die Nacht wert?"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, _s(f"Entfernung {zahl(p.d_km)} km, Zeitwert {zahl(p.z)} EUR je wache Stunde, Schlafwert {zahl(p.s, 2)}, Schlaf im Zug "
                            f"{zahl(100 * p.q_zug)} %, im Bett {zahl(100 * p.q_bett)} %, Hotel {zahl(p.hotel)} EUR, Nachtzugpreis "
                            f"{zahl(100 * p.preisfaktor)} % des Flugpreises. Alle Zahlen sind Annahmen."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.multi_cell(0, 5, _s(verdict_nacht(a)[1]), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    kopf = ("Weg", "Preis", "Hotel", "wach (h)", "Schlaf (h)", "Defizit (h)", "Gesamt")
    breiten = (70, 24, 24, 26, 26, 28, 28)
    pdf.set_font("Helvetica", "B", 9)
    for h, w in zip(kopf, breiten):
        pdf.cell(w, 6.5, _s(h), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for key, weg in a.wege.items():
        zeile = (C.WEG_NAMEN[key], f"{zahl(weg.preis)} EUR", f"{zahl(weg.hotel)} EUR", zahl(weg.wach_h, 2), zahl(weg.schlaf_h, 2),
                 zahl(weg.defizit_h, 2), f"{zahl(a.kosten[key])} EUR")
        for v, w in zip(zeile, breiten):
            pdf.cell(w, 6, _s(v), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, _s(f"Am billigsten insgesamt: {namen(a.sieger)}."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, _s("Gesamtkosten = Fahrpreis + Hotel + Zeitwert x (wache Reisestunden + Schlafwert x fehlende Schlafstunden). "
                            "Quelle: nachtzug-oder-flug-demo, Sebastian Hanisch."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
