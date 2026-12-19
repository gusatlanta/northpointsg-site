"""/salary-guide: the 2027 salary guide page and its form."""

import os
import re
import unittest

import app as site


class SalaryGuidePageTest(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()
        r = self.client.get("/salary-guide")
        self.addCleanup(r.close)
        self.status = r.status_code
        self.html = r.get_data(as_text=True)

    def test_clean_url_serves_the_page(self):
        self.assertEqual(self.status, 200)
        self.assertIn("2027 Salary Guide", self.html)
        self.assertIn('rel="canonical" href="https://www.northpointsearchgroup.com/salary-guide"', self.html)
        self.assertNotIn("2026 Salary Guide", self.html)

    def test_old_urls_go_to_the_clean_url(self):
        for path in ("/salary-guide/", "/salary-guide.html"):
            r = self.client.get(path + "?guide=legal")
            self.addCleanup(r.close)
            self.assertEqual(r.status_code, 301, path)
            self.assertTrue(r.headers["Location"].endswith("/salary-guide?guide=legal"), path)

    def test_form_has_the_human_check_and_a_honeypot(self):
        self.assertRegex(self.html, r"<form id=\"sgForm\" data-human-check")
        self.assertIn('<script src="/js/human-check.js"></script>', self.html)
        self.assertIn('name="website"', self.html)
        self.assertIn("HumanCheck.blocked(form)", self.html)
        self.assertIn("HumanCheck.refused(form, d)", self.html)
        self.assertIn("cf_turnstile_response", self.html)

    def test_form_posts_to_100x_with_a_brand_it_accepts(self):
        self.assertIn("https://100xrecruiting.com/api/public/salary-guide", self.html)
        self.assertIn("brand: 'wf'", self.html)

    def test_one_green_go_button_in_the_form(self):
        self.assertEqual(self.html.count('type="submit"'), 1)

    def test_every_guide_has_a_picker_option_table_and_pdf(self):
        ids = re.findall(r'<option value="([a-z-]+)"', self.html)
        self.assertEqual(len(ids), 11)
        self.assertEqual(ids[0], "marketing")
        for i in ids:
            self.assertEqual(self.html.count(f'data-guide="{i}"'), 2, i)
            self.assertIn(f'data-pick="{i}"', self.html)
            self.assertRegex(self.html, rf'"{i}":"https://100xworkforce\.com/static/marketing/guides/[^"]+\.pdf"')

    def test_verified_numbers_are_on_the_page(self):
        for text in ("$80K", "$95K", "$172.5K", "$350K", "$175K", "$7/hr", "1,447 candidate questionnaires",
                     "568 of the 570"):
            self.assertIn(text, self.html, text)

    def test_current_nav_and_footer_are_kept(self):
        self.assertIn("since 2003", self.html)
        self.assertNotIn("since 2005", self.html.lower())
        self.assertIn("#f97316", self.html)          # orange Hiring Club pill
        self.assertIn('href="/hiring-club"', self.html)
        self.assertIn('href="/salary-guide" aria-current="page">2027 Salary Guide', self.html)

    def test_home_page_points_at_the_new_page(self):
        with open(os.path.join(site.BASE, "index.html"), encoding="utf-8") as f:
            home = f.read()
        self.assertIn('<a href="/salary-guide">2027 Salary Guide</a>', home)
        self.assertNotIn(">2026 Salary Guide<", home)
        self.assertIn("Delivering Top Talent Since 2003", home)
        self.assertIn("northpointvas.com", home)

    def test_sitemap_lists_the_clean_url_only(self):
        r = self.client.get("/sitemap.xml")
        self.addCleanup(r.close)
        xml = r.get_data(as_text=True)
        self.assertRegex(xml, r"<loc>[^<]+/salary-guide</loc>")
        self.assertNotIn("salary-guide.html", xml)


if __name__ == "__main__":
    unittest.main()
