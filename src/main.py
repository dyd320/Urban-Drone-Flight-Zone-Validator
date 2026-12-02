"""AirGuard command line: run.sh --phase {lex|parse|sema|ir} FILE

Exit code 0 = good program, 2 = bad program (errors on stderr).
"""
import sys

from common import CompileError
from ir import dump_ir
from lexer import lex
from parser import dump_tree, parse
from sema import analyze

PHASES = ("lex", "parse", "sema", "ir")


def compile_phase(phase, src):
    """Run the compiler up to `phase`. Returns (text, errors); lex/parse errors are raised."""
    tokens = lex(src)
    if phase == "lex":
        return "\n".join(f"{t.line:>3}:{t.col:<3} {t.kind:<7} {t.text}" for t in tokens[:-1]), []
    tree = parse(tokens)
    if phase == "parse":
        return dump_tree(tree), []
    errors, prog = analyze(tree)
    if errors:
        return "", errors
    if phase == "sema":
        return (f"OK: buildings={len(prog.boxes)} zones={len(prog.zones)} "
                f"drones={len(prog.drones)} segments={len(prog.segs)}"), []
    return dump_ir(prog), []


def main(argv):
    if len(argv) != 3 or argv[0] != "--phase" or argv[1] not in PHASES:
        print("usage: run.sh --phase {lex|parse|sema|ir} FILE", file=sys.stderr)
        return 2
    phase, path = argv[1], argv[2]
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            src = f.read()
    except OSError:
        print(f"{path}:1:1: error[IO001]: cannot read file", file=sys.stderr)
        return 2
    try:
        text, errors = compile_phase(phase, src)
    except CompileError as e:
        text, errors = "", [e]
    if errors:
        for e in sorted(errors, key=lambda e: (e.line, e.col)):
            print(e.format(path), file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))
