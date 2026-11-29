"""The standalone hire-talent page and the safe card fields it shows."""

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
        self.assertIn('Clear Filters', html)
        self.assertNotIn('blind', html.lower())

    def test_aliases_redirect_to_the_clean_url(self):
        for path in ('/hire-talent.html?title=Controller', '/hire-talent/?title=Controller'):
            response = self.client.get(path)
            self.addCleanup(response.close)
            self.assertEqual(response.status_code, 301, path)
            self.assertTrue(response.headers['Location'].endswith('/hire-talent?title=Controller'), response.headers['Location'])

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
