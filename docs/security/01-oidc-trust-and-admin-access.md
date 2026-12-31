# Security issue: over-broad AWS access for GitHub Actions deployments

**Status:** I have identified the problem, but have not applied the fix yet.

When I first connected GitHub Actions to AWS, the deployment could not log in.
GitHub had changed the way it identified the repository, so AWS did not
recognize the token. I widened the rule that decides which GitHub workflows AWS
trusts, and that got the deployment working. The trust rule now uses a wildcard
pattern (`repo:Leospe24*/opsticket-practice*:*`) that matches more than the exact
repository and deployment context.

I later noticed that the rule was too broad: it could match other similarly
named repositories and deployment contexts, not just this project's approved
deployment. The role also has `AdministratorAccess`, which gives it far more
access than a staging deployment should need.

If an untrusted or compromised workflow matched the rule, it could use that
role to change or delete resources across the AWS account. That is a much
bigger impact than changing the staging application.

The original login failure and wildcard change are recorded in
`docs/github/troubleshooting.md`, Issue #08.

## How I would fix it

I would allow only this repository's protected staging deployment to use the
AWS role. The workflow now targets the `staging` environment; I would also
configure that environment in GitHub so only the protected `main` branch can
deploy, with required reviewers on the staging environment.

I would replace `AdministratorAccess` with permissions limited to the AWS
resources the deployment needs. Then I would check that a staging deployment
still works and that an unapproved deployment is denied, by testing both an
approved and a non-approved workflow run.

The current `terraform-bootstrap/oidc.tf` still has the broad rule and
administrator access, so this is a proposed fix — not a completed remediation.
