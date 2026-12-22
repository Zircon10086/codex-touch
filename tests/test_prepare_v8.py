"""Verify cache hits and failed downloads without network access."""
import hashlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

artifact = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/prepare-v8.py"))["artifact"]
digest = hashlib.sha256(b"synthetic").hexdigest()


class V8Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def test_verified_pair_member_is_reused(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b"synthetic")) as fetch:
            for _ in range(2):
                path = artifact(self.directory, "1.2.3", "fixture.rs", digest)
                self.assertEqual(path.read_bytes(), b"synthetic")
            fetch.assert_called_once()

    def test_bad_download_is_not_cached(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b"partial")):
            with self.assertRaises(ValueError):
                artifact(self.directory, "1.2.3", "fixture.rs", digest)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_bad_cache_is_rejected_without_replacing_files(self):
        path = self.directory / "fixture.rs"
        path.write_bytes(b"unknown")
        with self.assertRaises(ValueError):
            artifact(self.directory, "1.2.3", path.name, digest)
        self.assertEqual(path.read_bytes(), b"unknown")
        (self.directory / "link.rs").symlink_to(path)
        with self.assertRaises(ValueError):
            artifact(self.directory, "1.2.3", "link.rs", hashlib.sha256(b"unknown").hexdigest())


if __name__ == "__main__":
    unittest.main()
