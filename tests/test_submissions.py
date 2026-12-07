import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from scripts.build_registry import catalog, local_packs, parse_pack, validate_submission
from scripts.validate_registry import read_json

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = read_json(ROOT / 'schema.json')


def pack(owner='alice', pid='alice_tools', node='alice_node'):
    return dict(id=pid, name='Tools', author=owner, description='Example tools',
                repository=f'https://github.com/{owner}/{pid}', category='Utilities',
                license='MIT', min_spaghui_version='0.1.3', nodes=[dict(id=node, name='Node')])


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        (self.root / 'README.md').write_text('trusted')
        (self.root / 'packs').mkdir()
        (self.root / 'packs/.gitkeep').touch()
        self.put(pack('bob', 'bob_tools', 'bob_node'), 'bob')
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.PIPE).decode().strip()

    def put(self, data, owner='alice', filename=None):
        p = self.root / 'packs' / owner / (filename or f"{data['id']}.json")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data))
        return p

    def commit(self):
        self.git('add', '-A'); self.git('commit', '-qm', 'change'); return self.git('rev-parse', 'HEAD')

    def check(self, author='alice', base=None):
        return validate_submission(base or self.base, self.commit(), author, SCHEMA, self.root)

    def test_new_pack(self):
        self.put(pack()); self.assertEqual(len(self.check()['packs']), 2)

    def test_owner_case(self):
        self.put(pack()); self.check('Alice')

    def test_modify_own(self):
        p = pack('bob', 'bob_tools', 'bob_node'); p['description'] = 'Updated'; self.put(p, 'bob'); self.check('bob')

    def test_modify_other(self):
        p = pack('bob', 'bob_tools', 'bob_node'); p['description'] = 'Changed'; self.put(p, 'bob')
        with self.assertRaisesRegex(ValueError, 'Only packs/alice'): self.check()

    def test_delete_other(self):
        (self.root / 'packs/bob/bob_tools.json').unlink()
        with self.assertRaisesRegex(ValueError, 'Only packs/alice'): self.check()

    def test_delete_own(self):
        (self.root / 'packs/bob/bob_tools.json').unlink()
        with self.assertRaisesRegex(ValueError, 'removals require'): self.check('bob')

    def test_rename_other(self):
        (self.root / 'packs/bob/bob_tools.json').rename(self.root / 'packs/bob/stolen.json')
        with self.assertRaises(ValueError): self.check()

    def test_forge_owner(self):
        self.put(pack('bob', 'new_tools', 'new_node'))
        with self.assertRaisesRegex(ValueError, 'repository owner'): self.check()

    def test_repo_redirect(self):
        p = pack('bob', 'bob_tools', 'bob_node'); p['repository'] = 'https://github.com/bob/other'; self.put(p, 'bob')
        with self.assertRaisesRegex(ValueError, 'repository changes'): self.check('bob')

    def test_wrong_filename(self):
        self.put(pack(), filename='wrong.json')
        with self.assertRaisesRegex(ValueError, 'filename'): self.check()

    def test_duplicate_node(self):
        self.put(pack(node='bob_node'))
        with self.assertRaisesRegex(ValueError, 'Duplicate node ID'): self.check()

    def test_duplicate_pack(self):
        self.put(pack(pid='bob_tools'))
        with self.assertRaisesRegex(ValueError, 'Duplicate pack ID'): self.check()

    def test_generated_catalog_change(self):
        (self.root / 'registry.json').write_text('{}'); self.put(pack())
        with self.assertRaises(ValueError): self.check()

    def test_validator_or_workflow_change(self):
        for path in ('scripts/validate_registry.py', '.github/workflows/validate.yml', 'requirements-dev.txt'):
            with self.subTest(path=path):
                self.git('reset', '--hard', self.base)
                p = self.root / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('untrusted')
                with self.assertRaises(ValueError): self.check()

    def test_symlink(self):
        p = self.root / 'packs/alice/alice_tools.json'; p.parent.mkdir(); p.symlink_to('../../README.md')
        with self.assertRaisesRegex(ValueError, 'ordinary non-executable'): self.check()

    @unittest.skipIf(__import__('os').name == 'nt', 'POSIX executable bit test')
    def test_executable(self):
        p = self.put(pack()); p.chmod(0o755)
        with self.assertRaisesRegex(ValueError, 'ordinary non-executable'): self.check()

    def test_oversize(self):
        p = self.put(pack()); p.write_bytes(b' ' * (256*1024+1))
        with self.assertRaisesRegex(ValueError, '256 KiB'): self.check()

    def test_stale_branch(self):
        (self.root / 'README.md').write_text('updated main'); newer = self.commit()
        self.git('checkout', '--detach', self.base); self.put(pack())
        with self.assertRaisesRegex(ValueError, 'Update your PR'): self.check(base=newer)

    def test_local_matches_git(self):
        self.put(pack()); result = self.check(); self.assertEqual(result, catalog(local_packs(self.root), SCHEMA))

    def test_deterministic_sort(self):
        self.put(pack()); result = self.check(); self.assertEqual([x['id'] for x in result['packs']], ['alice_tools', 'bob_tools'])

    def test_bad_json(self):
        p = self.put(pack()); p.write_text('{"id": "alice_tools", "id": "alice_tools"}')
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON key'): self.check()

    def test_empty_manifest(self):
        p = self.put(pack()); p.write_text('null')
        with self.assertRaises(ValueError): self.check()
