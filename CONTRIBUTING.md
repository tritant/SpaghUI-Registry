# How to submit your custom nodes to the SpaghUI Registry

Have you created a custom node or a pack of nodes for SpaghUI? Follow this guide to list it in the community registry.

You can submit your pack directly from GitHub in your web browser. You do not need to clone the registry, install validation tools or use the command line.

## Step 1 — Publish your custom node pack

Your pack must be in your own public GitHub repository and use the native SpaghUI node API.

A minimal repository looks like this:

```text
my-spaghui-pack/
├── __init__.py          # Native node exports (required)
├── README.md            # What your nodes do and how to use them
├── LICENSE              # Your pack's license
├── requirements.txt     # Optional Python dependencies
└── web/                 # Optional JavaScript and other web assets
```

The `__init__.py` file must be at the root of your repository. It must export a native `NODE` or a `NODES` mapping. See the [technical notes](#technical-notes-for-pack-authors) below for details on node IDs.

Test your pack in SpaghUI before submitting it. Explain any dependencies, required models, supported platforms and minimum SpaghUI version in your README.

## Step 2 — Create a GitHub release

On your own pack repository:

1. Open **Releases** (or click **Create a new release**).
2. Click **Draft a new release**, if shown.
3. Choose or create a tag, for example `v1.0.0`.
4. Enter a release title, such as `Version 1.0.0`.
5. Leave the pre-release option unchecked and click **Publish release**.

That's it! GitHub automatically creates a source code archive. You do not need to upload a separate ZIP file.

The planned SpaghUI Manager uses stable releases rather than development branches. Installation and update support is still under development.

## Step 3 — Add your pack to the registry

Sign in to GitHub and open [registry.json](https://github.com/tritant/SpaghUI-Registry/blob/main/registry.json).

1. Click the pencil icon (**Edit this file**).
2. If GitHub asks you to fork the repository, accept. A fork is simply your personal copy of the registry; you will not modify the original repository directly.
3. Add your pack inside the `packs` list, keeping all existing entries.

Copy this example and replace the values with your own. This is a fictional example, not a real pack.

```json
{
  "id": "example_image_tools",
  "name": "Example Image Tools",
  "author": "example-author",
  "description": "Resize and crop images in SpaghUI.",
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

### What should I enter?

| Field | What to write |
| --- | --- |
| `id` | A unique, permanent short ID for your pack, e.g. `my_image_tools`. |
| `name` | The pack name users will see in the Manager. |
| `author` | Your name, GitHub username or organization. |
| `description` | A short explanation of what your pack does. |
| `repository` | The URL of your public GitHub repository (not a release or download URL). |
| `category` | Choose Image, Video, Audio, Text, 3D, Models, Utilities or Other. |
| `license` | Your pack's actual license, e.g. `MIT` if you use MIT. |
| `min_spaghui_version` | The oldest SpaghUI version you have tested and support, e.g. `0.1.3`. |
| `nodes` | Each node's exact internal ID and its name displayed in SpaghUI. |

**Important:** a node's internal ID is not necessarily its displayed name. If your pack exports only `NODE`, the node ID is the same as the pack `id`. If you export `NODES`, use the exact keys from that mapping, including uppercase and lowercase letters.

### Where exactly do I paste it?

If the catalog is empty, the complete file will look like this after adding the example pack:

```json
{
  "schema_version": 1,
  "packs": [
    {
      "id": "example_image_tools",
      "name": "Example Image Tools",
      "author": "example-author",
      "description": "Resize and crop images in SpaghUI.",
      "repository": "https://github.com/example-author/example-image-tools",
      "category": "Image",
      "license": "MIT",
      "min_spaghui_version": "0.1.3",
      "nodes": [
        {"id": "example_resize", "name": "Example Resize"},
        {"id": "example_crop", "name": "Example Crop"}
      ]
    }
  ]
}
```

If the catalog already contains packs, add a comma after the closing `}` of the last existing pack, then paste your new pack before the closing `]` of the `packs` list. Do not remove any existing packs, add a comma after the final pack or change `schema_version`.

## Step 4 — Submit your pull request

1. Click **Commit changes...** (GitHub may show **Propose changes** instead).
2. Use a short title, for example `Add My Image Tools`.
3. Save the change to your fork or a new branch, as prompted by GitHub.
4. Click **Create pull request** (or **Compare & pull request**).
5. Check that the destination is `tritant/SpaghUI-Registry`, branch `main`, and complete the pull request checklist.
6. Click **Create pull request** to submit it.

A pull request (PR) is simply a request for the registry maintainers to accept your change.

## Step 5 — Wait for validation and review

GitHub automatically checks your submission for formatting errors, missing fields and duplicate IDs or repositories.

- **Green check:** the automatic metadata checks passed. A maintainer still needs to review and merge your submission.
- **Red cross:** open the failed check to see what needs correcting, then edit your existing PR branch. GitHub will run the checks again. You do not need to open a second PR.

Once your PR is merged, your pack is listed in the public registry. It will be available in the Manager's catalog once registry integration is implemented.

Automatic checks do not certify the safety of a pack, verify its release or prove that it works in SpaghUI. Maintainers may request changes or decline a submission.

## Do I need to submit every new version?

**No.** Publish a new stable release on your own GitHub repository, for example `v1.0.1`. The planned Manager will detect eligible stable releases automatically.

Only update the registry entry when its information changes (for example, new nodes, a different minimum SpaghUI version or a new description). Keep existing pack and node IDs stable so saved workflows continue to work.

---

## Technical notes for pack authors

These details are useful when preparing your pack. They are not additional steps required to submit a PR.

- SpaghUI discovers native packages in immediate subdirectories of `data/custom_nodes/`. The future registry installer is intended to extract the source archive into `data/custom_nodes/<pack-id>/`.
- For a single `NODE` export, the installed directory name supplies the node ID. For a `NODES` mapping, its keys supply the IDs. Native IDs may contain ASCII letters, digits, underscores and hyphens, and must be 1–48 characters long. They are case-sensitive. Avoid collisions with built-in nodes and other packs.
- Pack IDs must be 1–48 characters long, use only lowercase ASCII letters, digits, underscores and hyphens, begin with a letter or digit and avoid Windows reserved names.
- A repository URL must use the form `https://github.com/owner/repository`, without `.git`, a branch, query or fragment. Only one registry entry per repository is allowed.
- The loader also supports `WEB_MODULES`, `EDITOR_INPUTS` and `ROUTES`. Place web assets in the pack's `web/` directory. Do not bundle or overwrite SpaghUI core files, require network access during import or assume automatic dependency installation or arbitrary setup scripts are supported.
- Use immutable stable release tags in `vMAJOR.MINOR.PATCH` format. Do not move or reuse tags. The planned installer resolves eligible stable versions to commits and stores the installed version and commit locally. Drafts and prereleases are excluded from normal installation.
- Keep the registered node list and minimum compatible SpaghUI version accurate for the current release line. Authors are responsible for their software and updates.
- For exact field constraints, see [schema.json](schema.json).

### Optional: validate locally

If you prefer to check your contribution before submitting, use Python 3.13 in a separate environment from SpaghUI and run these commands from the registry root:

```sh
python -m pip install -r requirements-dev.txt
python scripts/validate_registry.py
python -m unittest discover -s tests -v
```

These commands are optional for contributors; the automated GitHub check is required to pass.

### Notes for maintainers

Review the pack repository, stable release, license, native exports and claimed compatibility before merging. Automated checks validate registry metadata only; they do not execute or inspect remote pack code, verify release availability or check built-in node ID collisions. Review changes to CI workflows, schema, dependencies, tests and validation code separately from pack submissions. Where repository settings permit, require pull requests and the validation status check on `main`. The validation workflow requires no secrets or write token.
