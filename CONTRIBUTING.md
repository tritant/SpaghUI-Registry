# Add your custom nodes to the SpaghUI Registry

You only need a GitHub account, a public repository containing your native SpaghUI pack, and a stable release. You can submit a pack entirely from your browser. No terminal, Python installation or manual tests are required for submission.

## Step 1 — Prepare your pack

Your repository should look like this:

```text
my-image-tools/
├── __init__.py
├── README.md
├── LICENSE
└── requirements.txt   (only if needed)
```

The `__init__.py` at the repository root exports a native SpaghUI `NODE` or `NODES` mapping. Put any web assets in `web/`. Document dependencies, supported platforms and models. Do not include replacement SpaghUI core files or depend on network access during import. The Manager's automated installation features are still in development.

**Important:** if your pack exports a single `NODE`, its technical node ID is the installed folder name (your pack ID). If it exports `NODES`, the technical node IDs are the exact mapping keys, including case. These IDs are used to find missing nodes in workflows; keep them stable.

## Step 2 — Publish a release

1. Open your own pack repository on GitHub.
2. Click **Releases** (or **Create a new release**).
3. Click **Draft a new release**.
4. Choose a tag such as `v1.0.0` and create it if necessary. Select the commit or branch containing the code to release.
5. Enter a release title, describe the changes, and leave the pre-release option unchecked.
6. Click **Publish release**.

Use stable version tags such as `v1.0.0` or `v1.2.3`. Do not reuse or move published tags. The planned Manager will install versioned source archives rather than a moving development branch.

## Step 3 — Create your own registry file

1. Open the [SpaghUI Registry](https://github.com/tritant/SpaghUI-Registry).
2. Click **Fork**, then **Create fork**. If you already have a fork, use **Sync fork** to bring it up to date first.
3. In your fork, open the `main` branch at the repository root.
4. Click **Add file → Create new file**.
5. In the filename field, enter `packs/YOUR-LOGIN/YOUR-PACK-ID.json`.

For example, if your GitHub login is `alice` and your pack ID is `alice_image_tools`, use:

```text
packs/alice/alice_image_tools.json
```

Use your actual GitHub login in lowercase, not your display name. Typing the slashes creates the folders automatically. The filename (without `.json`) must match the `id` in the file. The repository must belong to that same GitHub account. If it belongs to an organization, or ownership has changed, open an issue to arrange a maintainer-reviewed submission.

**Never edit another developer's file or the generated catalog.**

## Step 4 — Copy this example and replace the values

The example is fictional. Paste the entire block into your new file, then replace the values with your own:

```json
{
  "id": "alice_image_tools",
  "name": "Alice Image Tools",
  "author": "alice",
  "description": "Native image processing tools for SpaghUI.",
  "repository": "https://github.com/alice/alice-image-tools",
  "category": "Image",
  "license": "MIT",
  "min_spaghui_version": "0.1.3",
  "nodes": [
    {"id": "alice_resize", "name": "Alice Resize"},
    {"id": "alice_crop", "name": "Alice Crop"}
  ]
}
```

| Field | What to enter |
| --- | --- |
| `id` | A unique folder name for your pack, matching your JSON filename. |
| `name` | Name displayed in the Manager. |
| `author` | Your public author name. This is display text, not proof of ownership. |
| `description` | A short description of what your pack does. |
| `repository` | Your public GitHub repository URL, without `.git` or `/tree/main`. |
| `category` | Image, Video, Audio, Text, 3D, Models, Utilities or Other. |
| `license` | The actual license of your pack, for example MIT. |
| `min_spaghui_version` | The minimum SpaghUI version you support and have tested. |
| `nodes` | Each node's exact technical ID and display name. |

Use a single JSON object per file. For a pack with only one node, use one entry in `nodes`. Keep the quotes and commas as shown; do not add a comma after the last item. If using a single `NODE` export instead of `NODES`, set that node's `id` equal to the pack `id`.

## Step 5 — Send your submission

1. Click **Commit changes** in your fork. Enter a message such as `Add Alice Image Tools` and commit to your fork's `main` branch.
2. Open the **Pull requests** tab of the [original registry](https://github.com/tritant/SpaghUI-Registry/pulls).
3. Click **New pull request**, then **compare across forks** if needed.
4. Check that the base is `tritant/SpaghUI-Registry:main` and the head is your fork and branch.
5. Click **Create pull request**, complete the short checklist and submit it.
6. In **Files changed**, verify that only your own pack file(s) appear.

## Step 6 — Wait for the check and review

GitHub automatically checks your submission. Look for `registry/submission` in the PR checks/status area. If it fails, click **Details** to see the validation log. Correct your file in your fork and commit again; your open PR updates automatically.

If the original registry has changed since your fork was updated, use **Update branch** on the PR if available, or sync your fork with `main`, resolve conflicts and retry. Never overwrite another author's file when resolving a conflict.

After a successful check and maintainer approval, the PR can be merged. The public catalog is rebuilt automatically. You do not need to modify it yourself.

## Updating your pack later

Publish a new stable release in your own repository. No registry change is needed if your metadata, minimum SpaghUI version and node list are unchanged. If those change, open a PR updating only your existing JSON file. Do not change the pack ID. If you need removal, a repository transfer or a renamed GitHub account, contact a maintainer.

## Technical details (optional)

- Pack IDs: 1–48 lowercase ASCII letters, digits, underscores or hyphens; begin with a letter or digit; Windows reserved names are forbidden. Node IDs: 1–48 ASCII letters, digits, underscores or hyphens, case-sensitive. All IDs must be unique in the catalog; avoid built-in IDs too.
- Metadata follows [schema version 1](schema.json). Files must be ordinary non-executable UTF-8 JSON, at most 256 KiB. No executable files, symlinks or extra files in a submission.
- Native exports may also include `WEB_MODULES`, `EDITOR_INPUTS` and `ROUTES`. A root `requirements.txt` may describe dependencies; arbitrary setup scripts are not part of the planned installation contract.
- Optional local validation (outside the SpaghUI environment): `python -m pip install -r requirements-dev.txt`, then `python scripts/build_registry.py --output registry.local.json` and `python -m unittest discover -s tests -v`. Do not commit the generated file.

Automated validation does not certify pack code, releases, safety or compatibility. Maintainers may request changes or decline a submission.
