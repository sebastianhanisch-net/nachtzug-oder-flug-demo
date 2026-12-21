"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import nzf_constants as C
import nzf_model as M
from nzf_evaluation import namen, zahl

_CODES = ("NZ", "TV", "FF", "FV", "=")


def _name(code: str) -> str:
    return C.GLEICHSTAND_NAME if code == "=" else C.WEG_NAMEN[code]


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    # Legende über dem Diagramm: unter der Achse überdeckte sie die Achsenbeschriftung.
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_karte(karte, d_jetzt: float, z_jetzt: float):
    """Sieger je Entfernung (x) und Zeitwert (y); der Punkt markiert die aktuellen Regler."""
    werte = [[_CODES.index(k) for k in zeile] for zeile in karte]
    n = len(_CODES)
    skala = []
    for i, code in enumerate(_CODES):
        skala += [[i / n, C.FARBEN[code]], [(i + 1) / n, C.FARBEN[code]]]
    text = [[f"{zahl(d)} km, {zahl(z)} €/h: {_name(karte[j][i])}" for i, d in enumerate(C.KARTE_D)] for j, z in enumerate(C.KARTE_Z)]
    fig = go.Figure(go.Heatmap(x=list(C.KARTE_D), y=list(C.KARTE_Z), z=werte, zmin=-0.5, zmax=n - 0.5, colorscale=skala, showscale=False,
                               text=text, hovertemplate="%{text}<extra></extra>"))
    for code in _CODES:
        if any(code in zeile for zeile in karte):
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=11, symbol="square", color=C.FARBEN[code]), name=_name(code)))
    fig.add_trace(go.Scatter(x=[d_jetzt], y=[z_jetzt], mode="markers", name="Ihre Einstellung",
                             marker=dict(size=13, symbol="x", color="black", line=dict(width=2, color="white")), hoverinfo="skip"))
    for kante in M.nachtzug_fenster_km():
        fig.add_vline(x=kante, line=dict(color="black", width=1, dash="dot"))
    fig.update_xaxes(title_text="Entfernung (km)", range=[C.D_MIN - C.D_STEP / 2, C.D_MAX + C.D_STEP / 2])
    fig.update_yaxes(title_text="Zeitwert (€ je wache Reisestunde)", range=[C.Z_MIN - C.Z_STEP / 2, C.Z_MAX + C.Z_STEP / 2])
    return _base(fig, 430)


def build_grenze_zeitwert(zeilen, z_jetzt: float, aufpreis_jetzt: float | None):
    """Aufpreis-Grenze über dem Zeitwert: je Alternative eine Linie, das Minimum (die Grenze) dick."""
    fig = go.Figure()
    xs = [r["z"] for r in zeilen]
    for key in ("TV", "FF", "FV"):
        fig.add_trace(go.Scatter(x=xs, y=[r[key] for r in zeilen], mode="lines", name=f"gegen {C.WEG_NAMEN[key]}",
                                 line=dict(color=C.FARBEN[key], width=1.5, dash="dot"),
                                 hovertemplate="%{x} €/h: %{y:.0f} €<extra>" + C.WEG_NAMEN[key] + "</extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[r["min"] for r in zeilen], mode="lines", name="Grenze (Minimum)", line=dict(color=C.FARBEN["NZ"], width=4),
                             hovertemplate="%{x} €/h: Aufpreis-Grenze %{y:.0f} €<extra></extra>"))
    if aufpreis_jetzt is not None:
        fig.add_trace(go.Scatter(x=[z_jetzt], y=[aufpreis_jetzt], mode="markers", name="Ihre Einstellung",
                                 marker=dict(size=12, color="black"), hoverinfo="skip"))
    fig.add_hline(y=0, line=dict(color="gray", width=1))
    # Die Linien gegen die teuren Alternativen würden die Achse strecken: auf den Bereich um das Minimum begrenzen.
    unten = min(r["min"] for r in zeilen)
    oben = max(r["min"] for r in zeilen)
    rand = max(30.0, 0.5 * (oben - unten))
    fig.update_xaxes(title_text="Zeitwert (€ je wache Reisestunde)")
    fig.update_yaxes(title_text="Aufpreis gegenüber Flugticket (€)", range=[unten - rand, oben + rand])
    return _base(fig, 380)


