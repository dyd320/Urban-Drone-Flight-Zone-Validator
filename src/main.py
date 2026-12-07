"""Command line: run.sh --phase {lex|parse|sema|ir|usd|svg} FILE

Exit code 0 = good program, 2 = bad program, 1 = bug in the compiler.
"""
import sys

from backend import to_svg, to_usda
from errors import CompileError, CompileErrors
from ir import format_ir, lower
from lexer import format_tokens, lex
from optimize import optimize
from safety import find_violations
from sema import analyze, format_table
from usd_parser import format_tree, parse

BACKENDS = {"usd": to_usda, "svg": to_svg}
PHASES = ("lex", "parse", "sema", "ir", *BACKENDS)


def run_phase(phase, src):
    tokens = lex(src)
    if phase == "lex":
        return format_tokens(tokens)
    tree = parse(tokens)
    if phase == "parse":
        return format_tree(tree)
    table = analyze(tree)                   # raises CompileErrors on SEM errors
    ir = optimize(lower(table))
    violations = find_violations(ir)        # SAF errors
    errors = [v.error() for v in violations]
    if phase in BACKENDS:
        output = BACKENDS[phase](ir, violations)
        if errors:                          # still give the scene, with the unsafe parts in red
            raise CompileErrors(errors, output)
        return output
    if errors:
        raise CompileErrors(errors)
    if phase == "sema":
        return format_table(table, ir)
    return format_ir(ir)


def main(argv):
    # Always print UTF-8. Otherwise a Korean Windows prints with cp949 and crashes on an emoji.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if len(argv) != 3 or argv[0] != "--phase" or argv[1] not in PHASES:
        print("usage: run.sh --phase lex|parse|sema|ir|usd|svg FILE", file=sys.stderr)
        return 2
    phase, path = argv[1], argv[2]
    try:
        with open(path, encoding="utf-8-sig") as f:
            src = f.read()
    except (OSError, UnicodeDecodeError):
        print(f"{path}:1:1: error[LEX000]: cannot read file as UTF-8 text", file=sys.stderr)
        return 2
    try:
        print(run_phase(phase, src))
        return 0
    except CompileError as e:
        print(e.format(path), file=sys.stderr)
        return 2
    except CompileErrors as es:
        if es.output:
            print(es.output)
        for e in sorted(es.errors, key=lambda e: (e.line, e.col)):
            print(e.format(path), file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001  reaching here means a bug in our code
        print(f"internal error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
