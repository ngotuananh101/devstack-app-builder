"""Exercise the patched SPC URL downloader without network access."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_build import REPO


@unittest.skipUnless(shutil.which("php"), "PHP CLI is required")
class PinnedSpcDownload(unittest.TestCase):
    def run_downloader(self, case):
        registry = json.loads((REPO / "runtimes/php/config/spc-source-patches.json").read_text())
        patch = next((p for p in registry["patches"] if p["file"].endswith("/Type/Url.php")), None)
        self.assertIsNotNone(patch, "SPC URL downloader has no SHA-256 gate")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Full pinned post-image includes real download/cache control flow.
            (root / "Url.php").write_text("<?php\n\n" + patch["replace"]["new"])
            fixture = REPO / "tests/fixtures/spc-url.php"
            result = subprocess.run(["php", "-n", str(fixture), str(root), case], text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            return json.loads(result.stdout)

    def test_fresh_download_requires_pinned_bytes(self):
        self.assertEqual(self.run_downloader("valid"), {"verified": True, "cached": True, "temporary": False})
        self.assertEqual(self.run_downloader("mismatch"), {"verified": False, "cached": False, "temporary": False})

    def test_cache_rejects_tampered_bytes_even_with_a_matching_url(self):
        self.assertEqual(self.run_downloader("cache"), {"valid": True, "changed": False, "wrong_name": False})
