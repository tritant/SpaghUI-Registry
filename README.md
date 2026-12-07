# SpaghUI Community Custom Nodes Registry

A public, community-maintained index of native custom node packs for [SpaghUI](https://github.com/orion4d/SpaghUI).

The registry contains metadata only. Pack source code, releases, documentation, licenses and support remain in their authors' own repositories. This project is independent of the SpaghUI core repository.

## Registry

- [Registry catalog](registry.json)
- [JSON schema](schema.json)
- [Submission guide](CONTRIBUTING.md)
- Raw catalog: `https://raw.githubusercontent.com/tritant/SpaghUI-Registry/main/registry.json`

The catalog starts empty until real packs are accepted. Registry schema version 1 describes pack IDs, display metadata, repository URLs, minimum SpaghUI versions and exact native node IDs. Release versions are deliberately not stored in the central catalog: the planned Manager will resolve the latest eligible stable GitHub Release and cache metadata locally. Registry integration, installation and update features in SpaghUI are under development; publishing an entry does not itself install a pack.

## Submit a pack

Publish a native SpaghUI pack in your own public GitHub repository, create a stable versioned release, then submit a pull request adding your entry to `registry.json`. See [CONTRIBUTING.md](CONTRIBUTING.md) for the format and package requirements.

## Validation and trust

GitHub Actions validates the registry on pull requests and pushes to `main`. Checks cover the schema, duplicate pack/repository/node identifiers and basic metadata constraints. They do not download or execute pack code, verify that a release exists, or guarantee safety or compatibility. Maintainers review submissions before merging and may remove entries when necessary.

Community packs run Python code with the privileges of the SpaghUI process, not in a sandbox. Review the source and trust the author before installing. Report registry metadata problems here; report pack bugs in the corresponding pack repository. For sensitive security reports, avoid posting exploit details publicly and contact the relevant maintainer privately when possible.

## License

Registry files and validation tooling are covered by this repository's MIT license. Listed packs retain their own licenses. Inclusion is not an endorsement or an assertion of official SpaghUI support.
