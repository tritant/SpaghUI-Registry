"""Build the public catalog from individual pack metadata (no pack code)."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from .validate_registry import ROOT, unique_keys, reject_constant, read_json, validate
else:
    from validate_registry import ROOT, unique_keys, reject_constant, read_json, validate

PATH_RE = re.compile(r"packs/([a-z0-9][a-z0-9-]{0,38})/([a-z0-9][a-z0-9_-]{0,47})\.json")
MAX_BYTES = 256 * 1024


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd)


def parse_pack(path, content):
    match = PATH_RE.fullmatch(path)
    if not match:
        raise ValueError(f'Invalid pack path: {path!r}')
    owner, pack_id = match.groups()
    if len(content) > MAX_BYTES:
        raise ValueError(f'{path}: manifest exceeds 256 KiB')
    pack = json.loads(content.decode('utf-8'), object_pairs_hook=unique_keys,
                      parse_constant=reject_constant)
    if not isinstance(pack, dict) or pack.get('id') != pack_id:
        raise ValueError(f'{path}: filename must match the pack id')
    repo = pack.get('repository')
    if not isinstance(repo, str) or not repo.lower().startswith(f'https://github.com/{owner}/'):
        raise ValueError(f'{path}: repository owner must match the owner directory')
    return pack


def tree_packs(ref, cwd=ROOT):
    """Read raw Git blobs, never check out the submitted tree."""
    result = {}
    for entry in git('ls-tree', '-r', '-z', ref, '--', 'packs', cwd=cwd).split(b'\0'):
        if not entry:
            continue
        meta, rawpath = entry.split(b'\t', 1)
        mode, kind, oid = meta.decode('ascii').split()
        path = rawpath.decode('utf-8')
        if mode != '100644' or kind != 'blob':
            raise ValueError(f'{path!r}: only ordinary non-executable files allowed')
        if path == 'packs/.gitkeep':
            if git('cat-file', '-s', oid, cwd=cwd).strip() != b'0':
                raise ValueError('packs/.gitkeep must be empty')
            continue
        if not PATH_RE.fullmatch(path):
            raise ValueError(f'Invalid pack path: {path!r}')
        if int(git('cat-file', '-s', oid, cwd=cwd)) > MAX_BYTES:
            raise ValueError(f'{path}: manifest exceeds 256 KiB')
        result[path] = parse_pack(path, git('cat-file', 'blob', oid, cwd=cwd))
    return result


def local_packs(root):
    result = {}
    directory = root / 'packs'
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError('Missing or invalid packs directory')
    for p in sorted(directory.rglob('*')):
        path = p.relative_to(root).as_posix()
        if p.is_symlink():
            raise ValueError(f'{path}: symbolic links not allowed')
        if p.is_dir():
            if not re.fullmatch(r'packs/[a-z0-9][a-z0-9-]{0,38}', path):
                raise ValueError(f'Invalid directory: {path}')
            continue
        if not p.is_file():
            raise ValueError(f'Invalid file: {path}')
        if path == 'packs/.gitkeep' and p.stat().st_size == 0:
            continue
        if p.stat().st_size > MAX_BYTES:
            raise ValueError(f'{path}: manifest exceeds 256 KiB')
        result[path] = parse_pack(path, p.read_bytes())
    return result


def catalog(packs, schema):
    data = {'schema_version': 1, 'packs': sorted(packs.values(), key=lambda p: p['id'])}
    errors = validate(data, schema)
    if errors:
        raise ValueError('\n'.join(errors))
    return data


def validate_submission(base, head, author, schema, cwd=ROOT):
    # Require the actual trusted base to be included, not a stale snapshot.
    if subprocess.run(['git', 'merge-base', '--is-ancestor', base, head], cwd=cwd).returncode:
        raise ValueError('Update your PR branch from main and try again.')
    author = author.lower()
    changes = [p.decode('utf-8') for p in git('diff', '--no-renames', '--name-only', '-z', base, head, '--', cwd=cwd).split(b'\0') if p]
    if not changes:
        raise ValueError('No pack changes found')
    for path in changes:
        match = PATH_RE.fullmatch(path)
        if not match or match.group(1) != author:
            raise ValueError(f'Only packs/{author}/<pack-id>.json may be changed: {path!r}')
    before = tree_packs(base, cwd)
    after = tree_packs(head, cwd)
    for path in changes:
        if path not in after:
            raise ValueError(f'{path}: removals require maintainer review; contact a maintainer')
        if path in before and before[path]['repository'].lower() != after[path]['repository'].lower():
            raise ValueError(f'{path}: repository changes require maintainer review')
    return catalog(after, schema)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--base')
    parser.add_argument('--head')
    parser.add_argument('--author')
    args = parser.parse_args()
    try:
        schema = read_json(ROOT / 'schema.json')
        if any((args.base, args.head, args.author)):
            if not all((args.base, args.head, args.author)):
                raise ValueError('--base, --head and --author must be provided together')
            data = validate_submission(args.base, args.head, args.author, schema)
        else:
            data = catalog(local_packs(ROOT), schema)
        if args.output:
            args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f"Registry valid: {len(data['packs'])} pack(s), {sum(len(p['nodes']) for p in data['packs'])} node(s).")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'Registry validation failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
