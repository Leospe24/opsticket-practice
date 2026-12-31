# Assignment Mapping — DevOps Officer Intern

## Q1. Create a basic CI/CD pipeline (GitHub Actions or similar) that runs tests, builds a Docker image, and deploys to a staging environment

| Requirement           | Where it is implemented                                                                                                                                                                                                               |
| :-------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Runs tests            | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) → `frontend` job (`npm test`, `npm run build`) and `backend` job (`npm test` against a Postgres 16 service container)                                                       |
| Builds a Docker image | [`ci.yml`](../.github/workflows/ci.yml) → `docker` job (Hadolint, `docker compose config -q`, builds both images, Trivy CVE scan); [`deploy.yml`](../.github/workflows/deploy.yml) → Phase 2 rebuilds and pushes both images to ECR   |
| Deploys to staging    | [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml) → `deploy` job (`environment: staging`), Terraform apply → EC2, then [`scripts/smoke_test.py`](../scripts/smoke_test.py) and the live URL in `$GITHUB_STEP_SUMMARY` |

Run links:

- CI (green — all 5 jobs): https://github.com/Leospe24/opsticket-practice/actions/runs/52984481366
- CD plan (shows `environment: staging`): https://github.com/Leospe24/opsticket-practice/actions/runs/52990297984/job/164070902992
- CD apply (staging, smoke test passed): https://github.com/Leospe24/opsticket-practice/actions/runs/52990513666/job/164071650129
- CD destroy (clean teardown): https://github.com/Leospe24/opsticket-practice/actions/runs/52991201191/job/164073960992

Live environment note: the AWS staging stack is intentionally torn down between
sessions to control cost. It can be redeployed on demand via
[`deploy.yml`](../.github/workflows/deploy.yml) (`workflow_dispatch` → `apply`)
or the Terraform CLI (`terraform apply` in [`terraform/`](../terraform/)).
Evidence of a working deploy is in the run links and the post-deploy
smoke-test output in the workflow summary.

## Q2. Document one security vulnerability you introduced and how you would fix it

- Writeup: [`docs/security/01-oidc-trust-and-admin-access.md`](security/01-oidc-trust-and-admin-access.md)
- Origin: [`docs/github/troubleshooting.md`](github/troubleshooting.md), Issue #08
- Current state: [`terraform-bootstrap/oidc.tf`](../terraform-bootstrap/oidc.tf) (broad `sub` wildcard + `AdministratorAccess` attached)
- Status: identified and documented; remediation proposed — not yet applied

## Supporting troubleshooting evidence

- [`docs/github/troubleshooting.md`](github/troubleshooting.md) — CI/CD incidents (Issues #01–#11)
- [`docs/terraform/troubleshooting.md`](terraform/troubleshooting.md) — deploy and cloud incidents
- [`docs/docker/troubleshooting.md`](docker/troubleshooting.md) — container hardening and break-fix

## Additional security work recorded in the repo

- Trivy CVE triage: [`docs/github/troubleshooting.md`](github/troubleshooting.md), Issues #04, #05, #10
- Gitleaks secret-scanning drill (dummy AWS-style key, not a real credential):
  [`docs/github/troubleshooting.md`](github/troubleshooting.md), Issue #11
- Branch protection and required checks: [`docs/github/troubleshooting.md`](github/troubleshooting.md), Issue #02
