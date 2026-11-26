"""Font lookup for tiles and faces.

A font is looked for in the configured assets directory first, then in the
fonts bundled next to this package, then as DejaVu Sans Bold where
distributions install it. Only when none of these can be opened does
Pillow's built-in font stand in, at the requested size: called without a
size, Pillow returns a 10 px font, a speck on a 640 px LCD.
"""

import logging
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

log = logging.getLogger(__name__)

BUNDLED_FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# DejaVu Sans Bold where distributions install it
SYSTEM_FONTS = (
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),    # Debian, Ubuntu
    Path("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),                # Arch
    Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"),  # Fedora
    Path("/usr/share/fonts/truetype/DejaVuSans-Bold.ttf"),           # openSUSE
    Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),             # Alpine, Gentoo
)

_warned: set[tuple[str, str]] = set()


def candidates(fonts_dir: Path, name: str) -> tuple[Path, ...]:
    """Where the font file *name* is looked for, in this order."""
    return tuple(dict.fromkeys((fonts_dir / name, BUNDLED_FONTS / name, *SYSTEM_FONTS)))


@lru_cache(maxsize=128)
def load_font(fonts_dir: Path, name: str, px: int):
    """The font file *name* at *px* pixels, or the first stand-in that opens."""
    for path in candidates(Path(fonts_dir), name):
        try:
            font = ImageFont.truetype(str(path), px)
        except (OSError, ImportError):  # missing file, or Pillow without FreeType
            continue
        if path.name != name:
            _warn_once(fonts_dir, name, str(path))
        return font
    _warn_once(fonts_dir, name, "Pillow's built-in font")
    try:
        return ImageFont.load_default(size=px)  # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def _warn_once(fonts_dir: Path, name: str, used: str) -> None:
    key = (str(fonts_dir), name)
    if key not in _warned:
        _warned.add(key)
        log.warning("font %s found neither in %s nor in %s, using %s",
                    name, fonts_dir, BUNDLED_FONTS, used)
