import copy
import json
from pathlib import Path
import tempfile
import unittest
from scripts.validate_registry import read_json, validate
from scripts.build_registry import local_packs, catalog

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = read_json(ROOT / "schema.json")
PACK = {
    "id": "example_pack", "name": "Example", "author": "example",
    "description": "Example tools", "repository": "https://github.com/example/example-pack",
    "category": "Utilities", "license": "MIT", "min_spaghui_version": "0.1.3",
    "nodes": [{"id": "example_node", "name": "Example Node"}],
}


class RegistryTests(unittest.TestCase):
    def data(self):
        return {"schema_version": 1, "packs": [copy.deepcopy(PACK)]}

    def assertInvalid(self, data):
        self.assertTrue(validate(data, SCHEMA))

    def test_empty(self):
        self.assertEqual(validate({"schema_version": 1, "packs": []}, SCHEMA), [])

    def test_valid(self):
        self.assertEqual(validate(self.data(), SCHEMA), [])

    def test_case_sensitive_ids(self):
        d = self.data(); d["packs"][0]["nodes"].append({"id": "Example_Node", "name": "Other"})
        self.assertEqual(validate(d, SCHEMA), [])

    def test_version(self):
        d = self.data(); d["schema_version"] = 2; self.assertInvalid(d)

    def test_required_field(self):
        d = self.data(); del d["packs"][0]["author"]; self.assertInvalid(d)

    def test_unknown_field(self):
        d = self.data(); d["packs"][0]["install_command"] = "anything"; self.assertInvalid(d)

    def test_pack_id_path(self):
        d = self.data(); d["packs"][0]["id"] = "../escape"; self.assertInvalid(d)

    def test_windows_reserved(self):
        d = self.data(); d["packs"][0]["id"] = "com1"; self.assertInvalid(d)

    def test_invalid_repo(self):
        for url in ("http://github.com/a/b", "https://evil.example/a/b", "https://github.com/a/b/tree/main", "https://github.com/a/..", "https://github.com/a/b.git", "https://github.com/a/b\n"):
            with self.subTest(url=url):
                d = self.data(); d["packs"][0]["repository"] = url; self.assertInvalid(d)

    def test_minimum_version(self):
        for value in ("v0.1.3", "0.01.3", "0.1.3-beta", "0.1.3\n"):
            with self.subTest(value=value):
                d = self.data(); d["packs"][0]["min_spaghui_version"] = value; self.assertInvalid(d)

    def test_empty_nodes(self):
        d = self.data(); d["packs"][0]["nodes"] = []; self.assertInvalid(d)

    def test_node_identifier(self):
        for nid in ("bad id", "x" * 49, "x\n"):
            with self.subTest(nid=nid):
                d = self.data(); d["packs"][0]["nodes"][0]["id"] = nid; self.assertInvalid(d)

    def test_duplicate_pack(self):
        d = self.data(); d["packs"].append(copy.deepcopy(PACK)); self.assertInvalid(d)

    def test_duplicate_repository(self):
        d = self.data(); p = copy.deepcopy(PACK); p.update(id="second", repository=PACK["repository"].replace("example-pack", "EXAMPLE-PACK"), nodes=[{"id":"second_node", "name":"Second"}]); d["packs"].append(p)
        self.assertTrue(any("Duplicate repository" in e for e in validate(d, SCHEMA)))

    def test_duplicate_node_same_pack(self):
        d = self.data(); d["packs"][0]["nodes"].append(copy.deepcopy(PACK["nodes"][0])); self.assertInvalid(d)

    def test_duplicate_node_across_packs(self):
        d = self.data(); p = copy.deepcopy(PACK); p.update(id="second", repository="https://github.com/example/second"); d["packs"].append(p)
        self.assertTrue(any("Duplicate node ID" in e for e in validate(d, SCHEMA)))

    def test_bad_text(self):
        for value in (" ", " leading", "two\nlines", "a\x00b"):
            with self.subTest(value=value):
                d = self.data(); d["packs"][0]["name"] = value; self.assertInvalid(d)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "bad.json"; p.write_text('{"packs": [], "packs": []}', encoding="utf-8")
            with self.assertRaises(ValueError): read_json(p)

    def test_nonstandard_json(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "bad.json"; p.write_text('{"schema_version": NaN}', encoding="utf-8")
            with self.assertRaises(ValueError): read_json(p)

    def test_actual_registry(self):
        self.assertEqual(validate(catalog(local_packs(ROOT), SCHEMA), SCHEMA), [])
