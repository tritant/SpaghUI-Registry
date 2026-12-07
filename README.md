# SpaghUI Community Custom Nodes Registry

A public, community-maintained index of native custom node packs for [SpaghUI](https://github.com/orion4d/SpaghUI). This registry is independent of the SpaghUI core repository.

## Submit your custom nodes

Have a native SpaghUI pack on GitHub? Follow the [step-by-step submission guide](CONTRIBUTING.md). You can do everything in your browser. You only create or edit **your own pack's JSON file**; never edit a shared list.

## Catalog

- Source entries: [`packs/`](packs/)
- [Generated catalog](https://github.com/tritant/SpaghUI-Registry/blob/catalog/registry.json)
- [JSON schema](schema.json)
- Raw URL for the planned Manager: `https://raw.githubusercontent.com/tritant/SpaghUI-Registry/catalog/registry.json`

The `catalog` branch is generated automatically after changes to `main`. It will exist after the first successful publication workflow. The catalog retains schema version 1 and starts empty. It contains metadata only: pack source code, releases, licenses, and support stay in each author's repository.

The planned Manager will resolve stable GitHub Releases without requiring a registry PR for each new release. Registry integration, installation and updates in the Manager are still under development.

## Validation and trust

Each manifest is stored under `packs/<github-login>/<pack-id>.json`. Submission checks use the PR author's GitHub login, not the declared author field. A submission cannot change another owner's files or the registry tooling. Repository transfers, organization-owned repositories, removals and maintenance changes require separate maintainer review. See [maintainer setup](MAINTAINERS.md) for the necessary branch protection and review rules.

The checks validate metadata, not pack source code, release availability, or real compatibility. Community packs run Python with the privileges of SpaghUI, not in a sandbox. Review and trust the source before installation. Report catalog problems here and pack bugs in the pack's own repository. For sensitive security reports, contact a maintainer privately when possible.

## License

Registry files and tooling are covered by this repository's MIT license. Listed packs retain their own licenses. Inclusion is not a security certification or an assertion of official SpaghUI support.
