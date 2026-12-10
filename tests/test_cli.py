import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class TestCLI(unittest.TestCase):
    def run_cli(self, payload, *, use_file=False):
        command = [sys.executable, "-m", "citecheck"]
        env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
        data = json.dumps(payload)
        with tempfile.TemporaryDirectory() as tmp:
            if use_file:
                path = Path(tmp) / "citations.json"
                path.write_text(data, encoding="utf-8")
                command.append(str(path))
            return subprocess.run(
                command, input="" if use_file else data,
                capture_output=True, text=True, env=env, check=False,
            )

    def test_rejects_missing_or_invalid_array(self):
        for payload in ({}, {"citations": "not an array"}, None):
            with self.subTest(payload=payload):
                result = self.run_cli(payload)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertEqual(
                    json.loads(result.stderr)["error"],
                    "Expected a citations array, or an object with a citations array.",
                )

    def test_rejects_nonobject_entries(self):
        result = self.run_cli({"citations": [None]}, use_file=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(json.loads(result.stderr)["error"], "Citation 1 must be an object.")

    def test_accepts_empty_wrapped_and_bare_arrays(self):
        for use_file, payload in ((False, {"citations": []}), (True, [])):
            with self.subTest(use_file=use_file):
                result = self.run_cli(payload, use_file=use_file)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                self.assertEqual(json.loads(result.stdout)["citations"], [])
