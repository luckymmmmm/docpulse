from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "main.py")


def test_app_starts_with_upload_prompt_only():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    assert app.info[0].value.startswith("Upload")
    assert not app.button and not app.radio