def build_grenze_bett(zeilen, qb_jetzt: int):
    """Aufpreis-Grenze über der Schlafqualität zu Hause und im Hotel; Farbe = bindende Alternative."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[r["qb"] for r in zeilen], y=[r["aufpreis"] for r in zeilen], mode="lines+markers", name="Aufpreis-Grenze",
                             line=dict(color=C.FARBEN["NZ"], width=3), marker=dict(size=9, color=[C.FARBEN[r["bindend"][0]] for r in zeilen]),
                             text=[namen(r["bindend"]) for r in zeilen], hovertemplate="Bett %{x} %: Aufpreis-Grenze %{y:.0f} € (grenzsetzend: %{text})<extra></extra>"))
    jetzt = next((r for r in zeilen if r["qb"] == qb_jetzt), None)
    if jetzt is not None:
        fig.add_trace(go.Scatter(x=[jetzt["qb"]], y=[jetzt["aufpreis"]], mode="markers", name="Ihre Einstellung",
                                 marker=dict(size=14, color="black", symbol="x"), hoverinfo="skip"))
    fig.add_hline(y=0, line=dict(color="gray", width=1))
    fig.update_xaxes(title_text="Schlafqualität zu Hause und im Hotel (%)")
    fig.update_yaxes(title_text="Aufpreis gegenüber Flugticket (€)")
    return _base(fig, 320)


def build_kosten(wege: dict, z: float, s: float):
    """Gesamtkosten je Weg, gestapelt: Fahrpreis, Hotel, wache Stunden, fehlender Schlaf."""
    xs = [C.WEG_NAMEN[k] for k in wege]
    teile = (("Fahrpreis", [w.preis for w in wege.values()], "#4c78a8"), ("Hotel", [w.hotel for w in wege.values()], "#8c6bb1"),
             ("wache Reisezeit", [z * w.wach_h for w in wege.values()], "#e07b39"), ("fehlender Schlaf", [z * s * w.defizit_h for w in wege.values()], "#2F6B65"))
    fig = go.Figure()
    for name, ys, farbe in teile:
        fig.add_trace(go.Bar(x=xs, y=ys, name=name, marker_color=farbe, hovertemplate="%{x}: %{y:.0f} €<extra>" + name + "</extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="Gesamtkosten (€)")
    return _base(fig, 360)


def build_anteile(anteile: dict):
    """Anteil der Reisenden je Weg."""
    keys = [k for k in _CODES if anteile.get(k, 0) > 0]
    fig = go.Figure(go.Bar(x=[_name(k) for k in keys], y=[100 * anteile[k] for k in keys], marker_color=[C.FARBEN[k] for k in keys],
                           hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.update_yaxes(title_text="Anteil der Reisenden (%)", range=[0, 100])
    return _base(fig, 300)


def build_anteil_preis(zeilen, preis_jetzt: int):
    """Anteil der Nachtzug-Sieger je Nachtzugpreis."""
    fig = go.Figure(go.Scatter(x=[p for p, _ in zeilen], y=[100 * v for _, v in zeilen], mode="lines+markers", name="Nachtzug gewinnt",
                               line=dict(color=C.FARBEN["NZ"], width=3), hovertemplate="Preis %{x} %: %{y:.1f} %<extra></extra>"))
    fig.add_vline(x=preis_jetzt, line=dict(color="black", width=1, dash="dot"))
    fig.update_xaxes(title_text="Nachtzugpreis in % des Flugpreises")
    fig.update_yaxes(title_text="Reisende, für die der Nachtzug gewinnt (%)", range=[0, 105])
    return _base(fig, 300)
