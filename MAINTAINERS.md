# Maintainer setup

## Initial migration

Replace the previous registry tooling with this version, remove the old `registry.json` on `main` (`git rm registry.json`), and commit the new files. The schema remains version 1. The source `packs/` directory starts empty. If migrating a nonempty registry, move each reviewed entry to the correct owner/ID manifest before removing the old catalog.

Push to `main`. The **Publish catalog** workflow validates the source, runs the tests, and creates or updates the separate `catalog` branch. It uses the repository's built-in `GITHUB_TOKEN` with contents write permission only in the trusted publishing job. No personal token or secret is required. Check the Actions tab and the raw catalog URL. If the run fails, fix the error and re-run it. Do not protect `catalog` with rules that block the publishing bot. Do not merge `catalog` into `main` or edit it by hand.

## Protect main before accepting community submissions

1. Create a test PR from a fork (for example a temporary test manifest matching the fork owner's login). Confirm the `registry/submission` commit status appears on the PR head, then close the test PR without merging. Test a forbidden change as well. This registers the status name for branch protection.
2. In **Settings → Branches**, add a branch protection rule matching exactly `main` (or an equivalent ruleset). Require pull requests, one approving review, dismissal of stale approvals and required status checks. Select **registry/submission**, not the workflow job named `validate`. Select GitHub Actions as the expected status source if available. Require branches to be up to date before merging. Disable force pushes and deletion. Save the rule. Do not enable a merge queue for this workflow.
3. Verify with a real fork PR that a failing check prevents merge and that a valid, reviewed, up-to-date submission can merge. Verify Philippe's collaborator permissions separately.

The protected-branch settings are not applied by this ZIP. Administrators may be able to bypass protection: never use the bypass for ordinary community submissions. Administrative maintenance (tooling changes, removals, organization-owned entries, owner/repository changes) must be separately reviewed and performed by the repository owner via the explicit admin maintenance route, then tested and published. No automatic exemption based on a claimed author or a PR label is provided. If admin bypass is disabled, use an explicitly reviewed temporary policy adjustment by the owner and restore protection immediately afterwards.

## Why the workflows are separate

`pull_request_target` runs the workflow and validator from the trusted base commit. It never checks out or executes the submitted branch. It fetches Git objects, compares the trusted base and submitted commit, and reads only plain manifest blobs as data. It reports `registry/submission` explicitly against the PR head SHA because the workflow's own check may otherwise be attached to the base commit. Its token has only contents read and commit statuses write permissions; no secrets are referenced. Do not add code execution, dependency installation from the PR, or caches shared with privileged jobs to this workflow.

Only pushes to `main` (or a manual run on `main`) trigger publication, which revalidates the accepted manifests and publishes to `catalog` without writing to protected `main`. Catalog generation is deterministic and serialized. The catalog can briefly lag behind main; a failed publication leaves the last successful catalog intact. If a failure persists, treat the published catalog as stale and investigate in Actions.

## Review policy and limits

Review the PR diff, repository ownership and actual release, license, native exports and compatibility. Check for impersonation, renamed/reused accounts, repository redirects or transfers, collisions with built-in IDs, and suspicious code or dependencies. The automatic ownership gate compares the authenticated PR creator's login with the manifest folder and repository URL; it does not independently verify remote repository ownership, organization membership or code safety. GitHub usernames can change. Escalate exceptions to the owner rather than weakening the gate. Do not recycle retired pack/node IDs casually. The registry does not provide permanent reservations for removed IDs.

A maintainer with write access is trusted; branch protection and peer review are essential. Never allow a community PR to modify workflows or validation tooling. Do not share personal tokens or install arbitrary submitted code on the runner. For publication failures, inspect Actions and manually rerun the publishing workflow on `main` after remediation.
