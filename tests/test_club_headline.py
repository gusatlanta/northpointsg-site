"""CLUB_HEADLINE_v1 (Gus 12-09): the home page's club block uses the same headline as the club page on 100X."""
import unittest
from pathlib import Path

HEAD = "Hiring in Atlanta? See matched candidates today. Have one working next week."


class ClubHeadline(unittest.TestCase):
    def test_home_page_headline(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn('<h2 id="jtcH">' + HEAD + "</h2>", html)
        for old in ("Like insurance for your team", "Without the Pile", "Stop Guessing on Your Next Hire"):
            self.assertNotIn(old, html)


if __name__ == "__main__":
    unittest.main()
