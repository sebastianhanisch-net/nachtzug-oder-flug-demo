"""Presets und Permalink: Vollständigkeit, gültige Werte auf den Rastern, Einrasten."""

import nzf_constants as C
import nzf_evaluation as ev
import nzf_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_on_the_slider_grid():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            assert spec.lo <= value <= spec.hi, (name, key)
            assert P.einrasten(value, spec) == value, (name, key)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS["Geschäftstermin 900 km"]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_snapping_clips_and_rounds():
    spec = P.SETTING_SPECS["d_slider"]
    assert P.einrasten(901, spec) == 900 and P.einrasten(10, spec) == 300 and P.einrasten(99999, spec) == 1500
    s = P.SETTING_SPECS["s_slider"]
    assert P.einrasten(1.1, s) == 1.0 and P.einrasten(-4.0, s) == 0.0


def test_slider_grid_reaches_the_window_edges():
    spec = P.SETTING_SPECS["d_slider"]
    assert P.einrasten(675, spec) == 675 and P.einrasten(1035, spec) == 1035
    assert 675 in C.KARTE_D and 1035 in C.KARTE_D and C.DEFAULT_D in C.KARTE_D and C.DEFAULT_Z in C.KARTE_Z
