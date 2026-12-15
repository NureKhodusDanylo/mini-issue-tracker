# LR3: detection matrix

Code: R0 = `lab02-implemented` (e45473f), M1 = `lr3/m1-reopen` (296a899), M2 = `lr3/m2-partial-patch` (a13ae86), M3 = `lr3/m3-sql-title` (f919854)
Tests: T0 = `lab02-implemented` (e45473f), T1 = `2993558` (2993558)

- T0 on R0: 86/86 passed, 8.3 s
- T1 on R0: 113/113 passed, 11.3 s

| Code | Detected by T0? | Detected by T1? |
|---|---|---|
| M1 | yes (2 of 86 failed) | yes (3 of 113 failed) |
| M2 | no | yes (2 of 113 failed) |
| M3 | yes (1 of 86 failed) | yes (2 of 113 failed) |

| Set | MS |
|---|---|
| T0 | 2/3 = 67 % |
| T1 | 3/3 = 100 % |

## Failed tests (evidence)

### M1 x T0
- `tests.test_issues::test_t09_t10_full_state_matrix[path6-OPEN-409]` — assert 200 == 409
- `tests.test_issues::test_t10_closed_cannot_reopen` — assert 200 == 409

### M1 x T1
- `tests.test_issues::test_t09_t10_full_state_matrix[path6-OPEN-409]` — assert 200 == 409
- `tests.test_issues::test_t10_closed_cannot_reopen` — assert 200 == 409
- `tests.test_lr3_ai::test_ai03_rejected_requests_do_not_change_data[patch-/issues/{closed}/status-body3-409]` — assert 200 == 409

### M2 x T1
- `tests.test_lr3_ai::test_ai01_patch_atomic_priority_with_unknown_assignee` — AssertionError: assert 'high' == 'medium'
- `tests.test_lr3_team::test_team_saltykova_patch_atomic_with_bad_assignee` — AssertionError: assert 'new' == 'old description'

### M3 x T0
- `tests.test_issues::test_patch_title_with_apostrophe_is_stored_as_is` — sqlite3.OperationalError: near "Brien": syntax error

### M3 x T1
- `tests.test_issues::test_patch_title_with_apostrophe_is_stored_as_is` — sqlite3.OperationalError: near "Brien": syntax error
- `tests.test_lr3_ai::test_ai07_title_is_stored_exactly[O'Brien]` — sqlite3.OperationalError: near "Brien": syntax error

