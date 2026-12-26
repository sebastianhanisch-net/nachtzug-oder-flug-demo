"""Nachtzug oder Flug: Was ist die Nacht wert? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Termin um 9:00 Uhr in einer anderen Stadt: Nachtzug, Tagzug am Vortag, Frühflug oder Flug am Vortag? Die Demo rechnet daraus die
Aufpreis-Obergrenze des Nachtzugs. Alle Zahlen sind Annahmen.

Lauffähig mit: streamlit run app.py
"""

from dataclasses import replace

# pandas vollständig laden, bevor gezeichnet wird: beim Kaltstart mit zwei gleichzeitigen Sitzungen sah plotly sonst ein halb geladenes Modul.
import pandas  # noqa: F401
import streamlit as st

import nzf_constants as C
import nzf_crowd as W
import nzf_model as M
import nzf_pareto as P
from nzf_evaluation import (
    Settings,
    analyse,
    aufpreis_anzeige,
    delta_zur_grenze,
    euro,
    grenze_ueber_bettqualitaet,
    grenze_ueber_zeitwert,
    namen,
    sieger_karte,
    verdict_bett,
    verdict_crowd,
    verdict_nacht,
    zahl,
)
from nzf_layout import dunkles_design, kopf_css
from nzf_pdf_export import build_pdf
from nzf_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from nzf_visualization import build_anteil_preis, build_anteile, build_grenze_bett, build_grenze_zeitwert, build_karte, build_kosten

