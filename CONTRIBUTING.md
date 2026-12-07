# Submit your custom nodes

You only need your GitHub account, a public native SpaghUI pack repository, and a stable GitHub Release. Everything happens in your browser.

## 1. Prepare your pack

Your pack should have an `__init__.py` at the repository root exporting native SpaghUI `NODE` or `NODES`. Add a README, a license and `requirements.txt` if needed. Put web assets in `web/`. Document dependencies and supported versions. Do not replace SpaghUI core files.

On your pack repository, open **Releases → Draft a new release**, choose a tag such as `v1.0.0`, enter a title and click **Publish release**. Leave the pre-release option unchecked. Do not reuse published tags.

## 2. Fill in the form

[**Submit a new pack →**](https://github.com/tritant/SpaghUI-Registry/issues/new?template=submit.yml)

The form asks for your pack name, repository URL, short description, category, license, minimum SpaghUI version and node list. Your GitHub username is detected automatically. No JSON or fork is needed.

Two fields matter for workflow compatibility:

- **Pack ID**: the installation folder name, e.g. `alice_image_tools`. Use lowercase letters, digits, underscores or hyphens, up to 48 characters. Keep it stable.
- **Nodes**: enter one technical ID and display name per line, separated by `|`:

  ```text
  alice_resize | Alice Resize
  alice_crop | Alice Crop
  ```

  If your pack exports `NODES`, the technical IDs are the exact mapping keys (case sensitive). If it exports a single `NODE`, its technical ID is the installed folder name, so use the Pack ID for that node. Never substitute a display name for a technical ID.

Use the canonical URL of your own public repository (no `.git` or `/tree/main`). For organization-owned repositories or transfers, contact a maintainer via the report form. Do not share secrets in the form: issues are public.

Tick the confirmation boxes and click **Submit new issue**.

## 3. Check the result

The automation posts a comment on your issue. If it finds a problem, edit the issue to correct your answers and keep the original field headings. If the check succeeds, the comment links to your automatically generated PR. You do not need to create, edit or merge a PR yourself.

A maintainer reviews the PR and the actual pack. After merge, the catalog is regenerated automatically and GitHub closes the linked issue. Publication can take a short time. You can follow the progress from your issue.

## Updating your pack

For new stable releases, just publish a new release in your own repository. No new submission is needed. If the description, compatibility or node list changes, use [Update an existing pack](https://github.com/tritant/SpaghUI-Registry/issues/new?template=update.yml). Keep the same Pack ID and repository URL, and submit the full current node list. Removing a pack or changing its repository requires maintainer review.

[Report a pack](https://github.com/tritant/SpaghUI-Registry/issues/new?template=report.yml) if there is a registry problem. Ordinary bugs belong in the pack's own repository.
