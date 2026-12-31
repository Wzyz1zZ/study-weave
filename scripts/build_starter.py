"""Refresh the two embedded assets in the standalone GitHub Pages lesson starter."""

import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "mentor.html"


def render(page):
    code = (ROOT / "assets" / "mentor.js").read_text(encoding="utf-8").rstrip()
    logo = base64.b64encode((ROOT / "assets" / "mark.svg").read_bytes()).decode()
    if "</script" in code.lower():
        raise ValueError("Cannot inline a script containing an HTML closing tag")
    page, images = re.subn(
        r'<img src="(?:\.\./assets/mark\.svg|data:image/svg\+xml;base64,[^"]+)"',
        f'<img src="data:image/svg+xml;base64,{logo}"',
        page,
    )
    page, scripts = re.subn(
        r'<script (?:id="mentor-rules"|src="\.\./assets/mentor\.js")>.*?</script>',
        lambda _: f'<script id="mentor-rules">\n{code}\n    </script>',
        page,
        flags=re.DOTALL,
    )
    if (images, scripts) != (1, 1):
        raise ValueError("Expected one logo and one mentor script")
    return page


if __name__ == "__main__":
    PAGE.write_text(render(PAGE.read_text(encoding="utf-8")), encoding="utf-8")
