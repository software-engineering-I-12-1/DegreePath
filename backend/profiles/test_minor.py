from datetime import date
from unittest.mock import patch

from catalog.models import DegreeProgram
from rest_framework.test import APITestCase

ME = '/api/profiles/me/'
BASE = {
    'major': 'Computer Science (BS)',
    'credit_limit': 15,
    'target_term': 'Spring 2028',
    'completed_courses': [],
}


def fields(res):
    return {d['field'] for d in res.json()['error']['details']}


class MinorProfileTests(APITestCase):
    def setUp(self):
        patcher = patch('profiles.terms.today', return_value=date(2026, 10, 27))
        patcher.start()
        self.addCleanup(patcher.stop)
        DegreeProgram.objects.create(name='Mathematics Minor', kind='minor')
        DegreeProgram.objects.create(name='Computer Science', kind='major')
        res = self.client.post('/api/auth/register/', {'email': 'a@nyu.edu', 'password': 'password123'}, format='json')
        self.assertEqual(res.status_code, 201)

    def put(self, **changes):
        return self.client.put(ME, {**BASE, **changes}, format='json')

    def test_major_only_profile_still_works(self):
        res = self.put()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['minor'], '')
        self.assertTrue(res.json()['ready'])

    def test_minor_is_saved_and_returned(self):
        self.assertEqual(self.put(minor='Mathematics Minor').json()['minor'], 'Mathematics Minor')
        self.assertEqual(self.client.get(ME).json()['minor'], 'Mathematics Minor')

    def test_minor_matching_is_case_insensitive_and_canonical(self):
        self.assertEqual(self.put(minor='  mathematics minor ').json()['minor'], 'Mathematics Minor')

    def test_omitting_minor_keeps_the_existing_one(self):
        self.put(minor='Mathematics Minor')
        res = self.client.put(ME, {**BASE, 'credit_limit': 12}, format='json')  # no "minor" key
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['minor'], 'Mathematics Minor')

    def test_null_or_empty_minor_clears_it(self):
        for value in (None, ''):
            self.put(minor='Mathematics Minor')
            self.assertEqual(self.put(minor=value).json()['minor'], '', value)

    def test_unknown_minor_rejected_and_profile_unchanged(self):
        self.put(minor='Mathematics Minor')
        res = self.put(minor='Underwater Basket Weaving', credit_limit=12)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(fields(res), {'minor'})
        data = self.client.get(ME).json()
        self.assertEqual((data['minor'], data['credit_limit']), ('Mathematics Minor', 15))

    def test_a_major_program_cannot_be_used_as_a_minor(self):
        res = self.put(minor='Computer Science')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(fields(res), {'minor'})

    def test_minor_must_differ_from_major(self):
        DegreeProgram.objects.create(name='Computer Science (BS)', kind='minor')
        res = self.put(minor='Computer Science (BS)')
        self.assertEqual(res.status_code, 400)
        self.assertIn('different', res.json()['error']['details'][0]['message'])

    def test_non_string_minor_rejected(self):
        self.assertEqual(self.put(minor=5).status_code, 400)

    def test_profile_version_bumps_only_when_the_minor_changes(self):
        self.assertEqual(self.put().json()['profile_version'], 2)
        self.assertEqual(self.put(minor='Mathematics Minor').json()['profile_version'], 3)
        self.assertEqual(self.put(minor='Mathematics Minor').json()['profile_version'], 3)
        self.assertEqual(self.put(minor=None).json()['profile_version'], 4)

    def test_options_list_imported_minors_only(self):
        self.assertEqual(self.client.get('/api/profiles/options/').json()['minors'], ['Mathematics Minor'])