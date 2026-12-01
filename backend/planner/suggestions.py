"""
Plain-language fixes for infeasible plans (US-15, issue #35; builds on US-12).

suggest() takes the conflict set from explainer.explain() and returns two kinds of suggestion:

- verified: a change to one of the student's own profile fields (credit limit or target term)
  that the generator confirms gives a valid plan. Only these carry `changes`, which the
  frontend can apply to the profile.
- suggested: a plain-language hint about a conflict the student cannot fix with one profile
  field (a prerequisite, a required course, instructor permission...). Nothing here is checked
  by the generator, and `changes` is always None.

Each verified change is checked by running the same generator as plan generation on a copy of
the snapshot with that one field changed. A larger credit limit or a later target term never
removes a plan, so the smallest value that works is found by binary search. Every check shares
the request deadline (design DR-8). If the time runs out, nothing unchecked is reported as
verified.

Nothing here logs course codes (NFR-5).
"""

import logging
import time
from dataclasses import dataclass, replace
from typing import Optional

from .engine import GENERATION_LIMITS, PlannerBug, PlannerTimeout, SolverLimits, ValidPlan, generate
from .explainer import relevant_courses
from .snapshot import Term

logger = logging.getLogger(__name__)

MAX_CREDIT_LIMIT = 24  # profiles.validators: credit limits are 1..24


@dataclass(frozen=True)
class Suggestion:
    kind: str                       # 'verified' or 'suggested'
    refs: tuple                     # conflict refs this suggestion addresses
    message: str
    changes: Optional[dict] = None  # profile fields to set; verified suggestions only

    def as_dict(self):
        return {'kind': self.kind, 'refs': list(self.refs), 'message': self.message, 'changes': self.changes}


class _Probe:
    """Generator checks against one shared deadline. `complete` turns False once a check could not finish."""

    def __init__(self, deadline, clock):
        self.deadline = deadline
        self.clock = clock
        self.complete = True

    def feasible(self, snapshot):
        """True or False, or None when the check could not finish (out of time, or the solver gave up)."""
        remaining = self.deadline - self.clock()
        if remaining <= 0:
            self.complete = False
            return None
        limits = SolverLimits(
            wall_seconds=min(GENERATION_LIMITS.wall_seconds, remaining),
            deterministic_seconds=GENERATION_LIMITS.deterministic_seconds,
        )
        try:
            result = generate(snapshot, limits=limits)
        except PlannerBug:
            logger.error('Fix check produced an invalid plan and was skipped')
            self.complete = False
            return None
        if isinstance(result, PlannerTimeout):
            self.complete = False
            return None
        return isinstance(result, ValidPlan)


def _least_feasible(probe, options, with_value):
    """
    The smallest option whose snapshot has a valid plan. Returns ('found', value), ('none', None)
    when even the largest option has no plan, or ('unknown', None) when a check could not finish.
    Options are ascending and a looser setting never removes a plan, so binary search works.
    """
    if not options:
        return 'none', None
    top = probe.feasible(with_value(options[-1]))
    if top is None:
        return 'unknown', None
    if top is False:
        return 'none', None
    lo, hi = 0, len(options) - 1           # options[hi] is always one that has been checked
    while lo < hi:
        mid = (lo + hi) // 2
        ok = probe.feasible(with_value(options[mid]))
        if ok is None:
            break                          # out of time: keep the verified option we already have
        if ok:
            hi = mid
        else:
            lo = mid + 1
    return 'found', options[hi]


