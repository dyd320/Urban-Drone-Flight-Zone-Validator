"""Run every test case through ./run.sh and check exit code and output.

Also checks that every error code in docs/errors.md is triggered by some test,
and that no test triggers a code that is not documented.   Usage: python3 tests/run_tests.py
"""
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CASES = os.path.join(ROOT, "tests", "cases")

# (phase, file, expected exit code, text that must appear in the output)
TESTS = [
    ("lex", "easy", 0, "4:19  NUMBER  40"),
    ("lex", "medium", 0, "LPAREN"),
    ("lex", "lex_bad_char", 2, ":3:20: error[LEX001]"),
    ("lex", "lex_bad_string", 2, ":1:10: error[LEX002]"),
    ("lex", "lex_garbage", 2, "error[LEX001]"),
    ("lex", "empty", 2, "error[LEX003]"),
    ("lex", "header_only", 2, "error[LEX003]"),
    ("parse", "easy", 0, 'Prim Cube "BuildingA"'),
    ("parse", "medium", 0, '  Prim Cube "TowerA"'),
    ("parse", "parse_bad_missing_eq", 2, ":3:19: error[PAR001]: expected '=' but found '1.0'"),
    ("parse", "parse_bad_unclosed", 2, "error[PAR001]: expected an attribute, 'def' or '}' but found end of file"),
    ("parse", "parse_bad_toplevel", 2, ":5:1: error[PAR001]: expected 'def' but found 'double'"),
    ("parse", "parse_too_deep", 2, "error[PAR002]"),
    ("parse", "parse_number_too_large", 2, "error[PAR001]: number is too large"),
    ("sema", "easy", 0, "OK: buildings=1"),
    ("sema", "medium", 0, "OK: buildings=2 zones=1 drones=1 segments=2"),
    ("sema", "sema_dup_name", 2, ":4:5: error[SEM001]: duplicate attribute 'radius'"),
    ("sema", "sema_dup_name", 2, ":7:1: error[SEM001]: duplicate prim name 'Ball'"),
    ("sema", "sema_bad_type", 2, ":3:5: error[SEM002]: 'radius' is declared double but its value is a string"),
    ("sema", "sema_bad_type", 2, ":4:5: error[SEM002]: 'xformOp:translate' is declared float3 but its value is a tuple of 2 numbers"),
    ("sema", "sema_bad_type", 2, ":5:5: error[SEM002]: unknown attribute type 'foo'"),
    ("sema", "sema_negative", 2, ":3:5: error[SEM003]: 'radius' must be positive, got -3"),
    ("sema", "sema_missing_attr", 2, ":1:1: error[SEM004]: Cube 'BuildingA' is missing required attribute 'size'"),
    ("sema", "sema_missing_attr", 2, ":5:1: error[SEM004]: drone 'Drone1' needs at least 2 waypoints"),
    ("sema", "sema_unknown_type", 2, ":1:1: error[SEM005]: unknown prim type 'Cone'"),
    ("sema", "sema_altitude", 2, ":5:5: error[SEM006]: waypoint 'WP2' altitude 80 exceeds max altitude 50"),
    ("sema", "sema_zone", 2, "error[SEM007]: route segment WP1->WP2 enters no-fly zone 'NoFlyZone'"),
    ("sema", "sema_building", 2, "error[SEM008]: route segment WP1->WP2 passes through building 'BuildingA'"),
    ("sema", "sema_too_close", 2, "error[SEM009]: route segment WP1->WP2 comes within 5 of building 'BuildingA'"),
    ("sema", "sema_multi", 2, "error[SEM003]"),
    ("sema", "unsafe", 2, "error[SEM008]"),
    ("sema", "unsafe", 2, "error[SEM006]"),
    ("sema", "unsafe", 2, "error[SEM007]"),
    ("ir", "easy", 0, "BOX    B0 min=(10, 0, -20) max=(50, 40, 20)"),
    ("ir", "medium", 0, "SEG    S1 D0 (30, 60, 0) -> (60, 100, 60)    ; WP2->WP3"),
    ("ir", "unsafe", 2, "error[SEM008]"),
    ("ir", "sema_building", 2, "error[SEM008]"),
    ("ir", "empty", 2, "error[LEX003]"),
    ("ir", "lex_garbage", 2, "error[LEX001]"),
]


def run(phase, path):
    r = subprocess.run([os.path.join(ROOT,"src", "main.py"), "--phase", phase, path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout, r.stderr


def main():
    failures, seen = 0, set()
    for phase, name, code, expect in TESTS:
        rc, out, err = run(phase, os.path.join(CASES, name + ".src"))
        seen.update(re.findall(r"error\[(\w+)\]", err))
        shown = out if code == 0 else err
        # good run: nothing on stderr; bad run: nothing on stdout; never a Python traceback
        ok = (rc == code and expect in shown and "Traceback" not in err
              and (err == "" if code == 0 else out == ""))
        if not ok:
            failures += 1
            print(f"FAIL  {phase:5} {name}: exit={rc} (want {code}), looking for {expect!r}\n{out}{err}")
    rc, _, err = run("ir", os.path.join(CASES, "does_not_exist.src"))
    seen.update(re.findall(r"error\[(\w+)\]", err))
    failures += rc != 2

    with open(os.path.join(ROOT, "docs", "errors.md"), encoding="utf-8") as f:
        documented = set(re.findall(r"^\| (\w+\d{3}) \|", f.read(), re.M))
    for code in sorted(documented - seen):
        failures += 1
        print(f"FAIL  {code} is in docs/errors.md but no test triggers it")
    for code in sorted(seen - documented):
        failures += 1
        print(f"FAIL  {code} is triggered but missing from docs/errors.md")

    print(f"{len(TESTS) + 1} tests, {len(documented)} error codes documented, {failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
