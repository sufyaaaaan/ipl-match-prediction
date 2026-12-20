# Failure isolation demonstration

Branch: [`feature/php-failure-isolation`](https://github.com/sufyaaaaan/ipl-match-prediction/tree/feature/php-failure-isolation)
(never merged). One commit changes a single PHPUnit assertion in `backend-php/tests/AppTest.php`
(`240` records -> `239`).

Result of pushing it ([run 50615647364](https://github.com/sufyaaaaan/ipl-match-prediction/actions/runs/50615647364)):

| Workflow | Outcome on this push |
|---|---|
| Backend CI (PHP) | **ran and failed** at the PHPUnit step |
| Frontend CI (Angular) | **not triggered** (no `frontend/**` change), so it is neither passed nor failed |
| Integration E2E | not triggered (it only runs for `main`/`develop` and their PRs) |

![failure isolation](actions-failure-isolation.png)
