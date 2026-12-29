"""Hiring Club tab in the top nav, ."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAV_HREF = "/hiring-club"
JOIN_HREF = "https://100xrecruiting.com/hiring-club/join"
PILL = (
    'href="' + NAV_HREF + '" style="font-weight:700;white-space:nowrap;">Hiring Club'
    '<span style="display:inline-block;margin-left:.35rem;padding:.08rem .45rem;'
    'border-radius:999px;background:#f97316;color:#0b1f3a;font-size:.62rem;font-weight:800;'
    'letter-spacing:.06em;vertical-align:super;">JOIN</span>'
)
HOMES = ["index.html"]


def _html_files():
    return [p for p in ROOT.rglob("*.html") if "node_modules" not in p.parts]


def _has_nav(text):
    return 'class="nav-links"' in text or 'id="navLinks"' in text


class HiringClubNavTest(unittest.TestCase):
    def test_every_nav_has_the_join_pill(self):
        missing = []
        checked = 0
        for path in _html_files():
            text = path.read_text(encoding="utf-8")
            if not _has_nav(text):
                continue
            checked += 1
            if PILL not in text:
                missing.append(str(path.relative_to(ROOT)))
        self.assertGreater(checked, 0)
        self.assertEqual(missing, [])

    def test_desktop_and_mobile_on_the_home_page(self):
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        desk = text.split('id="mobNav"', 1)[0]
        mob = text.split('id="mobNav"', 1)[1].split("</div>", 1)[0]
        self.assertIn(PILL, desk)
        self.assertIn(PILL, mob)
        self.assertNotIn("Take the 3-minute hiring check", text)
        self.assertNotIn("See all three ways to hire", text)
        self.assertNotIn("Get my hiring check", text)

if __name__ == "__main__":
    unittest.main()
