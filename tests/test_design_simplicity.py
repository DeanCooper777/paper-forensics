"""Automated UI simplicity linter enforcing DESIGN.md on site/index.html.

Encodes 'Simple is better than complex. Clarity is better than complexity.'
as a hard CI check so future edits cannot creep back into data-heavy clutter.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

SITE_HTML = Path(__file__).resolve().parents[1] / "site" / "index.html"


class _SectionTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.skip_depth = 0
        self.in_take_part = False
        self.take_part_depth = 0
        self.take_part_paragraphs = 0
        self.in_nav = False
        self.nav_controls = 0
        self.in_tabs = False
        self.tab_count = 0
        self.visible_words: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        cls = (attr_map.get("class") or "").split()
        el_id = attr_map.get("id") or ""

        if tag in {"script", "style", "head"} or "take-part" in cls:
            self.skip_depth += 1
        if el_id == "take-part":
            self.in_take_part = True
            self.take_part_depth = 1
        elif self.in_take_part:
            self.take_part_depth += 1
            if tag == "p":
                self.take_part_paragraphs += 1

        if tag == "nav":
            self.in_nav = True
        elif self.in_nav and tag in {"a", "button"} and "wordmark" not in cls:
            self.nav_controls += 1

        if el_id == "filter-tabs":
            self.in_tabs = True
        elif self.in_tabs and tag == "button":
            self.tab_count += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "head"} and self.skip_depth > 0:
            self.skip_depth -= 1
        if self.in_take_part:
            self.take_part_depth -= 1
            if self.take_part_depth <= 0:
                self.in_take_part = False
                if self.skip_depth > 0:
                    self.skip_depth -= 1
        if tag == "nav":
            self.in_nav = False
        if tag == "div" and self.in_tabs:
            self.in_tabs = False

    def handle_data(self, data: str) -> None:
        if self.skip_depth == 0:
            self.visible_words.extend(re.findall(r"[A-Za-z0-9']+", data))


def test_site_obeys_design_simplicity_rules() -> None:
    html = SITE_HTML.read_text(encoding="utf-8")
    parser = _SectionTextExtractor()
    parser.feed(html)

    # 1. Above-the-fold static text budget (<= 35 words total on initial paint)
    assert len(parser.visible_words) <= 35, (
        f"Initial visible chrome has {len(parser.visible_words)} words (max 35): "
        f"{' '.join(parser.visible_words)}"
    )

    # 2. Whisper-quiet navigation (<= 3 actions) & filter bar (<= 3 tabs)
    assert parser.nav_controls <= 3, f"Too many topbar controls ({parser.nav_controls}, max 3)"
    assert parser.tab_count <= 3, f"Too many filter tabs ({parser.tab_count}, max 3)"

    # 3. No explanatory prose paragraphs inside Take Part drawer
    assert parser.take_part_paragraphs == 0, (
        f"Found {parser.take_part_paragraphs} <p> paragraph(s) inside #take-part; use short step labels only."
    )

    # 4. No SaaS dashboard shadows or 999px pill clutter
    assert "box-shadow:" not in html, "DESIGN.md prohibits box-shadow chrome"
    assert "border-radius: 999px" not in html, "DESIGN.md prohibits 999px SaaS pill badges"
