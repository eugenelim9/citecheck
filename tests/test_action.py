import os, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "action" / "run_check.py"
FAKE = ROOT / "tests" / "fixtures" / "fake_citecheck.py"

def run(path, cmd=None, fail_on="unsupported,unreachable"):
    d = tempfile.mkdtemp()
    summ = os.path.join(d, "s.md")
    env = dict(os.environ, CITECHECK_PATH=path, CITECHECK_FAIL_ON=fail_on, GITHUB_STEP_SUMMARY=summ,
               CITECHECK_CMD=cmd or f'"{sys.executable}" "{FAKE}"')
    r = subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True, cwd=d)
    return r, (open(summ).read() if os.path.exists(summ) else "")

class T(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        for n in ("ok1.json", "fail1.json", "boom1.json"):
            (self.d / n).write_text("{}")
    def test_pass(self):
        r, s = run(str(self.d / "ok1.json")); self.assertEqual(r.returncode, 0); self.assertIn("| supported |", s)
    def test_fail_on_unsupported(self):
        r, s = run(str(self.d / "fail1.json")); self.assertEqual(r.returncode, 1)
        self.assertIn("::error", r.stdout); self.assertIn("1 failing", s)
    def test_fail_on_configurable(self):
        r, _ = run(str(self.d / "fail1.json"), fail_on="unreachable"); self.assertEqual(r.returncode, 0)
    def test_glob(self):
        r, s = run(str(self.d / "*1.json")); self.assertEqual(r.returncode, 1); self.assertIn("3 file", s.replace("3 citations in 3 file", "3 file"))
    def test_cli_error(self):
        r, _ = run(str(self.d / "boom1.json")); self.assertEqual(r.returncode, 1)
    def test_no_match(self):
        r, _ = run(str(self.d / "nope*.json")); self.assertEqual(r.returncode, 2)
    def test_real_cli_invalid_input_nonzero(self):
        bad = self.d / "bad.json"; bad.write_text("not json")
        r, _ = run(str(bad), cmd=f'"{sys.executable}" -m citecheck'.replace('-m citecheck', '-m citecheck'))
        self.assertNotEqual(r.returncode, 0)
if __name__ == "__main__": unittest.main()
