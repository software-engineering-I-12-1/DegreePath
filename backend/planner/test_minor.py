from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from catalog.models import Course, CourseOffering, DegreeProgram, Requirement, RequirementCourse
from planner.loader import ProgramNotImported, load_snapshot
from planner.service import validate_entries
from profiles.models import Profile


def entries(*codes):
    return [{'term': 'Spring 2028', 'course_code': code} for code in codes]


class MinorRulesTests(TestCase):
    def setUp(self):
        patcher = patch('profiles.terms.today', return_value=date(2026, 10, 27))
        patcher.start()
        self.addCleanup(patcher.stop)

        user = get_user_model().objects.create_user('minor@example.com', 'password123')
        self.profile = Profile.objects.create(
            user=user, major='Computer Science', credit_limit=15, target_term='Spring 2028',
        )
        cs = Course.objects.create(code='CS 1000', title='Programming', credits=4)
        ma = Course.objects.create(code='MA 1000', title='Calculus', credits=4)
        for course in (cs, ma):
            CourseOffering.objects.create(course=course, season='Spring')

        self.major = DegreeProgram.objects.create(name='Computer Science', max_elective_pools_per_course=2)
        core = Requirement.objects.create(program=self.major, name='Core', type='required')
        RequirementCourse.objects.create(requirement=core, course=cs)

        self.minor = DegreeProgram.objects.create(name='Mathematics Minor', kind='minor')
        minor_core = Requirement.objects.create(program=self.minor, name='Minor core', type='required')
        RequirementCourse.objects.create(requirement=minor_core, course=ma)

    def set_minor(self, name='Mathematics Minor'):
        self.profile.minor = name
        self.profile.save()

    def test_major_only_snapshot_has_only_major_requirements(self):
        self.assertEqual([r.name for r in load_snapshot(self.profile).requirements], ['Core'])

    def test_snapshot_adds_minor_requirements_prefixed_with_the_program(self):
        self.set_minor()
        self.assertEqual(
            [r.name for r in load_snapshot(self.profile).requirements],
            ['Core', 'Mathematics Minor: Minor core'],
        )

    def test_pool_limit_uses_the_stricter_program(self):
        self.minor.max_elective_pools_per_course = 1
        self.minor.save()
        self.set_minor()
        self.assertEqual(load_snapshot(self.profile).max_pools_per_course, 1)

    def test_major_only_plan_is_valid_without_a_minor(self):
        self.assertEqual(validate_entries(self.profile, entries('CS 1000')), [])

    def test_plan_must_also_satisfy_the_minor(self):
        self.set_minor()
        self.assertTrue(validate_entries(self.profile, entries('CS 1000')))
        self.assertEqual(validate_entries(self.profile, entries('CS 1000', 'MA 1000')), [])

    def test_completed_minor_course_satisfies_the_minor(self):
        self.set_minor()
        self.profile.completed_courses = ['MA 1000']
        self.profile.save()
        self.assertEqual(validate_entries(self.profile, entries('CS 1000')), [])

    def test_minor_that_is_no_longer_imported_is_reported(self):
        self.set_minor()
        self.minor.delete()
        with self.assertRaises(ProgramNotImported):
            validate_entries(self.profile, entries('CS 1000'))

    def test_a_major_program_is_not_loaded_as_a_minor(self):
        self.set_minor('Computer Science')
        with self.assertRaises(ProgramNotImported):
            load_snapshot(self.profile)