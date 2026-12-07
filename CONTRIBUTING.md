# Contributing a native SpaghUI pack

## 1. Prepare your repository

Use a public GitHub repository containing a native SpaghUI package. The current Manager discovers immediate subdirectories of `data/custom_nodes/` with an `__init__.py` file. For registry installations, put `__init__.py` at the root of your source repository, so the future installer can extract the GitHub-generated source archive into `data/custom_nodes/<pack-id>/`.

Export a native `NODE` object or a nonempty `NODES` mapping from `__init__.py`. For a single `NODE`, the current loader uses the installed directory name as its node ID. For `NODES`, the mapping keys are the node IDs. IDs are case-sensitive and must match `[a-zA-Z0-9_-]{1,48}`. Do not reuse IDs from other packs or the built-in catalog. Keep identifiers stable across versions: existing workflows refer to these IDs, not display names.

The native loader also supports `WEB_MODULES`, `EDITOR_INPUTS` and `ROUTES`; web assets belong in the pack's `web/` directory. Do not bundle SpaghUI core files or require users to overwrite them. Document all dependencies, model downloads, supported platforms and minimum SpaghUI version. A root `requirements.txt` may describe Python dependencies, but automatic dependency handling is not implemented yet; do not assume arbitrary setup scripts will run. Do not require network access during package import.

## 2. Publish a stable release

Publish a public GitHub Release with a `vMAJOR.MINOR.PATCH` tag (e.g. `v1.0.0`). Keep drafts, prereleases and development branches out of the default installation channel. The intended Manager policy is to resolve the highest eligible stable semantic version, download its source archive by resolved commit, and keep installed version/commit metadata locally. It will not use the moving default branch as a release. Do not move or reuse release tags. No central registry edit is required for a release that leaves the catalog metadata unchanged.

## 3. Add your metadata

Fork this registry, add one pack object to the `packs` array in `registry.json`, and open a PR. The following is an illustrative entry, **not an actual published pack**. Replace all example values with your own:

```json
{
  "id": "example_image_tools",
  "name": "Example Image Tools",
  "author": "example-author",
  "description": "Native image processing utilities for SpaghUI.",
  "repository": "https://github.com/example-author/example-image-tools",
  "category": "Image",
  "license": "MIT",
  "min_spaghui_version": "0.1.3",
  "nodes": [
    {"id": "example_resize", "name": "Example Resize"},
    {"id": "example_crop", "name": "Example Crop"}
  ]
}
```

| Field | Requirement |
| --- | --- |
| `id` | Stable, unique installation directory; lowercase letters, digits, underscores and hyphens; 1–48 characters; begins with letter/digit; no Windows reserved names. |
| `name` | Human-readable pack title. |
| `author` | Pack author or organization. |
| `description` | Short, plain-text description. |
| `repository` | Canonical public HTTPS GitHub repository URL, no `.git`, branch, query or fragment. One entry per repository. |
| `category` | Image, Video, Audio, Text, 3D, Models, Utilities or Other. |
| `license` | Actual pack license, preferably an SPDX identifier or expression; use an accurate description otherwise. |
| `min_spaghui_version` | Lowest tested/supported SpaghUI release, numeric `MAJOR.MINOR.PATCH`. |
| `nodes` | List of exact native node IDs and user-visible names. For a single `NODE` export, the node ID equals `id`. |

Update your entry when metadata or node IDs change; do not change existing pack IDs to publish new versions. The catalog describes the current release line; minimum version and node list must remain accurate. Removing or renaming existing node IDs can break workflows. Do not use the registry to submit executable installers or dependency scripts.

## 4. Validate locally

From the registry root, using Python 3.13 (a separate environment from SpaghUI is recommended):

```sh
python -m pip install -r requirements-dev.txt
python scripts/validate_registry.py
python -m unittest discover -s tests -v
```

## 5. Review and merge

The validation job must pass. Maintainers review the pack repository, stable release, license, native exports and claimed compatibility before merging. Automated checks only validate catalog metadata, not the remote code, built-in ID collisions or release availability. A maintainer can ask for changes or decline a submission. Pack authors remain responsible for their software and updates.

Maintainers: review any changes to workflow files, schema, dependencies, tests or the validator separately from ordinary pack submissions. Enable a required validation status check and require pull requests on `main` if repository settings permit. No secrets or write token are required by the validation workflow.
