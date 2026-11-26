import inspect
import logging

import pytest
from PIL import ImageFont

from kraken_lcd import fonts
from kraken_lcd.fonts import BUNDLED_FONTS, load_font


@pytest.fixture(autouse=True)
def _fresh_lookup():
    load_font.cache_clear()
    fonts._warned.clear()
    yield
    load_font.cache_clear()
    fonts._warned.clear()


def _warnings(caplog):
    return [r for r in caplog.records if r.name == "kraken_lcd.fonts"]


def test_the_bundled_font_is_used_at_the_requested_size(caplog):
    font = load_font(BUNDLED_FONTS, "Barlow-Bold.ttf", 64)
    assert isinstance(font, ImageFont.FreeTypeFont)
    assert font.path.endswith("Barlow-Bold.ttf")
    assert font.size == 64
    assert not _warnings(caplog)


def test_an_assets_dir_without_fonts_falls_back_to_the_bundled_ones(tmp_path, caplog):
    font = load_font(tmp_path, "Barlow-Bold.ttf", 40)
    assert font.path == str(BUNDLED_FONTS / "Barlow-Bold.ttf")
    assert not _warnings(caplog)  # the font asked for, just from another folder


def test_a_system_font_stands_in_and_is_reported_once(tmp_path, monkeypatch, caplog):
    stand_in = BUNDLED_FONTS / "Barlow-Regular.ttf"  # plays DejaVu Sans Bold
    monkeypatch.setattr(fonts, "BUNDLED_FONTS", tmp_path / "nothing")
    monkeypatch.setattr(fonts, "SYSTEM_FONTS", (tmp_path / "missing.ttf", stand_in))
    with caplog.at_level(logging.WARNING, logger="kraken_lcd.fonts"):
        small = load_font(tmp_path, "Barlow-Bold.ttf", 30)
        large = load_font(tmp_path, "Barlow-Bold.ttf", 90)
    assert small.path == large.path == str(stand_in)
    assert large.size == 90
    assert len(_warnings(caplog)) == 1


@pytest.mark.skipif("size" not in inspect.signature(ImageFont.load_default).parameters,
                    reason="Pillow < 10.1 has only its 10 px built-in font")
def test_without_any_font_file_pillow_stands_in_at_the_requested_size(
        tmp_path, monkeypatch, caplog):
    # 1.4.0 called load_default() without a size: a 10 px font, a speck on
    # the 640 px LCD, which every tile showed on distributions without
    # DejaVu at its Debian path
    monkeypatch.setattr(fonts, "BUNDLED_FONTS", tmp_path / "nothing")
    monkeypatch.setattr(fonts, "SYSTEM_FONTS", ())
    with caplog.at_level(logging.WARNING, logger="kraken_lcd.fonts"):
        font = load_font(tmp_path, "Barlow-Bold.ttf", 120)
    left, top, right, bottom = font.getbbox("88")
    assert bottom - top >= 60
    assert len(_warnings(caplog)) == 1
