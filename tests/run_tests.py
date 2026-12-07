"""Run every test through ./run.sh and compare with the expected output.

  tests/<phase>/<name>.usda       input, run with --phase <phase> (lex, parse, sema, ir, usd, svg)
  tests/<phase>/<name>.expected   expected output: stdout if the program is good, stderr if bad
                                  (usd and svg still print the scene for a bad program: stdout + stderr)
  A name starting with "error" must exit with 2, any other name with 0.
  tests/robust/*                  every phase; must never exit 1 or print a Python traceback.

It also checks that every code in docs/errors.md is produced by some test, and that
no test produces a code that is missing from docs/errors.md.

Usage:  python tests/run_tests.py            run the tests
        python tests/run_tests.py --update   rewrite the .expected files (check them by hand!)
(Use python3 instead of python if that is the name on your computer.)
"""
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHASES = ("lex", "parse", "sema", "ir", "usd", "svg")
CODE_RE = re.compile(r"error\[(\w+)\]")


# Through run.sh when a shell is available (Git Bash, Linux, macOS), so run.sh itself is tested.
# Without a shell (Windows PowerShell or cmd), run src/main.py with this same Python.
if shutil.which("sh"):
    COMMAND = ["sh", "run.sh"]
else:
    COMMAND = [sys.executable, os.path.join("src", "main.py")]


def run(phase, path):
    r = subprocess.run(COMMAND + ["--phase", phase, path], cwd=ROOT, check=False,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout, r.stderr


def main():
    update = "--update" in sys.argv
    failures, count, seen = [], 0, set()

    for phase in PHASES:
        for path in sorted(glob.glob(os.path.join(ROOT, "tests", phase, "*.usda"))):
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            want = 2 if os.path.basename(path).startswith("error") else 0
            code, out, err = run(phase, rel)
            count += 1
            seen.update(CODE_RE.findall(err))
            shown = out if want == 0 else out + err
            expected_file = path[:-len(".usda")] + ".expected"
            if update:
                with open(expected_file, "w", encoding="utf-8", newline="\n") as f:
                    f.write(shown)
            with open(expected_file, encoding="utf-8") as f:
                expected = f.read()
            if code != want or shown != expected or "Traceback" in err:
                failures.append(f"{rel} --phase {phase}: exit {code} (want {want})\n"
                                f"--- expected\n{expected}--- got\n{shown}")

    for path in sorted(glob.glob(os.path.join(ROOT, "tests", "robust", "*"))):
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        for phase in PHASES:
            code, _, err = run(phase, rel)
            count += 1
            seen.update(CODE_RE.findall(err))
            if code == 1 or "Traceback" in err:
                failures.append(f"{rel} --phase {phase}: the compiler crashed\n{err}")

    with open(os.path.join(ROOT, "docs", "errors.md"), encoding="utf-8") as f:
        documented = set(re.findall(r"^\| (\w+\d{3}) ", f.read(), re.MULTILINE))
    for c in sorted(documented - seen):
        failures.append(f"{c} is in docs/errors.md but no test produces it")
    for c in sorted(seen - documented):
        failures.append(f"{c} is produced by a test but missing from docs/errors.md")

    for f in failures:
        print("FAIL", f)
    print(f"{count} runs, {len(documented)} error codes documented, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
