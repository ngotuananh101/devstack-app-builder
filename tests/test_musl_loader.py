"""musl loader download fallback and checksum contracts."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_build import REPO, load

PRIMARY = "https://musl.libc.org/releases/musl-1.2.5.tar.gz"
MIRROR = "https://distfiles.alpinelinux.org/distfiles/v3.21/musl-1.2.5.tar.gz"
ARCHIVE = b"verified archive fixture"


class MuslDownloadContracts(unittest.TestCase):
    def setUp(self):
        self.loader = load("musl_loader")

    def fetch(self, first_error=None, first_bytes=ARCHIVE, mirror_bytes=ARCHIVE):
        pin = self.loader.config(REPO / "runtimes/php")
        pin["sha256"] = hashlib.sha256(ARCHIVE).hexdigest()
        urls = []

        def download(argv, *, check):
            url = argv[-1]
            urls.append(url)
            output = Path(argv[argv.index("--output") + 1])
            if url == PRIMARY and first_error is not None:
                output.write_bytes(b"incomplete transfer")
                raise subprocess.CalledProcessError(first_error, argv)
            if url == MIRROR:
                self.assertFalse(output.exists(), "partial primary download must be removed")
            output.write_bytes(first_bytes if url == PRIMARY else mirror_bytes)

        with tempfile.TemporaryDirectory() as tmp:
            downloads = Path(tmp) / "downloads"
            with patch.object(self.loader.subprocess, "run", side_effect=download):
                if first_bytes != ARCHIVE or (first_error is not None and mirror_bytes != ARCHIVE):
                    with self.assertRaisesRegex(ValueError, "digest mismatch"):
                        self.loader.fetch(pin, downloads)
                    self.assertEqual(list(downloads.iterdir()), [])
                else:
                    archive = self.loader.fetch(pin, downloads)
                    self.assertEqual(archive.name, "musl-1.2.5.tar.gz")
                    self.assertEqual(archive.read_bytes(), ARCHIVE)
        return urls

    def test_primary_success_does_not_use_mirror(self):
        self.assertEqual(self.fetch(), [PRIMARY])

    def test_http_failure_or_timeout_falls_back_to_verified_alpine_archive(self):
        for code in (22, 28):
            with self.subTest(curl_exit=code):
                self.assertEqual(self.fetch(first_error=code), [PRIMARY, MIRROR])

    def test_wrong_mirror_checksum_leaves_no_archive(self):
        self.assertEqual(self.fetch(first_error=22, mirror_bytes=b"wrong"), [PRIMARY, MIRROR])

    def test_wrong_primary_checksum_fails_closed_without_mirror(self):
        self.assertEqual(self.fetch(first_bytes=b"wrong"), [PRIMARY])
