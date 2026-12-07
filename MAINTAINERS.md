# Maintainer setup

## Enable form automation

After pushing these files to `main`, open **Settings → Actions → General → Workflow permissions**. Enable **Allow GitHub Actions to create and approve pull requests** and save. Leave the default token permissions restricted if possible; each trusted workflow requests only the permissions it needs. No personal token, secret or external server is required. The automation creates PRs but never approves or merges them. GitHub may require an organization administrator to allow this setting.

Ensure Issues and Actions are enabled. The three forms appear under **Issues → New issue**. `Process pack form` reads new, edited, reopened or closed submission issues, validates their original author and the current form, checks the public GitHub repository owner ID and latest stable release, and creates or updates a PR on the reserved branch `submissions/issue-N`. Do not manually push to this namespace. A closed issue invalidates and closes its open generated PR; accepted PRs use GitHub's normal `Closes #N` linkage. Report issues are not converted into PRs.

GitHub's built-in token does not reliably trigger `pull_request_target` when it creates a PR. Therefore the form workflow validates the exact generated head against current trusted main and explicitly writes `registry/submission`. The existing validation workflow also supports generated PRs on subsequent human-triggered updates. It authenticates the bot, same-repository branch, linked issue's original author and exact manifest content, never a claimed author or editable PR description. All code executed comes from main. Do not approve arbitrary workflows or check out untrusted PR code.

## Protect main before accepting community submissions

1. Submit a real test pack that has a public repository and stable release. Verify the form creates a PR, its `registry/submission` status succeeds and exactly one expected manifest is changed. Test an invalid form and a direct PR trying to modify another pack. Close test PRs unless you intend to publish them.
2. In **Settings → Branches**, add a branch protection rule matching exactly `main` (or equivalent ruleset). Require pull requests, one approving review, dismissal of stale approvals and required status checks. Select **registry/submission**, not the job named `validate` or `process`. Select GitHub Actions as expected status source if available. Require branches to be up to date before merging. Disable force pushes and deletion. Do not enable a merge queue for this workflow. Protect `catalog` from unwanted writes without blocking the publishing workflow; do not apply the same required PR rule to it.
3. Verify failing checks block merge and that a valid, reviewed, up-to-date PR can merge. Philippe must have write access. Never bypass these rules for community submissions.

If main advances while a generated PR is waiting, use **Actions → Process pack form → Run workflow**, select `main`, and enter the issue number. The workflow rebuilds that submission from current main. This also retries failed API calls. Do not hand-edit generated branches. If multiple issues target the same ID, the first merged entry wins; the others must be revalidated against current main. Review the current issue and exact PR diff immediately before merging, since issue edits and checks are asynchronous.

The protected-branch settings are not applied by this ZIP. Administrative maintenance (tooling changes, removals, organization-owned entries, owner/repository changes) must be separately reviewed and performed by the owner through the explicit administrative route, then tested and published. No automatic exemption based on a claimed author or label is provided. If admin bypass is disabled, use an explicitly reviewed temporary policy adjustment by the owner and restore protection immediately afterwards.

## Publication and review policy

Only trusted pushes to `main` or manual publication on `main` trigger **Publish catalog**, which revalidates the accepted manifests and publishes to `catalog` without writing to protected main. Do not merge catalog into main or edit it by hand. Catalog generation is deterministic and serialized. A failed publication leaves the last successful catalog intact; investigate in Actions and rerun publication after remediation.

Review the PR diff, repository ownership and actual release, license, native exports and compatibility. Check for impersonation, renamed/reused accounts, repository redirects or transfers, collisions with built-in IDs, and suspicious code or dependencies. The form's checks verify metadata and a public repository/release at submission time, not the safety of code or future releases. Direct PRs retain the original local ownership gate; maintainers must verify the remote repository and release for those. GitHub usernames can change; escalate ownership exceptions rather than weakening checks. Do not recycle retired IDs casually. The registry does not provide permanent reservations for removed IDs.

A maintainer with write access is trusted. Never allow a community PR to modify workflows or validation tooling. Do not execute or install submitted code on the runner. No automation can certify a community pack as safe.
