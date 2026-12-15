import unittest
from urllib.error import URLError
from scripts.build_releases import build, stable_tags


def release(tag, draft=False, prerelease=False):
    return {'tag_name': tag, 'draft': draft, 'prerelease': prerelease}


CATALOG = {'schema_version': 1, 'packs': [
    {'id': 'b_pack', 'repository': 'https://github.com/example/b'},
    {'id': 'a_pack', 'repository': 'https://github.com/example/a'},
]}


class ReleaseListTests(unittest.TestCase):
    def test_stable_tags_only_in_github_order(self):
        pages = [[release('1.3.0-rc1', prerelease=True), release('1.2.0'), release('1.2.1', draft=True), release('1.1.0')],
                 [release('1.1.0'), release('bad\ntag'), release('1.0.0')]]
        self.assertEqual(stable_tags(pages), ['1.2.0', '1.1.0', '1.0.0'])

    def test_build_sorted_with_latest(self):
        data = build(CATALOG, {}, lambda repo: {'latest': repo[-1], 'versions': [repo[-1]]})
        self.assertEqual(list(data['packs']), ['a_pack', 'b_pack'])
        self.assertEqual(data['packs']['a_pack'], {'latest': 'a', 'versions': ['a']})

    def test_transient_error_keeps_previous_list(self):
        def fetch(repo):
            if repo.endswith('/a'):
                raise URLError('offline')
            return {'latest': None, 'versions': []}
        previous = {'a_pack': {'latest': '1.0.0', 'versions': ['1.0.0']}}
        data = build(CATALOG, previous, fetch)
        self.assertEqual(data['packs']['a_pack'], previous['a_pack'])
        self.assertEqual(data['packs']['b_pack'], {'latest': None, 'versions': []})


if __name__ == '__main__':
    unittest.main()
