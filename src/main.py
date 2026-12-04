"""Command line: run.sh --phase {lex|parse|sema|ir} FILE

Exit code 0 = good program, 2 = bad program, 1 = bug in the compiler.
"""
import sys

from errors import CompileError, CompileErrors
from ir import format_ir, lower
from lexer import format_tokens, lex
from optimize import optimize
from parser import format_tree, parse
from safety import check_safety
from sema import analyze, format_table

PHASES = ("lex", "parse", "sema", "ir")


def run_phase(phase, src):
    tokens = lex(src)
    if phase == "lex":
        return format_tokens(tokens)
    tree = parse(tokens)
    if phase == "parse":
        return format_tree(tree)
    table = analyze(tree)            # raises CompileErrors on SEM errors
    ir = optimize(lower(table))
    check_safety(ir)                 # raises CompileErrors on SAF errors
    if phase == "sema":
        return format_table(table, ir)
    return format_ir(ir)


def main(argv):
    if len(argv) != 3 or argv[0] != "--phase" or argv[1] not in PHASES:
        print("usage: run.sh --phase lex|parse|sema|ir FILE", file=sys.stderr)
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
        for e in sorted(es.errors, key=lambda e: (e.line, e.col)):
            print(e.format(path), file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001  reaching here means a bug in our code
        print(f"internal error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
