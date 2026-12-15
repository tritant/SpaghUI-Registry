"""Build releases.json: the stable release tags of every pack in the catalog.

SpaghUI reads this file from the catalog branch to fill its version lists
without calling the GitHub API from each user's machine.
"""
import argparse
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MAX_PAGES = 10


def stable_tag(release):
    tag = release.get('tag_name') if isinstance(release, dict) else None
    if (not isinstance(release, dict) or release.get('draft') is not False or release.get('prerelease') is not False
            or not isinstance(tag, str) or not tag or len(tag) > 250
            or any(ord(c) < 32 or ord(c) == 127 for c in tag)):
        return None
    return tag


def stable_tags(pages):
    """Stable tags in GitHub order (newest first), without duplicates."""
    tags = []
    for releases in pages:
        for release in releases:
            tag = stable_tag(release)
            if tag and tag not in tags:
                tags.append(tag)
    return tags


def github(path, token):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'SpaghUI-Registry-Releases/1',
               'X-GitHub-Api-Version': '2022-11-28'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    with urlopen(Request('https://api.github.com/' + path, headers=headers), timeout=30) as response:
        return json.loads(response.read(4 * 1024 * 1024))


def pack_releases(repository, token):
    owner, name = repository.rstrip('/').split('/')[-2:]
    pages = []
    for page in range(1, MAX_PAGES + 1):
        releases = github(f'repos/{owner}/{name}/releases?per_page=100&page={page}', token)
        if not isinstance(releases, list):
            raise ValueError('Invalid GitHub response.')
        pages.append(releases)
        if len(releases) < 100:
            break
    tags = stable_tags(pages)
    return {'latest': tags[0] if tags else None, 'versions': tags}


def build(catalog, previous, fetch):
    packs = {}
    for pack in sorted(catalog['packs'], key=lambda p: p['id']):
        try:
            packs[pack['id']] = fetch(pack['repository'])
        except (HTTPError, URLError, OSError, ValueError) as exc:
            print(f"{pack['id']}: {exc}", file=sys.stderr)
            # Keep the last known list rather than dropping the pack on a transient error.
            if pack['id'] in previous:
                packs[pack['id']] = previous[pack['id']]
    return {'schema_version': 1, 'packs': packs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text(encoding='utf-8'))
    previous = {}
    if args.previous and args.previous.is_file() and args.previous.stat().st_size:
        try:
            previous = json.loads(args.previous.read_text(encoding='utf-8')).get('packs', {})
        except (ValueError, AttributeError):
            previous = {}
    token = os.environ.get('GH_TOKEN', '')
    data = build(catalog, previous, lambda repository: pack_releases(repository, token))
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"Release list: {len(data['packs'])} / {len(catalog['packs'])} pack(s).")
    return 0


if __name__ == '__main__':
    sys.exit(main())
