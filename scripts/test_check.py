#!/usr/bin/env python3
"""The rules that keep unsafe plugins out, proved on broken copies of this repository."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tree = Path(self.tmp.name) / "tree"
        shutil.copytree(ROOT, self.tree, ignore=shutil.ignore_patterns(".git"))

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self):
        args = [sys.executable, "-I", str(ROOT / "scripts/check.py"), "--root", str(self.tree)]
        return subprocess.run(args, capture_output=True, text=True)

    def red(self, expected):
        run = self.run_check()
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertIn(expected, run.stdout)

    def ship(self, name, text):
        """Adds a file to the example plugin with every hash in order, so only the content is at fault."""
        folder = self.tree / "ui/word-count"
        (folder / name).write_text(text)
        manifest = json.loads((folder / "plugin.json").read_text())
        manifest["files"][name] = hashlib.sha256(text.encode()).hexdigest()
        (folder / "plugin.json").write_text(json.dumps(manifest))
        data = (folder / "plugin.json").read_bytes()
        index = json.loads((self.tree / "index.json").read_text())
        meta = index["ui"][0]["manifest"]
        meta["size"], meta["sha256"] = len(data), hashlib.sha256(data).hexdigest()
        (self.tree / "index.json").write_text(json.dumps(index))

    def test_repository_is_green(self):
        run = self.run_check()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_network_in_a_script(self):
        for code in ('fetch("https://example.com")', "window.top.close()", "location = 'x'", "import('x')"):
            self.ship("main.js", code)
            self.red("main.js uses")

    def test_css_that_loads(self):
        for css in ("a{background:url(//x)}", '@import "x";', "a{background:u\\72l(//x)}"):
            self.ship("style.css", css)
            self.red("style.css may not use")

    def test_minified(self):
        self.ship("main.js", "a=1;" * 200)
        self.red("minified")

    def test_wasm_without_matching_source(self):
        source = self.tree / "plugins/sortlines/main.go"
        source.write_text(source.read_text() + "\nfunc init() { println(1) }\n")
        self.red("not what the source builds")
        source.unlink()
        self.red("no Go source")


if __name__ == "__main__":
    unittest.main()
