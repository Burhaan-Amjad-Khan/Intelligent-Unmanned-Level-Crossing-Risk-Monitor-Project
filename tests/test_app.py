from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("CROSSING_DB_PATH", str(tmp_path / "app.db"))
    return AppTest.from_file(str(APP), default_timeout=60)


def _nav_radio(app):
    """Find the navigation radio by its options (the twin view radio also uses st.radio)."""
    for radio in app.radio:
        if "Mission monitor" in [str(option) for option in radio.options]:
            return radio
    raise AssertionError("navigation radio missing")


def test_app_loads_without_exceptions(app):
    app.run()
    assert not app.exception
    assert _nav_radio(app).value == "Mission monitor"


def test_default_source_is_the_demo_scene(app):
    app.run()
    assert app.selectbox[0].value == "Passing traffic"


def test_navigation_pages_render(app):
    app.run()
    for page in ("Events & analytics", "Project dossier", "Mission monitor"):
        _nav_radio(app).set_value(page).run()
        assert not app.exception


def test_monitor_page_shows_3d_twin_and_risk_trace(app):
    app.run()
    html_blocks = [block.value for block in app.markdown
                   if isinstance(block.value, str)]
    assert any("section-label" in block and "digital twin" in block
               for block in html_blocks)
    assert not app.exception
