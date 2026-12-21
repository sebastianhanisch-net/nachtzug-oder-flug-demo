"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def _set_all(at, seite):
    for slider in at.sidebar.slider:
        value = slider.min if seite == "min" else slider.max
        slider.set_value(int(value) if isinstance(slider.value, int) else value)
    at.sidebar.number_input[0].set_value(0 if seite == "min" else 999999)
    at.run(timeout=TIMEOUT)


def test_all_controls_together_at_min_and_max_do_not_raise():
    for seite in ("min", "max"):
        at = _fresh_app()
        _set_all(at, seite)
        assert not at.exception, (seite, [str(e) for e in at.exception])


def test_permalink_is_clipped_and_snapped():
    at = AppTest.from_file(APP_PATH)
    at.query_params["d"] = "99999"
    at.query_params["z"] = "7"
    at.query_params["s"] = "abc"
    at.query_params["seed"] = "-3"
    at.query_params["budget"] = "9999"
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert at.sidebar.slider(key="d_slider").value == 1500
    assert at.sidebar.slider(key="z_slider").value == 5
    assert at.sidebar.slider(key="s_slider").value == 1.0
    assert at.sidebar.number_input(key="seed_input").value == 0
    assert at.slider(key="budget_slider").value == 400


def test_pdf_button_creates_a_download_for_the_current_settings():
    at = _fresh_app()
    assert not at.get("download_button")
    at.button(key="pdf_start").click().run(timeout=TIMEOUT)
    assert not at.exception and len(at.get("download_button")) == 1
    at.sidebar.slider(key="d_slider").set_value(1200).run(timeout=TIMEOUT)
    assert not at.get("download_button")            # veraltet: gehört zu anderen Einstellungen


def test_night_train_disappears_outside_the_window():
    at = _fresh_app()
    at.sidebar.slider(key="d_slider").set_value(1200).run(timeout=TIMEOUT)
    assert not at.exception
    assert [m.value for m in at.metric][1:] == ["–", "–", "–"]
    assert any("keinen Nachtzug" in w.value for w in at.warning)


def test_budget_is_mirrored_in_the_address_bar_and_leaves_the_preset_marked():
    at = _fresh_app()
    at.slider(key="budget_slider").set_value(250).run(timeout=TIMEOUT)
    assert not at.exception and at.query_params["budget"] in ("250", ["250"])
    assert [b.proto.type for b in at.sidebar.button if b.label == "Geschäftstermin 900 km"] == ["primary"]


def test_negative_bound_shows_no_price_instead_of_a_negative_one():
    at = AppTest.from_file(APP_PATH)
    for key, value in (("qz", "30"), ("s", "3"), ("z", "100")):
        at.query_params[key] = value
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert [m.value for m in at.metric][1:] == ["keiner", "keine", "150 €"]
    assert any("selbst bei einem Preis von 0 €" in e.value for e in at.error)
