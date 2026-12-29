"""CLUB_BANNERS_OFF_v1 (Gus 12-29): no Hiring Club banners or menu links until the strategy is settled."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NoHiringClubPromo(unittest.TestCase):
    def test_no_page_links_to_or_promotes_the_club(self):
        bad = []
        for path in ROOT.rglob("*.html"):
            if path.name == "hiring-club.html" or "node_modules" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            if 'class="jtc"' in text or re.search(r'href="[^"]*hiring-club', text):
                bad.append(str(path.relative_to(ROOT)))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
