import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import sources, start


class SourceTests(unittest.TestCase):
    def test_content_and_attributes(self):
        parser = sources.Text()
        parser.feed(
            "<title>Guidance</title><nav>skip menu</nav><main><script>skip script</script>"
            '<icon-navigation x-title="Rights" x-description="Important"></icon-navigation>'
            + "<p>## Buyer requirements &amp; evidence</p>" * 20
            + "</main>"
        )
        title, body = parser.result()
        self.assertEqual(title, "Guidance")
        self.assertNotIn("skip", body)
        self.assertNotIn("## ", body)
        self.assertIn("Rights", body)
        self.assertIn("requirements & evidence", body)

    def test_failed_download_aborts_refresh(self):
        with patch.object(sources, "fetch", return_value=None):
            with self.assertRaises(SystemExit):
                sources.collect()

    def test_all_note_urls_are_in_the_catalogue(self):
        urls = {
            line.split("\t")[1]
            for line in Path("scripts/sources.tsv").read_text().splitlines()
        }
        self.assertTrue(all(url.startswith("https://") for url in urls))
        for file in Path("knowledge").glob("*.md"):
            for line in file.read_text().splitlines():
                if line.startswith("https://"):
                    self.assertIn(line, urls)

    def test_signed_snapshot_offline_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = dict(
                kind="Engineering",
                url="https://example.org/",
                title="Test",
                body="Public content " * 40,
                sha256="sample",
            )
            sources.save([page], root / "public")
            with patch.object(sources, "fetch", side_effect=AssertionError):
                notes = start.updates(root)
            self.assertIn(page["body"], notes[-1])
            manifest = json.loads((root / "public/manifest.json").read_text())
            self.assertNotIn("body", manifest[0])
            (root / "public/library.json").write_text("[]")
            with self.assertRaises(subprocess.CalledProcessError):
                start.updates(root)
