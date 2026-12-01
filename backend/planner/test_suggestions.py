"""Plain-language fixes for infeasible plans (US-15). Pure planner tests, no database."""

import time
import unittest
from unittest.mock import patch

from . import conflicts
from .engine import PlannerTimeout
from .explainer import explain
from .fixtures import course, required, snapshot
from .snapshot import Term
from .suggestions import suggest


def verified_changes(suggestions):
    return [s.changes for s in suggestions if s.kind == 'verified']


def run(snap, conflict_list, **kwargs):
    return suggest(snap, conflict_list, deadline=kwargs.pop('deadline', time.monotonic() + 28), **kwargs)


class VerifiedProfileFixes(unittest.TestCase):
    def test_credit_limit_gets_the_smallest_limit_that_has_a_plan(self):      # US-15 AC1
        # Two terms, 4 credits each, so a limit of 4 fits one course per term. Three required
        # courses need 8 credits in one term, so the smallest limit with a plan is 8.
        snap = snapshot(course('A-UY 1001'), course('B-UY 1002'), course('C-UY 1003'),
                        requirements=(required('Core', 'A-UY 1001', 'B-UY 1002', 'C-UY 1003'),),
                        credit_limit=4, first=Term('Fall', 2026), target=Term('Spring', 2027))
        conflict_set = explain(snap, deadline=time.monotonic() + 28).conflicts
        self.assertIn('profile.credit_limit', {c.ref for c in conflict_set})

        found = verified_changes(run(snap, conflict_set))
        self.assertIn({'credit_limit': 8}, found)
        self.assertIn({'target_term': 'Fall 2027'}, found)   # a third term also works, with the cap still 4

    def test_target_term_gets_the_earliest_term_that_has_a_plan(self):       # US-15 AC1
        # B needs A in an earlier term and is offered only in Spring. Fall 2026 is too early.
        snap = snapshot(course('A-UY 1001', offered=('Fall',)),
                        course('B-UY 1002', offered=('Spring',), prereqs=(('A-UY 1001',),)),
                        requirements=(required('Core', 'B-UY 1002'),),
                        credit_limit=16, first=Term('Fall', 2026), target=Term('Fall', 2026))
        conflict_set = explain(snap, deadline=time.monotonic() + 28).conflicts
        self.assertIn('profile.target_term', {c.ref for c in conflict_set})

        suggestions = run(snap, conflict_set)
        self.assertEqual(verified_changes(suggestions), [{'target_term': 'Spring 2027'}])
        verified = [s for s in suggestions if s.kind == 'verified'][0]
        self.assertEqual(verified.refs, ('profile.target_term',))
        self.assertIn('Spring 2027', verified.message)

    def test_a_fix_that_does_not_help_is_not_verified(self):                 # US-15 AC2
        # A manual-review course can never be planned, so no credit limit helps.
        snap = snapshot(course('X-UY 3001', manual_review=True),
                        requirements=(required('Core', 'X-UY 3001'),),
                        credit_limit=4, first=Term('Fall', 2026), target=Term('Spring', 2027))
        suggestions = run(snap, [conflicts.credit_cap(snap)])

        self.assertEqual(len(suggestions), 1)
        self.assertEqual(suggestions[0].kind, 'suggested')
        self.assertIsNone(suggestions[0].changes)
        self.assertIn('even at 24', suggestions[0].message)

    def test_running_out_of_time_reports_nothing_as_verified(self):          # NFR-3, DR-8
        snap = snapshot(course('A-UY 1001', offered=('Fall',)),
                        course('B-UY 1002', offered=('Spring',), prereqs=(('A-UY 1001',),)),
                        requirements=(required('Core', 'B-UY 1002'),),
                        credit_limit=16, first=Term('Fall', 2026), target=Term('Fall', 2026))
        conflict_set = explain(snap, deadline=time.monotonic() + 28).conflicts

        suggestions = run(snap, conflict_set, deadline=0.0, clock=lambda: 1.0)
        self.assertEqual(verified_changes(suggestions), [])
        self.assertTrue(any('ran out of time' in s.message for s in suggestions))

    def test_solver_timeout_during_a_check_reports_nothing_as_verified(self):
        snap = snapshot(course('A-UY 1001', offered=('Fall',)),
                        course('B-UY 1002', offered=('Spring',), prereqs=(('A-UY 1001',),)),
                        requirements=(required('Core', 'B-UY 1002'),),
                        credit_limit=16, first=Term('Fall', 2026), target=Term('Fall', 2026))
        conflict_set = explain(snap, deadline=time.monotonic() + 28).conflicts

        with patch('planner.suggestions.generate', return_value=PlannerTimeout()):
            suggestions = run(snap, conflict_set)
        self.assertEqual(verified_changes(suggestions), [])


class PlainLanguageHints(unittest.TestCase):
    def test_non_profile_conflicts_get_hints_and_no_changes(self):           # US-15 AC1
        snap = snapshot(course('X-UY 3001', manual_review=True),
                        requirements=(required('Core', 'X-UY 3001'),),
                        credit_limit=16, first=Term('Fall', 2026), target=Term('Spring', 2027))
        conflict_set = explain(snap, deadline=time.monotonic() + 28).conflicts
        self.assertEqual({c.type for c in conflict_set}, {'MANUAL_REVIEW', 'REQUIRED_COURSE'})

        suggestions = run(snap, conflict_set)
        self.assertEqual(len(suggestions), 2)
        self.assertTrue(all(s.kind == 'suggested' and s.changes is None for s in suggestions))
        self.assertTrue(all(s.message and s.refs for s in suggestions))
        self.assertTrue(any('instructor permission' in s.message for s in suggestions))

    def test_no_conflicts_no_suggestions(self):
        snap = snapshot(course('A-UY 1001'), requirements=(required('Core', 'A-UY 1001'),))
        self.assertEqual(run(snap, []), [])

    def test_verified_suggestions_come_first(self):
        snap = snapshot(course('A-UY 1001', offered=('Fall',)),
                        course('B-UY 1002', offered=('Spring',), prereqs=(('A-UY 1001',),)),
                        requirements=(required('Core', 'B-UY 1002'),),
                        credit_limit=16, first=Term('Fall', 2026), target=Term('Fall', 2026))
        conflict_set = explain(snap, deadline=time.monotonic() + 28).conflicts

        kinds = [s.kind for s in run(snap, conflict_set)]
        self.assertEqual(kinds, sorted(kinds, key=lambda k: k != 'verified'))
        self.assertEqual(kinds[0], 'verified')