def _credit_suggestion(snapshot, probe, refs):
    current = snapshot.credit_limit
    options = list(range(current + 1, MAX_CREDIT_LIMIT + 1))
    if not options:
        return Suggestion('suggested', refs,
                          f'Your credit limit is already at the maximum of {MAX_CREDIT_LIMIT} credits per term, '
                          'so it cannot be raised. The other conflicts below need changes.')
    status, value = _least_feasible(probe, options, lambda v: replace(snapshot, credit_limit=v))
    if status == 'found':
        return Suggestion('verified', refs,
                          f'Raise your credit limit from {current} to {value} credits per term. '
                          'A valid plan exists with this change.',
                          {'credit_limit': value})
    if status == 'unknown':
        return Suggestion('suggested', refs,
                          'Planning ran out of time before a higher credit limit could be checked.')
    return Suggestion('suggested', refs,
                      f'Raising your credit limit alone does not make a plan possible, even at '
                      f'{MAX_CREDIT_LIMIT} credits per term. The other conflicts below need changes too.')


def _target_suggestion(snapshot, probe, refs):
    current = snapshot.target_term
    options = _later_terms(snapshot)
    if not options:
        return Suggestion('suggested', refs,
                          f'Moving your target term past {current} does not make a plan possible on its own.')
    status, value = _least_feasible(probe, options, lambda t: replace(snapshot, target_term=t))
    if status == 'found':
        return Suggestion('verified', refs,
                          f'Move your target graduation term from {current} to {value}. '
                          'A valid plan exists with this change.',
                          {'target_term': str(value)})
    if status == 'unknown':
        return Suggestion('suggested', refs,
                          'Planning ran out of time before a later target term could be checked.')
    return Suggestion('suggested', refs,
                      f'A later target term alone does not make a plan possible (checked through {options[-1]}). '
                      'The other conflicts below need changes too.')


def _later_terms(snapshot):
    # Same window as explainer.explanation_terms: long enough for any plan to fit.
    last = max(snapshot.target_term.index, snapshot.first_term.index + 2 * len(relevant_courses(snapshot)) + 1)
    return [Term.from_index(i) for i in range(snapshot.target_term.index + 1, last + 1)]


def _hint(conflict):
    text = conflict.text
    if conflict.type == 'PREREQ':
        message = (f'{text}. If you have already completed one of these courses, add it to your completed '
                   'courses. Otherwise, plan it in an earlier term.')
    elif conflict.type == 'COREQ':
        message = (f'{text}. Both courses share one term, so that term needs room for both. '
                   'A higher credit limit can help.')
    elif conflict.type == 'OFFERING':
        message = f'{text}. A later target term may include a term when it is offered.'
    elif conflict.type == 'REQUIRED_COURSE':
        message = (f'{text}. This course is required for your major. If you have already taken it, add it to '
                   'your completed courses. Otherwise, a higher credit limit or a later target term may make room.')
    elif conflict.type == 'POOL':
        message = (f'{text}. Add any pool courses you have already completed to your completed courses, '
                   'or allow more credits per term or a later target term.')
    elif conflict.type == 'CREDIT_THRESHOLD':
        message = (f'{text}. Upper-level courses need room in your plan. A higher credit limit or a later '
                   'target term can help.')
    elif conflict.type == 'MANUAL_REVIEW':
        message = (f'{text}. The planner cannot schedule courses that need instructor permission. '
                   'Ask your advisor whether permission is possible, or whether another course can count instead.')
    else:
        message = f'{text}. Check this against your completed courses and your plan.'
    return Suggestion('suggested', (conflict.ref,), message)


def suggest(snapshot, conflicts, *, deadline, clock=time.monotonic):
    """
    Suggestions for the conflict set of an infeasible snapshot (US-15 AC1, AC2). deadline is a
    clock() value, normally request start + REQUEST_DEADLINE_SECONDS. Verified suggestions come first.
    """
    conflicts = list(conflicts)
    refs = {c.ref for c in conflicts}
    probe = _Probe(deadline, clock)

    suggestions = []
    if 'profile.credit_limit' in refs:
        suggestions.append(_credit_suggestion(snapshot, probe, ('profile.credit_limit',)))
    if 'profile.target_term' in refs:
        suggestions.append(_target_suggestion(snapshot, probe, ('profile.target_term',)))
    suggestions += [_hint(c) for c in conflicts if not c.ref.startswith('profile.')]

    return sorted(suggestions, key=lambda s: s.kind != 'verified')   # stable: verified first
