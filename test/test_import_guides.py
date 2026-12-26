"""Exercise the release CLI against a disposable Kit and documentation site."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ImportGuidesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.docs = self.root / "kit/docs"
        self.guides = self.root / "site/guides"
        self.script = self.root / "site/scripts/import_guides.py"
        for directory in (self.docs, self.guides, self.script.parent):
            directory.mkdir(parents=True)
        shutil.copyfile(ROOT / "scripts/import_guides.py", self.script)
        (self.guides.parent / "LICENSE").write_text("License\n", encoding="utf-8")
        (self.docs.parent / "THIRD_PARTY_NOTICES.md").write_text("# Third-party notices\n", encoding="utf-8")
        for guide in (ROOT / "guides").glob("*.md"):
            (self.docs / guide.name).write_text("# Private title\n\n## New heading\n", encoding="utf-8")
            (self.guides / guide.name).write_text("## Published heading\n", encoding="utf-8")

    def run_import(self, *args):
        return subprocess.run(
            [sys.executable, str(self.script), "--source", str(self.docs.parent), *args],
            cwd=self.root, capture_output=True, text=True,
        )

    def snapshot(self):
        return {
            path: (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
            for path in self.root.rglob("*")
        }

    def test_check_does_not_create_or_overwrite_outputs(self):
        (self.guides / "theme.md").unlink()
        (self.docs / "theme.md").write_text("[Next](./list.md#new-heading)", encoding="utf-8")
        before = self.snapshot()
        result = self.run_import("--check")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_links_fail_before_any_writes(self):
        for href in (
            "unknown.md", "subdir/theme.md", "../theme.md", "./internal/notes.md#private",
            "subdir/notes(1).md", "%2e%2e/theme.md", "list.md#New-heading",
            "list.md#published-heading", "localization.md#new-heading", "#missing",
            "theme.md#private-title", "./list.md?view=full#missing",
        ):
            for args in (("--check",), ()):
                with self.subTest(href=href, args=args):
                    (self.docs / "support-prompt.md").write_text(f"[Read]({href})", encoding="utf-8")
                    before = self.snapshot()
                    result = self.run_import(*args)
                    self.assertEqual(self.snapshot(), before)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("support-prompt.md", result.stderr)
                    self.assertIn(href, result.stderr)

    def test_output_preserves_suffixes_and_uses_the_published_heading_set(self):
        (self.docs / "list.md").write_text(
            "# Lists\n\n## Use `Item` & filters!\n\n## Use `Item` & filters!\n\n## Details {#custom}\n",
            encoding="utf-8",
        )
        (self.docs / "theme.md").write_text(
            '# Theme\n\n## Local\n[Here](#local) [List](./list.md?q=1#use-item--filters-1 "Title")\n'
            '[Details](list.md#custom) [Manual](component-contract.md#published-heading)\n'
            '[more]: localization.md#published%2Dheading\n',
            encoding="utf-8",
        )
        result = self.run_import()
        self.assertEqual(result.returncode, 0, result.stderr)
        output = (self.guides / "theme.md").read_text(encoding="utf-8")
        self.assertTrue(output.endswith(
            '## Local\n[Here](#local) [List]({{ site.baseurl }}{% link guides/list.md %}?q=1#use-item--filters-1 "Title")\n'
            '[Details]({{ site.baseurl }}{% link guides/list.md %}#custom) '
            '[Manual]({{ site.baseurl }}{% link guides/component-contract.md %}#published-heading)\n'
            '[more]: {{ site.baseurl }}{% link guides/localization.md %}#published%2Dheading\n'
        ), output)

    def test_external_links_liquid_and_examples_are_untouched(self):
        body = (
            "[Web](https://example.org/a(b.md)?q=1#outside) [CDN](//example.org/file.md)\n"
            "[Mail](mailto:hello@example.md) [Asset](images/pic.png) (private.md)\n"
            "[Built]({{ site.baseurl }}{% link guides/list.md %}#selection)\n"
            "`[example](private.md)`\n\n~~~md\n[example](../draft.md)\n~~~\n"
            "\n```md\n[more](secret.md)\n```\n"
        )
        (self.docs / "theme.md").write_text(body, encoding="utf-8")
        result = self.run_import()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.guides / "theme.md").read_text(encoding="utf-8").endswith(body))

    def test_fenced_headings_are_not_targets(self):
        (self.docs / "theme.md").write_text("```md\n## Example\n```\n\n[Bad](#example)", encoding="utf-8")
        result = self.run_import("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("#example", result.stderr)

    def test_reference_definition_cannot_bypass_validation(self):
        (self.docs / "theme.md").write_text(
            "[Read][guide]\n\n[guide]: <nested/list.md#new-heading>\n", encoding="utf-8",
        )
        result = self.run_import("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("nested/list.md#new-heading", result.stderr)
