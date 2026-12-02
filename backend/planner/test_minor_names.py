from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from catalog.models import Course, CourseOffering, DegreeProgram, Requirement, RequirementCourse
from planner.loader import load_snapshot
from planner.service import validate_entries
from plans.models import Plan
from profiles.models import Profile

TERM = 'Spring 2028'


def make_course(code):
    course = Course.objects.create(code=code, title=code, credits=4)
    CourseOffering.objects.create(course=course, season='Spring')
    return course


def make_requirement(program, name, kind, *courses, position=0, choose_n=None):
    requirement = Requirement.objects.create(
        program=program, name=name, type=kind, position=position, choose_n=choose_n,
    )
    for course in courses:
        RequirementCourse.objects.create(requirement=requirement, course=course)
    return requirement


class MinorNameTestCase(TestCase):
    def setUp(self):
        patcher = patch('profiles.terms.today', return_value=date(2026, 10, 27))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user = get_user_model().objects.create_user('names@example.com', 'password123')
        self.profile = Profile.objects.create(
            user=self.user, major='Computer Science', minor='Mathematics Minor',
            credit_limit=15, target_term=TERM,
        )
        self.major = DegreePath = DegreeProgram.objects.create(name='Computer Science')
        self.minor = DegreeProgram.objects.create(name='Mathematics Minor', kind='minor')

    def names(self):
        return [r.name for r in load_snapshot(self.profile).requirements]


class LongMinorPoolNameTests(MinorNameTestCase):
    def setUp(self):
        super().setUp()
        cs, ma, ma2 = make_course('CS 1000'), make_course('MA 1000'), make_course('MA 2000')
        make_requirement(self.major, 'Core', 'required', cs)
        make_requirement(self.minor, 'Minor core', 'required', ma)
        self.long_name = 'Elective pool ' + 'x' * 236  # 250 characters, valid as an imported rule name
        make_requirement(self.minor, self.long_name, 'pool', ma2, position=1, choose_n=1)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_combined_names_fit_the_save_limit_and_are_unique(self):
        names = self.names()
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(len(n) <= 255 for n in names), [len(n) for n in names])
        self.assertTrue(any(n.startswith('Mathematics Minor: Elective pool') for n in names))

    def test_two_long_names_that_truncate_to_the_same_text_stay_distinct(self):
        make_requirement(self.minor, self.long_name + 'A', 'pool', Course.objects.get(code='MA 2000'),
                         position=2, choose_n=1)
        names = self.names()
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(len(n) <= 255 for n in names))

    def test_a_long_minor_pool_can_be_allocated_and_saved(self):
        pool = next(n for n in self.names() if n.startswith('Mathematics Minor: Elective pool'))
        entries = [
            {'term': TERM, 'course_code': 'CS 1000'},
            {'term': TERM, 'course_code': 'MA 1000'},
            {'term': TERM, 'course_code': 'MA 2000', 'counted_for': pool},
        ]
        self.assertEqual(validate_entries(self.profile, entries), [])

        response = self.client.post('/api/plans/', {'name': 'With minor pool', 'entries': entries}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        saved = Plan.objects.get(pk=response.data['id'])
        self.assertIn(pool, [e.get('counted_for') for e in saved.entries])
        self.assertEqual(self.client.get(f'/api/plans/{saved.id}/').status_code, 200)


class MinorPoolNameCollisionTests(MinorNameTestCase):
    def setUp(self):
        super().setUp()
        cs2, ma2 = make_course('CS 2000'), make_course('MA 2000')
        # The major already owns a pool called "Mathematics Minor: Electives"; the minor's own pool is "Electives".
        make_requirement(self.major, 'Mathematics Minor: Electives', 'pool', cs2, choose_n=1)
        make_requirement(self.minor, 'Electives', 'pool', ma2, choose_n=1)

    def pools(self):
        requirements = load_snapshot(self.profile).requirements
        major_pool = next(r.name for r in requirements if r.courses == ('CS 2000',))
        minor_pool = next(r.name for r in requirements if r.courses == ('MA 2000',))
        return major_pool, minor_pool

    def test_names_are_disjoint(self):
        major_pool, minor_pool = self.pools()
        self.assertEqual(major_pool, 'Mathematics Minor: Electives')  # the major's name is never renamed
        self.assertNotEqual(major_pool, minor_pool)
        self.assertEqual(len(self.names()), len(set(self.names())))

    def test_both_rules_are_enforced(self):
        major_pool, minor_pool = self.pools()
        major_only = [{'term': TERM, 'course_code': 'CS 2000', 'counted_for': major_pool}]
        minor_only = [{'term': TERM, 'course_code': 'MA 2000', 'counted_for': minor_pool}]
        both = major_only + minor_only

        self.assertTrue(validate_entries(self.profile, major_only), 'minor pool unmet should be reported')
        self.assertTrue(validate_entries(self.profile, minor_only), 'major pool unmet should be reported')
        self.assertEqual(validate_entries(self.profile, both), [])

    def test_a_course_cannot_be_counted_for_the_other_programs_pool(self):
        major_pool, _ = self.pools()
        wrong = [
            {'term': TERM, 'course_code': 'CS 2000', 'counted_for': major_pool},
            {'term': TERM, 'course_code': 'MA 2000', 'counted_for': major_pool},
        ]
        self.assertTrue(validate_entries(self.profile, wrong))