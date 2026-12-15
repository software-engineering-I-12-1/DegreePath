# Final product backlog

All 18 numbered user stories have closed issues linked below. PR links point to the implementation history.

| Story | Delivered behavior | Status | Issue | PR |
| --- | --- | --- | --- | --- |
| US-01 | Student registration and sign-in | Done | [1](https://github.com/software-engineering-I-12-1/DegreePath/issues/1) | [7](https://github.com/software-engineering-I-12-1/DegreePath/pull/7), [14](https://github.com/software-engineering-I-12-1/DegreePath/pull/14) |
| US-02 | Profile and course history | Done | [4](https://github.com/software-engineering-I-12-1/DegreePath/issues/4) | [8](https://github.com/software-engineering-I-12-1/DegreePath/pull/8), [14](https://github.com/software-engineering-I-12-1/DegreePath/pull/14) |
| US-03 | Profile edits flag stale plans | Done | [32](https://github.com/software-engineering-I-12-1/DegreePath/issues/32) | [40](https://github.com/software-engineering-I-12-1/DegreePath/pull/40) |
| US-04 | Catalog search and details | Done | [3](https://github.com/software-engineering-I-12-1/DegreePath/issues/3) | [12](https://github.com/software-engineering-I-12-1/DegreePath/pull/12) |
| US-05 | Catalog import | Done | [2](https://github.com/software-engineering-I-12-1/DegreePath/issues/2) | [11](https://github.com/software-engineering-I-12-1/DegreePath/pull/11) |
| US-06 | AND/OR prerequisites and corequisites | Done | [5](https://github.com/software-engineering-I-12-1/DegreePath/issues/5) | [10](https://github.com/software-engineering-I-12-1/DegreePath/pull/10) |
| US-07 | Cycle and contradiction rejection | Done | [6](https://github.com/software-engineering-I-12-1/DegreePath/issues/6) | [13](https://github.com/software-engineering-I-12-1/DegreePath/pull/13) |
| US-08 | Degree requirements import | Done | [18](https://github.com/software-engineering-I-12-1/DegreePath/issues/18) | [27](https://github.com/software-engineering-I-12-1/DegreePath/pull/27) |
| US-09 | Semester plan generation | Done | [21](https://github.com/software-engineering-I-12-1/DegreePath/issues/21) | [28](https://github.com/software-engineering-I-12-1/DegreePath/pull/28) |
| US-10 | Save and reopen a validated plan | Done | [23](https://github.com/software-engineering-I-12-1/DegreePath/issues/23) | [25](https://github.com/software-engineering-I-12-1/DegreePath/pull/25) |
| US-11 | Permanently delete a saved plan | Done | [33](https://github.com/software-engineering-I-12-1/DegreePath/issues/33) | [41](https://github.com/software-engineering-I-12-1/DegreePath/pull/41) |
| US-12 | Explain conflicting constraints | Done | [30](https://github.com/software-engineering-I-12-1/DegreePath/issues/30) | [31](https://github.com/software-engineering-I-12-1/DegreePath/pull/31) |
| US-13 | Export a valid plan as CSV | Done | [22](https://github.com/software-engineering-I-12-1/DegreePath/issues/22) | [26](https://github.com/software-engineering-I-12-1/DegreePath/pull/26) |
| US-14 | Compare credit caps and graduation targets | Done | [34](https://github.com/software-engineering-I-12-1/DegreePath/issues/34) | [39](https://github.com/software-engineering-I-12-1/DegreePath/pull/39) |
| US-15 | Suggest and verify fixes for infeasibility | Done | [35](https://github.com/software-engineering-I-12-1/DegreePath/issues/35) | [43](https://github.com/software-engineering-I-12-1/DegreePath/pull/43) |
| US-16 | Export student-entered registration dates | Done | [36](https://github.com/software-engineering-I-12-1/DegreePath/issues/36) | [38](https://github.com/software-engineering-I-12-1/DegreePath/pull/38) |
| US-17 | Plan for a major and optional minor | Done | [37](https://github.com/software-engineering-I-12-1/DegreePath/issues/37) | [42](https://github.com/software-engineering-I-12-1/DegreePath/pull/42) |
| US-18 | Enforce degree rules and allocate elective pools | Done | [19](https://github.com/software-engineering-I-12-1/DegreePath/issues/19) | [29](https://github.com/software-engineering-I-12-1/DegreePath/pull/29) |
| Demo fixture | CS major test catalog | Done | [20](https://github.com/software-engineering-I-12-1/DegreePath/issues/20) | [24](https://github.com/software-engineering-I-12-1/DegreePath/pull/24) |

## Deferred work

| Item | Status | Final scope |
| --- | --- | --- |
| Compare scenarios with excluded courses | Deferred | Comparison supports temporary caps and targets. |
| Calendar term-start events | Deferred | Export uses student-entered registration dates. |
| Full NYU degree audit and section-level schedules | Deferred | Demo rules and seasonal availability cover selected pathways. |
| Fractional and variable credits | Deferred | The importer accepts fixed whole-number credits. |

## Contribution examples

- Omkar Gadute — catalog search, prerequisite modeling, save/reopen, scenario comparison, and calendar export.
- Achyuthan Sivasankar — cycle checks, plan generation, conflict explanation, and verified fixes.
- Maitri Savaliya — authentication, profile, CSV export, and optional minor.
- Han Yang — catalog import, degree constraint enforcement, and stale-plan warnings.
- Hanyue Liao — degree rules import and deletion of saved plans.

See the [merged pull requests](https://github.com/software-engineering-I-12-1/DegreePath/pulls?q=is%3Apr+is%3Amerged) for author and reviewer history.
