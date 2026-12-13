"""Run citecheck over files/globs; write a job summary; exit 1 on failing verdicts."""
import glob, json, os, shlex, subprocess, sys

def main(argv=None):
    pattern = os.environ.get("CITECHECK_PATH", "")
    fail_on = {v.strip() for v in os.environ.get("CITECHECK_FAIL_ON", "unsupported,unreachable").split(",") if v.strip()}
    cmd = shlex.split(os.environ.get("CITECHECK_CMD", "citecheck"))
    files = sorted(f for p in pattern.split() for f in glob.glob(p, recursive=True) if os.path.isfile(f))
    if not files:
        print(f"::error::no files matched {pattern!r}"); return 2
    rows, bad, errors = [], 0, 0
    for f in files:
        r = subprocess.run(cmd + [f], capture_output=True, text=True)
        if r.returncode != 0:
            errors += 1
            print(f"::error file={f}::citecheck failed (exit {r.returncode}): {r.stderr.strip()[:300]}")
            rows.append((f, "-", "error", r.stderr.strip()[:80])); continue
        for c in json.loads(r.stdout).get("citations", []):
            v = c.get("verdict", "?")
            if v in fail_on:
                bad += 1
                print(f"::error file={f}::{v}: {c.get('url')}")
            rows.append((f, c.get("url", ""), v, c.get("error") or ""))
    lines = ["## citecheck", "", f"{len(rows)} citations in {len(files)} file(s); {bad} failing, {errors} file error(s).", "",
             "| File | URL | Verdict | Note |", "|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} |".replace("\n", " ") for a, b, c, d in rows]
    lines += ["", "_Evidence-presence check, not a fact checker: `supported` means the excerpt appears on the page, not that the claim is true._"]
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    text = "\n".join(lines) + "\n"
    if out:
        open(out, "a", encoding="utf-8").write(text)
    else:
        print(text)
    return 1 if (bad or errors) else 0

if __name__ == "__main__":
    raise SystemExit(main())
