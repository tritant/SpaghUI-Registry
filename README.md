# SpaghUI Community Custom Nodes Registry

A public, community-maintained index of native custom node packs for [SpaghUI](https://github.com/orion4d/SpaghUI). This registry is independent of SpaghUI core.

## Share your custom nodes

[**Submit your custom nodes →**](https://github.com/tritant/SpaghUI-Registry/issues/new?template=submit.yml)

Have a public GitHub repository and a stable release? Fill in the form. No fork, JSON editing, terminal or manual pull request needed. Our automation checks the information and creates a pull request. A maintainer must review and merge it before publication.

- [Update your pack information](https://github.com/tritant/SpaghUI-Registry/issues/new?template=update.yml)
- [Report a pack](https://github.com/tritant/SpaghUI-Registry/issues/new?template=report.yml)
- [Simple submission guide](CONTRIBUTING.md)

New stable releases do not need a new registry submission. The planned Manager will detect them automatically.

Updates to already registered packs may take up to 24 hours to appear in the Manager due to GitHub Actions scheduling delays.

## Catalog

- Source entries: [`packs/`](packs/)
- [Generated catalog](https://github.com/tritant/SpaghUI-Registry/blob/catalog/registry.json)
- [JSON schema](schema.json)
- Raw URL: `https://raw.githubusercontent.com/tritant/SpaghUI-Registry/catalog/registry.json`

The `catalog` branch is generated automatically after changes to `main`. The catalog retains schema version 1. It contains metadata only. Pack source, releases, licenses and support stay in each author's repository. Manager installation and updates are still in development.

## Validation and trust

Each manifest is stored under `packs/<github-login>/<pack-id>.json`. Form processing uses the issue author's authenticated GitHub identity, checks the public repository owner and latest stable release, and validates metadata and duplicates. It never downloads or executes pack code. Generated PRs are checked against the original issue and the trusted main branch. Direct PRs remain subject to the original ownership validator. Transfers, organization-owned repositories, removals and maintenance changes require separate maintainer review. See [maintainer setup](MAINTAINERS.md).

Automatic checks do not certify code safety or compatibility. Community packs run Python with SpaghUI's privileges, not in a sandbox. Review and trust their code before installation. Report pack bugs in the pack's own repository. For sensitive security reports, contact a maintainer privately when possible.

## License

Registry files and tooling are covered by this repository's MIT license. Listed packs retain their own licenses. Inclusion is not a security certification or official SpaghUI support.
