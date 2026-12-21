"""Permalink (Begrenzen und Einrasten), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import nzf_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    step: float | None = None


SETTING_SPECS = {
    "d_slider": SettingSpec("d", int, C.DEFAULT_D, C.D_MIN, C.D_MAX, C.D_STEP),
    "z_slider": SettingSpec("z", int, C.DEFAULT_Z, C.Z_MIN, C.Z_MAX, C.Z_STEP),
    "s_slider": SettingSpec("s", float, C.DEFAULT_S, C.S_MIN, C.S_MAX, C.S_STEP),
    "qz_slider": SettingSpec("qz", int, C.DEFAULT_QZ, C.QZ_MIN, C.QZ_MAX, C.QZ_STEP),
    "qb_slider": SettingSpec("qb", int, C.DEFAULT_QB, C.QB_MIN, C.QB_MAX, C.QB_STEP),
    "preis_slider": SettingSpec("preis", int, C.DEFAULT_PREIS, C.PREIS_MIN, C.PREIS_MAX, C.PREIS_STEP),
    "hotel_slider": SettingSpec("hotel", int, C.DEFAULT_HOTEL, C.HOTEL_MIN, C.HOTEL_MAX, C.HOTEL_STEP),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX, 1),
}
# In der Adresszeile gespiegelt, aber kein Teil der Presets (Regler im Methodenvergleich, nicht in der Seitenleiste).
LINK_SPECS = {"budget_slider": SettingSpec("budget", int, C.DEFAULT_BUDGET, C.BUDGET_MIN, C.BUDGET_MAX, C.BUDGET_STEP)}
ALL_SPECS = {**SETTING_SPECS, **LINK_SPECS}
PRESET_KEYS = {"d": "d_slider", "z": "z_slider", "s": "s_slider", "qz": "qz_slider", "qb": "qb_slider", "preis": "preis_slider",
               "hotel": "hotel_slider", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in ALL_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = ALL_SPECS[state_key]
    return spec.lo, spec.hi


def einrasten(value, spec: SettingSpec):
    """Wert aus der Adresszeile auf die Grenzen begrenzen und auf das Raster des Reglers einrasten."""
    value = min(spec.hi, max(spec.lo, value))
    schritte = round((value - spec.lo) / spec.step)
    return spec.caster(min(spec.hi, spec.lo + schritte * spec.step))


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, begrenzt und eingerastet."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in ALL_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
                if value != value:   # NaN
                    continue
                st.session_state[state_key] = einrasten(value, spec)
            except (ValueError, TypeError, OverflowError):
                continue
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[ALL_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
