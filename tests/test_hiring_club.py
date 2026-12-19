"""HIRING_CLUB_CHECK_v1: the Hiring Club pricing page and 3-minute hiring check at /hiring-club."""

import os
import re
import unittest

import app as site

_PAGES_WITH_CLUB_LINK = ('index.html', 'hire-talent.html', 'hire-talent-results.html', 'hiring-club.html')


def _read(rel):
    with open(os.path.join(site.BASE, rel), encoding='utf-8') as f:
        return f.read()


class HiringClubPageTest(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()

    def _get(self, path):
        response = self.client.get(path)
        self.addCleanup(response.close)
        return response

    def test_clean_url_serves_the_page(self):
        response = self._get('/hiring-club')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'text/html')
        html = response.get_data(as_text=True)
        self.assertIn('<link rel="canonical" href="https://www.northpointsearchgroup.com/hiring-club">', html)
        self.assertIn('/css/hiring-club.css', html)
        self.assertIn('/js/human-check.js', html)
        self.assertIn('/js/hiring-club.js', html)
        self.assertIn('id="chkForm"', html)
        self.assertIn('Hiring in Atlanta? See matched candidates today. Have one working next week.', html)
        self.assertIn('Start Your 14-Day Free Trial (No Card Needed)', html)
        self.assertIn('https://100xrecruiting.com/hiring-club/join', html)
        self.assertNotIn('skool.com', html.lower())

    def test_aliases_redirect_to_the_clean_url(self):
        for path in ('/hiring-club.html?utm_source=x', '/hiring-club/?utm_source=x'):
            response = self._get(path)
            self.assertEqual(response.status_code, 301, path)
            self.assertTrue(response.headers['Location'].endswith('/hiring-club?utm_source=x'), response.headers['Location'])

    def test_sitemap_lists_the_clean_url_only(self):
        xml = self._get('/sitemap.xml').get_data(as_text=True)
        self.assertIn('/hiring-club</loc>', xml)
        self.assertNotIn('hiring-club.html', xml)

    def test_published_prices(self):
        html = _read('hiring-club.html')
        js = _read('js/hiring-club.js')
        for text in ('Hiring Club members pay 20% of first-year salary. Everyone else pays 25%.',
                     'Member placement fee, 20% instead of 25%, on a $70,000 hire',
                     'Pay rate × 1.5', '60-day replacement guarantee',
                     '$0</b>conversion fee after 1,000 hours',
                     'Total value:', '$8,387',
                     'Your price:', '$99 a month, or $990 a year (2 months free)',
                     'Always-On Recruiting with our AI Recruiting Agent'):
            self.assertIn(text, html)
        self.assertNotIn('$399.99', html)
        self.assertIn('href="https://100xrecruiting.com/hiring-club?b=northpoint">See everything members get', html)
        self.assertNotIn('$49.99', html)
        self.assertNotIn('$399.99', js)
        self.assertNotIn('$49.99', js)
        self.assertIn('const MONTHLY = 99, DUES = 990, MEM = 0.20, STD = 0.25, MULT = 1.5', js)

    def test_club_copy_rules(self):
        # OFFER_COACH_v1 (Gus 12-19): one primary trial CTA, native checkout, approved offer copy.
        html = _read('hiring-club.html')
        js = _read('js/hiring-club.js')
        offer = html.split('id="hcOffer"', 1)[1].split('id="hcPricing"', 1)[0]
        self.assertIn('Hiring in Atlanta? See matched candidates today. Have one working next week.', offer)
        self.assertIn('Start a temp through our back office at 1.5x pay rate with zero conversion fee after 1,000 hours, or hire direct at 20% instead of 25%. Our recruiters have been talking to candidates since 2003.', offer)
        self.assertIn('$99 a month, or $990 a year (2 months free). 100% of your membership fees come off your first Direct Hire fee.', offer)
        self.assertIn('$30/hr temp bills at $45/hr (1.5x) instead of $51/hr (typical 70% markup). Save $240 a week, and pay $0 conversion fee after 1,000 hours.', offer)
        self.assertIn('20% instead of 25%. Save $3,500 on one $70,000 hire, plus your Club fees credited back.', offer)
        self.assertEqual(offer.count('class="btn btn-go"'), 1)
        self.assertIn('href="https://100xrecruiting.com/hiring-club/join">Start Your 14-Day Free Trial (No Card Needed)</a>', html)
        self.assertNotIn('Join from $99 a month', html)
        self.assertNotIn('>Join the Club</a>', html)
        self.assertNotIn('Take the 3-minute hiring check <span', html)
        self.assertNotIn('Talk to a recruiting manager', offer)
        self.assertNotIn('ask to join', html.lower())
        self.assertNotIn('ask to join', js.lower())
        self.assertIn('14-day free trial. No card needed.', html)
        self.assertIn('$("#join").innerHTML', js)
        self.assertIn('https://100xrecruiting.com/hiring-club/join', html)
        self.assertNotIn('skool.com', html.lower())
        self.assertNotIn('Direct placement', html)
        self.assertNotIn('Direct placement', js)
        self.assertNotIn('since 2005', html)
        self.assertIn('since 2003', html)
        self.assertNotRegex(html.lower(), r'30[- ]second')
        self.assertNotIn('guaranteed', html.lower())

    def test_no_outside_names(self):
        # Gus: make it for NorthPoint Search Group, no mention of the firm or person it was modeled on.
        for rel in ('hiring-club.html', 'js/hiring-club.js', 'css/hiring-club.css'):
            text = _read(rel).lower()
            for word in ('cindi', 'innovative', 'outsourcing', 'calendly', 'lunch', 'mockup'):
                self.assertNotIn(word, text, f'{word} in {rel}')

    def test_one_club_name(self):
        # CLUB_ONE_NAME (Gus 12-03: "ITS THE 100X HIRING CLUB"): every brand door is the 100X Hiring Club.
        # NorthPoint keeps its own pricing, but the club is never "the NorthPoint (Search Group) Hiring Club".
        for rel in ('hiring-club.html', 'index.html', 'js/hiring-club.js'):
            self.assertNotRegex(_read(rel), r'(?i)northpoint(\s+search\s+group)?\s+hiring\s+club', rel)
        self.assertIn('<h3>Join the 100X Hiring Club</h3>', _read('hiring-club.html'))

    def test_answers_go_to_the_100x_inquiry_endpoint(self):
        js = _read('js/hiring-club.js')
        self.assertIn('https://100xrecruiting.com/api/public/inquiry', js)
        self.assertIn('inquiry_type: "hiring-check"', js)
        self.assertIn('source: "northpointsearchgroup.com" + location.pathname', js)
        self.assertIn('cf_turnstile_response', js)
        self.assertIn('hp_website', js)
        self.assertIn('HumanCheck.attach(form', js)
        self.assertIn('HumanCheck.blocked(form)', js)
        self.assertIn('HumanCheck.refused(form, data)', js)
        # 100X drops notes with these as spam, so the summary we build must never add them.
        self.assertNotRegex(js, r'>>>|<<<|graph\.org')

    def test_home_page_has_the_salary_slider(self):
        # HOME_FEE_SLIDER_v1 (Gus 12-04): the same slider on the home page, run by the same script.
        html = self._get('/').get_data(as_text=True)
        self.assertIn('id="pricing"', html)
        self.assertIn('<input type="range" id="sal" min="30000" max="200000" step="1000" value="70000">', html)
        for el in ('salOut', 'feeMem', 'feeStd', 'barMem', 'barStd', 'calcHires', 'answer', 'answerSub', 'tempLine', 'execLine'):
            self.assertEqual(html.count(f'id="{el}"'), 1, el)
        self.assertIn('Hiring in Atlanta? See matched candidates today. Have one working next week.', html)
        self.assertIn('/css/hiring-club.css?v=4', html)
        self.assertIn('/js/hiring-club.js?v=8', html)
        self.assertIn('Start Your 14-Day Free Trial (No Card Needed)', html)
        self.assertIn('The Hiring Club is $99 a month, or $990 a year (2 months free).', html)
        self.assertNotIn('Take the 3-minute hiring check', html)
        self.assertNotIn('See all three ways to hire', html)
        self.assertNotIn('Get my hiring check', html)
        self.assertIn('https://100xrecruiting.com/hiring-club/join', html)
        self.assertEqual(html.count('data-carry'), 0)
        self.assertNotIn('ask to join', html.lower())
        self.assertNotIn('id="chkForm"', html)

    def test_slider_runs_without_the_hiring_check(self):
        # The home page has no hiring check, so the script must not stop before the slider is painted,
        # and it carries the salary and hires to /hiring-club, which reads them back.
        js = _read('js/hiring-club.js')
        self.assertIn('if (!$("#sal")) return;', js)
        self.assertNotIn('if (!$("#sal") || !$("#chkForm")) return;', js)
        self.assertLess(js.index('paintCalc();\n'), js.index('if (!$("#chkForm")) return;'))
        self.assertIn('`/hiring-club?sal=${s}&h=${calcHires}#check`', js)
        self.assertIn('new URLSearchParams(location.search)', js)

    def test_both_pages_load_the_same_versions(self):
        for rel in ('index.html', 'hiring-club.html'):
            html = _read(rel)
            self.assertIn('/css/hiring-club.css?v=4', html, rel)
            self.assertIn('/js/hiring-club.js?v=8', html, rel)

    def test_value_stack_and_no_old_offer(self):
        # Gus 12-06: exact stack dollars, the Dec 31 line, and none of the retired offer language.
        banned_price = "249" + ".99"
        banned_phrase = "founding" + " member"
        rows = (
            ('First Look at Our Candidates (live candidate stream, today\'s top candidate, Candidate Alerts)', '$1,680'),
            ('Member placement fee, 20% instead of 25%, on a $70,000 hire', '$3,500'),
            ('Recruiter Office Hours, Tuesdays and Thursdays, 10:30 AM ET', '$1,200'),
            ('Market News, salary benchmarks, and your org chart with BLS stats', '$499'),
            ('Candidate Screener', '$1,188'),
            ('100X Chrome extension', '$240'),
            ('Always-On Recruiting with our AI Recruiting Agent', '$80'),
        )
        html = _read('hiring-club.html')
        for label, amount in rows:
            self.assertIn(label, html)
            self.assertIn(amount, html)
        self.assertNotIn('Scout', html)
        self.assertNotIn('Scout', _read('js/hiring-club.js'))
        root = site.BASE
        hits = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in ('.git', '__pycache__')]
            for name in filenames:
                if os.path.splitext(name)[1].lower() not in ('.html', '.js', '.css', '.py', '.txt', '.md'):
                    continue
                path = os.path.join(dirpath, name)
                with open(path, encoding='utf-8') as fh:
                    text = fh.read()
                if banned_phrase in text.lower() or banned_price in text:
                    hits.append(os.path.relpath(path, root))
        self.assertEqual(hits, [])

    def test_site_links_open_the_page(self):
        for rel in _PAGES_WITH_CLUB_LINK:
            html = _read(rel)
            self.assertEqual(len(re.findall(r'href="/hiring-club">Hiring Club</a>', html)), 3, rel)
            self.assertNotIn('join?b=northpoint">Hiring Club</a>', html, rel)


if __name__ == '__main__':
    unittest.main()
