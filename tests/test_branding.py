"""Public source asset and supported theme contract."""

import tomllib
from pathlib import Path

from PIL import Image

from market_explorer.design import BLUE, LOGO, NAVY


def test_local_original_logo_and_theme():
    assert LOGO.is_file()
    with Image.open(LOGO) as image:
        assert image.format == "GIF"
        assert image.size == (173, 52)
    theme = tomllib.loads(Path(".streamlit/config.toml").read_text())["theme"]
    assert theme["primaryColor"] == BLUE
    assert theme["sidebar"]["backgroundColor"] == NAVY
    assert theme["sidebar"]["textColor"] == "#FFFFFF"
    assert theme["sidebar"]["primaryColor"] == BLUE
