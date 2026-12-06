"""Hiring Club tab in the top nav, and the Join the Club section on the home page."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAV_HREF = "/hiring-club"
JOIN_HREF = "https://100xrecruiting.com/hiring-club/join?b=northpoint"
PILL = (
    'href="' + NAV_HREF + '" style="font-weight:700;white-space:nowrap;">Hiring Club'
    '<span style="display:inline-block;margin-left:.35rem;padding:.08rem .45rem;'
    'border-radius:999px;background:#2563eb;color:#fff;font-size:.62rem;font-weight:800;'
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

    def test_home_join_section_button(self):
        for rel in HOMES:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn('id="join-the-club"', text, rel)
            self.assertEqual(text.count('class="jtc-btn"'), 1, rel)
            self.assertIn(
                'class="jtc-btn" href="' + JOIN_HREF + '">Join the Club</a>',
                text,
                rel,
            )
            self.assertIn("$249", text, rel)
            self.assertNotIn("249" + ".99", text, rel)
            self.assertNotIn("After December 31", text, rel)
            card = text.split('class="jtc-card"', 1)[1].split("</div>", 1)[0]
            self.assertLess(card.index("a year"), card.index("Join by Dec 31, then $399."))
            self.assertLess(card.index("Join by Dec 31, then $399."), card.index("Join the Club"))


    def test_desktop_and_mobile_on_the_home_page(self):
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        desk = text.split('id="mobNav"', 1)[0]
        mob = text.split('id="mobNav"', 1)[1].split("</div>", 1)[0]
        self.assertIn(PILL, desk)
        self.assertIn(PILL, mob)
        self.assertIn("Slide to the salary.", text)
        self.assertIn("Join for $249", text)
        self.assertNotIn("Take the 3-minute hiring check", text)
        self.assertNotIn("See all three ways to hire", text)
        self.assertNotIn("Get my hiring check", text)

    def test_price_comes_from_the_slider_dues(self):
        js = (ROOT / "js" / "hiring-club.js").read_text(encoding="utf-8")
        self.assertIn("const DUES = 249", js)
        self.assertIn("duesEl.textContent = usd(DUES)", js)
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('<span id="jtcDues">$249</span>', text)
        self.assertIn("The Hiring Club costs $249 a year.", text)
        self.assertIn("Join by Dec 31, then $399.", text)
        self.assertNotIn("249" + ".99", text)
        self.assertNotIn("After December 31", text)


if __name__ == "__main__":
    unittest.main()
