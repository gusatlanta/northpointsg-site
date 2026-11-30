"""The standalone hire-talent page and the safe card fields it shows."""

import os
import unittest
from unittest import mock

import app as site

_SAMPLE = """
<script>
const SEEKER_EXTRAS = {"current_company": "Milner Inc.", "candidate_name": "Jane Doe",
  "work_history": [
    {"title": "Senior Accountant", "company": "Secret Co"},
    {"title": "Staff Accountant", "company": "Other Co"},
    {"title": "Senior Accountant", "company": "Dup"}
  ],
  "education": [
    {"school_name": "Secret University", "degrees": ["M.B.A."], "school": "Secret University"},
    {"school_name": "State College", "degrees": ["Bachelor of Science"]}
  ]}
</script>
"""


class HireTalentPageTest(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()
        site._CARD_CACHE.clear()

    def test_clean_url_serves_the_page(self):
        response = self.client.get('/hire-talent')
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('Discover Your Next Hire', html)
        self.assertIn('Explore our talent network. Enter a job title to begin.', html)
        self.assertIn('Preview candidates', html)
        self.assertIn('Book consultation', html)
        self.assertIn('href="/#contact"', html)
        self.assertIn('678-777-5627', html)
        self.assertIn('Need immediate help?', html)
        self.assertIn('action="/hire-talent/results"', html)
        self.assertNotIn('blind', html.lower())

    def test_aliases_redirect_to_the_clean_url(self):
        for path in ('/hire-talent.html?title=Controller', '/hire-talent/?title=Controller'):
            response = self.client.get(path)
            self.addCleanup(response.close)
            self.assertEqual(response.status_code, 301, path)
            self.assertTrue(response.headers['Location'].endswith('/hire-talent?title=Controller'), response.headers['Location'])

    def test_start_page_with_a_title_opens_the_results(self):
        response = self.client.get('/hire-talent?title=Marketing%20Manager')
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers['Location'].endswith('/hire-talent/results?title=Marketing%20Manager'),
                        response.headers['Location'])

    def test_results_page_is_served(self):
        response = self.client.get('/hire-talent/results?title=Marketing%20Manager')
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('id="rsTitle"', html)
        self.assertIn('id="htProgress"', html)
        self.assertIn('id="htCount"', html)
        self.assertIn('Let’s talk about your shortlist', html)
        self.assertIn('Choose up to five profiles', html)
        self.assertIn('href="#get-started"', html)
        self.assertIn('id="getStartedForm"', html)
        self.assertIn('678-777-5627', html)
        self.assertIn('Clear Filters', html)
        for pill in ('loc', 'skills', 'edu', 'years'):
            self.assertIn(f'data-name="{pill}"', html)
        self.assertIn('/js/human-check.js', html)
        self.assertIn('/js/np-pages.js', html)
        self.assertIn('/js/hire-talent.js', html)
        self.assertIn('noindex', html)
        self.assertNotIn('blind', html.lower())
        self.assertNotIn('lunch', html.lower())

    def test_results_aliases_redirect_to_the_clean_url(self):
        for path in ('/hire-talent-results.html?title=Sales%20Manager', '/hire-talent/results/?title=Sales%20Manager'):
            response = self.client.get(path)
            self.addCleanup(response.close)
            self.assertEqual(response.status_code, 301, path)
            self.assertTrue(response.headers['Location'].endswith('/hire-talent/results?title=Sales%20Manager'),
                            response.headers['Location'])

    def test_search_reads_sales_marketing_and_hr_titles(self):
        with open(os.path.join(site.BASE, 'js', 'hire-talent.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn("FIELD = 'exec'", js)
        self.assertIn("field: FIELD", js)                     # the page loader
        self.assertIn("'?field=' + FIELD + '&per=20", js)     # the suggestions fallback
        self.assertIn("'&field=' + FIELD", js)                # the search-titles call
        self.assertNotIn('af=1', js)                          # Staff Financial's accounting-only flag
        self.assertNotIn("af: ", js)
        self.assertNotIn('metro=', js)
        self.assertIn('toLocaleString', js)                   # comma counts

    def test_every_nav_has_hire_talent(self):
        for root, dirs, files in os.walk(site.BASE):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('__pycache__', 'tests')]
            for name in files:
                if not name.endswith('.html'):
                    continue
                with open(os.path.join(root, name), encoding='utf-8') as f:
                    html = f.read()
                nav = html[html.index('class="nav-links"'):html.index('</ul>', html.index('class="nav-links"'))]
                mob = html[html.index('id="mobNav"'):]
                self.assertIn('<li><a href="/hire-talent">Hire Talent</a></li>', nav, name)
                self.assertIn('<a href="/hire-talent">Hire Talent</a>', mob[:600], name)

    def test_home_find_talent_leaves_the_page(self):
        response = self.client.get('/')
        self.addCleanup(response.close)
        html = response.get_data(as_text=True)
        self.assertIn('href="/hire-talent"', html)
        self.assertNotIn('href="#find-talent"', html)
        self.assertNotIn('href="#talent"', html)
        self.assertNotIn('href="#talent-results"', html)
        self.assertNotIn('id="find-talent"', html)
        self.assertNotIn('id="npq"', html)
        self.assertNotIn('id="heroFilters"', html)
        self.assertIn('Request talent', html)
        self.assertIn('href="#contact"', html)

    def test_sitemap_lists_the_clean_url(self):
        response = self.client.get('/sitemap.xml')
        self.addCleanup(response.close)
        xml = response.get_data(as_text=True)
        self.assertIn('/hire-talent<', xml)
        self.assertNotIn('hire-talent.html', xml)
        self.assertNotIn('hire-talent-results', xml)
        self.assertNotIn('hire-talent/results', xml)

    def test_card_fields_drop_names_employers_and_schools(self):
        card = site._card_from_html(_SAMPLE)
        self.assertEqual(card['past_titles'], ['Senior Accountant', 'Staff Accountant'])
        self.assertEqual(card['education'], 'MBA')
        self.assertEqual(card['education_key'], 'mba')
        blob = str(card)
        self.assertNotIn('Milner', blob)
        self.assertNotIn('Jane', blob)
        self.assertNotIn('Secret', blob)
        self.assertNotIn('State College', blob)

    def test_lowercase_titles_are_capitalized(self):
        html = 'const SEEKER_EXTRAS = {"work_history":[{"title":"accounting manager"},{"title":"Senior Accountant"}]}'
        card = site._card_from_html(html)
        self.assertEqual(card['past_titles'], ['Accounting Manager', 'Senior Accountant'])

    def test_degree_labels(self):
        cases = [
            ([{"degrees": ["Bachelor of Science"]}], 'Bachelors', 'bachelor'),
            ([{"degrees": ["B.S."]}], 'Bachelors', 'bachelor'),
            ([{"degrees": ["Master of Science"]}], 'Masters', 'master'),
            ([{"degrees": ["M.S."]}], 'Masters', 'master'),
            ([{"degrees": ["J.D."]}], 'JD', 'jd'),
            ([{"degrees": ["Ph.D."]}], 'Doctorate', 'doctor'),
            ([{"degrees": ["Associate of Arts"]}], 'Associates', 'assoc'),
            ([{"degrees": ["High School Diploma"]}], 'High school', 'hs'),
            ([], '', ''),
        ]
        for education, label, key in cases:
            got_label, got_key = site._best_education(education)
            self.assertEqual((got_label, got_key), (label, key), education)

    def test_cards_endpoint_limits_ids_and_hides_private_fields(self):
        def fake_html(cid):
            return _SAMPLE

        with mock.patch.object(site, '_fetch_resume_html', side_effect=fake_html):
            response = self.client.get('/api/hire-talent/cards?ids=10,nope,11,12,13,14,15,16,17,18,19')
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        data = response.get_json()
        self.assertEqual([c['id'] for c in data['cards']], [10, 11, 12, 13, 14, 15, 16, 17, 18])
        self.assertNotIn('Milner', body)
        self.assertNotIn('Jane', body)
        self.assertNotIn('Secret University', body)
        self.assertIn('Staff Accountant', body)


if __name__ == '__main__':
    unittest.main()
