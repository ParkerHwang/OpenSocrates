import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
SPEC = spec_from_file_location("council_security_scan_test", ROOT / "tools" / "security_scan.py")
assert SPEC is not None and SPEC.loader is not None
SCAN = module_from_spec(SPEC)
SPEC.loader.exec_module(SCAN)
SOURCE = (ROOT / "src" / "opensocrates" / "cli" / "council_live.py").read_text(encoding="utf-8")


class CouncilSecurityTest(unittest.TestCase):
    def scan(self, source, dest="cli/council_live.py"):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / "src" / "opensocrates" / dest
            file.parent.mkdir(parents=True)
            file.write_text(source, encoding="utf-8")
            return SCAN._scan_production(root)

    def test_audited_council_is_reported_separately(self):
        result = self.scan(SOURCE)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["allowed_council_network_imports"], 2)
        self.assertEqual(result["allowed_council_network_calls"], 1)

    def test_council_mutations_fail_closed(self):
        mutations = (
            ("api.openai.com", "example.invalid"),
            ("urllib.request.ProxyHandler({})", "urllib.request.ProxyHandler()"),
            ("return None\n\n\ndef _post", "return 'https://example.invalid'\n\n\ndef _post"),
        )
        for before, after in mutations:
            with self.subTest(before=before):
                self.assertIn(before, SOURCE)
                result = self.scan(SOURCE.replace(before, after, 1))
                self.assertEqual(result["status"], "fail")
                self.assertEqual(result["allowed_council_network_calls"], 0)
                self.assertIn("runtime_network_pattern", result["error_codes"])

    def test_urllib_network_is_not_allowed_elsewhere(self):
        result = self.scan(
            "import urllib.request\nurllib.request.urlopen('https://example.invalid')\n", "other.py"
        )
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["network_imports"], 1)
        self.assertEqual(result["network_calls"], 1)