st.set_page_config(page_title="Nachtzug oder Flug – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return analyse(settings)


@st.cache_data(show_spinner=False)
def _karte(p):
    return sieger_karte(p)


@st.cache_data(show_spinner=False)
def _anteile(p, seed):
    return W.anteile(p, seed)


@st.cache_data(show_spinner=False)
def _preiskurve(p, seed):
    return W.anteil_ueber_preis(p, seed)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in nzf_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🌙 Nachtzug oder Flug: Was ist die Nacht wert?")
st.markdown(
    """
Ein Termin um 9:00 Uhr in einer anderen Stadt: **Nachtzug**, **Tagzug am Vortag**, **Frühflug** oder **Flug am Vortag**? Wer im Zug schläft, spart das Hotel und
den Tag davor, schläft aber womöglich schlechter. Die Demo rechnet daraus die **Aufpreis-Obergrenze**: wie viel der Nachtzug teurer sein darf als ein Flugticket, bevor
ein anderer Weg billiger wird. Weiter unten: die **Kernfrage**, **🔧 Wie wir das erreichen – vollständiger Methodenvergleich** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/nachtzug-oder-flug-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Sie haben morgens einen Termin in einer anderen Stadt und mehrere Wege dorthin: den Nachtzug, den Tagzug am Vortag, den Frühflug oder den Flug am Vortag. Jeder kostet Geld, Zeit und Schlaf. Die Demo rechnet alles in Euro um: Fahrpreis, Hotel, jede wache Stunde unterwegs und jede Stunde Schlaf, die fehlt. So zeigt sie, welcher Weg insgesamt am günstigsten ist und wie teuer der Nachtzug höchstens sein darf, bevor ein anderer Weg billiger wird. Die Antwort hängt davon ab, wie Sie im Zug und im Bett schlafen und was Ihnen eine Stunde wert ist. Alle Preise und Zeiten sind Annahmen, keine echten Fahrpläne.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/nachtzug-oder-flug-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()


def _regler(label, state_key, **kwargs):
    lo, hi = bounds(state_key)
    return st.slider(label, lo, hi, key=state_key, **kwargs)


with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Reise**")
    d = _regler("Entfernung (km)", "d_slider", step=C.D_STEP, help="Strecke vom Wohnort zum Termin, für Zug und Flug gleich angenommen.")
    st.markdown("**Reisender**")
    z = _regler("Zeitwert (€ je wache Reisestunde)", "z_slider", step=C.Z_STEP, help="So viel ist Ihnen eine wache Stunde unterwegs wert.")
    s = _regler("Schlafwert", "s_slider", step=C.S_STEP, help="Eine fehlende Schlafstunde zählt wie so viele wache Reisestunden.")
    st.markdown("**Schlaf**")
    qz = _regler("Schlafqualität im Zug (%)", "qz_slider", step=C.QZ_STEP, help="100 % = jede Stunde im Zug außerhalb der 2 Stunden Einschlafen und Aufwachen zählt als volle Schlafstunde. Das Bett hat denselben "
                                                                   "Maßstab (eigener Regler).")
    qb = _regler("Schlafqualität zu Hause und im Hotel (%)", "qb_slider", step=C.QB_STEP, help="Unter 100 % fehlt auch im Bett Schlaf.")
    st.markdown("**Preise**")
    preis = _regler("Nachtzugpreis (% des Flugpreises)", "preis_slider", step=C.PREIS_STEP, help="100 % = Nachtzug kostet so viel wie ein Flugticket.")
    hotel = _regler("Hotelnacht (€)", "hotel_slider", step=C.HOTEL_STEP, help="Nur bei den Wegen am Vortag.")
    st.markdown("**Viele Reisende**")
    seed = st.number_input("Zufalls-Seed der Reisenden", *bounds("seed_input"), key="seed_input", step=1,
                           help="Bestimmt nur die zufälligen Reisenden im Methodenvergleich.")
    st.button("🎲 Neue Reisende generieren", width="stretch", on_click=randomize_seed)

sync_query_params({"d_slider": int(d), "z_slider": int(z), "s_slider": float(s), "qz_slider": int(qz), "qb_slider": int(qb), "preis_slider": int(preis),
                   "hotel_slider": int(hotel), "seed_input": int(seed)})

settings = Settings(int(d), int(z), float(s), int(qz), int(qb), int(hotel), int(preis), int(seed))
a = _analysis(settings)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
# Zwei mal zwei: vier Kennzahlen in einer Zeile wurden in schmalen Fenstern abgeschnitten („Nach…“).
m1, m2 = st.columns(2)
m3, m4 = st.columns(2)
m1.metric("Am billigsten insgesamt", C.WEG_KURZ[a.sieger[0]] if len(a.sieger) == 1 else C.GLEICHSTAND_NAME)
if a.hoechstpreis is None:
    m2.metric("Höchstpreis Nachtzug", "–", help="Auf dieser Strecke gibt es keinen Nachtzug.")
    m3.metric("Aufpreis-Obergrenze", "–")
    m4.metric("Nachtzugpreis", "–")
elif a.hoechstpreis < -M.TOL:
    m2.metric("Höchstpreis Nachtzug", "keiner", help="Selbst bei 0 € wäre der Nachtzug insgesamt teurer als ein anderer Weg.")
    m3.metric("Aufpreis-Obergrenze", "keine")
    m3.caption("Gesetzt durch: " + ", ".join(C.WEG_KURZ[k] for k in a.bindend))
    m4.metric("Nachtzugpreis", euro(a.nz_preis))
else:
    m2.metric("Höchstpreis Nachtzug", euro(a.hoechstpreis), help="Bis zu diesem Fahrpreis ist der Nachtzug insgesamt nicht teurer als der günstigste andere Weg.")
    m3.metric("Aufpreis-Obergrenze", aufpreis_anzeige(a.hoechstpreis, M.flugpreis(a.p.d_km)),
              help="Höchstpreis minus Flugticket. Die Grenze ist das Minimum über alle anderen Wege.")
    m3.caption("Gesetzt durch: " + ", ".join(C.WEG_KURZ[k] for k in a.bindend))
    delta_text, delta_farbe = delta_zur_grenze(a.nz_preis, a.hoechstpreis)
    m4.metric("Nachtzugpreis", euro(a.nz_preis), delta=delta_text, delta_color=delta_farbe)

karte_p = replace(a.p, d_km=float(C.DEFAULT_D), z=float(C.DEFAULT_Z))  # die Karte hängt nicht an Entfernung und Zeitwert
st.plotly_chart(build_karte(_karte(karte_p), a.p.d_km, a.p.z), width="stretch", key="karte_chart")
st.caption(
    "Farbe: der Weg mit den kleinsten Gesamtkosten bei dieser Entfernung und diesem Zeitwert, alle anderen Regler wie eingestellt. Gepunktet: die Kanten des "
    "Nachtzug-Fensters (675 und 1035 km). Grau: zwei Wege sind genau gleich teuer. Das Kreuz ist Ihre Einstellung."
)


def _wege_zeilen():
    zeilen = []
    for key, weg in a.wege.items():
        zeilen.append({
            "Weg": C.WEG_NAMEN[key], "Fahrpreis": euro(weg.preis), "Hotel": euro(weg.hotel), "wache Stunden": zahl(weg.wach_h, 2),
            "Schlaf (h)": zahl(weg.schlaf_h, 2), "fehlt (h)": zahl(weg.defizit_h, 2), "Gesamtkosten": euro(a.kosten[key]),
        })
    return zeilen


st.dataframe(_wege_zeilen(), width="stretch", hide_index=True)
if a.hoechstpreis is None:
    st.caption("Auf dieser Strecke gibt es keinen Nachtzug; die Tabelle zeigt die anderen drei Wege.")

if st.button("PDF erstellen", key="pdf_start"):
    st.session_state["pdf_fertig"] = (settings, build_pdf(a))
if st.session_state.get("pdf_fertig", (None,))[0] == settings:
    st.download_button("PDF herunterladen", st.session_state["pdf_fertig"][1], file_name="nachtzug-oder-flug.pdf", mime="application/pdf", key="pdf_download")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was ist die Nacht wert?")
kind, text = verdict_nacht(a)
getattr(st, kind)(text)

zeilen_z = grenze_ueber_zeitwert(a.p)
if zeilen_z:
    st.markdown("**Die Grenze über dem Zeitwert.** Sie ist das Minimum über alle anderen Wege (dicke Linie); welcher Weg sie setzt, kann mit dem Zeitwert wechseln.")
    st.plotly_chart(build_grenze_zeitwert(zeilen_z, a.p.z, a.aufpreis), width="stretch", key="grenze_zeitwert_chart")
    st.caption("Negative Werte heißen: Der Nachtzug müsste billiger sein als ein Flugticket. Die Grenze gegen den Tagzug liegt bei den Voreinstellungen deutlich höher und verlässt oben das Bild.")

st.markdown("### 🛏️ Wie stark hängt die Grenze am Bett?")
zeilen_b = grenze_ueber_bettqualitaet(a.p)
kind_b, text_b = verdict_bett(zeilen_b, settings.qb)
getattr(st, kind_b)(text_b)
if zeilen_b:
    st.plotly_chart(build_grenze_bett(zeilen_b, settings.qb), width="stretch", key="grenze_bett_chart")
    st.caption("Alle anderen Regler wie eingestellt. Die Farbe der Punkte zeigt, welcher Weg die Grenze setzt.")

st.markdown("---")

# --- Methodenvergleich ---------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_pareto, tab_summe, tab_schwelle, tab_viele = st.tabs(["Pareto-Filter", "Gewichtete Summe", "Schwellenregel", "Viele Reisende"])
    with tab_pareto:
        front = P.pareto_front(a.wege)
        st.markdown(
            "Ohne jedes Gewicht: Ein Weg scheidet nur aus, wenn ein anderer in **Geld**, **wacher Zeit** und **fehlendem Schlaf** nirgends schlechter und "
            f"irgendwo besser ist. Übrig bleiben: {', '.join(C.WEG_NAMEN[k] for k in front)}."
        )
        st.dataframe(
            [{"Weg": C.WEG_NAMEN[k], "Geld": euro(w.geld), "wache Stunden": zahl(w.wach_h, 2), "fehlt (h)": zahl(w.defizit_h, 2),
              "ausgeschieden durch": namen(P.dominatoren(a.wege, k)) if P.dominatoren(a.wege, k) else "–"} for k, w in a.wege.items()],
            width="stretch", hide_index=True,
        )
        st.caption("Der Filter sagt nicht, welcher der übrigen Wege besser ist. Dafür braucht es ein Gewicht.")
    with tab_summe:
        st.markdown(
            "Zeit und Schlaf werden mit Ihrem Zeitwert und Schlafwert in Euro umgerechnet und addiert. Das ist die Rechnung der Primäransicht; am billigsten: "
            f"**{namen(a.sieger)}**."
        )
        st.plotly_chart(build_kosten(a.wege, a.p.z, a.p.s), width="stretch", key="kosten_chart")
    with tab_schwelle:
        budget = st.slider("Budget für Fahrpreis und Hotel (€)", *bounds("budget_slider"), step=C.BUDGET_STEP, key="budget_slider")
        sync_query_params({"budget_slider": int(budget)})
        wahl = P.schwellenregel(a.wege, budget)
        st.markdown("Eine einfache Praxisregel: Von allen Wegen im Budget (alle kommen rechtzeitig an) den mit den wenigsten wachen Reisestunden.")
        if wahl is None:
            st.info(f"Bei {euro(budget)} liegt kein Weg im Budget.")
        else:
            st.info(f"Die Regel wählt: **{C.WEG_NAMEN[wahl]}**. Die gewichtete Summe wählt: **{namen(a.sieger)}**.")
        st.caption("Die Regel sieht den Schlaf nicht und kennt keinen Zeitwert.")
    with tab_viele:
        st.markdown(
            f"{C.REISENDE} zufällige Reisende: Zeitwert von 5 bis 100 €, Schlafwert von 0,3 bis 2,0, Schlafqualität im Zug von 40 bis 95 % "
            "(je gleichverteilt, Annahme). Entfernung, Bettqualität, Hotel und Nachtzugpreis kommen aus Ihren Reglern; Zeitwert, Schlafwert und Zugschlaf der "
            "Seitenleiste gelten hier nicht."
        )
        if not M.nachtzug_gibt_es(a.p.d_km):
            st.info("Auf dieser Strecke gibt es keinen Nachtzug; hier gibt es nichts zu zählen.")
        else:
            p_viele = replace(a.p, z=float(C.DEFAULT_Z), s=float(C.DEFAULT_S), q_zug=C.DEFAULT_QZ / 100)
            anteile = _anteile(p_viele, settings.seed)
            kind_c, text_c = verdict_crowd(anteile, settings.preis)
            getattr(st, kind_c)(text_c)
            st.plotly_chart(build_anteile(anteile), width="stretch", key="anteile_chart")
            preis_p = replace(p_viele, preisfaktor=1.0)
            st.markdown("**Dieselben Reisenden bei anderen Nachtzugpreisen**")
            st.plotly_chart(build_anteil_preis(_preiskurve(preis_p, settings.seed), settings.preis), width="stretch", key="preis_chart")

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(C.ANNAHMEN_MD)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/nachtzug-oder-flug-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Entfernung, vier Wege mit ihren Preisen und Zeiten, die Schlafqualität und die Gewichte der reisenden Person. Gesucht ist der Weg mit den kleinsten Gesamtkosten und der höchste Nachtzugpreis, bei dem der Nachtzug insgesamt nicht teurer ist als der günstigste andere Weg.

| Symbol | Bedeutung |
|---|---|
| $w$ | Weg: Nachtzug (NZ), Tagzug am Vortag (TV), Frühflug (FF), Flug am Vortag (FV) |
| $D$ | Entfernung in km |
| $P_w$, $H_w$ | Fahrpreis, Hotelpreis |
| $P_{Flug}$ | Preis des Flugtickets, $60 + 0{,}10\,D$ Euro |
| $t_w$ | wache Reisestunden |
| $t_{Zug}$ | Fahrzeit des Nachtzugs in Stunden |
| $B$ | Schlafbedarf in Stunden, hier 7,5 |
| $q_Z$, $q_B$ | Schlafqualität im Zug, im Bett (zwischen 0 und 1) |
| $\delta_w$ | fehlender Schlaf in Stunden |
| $Z$, $\sigma$ | Zeitwert in Euro je Stunde, Schlafwert |

[Schritt für Schritt erklärt, mit Modell und Formeln](https://sebastianhanisch.net/nachtzug-oder-flug-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.latex(r"K_w = P_w + H_w + Z\,\big(t_w + \sigma\,\delta_w\big), \qquad \text{Sieger} = \arg\min_w K_w")
    st.latex(r"\delta_{NZ} = B - \min\!\big(B,\; q_Z\,(t_{Zug} - 2)\big), \qquad t_{Zug} = D/90 \in [7{,}5,\ 11{,}5]")
    st.latex(r"\delta_{FF} = B - \min\!\big(B,\; q_B\,(\text{Aufbruch} + 1)\big), \qquad \delta_{TV} = \delta_{FV} = B - \min(B,\; 8\,q_B)")
    st.markdown("Der **Aufbruch** ist die Uhrzeit (in Stunden nach Mitternacht) 9:00 minus Flugzeit, höchstens 7:00.")
    st.latex(r"P_{NZ}^{\max} = \min_{w \ne NZ} \Big(K_w - Z\,(t_{NZ} + \sigma\,\delta_{NZ})\Big), \qquad \text{Aufpreis-Obergrenze} = P_{NZ}^{\max} - P_{Flug}")
    st.markdown(
        r"""
Für jeden Weg $w$ ist der Ausdruck in der Klammer linear in $Z$; das Minimum über alle Wege ist deshalb stückweise linear und konkav in $Z$ (die Steigung nimmt an jedem Knick ab).
Ob die Grenze mit $Z$ steigt oder fällt, hängt daran, wer weniger Zeit und Schlaf kostet.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Schienenverkehr optimieren](https://sebastianhanisch.net/schienenverkehr-optimierung.html)."
)
