"""Trusted issue-form processing. Treat issue text as data, never execute pack code."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if __package__:
    from .build_registry import ROOT, catalog, local_packs, parse_pack, validate_submission
    from .validate_registry import read_json
else:
    from build_registry import ROOT, catalog, local_packs, parse_pack, validate_submission
    from validate_registry import read_json

OWNER = re.compile(r'[a-z0-9][a-z0-9-]{0,38}')
PACK_ID = re.compile(r'[a-z0-9][a-z0-9_-]{0,47}')
REPO = re.compile(r'https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})')
FIELDS = ('Pack ID', 'Pack name', 'GitHub repository', 'Description', 'Category', 'License', 'Minimum SpaghUI version', 'Nodes', 'Confirmations')
CONFIRM = ('I own this GitHub repository.', 'I have tested this pack with SpaghUI.', 'I have published a stable release.')
BOT = 'github-actions[bot]'
CONTEXT = 'registry/submission'


def parse_form(body):
    if not isinstance(body, str) or len(body) > 65536:
        raise ValueError('Missing or oversized form.')
    parts = re.split(r'^### ([^\r\n]+)\r?$', body.replace('\r\n', '\n'), flags=re.M)
    if parts[0].strip() or tuple(parts[1::2]) != FIELDS:
        raise ValueError('Use the submission form and retain all field headings in their original order.')
    fields = dict(zip(parts[1::2], (s.strip() for s in parts[2::2])))
    for key in FIELDS[:-1]:
        if not fields[key] or fields[key] == '_No response_':
            raise ValueError(f'Complete the {key} field.')
    expected = [f'- [x] {s}' for s in CONFIRM]
    if [line.replace('- [X] ', '- [x] ', 1) for line in fields['Confirmations'].splitlines()] != expected:
        raise ValueError('Please tick all three confirmation boxes.')
    return fields


def issue_pack(issue):
    title = issue.get('title', '')
    if title.startswith('[Submit] '):
        kind = 'submit'
    elif title.startswith('[Update] '):
        kind = 'update'
    else:
        raise ValueError('Use the Submit or Update form and keep its title prefix.')
    user = issue.get('user') or {}
    owner = user.get('login', '').lower()
    if user.get('type') != 'User' or not OWNER.fullmatch(owner):
        raise ValueError('A personal GitHub account is required.')
    f = parse_form(issue.get('body'))
    pid = f['Pack ID']
    if not PACK_ID.fullmatch(pid):
        raise ValueError('Pack ID: use up to 48 lowercase letters, digits, underscores or hyphens; start with a letter or digit.')
    repo = REPO.fullmatch(f['GitHub repository'])
    if not repo or repo[1].lower() != owner or repo[2] in {'.', '..'} or repo[2].lower().endswith('.git'):
        raise ValueError('Enter the canonical public GitHub URL of a repository owned by your own account, without .git.')
    nodes = []
    for line in f['Nodes'].splitlines():
        if not line.strip():
            continue
        bits = [x.strip() for x in line.split('|')]
        if len(bits) != 2 or not all(bits):
            raise ValueError('Nodes: enter one technical ID | Display name per line.')
        nodes.append({'id': bits[0], 'name': bits[1]})
    pack = dict(id=pid, name=f['Pack name'], author=user['login'], description=f['Description'],
                repository=f['GitHub repository'], category=f['Category'], license=f['License'],
                min_spaghui_version=f['Minimum SpaghUI version'], nodes=nodes)
    return kind, owner, f'packs/{owner}/{pid}.json', pack


def proposed(issue, existing, schema):
    kind, owner, path, pack = issue_pack(issue)
    old = existing.get(path)
    if kind == 'submit' and old:
        raise ValueError('This pack already exists. Use the Update a pack form.')
    if kind == 'update' and not old:
        raise ValueError('Pack not found under your account. Check its existing Pack ID.')
    if old and old['repository'].lower() != pack['repository'].lower():
        raise ValueError('Repository transfers or renames require maintainer review.')
    if old == pack:
        raise ValueError('No metadata changes found.')
    parse_pack(path, json.dumps(pack).encode())
    catalog({**existing, path: pack}, schema)
    return owner, path, pack


def api(path, method='GET', payload=None):
    cmd = ['gh', 'api', '--method', method, path]
    if payload is not None:
        cmd += ['--input', '-']
    result = subprocess.run(cmd, input=None if payload is None else json.dumps(payload),
                            capture_output=True, text=True, encoding='utf-8')
    if result.returncode:
        # Avoid echoing raw user-controlled API responses to the workflow log.
        raise RuntimeError(f'GitHub API request failed ({method}). Check repository access and Actions permissions.')
    return json.loads(result.stdout) if result.stdout.strip() else None


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def verify_repository(issue, pack, request=api):
    match = REPO.fullmatch(pack['repository'])
    full_name = f'{match[1]}/{match[2]}'
    try:
        repo = request(f'repos/{full_name}')
        release = request(f'repos/{full_name}/releases/latest')
    except RuntimeError as exc:
        raise ValueError('The public repository or its latest stable GitHub Release could not be found.') from exc
    user = issue['user']
    if (repo.get('private') is not False or repo.get('archived') or repo.get('disabled')
            or repo.get('full_name', '').lower() != full_name.lower()
            or repo.get('owner', {}).get('id') != user.get('id')
            or not isinstance(user.get('id'), int)):
        raise ValueError('Repository ownership, public access or canonical URL could not be confirmed.')
    if release.get('draft') is not False or release.get('prerelease') is not False or not re.fullmatch(r'v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', release.get('tag_name', '')):
        raise ValueError('Publish a stable GitHub Release with a version tag such as v1.0.0.')


def status(repo, sha, state, description):
    api(f'repos/{repo}/statuses/{sha}', 'POST', dict(state=state, context=CONTEXT, description=description,
        target_url=f"{os.environ['GITHUB_SERVER_URL']}/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"))


def comment(repo, number, message):
    api(f'repos/{repo}/issues/{number}/comments', 'POST', {'body': message})


def generated_owner(pr, issue, repo, schema, base, head, cwd=ROOT):
    """Authenticate bot PR provenance; verify its exact diff against the current issue."""
    if __package__:
        from .build_registry import tree_packs
    else:
        from build_registry import tree_packs
    number = issue.get('number')
    if (pr.get('user', {}).get('login') != BOT or pr.get('head', {}).get('repo', {}).get('full_name', '').lower() != repo.lower()
            or pr.get('head', {}).get('ref') != f'submissions/issue-{number}'
            or pr.get('base', {}).get('repo', {}).get('full_name', '').lower() != repo.lower()
            or pr.get('base', {}).get('ref') != 'main' or issue.get('state') != 'open'):
        raise ValueError('Invalid automated submission provenance.')
    before = tree_packs(base, cwd)
    owner, path, pack = proposed(issue, before, schema)
    validate_submission(base, head, owner, schema, cwd)
    after = tree_packs(head, cwd)
    if after != {**before, path: pack}:
        raise ValueError('PR content does not match the current issue form.')
    return owner


def run_issue(number):
    repo = os.environ['GITHUB_REPOSITORY']
    branch = f'submissions/issue-{number}'
    issue = api(f'repos/{repo}/issues/{number}')
    if issue.get("pull_request"):
        return
    prs = api(f'repos/{repo}/pulls?state=open&head={repo.split("/")[0]}:{branch}&base=main')
    if len(prs) > 1:
        raise RuntimeError('Multiple PRs for the same issue.')
    pr = prs[0] if prs else None
    if pr and (pr.get('user', {}).get('login') != BOT or pr.get('head', {}).get('repo', {}).get('full_name', '').lower() != repo.lower()):
        raise RuntimeError('Submission branch is not owned by the automation.')
    if issue.get('state') != 'open':
        if pr:
            status(repo, pr['head']['sha'], 'failure', 'Submission issue closed')
            api(f'repos/{repo}/pulls/{pr["number"]}', 'PATCH', {'state': 'closed'})
        return
    if not pr and not issue.get('title', '').startswith(('[Submit] ', '[Update] ')):
        return
    if pr:
        status(repo, pr['head']['sha'], 'pending', 'Rechecking edited submission')
    try:
        schema = read_json(ROOT / 'schema.json')
        owner, path, pack = proposed(issue, local_packs(ROOT), schema)
        verify_repository(issue, pack)
        base = git('rev-parse', 'HEAD')
        file = ROOT / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        git('add', '--', path)
        git('config', 'user.name', BOT)
        git('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
        git('commit', '-m', f'Registry submission #{number}')
        head = git('rev-parse', 'HEAD')
        validate_submission(base, head, owner, schema)
        # Reject changes while processing, rather than silently publishing an older form.
        latest = api(f'repos/{repo}/issues/{number}')
        if latest.get('state') != 'open' or issue_pack(latest) != issue_pack(issue):
            raise ValueError('The form changed during validation. Edit it again to retry.')
        # The namespace is reserved for automation. No force push without an exact lease.
        remote = git('ls-remote', '--heads', 'origin', f'refs/heads/{branch}')
        expected = remote.split()[0] if remote else ''
        if pr and expected != pr['head']['sha']:
            raise RuntimeError('Submission branch changed; retry from the issue.')
        # An orphaned branch after a failed PR creation can be reused only when it is a
        # bot-created branch in this reserved namespace (maintainers must not write here).
        git('push', f'--force-with-lease=refs/heads/{branch}:{expected}', 'origin', f'HEAD:refs/heads/{branch}')
        status(repo, head, 'pending', 'Checking generated pull request')
        if not pr:
            pr = api(f'repos/{repo}/pulls', 'POST', {'title': f'Registry submission #{number}', 'head': branch, 'base': 'main',
                'body': f'Automatically generated from issue #{number}. Review the manifest and repository before merging.\n\nCloses #{number}.'})
        else:
            pr = api(f'repos/{repo}/pulls/{pr["number"]}')
        if pr['head']['sha'] != head:
            raise RuntimeError('PR head does not match generated commit.')
        # Re-read trusted current main; strict branch protection will also enforce freshness.
        git('fetch', '--no-tags', 'origin', 'main')
        current_base = git('rev-parse', 'FETCH_HEAD')
        latest = api(f'repos/{repo}/issues/{number}')
        generated_owner(pr, latest, repo, schema, current_base, head)
        status(repo, head, 'success', 'Pack ownership and metadata validated')
        comment(repo, number, f'Your submission passed automatic checks. Pull request #{pr["number"]} is ready for maintainer review. No pack is published until the PR is merged.')
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        if pr:
            # Always fail the current head, not an outdated revision.
            current = api(f'repos/{repo}/pulls/{pr["number"]}')
            status(repo, current['head']['sha'], 'failure', 'Submission needs correction')
        # Fence user-derived error text without allowing markdown mentions or hidden commands.
        message = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else 'Automation could not complete. Please contact a maintainer.'
        safe = message.replace('`', "'").replace('@', '＠')[:1500]
        comment(repo, number, 'Your submission needs attention. Correct the form by editing this issue (keep the field headings).\n\n```text\n' + safe + '\n```')
        raise


def validate_pr(number, base, head, author):
    repo = os.environ['GITHUB_REPOSITORY']
    schema = read_json(ROOT / 'schema.json')
    if author == BOT:
        pr = api(f'repos/{repo}/pulls/{number}')
        match = re.fullmatch(r'submissions/issue-([1-9][0-9]*)', pr.get('head', {}).get('ref', ''))
        if not match or pr['head']['sha'] != head:
            raise ValueError('Invalid automated PR branch or SHA.')
        issue = api(f'repos/{repo}/issues/{match[1]}')
        generated_owner(pr, issue, repo, schema, base, head)
        verify_repository(issue, issue_pack(issue)[3])
    else:
        validate_submission(base, head, author, schema)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    issue = sub.add_parser('issue'); issue.add_argument('number', type=int)
    pr = sub.add_parser('validate-pr'); pr.add_argument('number', type=int); pr.add_argument('base'); pr.add_argument('head'); pr.add_argument('author')
    args = p.parse_args()
    try:
        if args.command == 'issue':
            run_issue(args.number)
        else:
            validate_pr(args.number, args.base, args.head, args.author)
        return 0
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        # Do not echo arbitrary issue content as workflow commands.
        print('Submission validation failed; see issue feedback or PR checks.', file=sys.stderr)
        if isinstance(exc, (ValueError, RuntimeError)):
            print('  ' + str(exc).replace('\n', '\n  '), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
