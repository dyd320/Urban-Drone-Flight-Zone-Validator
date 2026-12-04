"""Generated tests (two checks on thousands of damaged or random programs).

1. Robustness: randomly damaged copies of the test programs must give a compile error
   (CompileError / CompileErrors) or an output, never any other exception (exit code 1).
2. Optimization: on random valid programs, the safety errors found on the optimized IR
   must be exactly the same as on the unoptimized IR.

Usage: python tests/fuzz.py [iterations]   (or python3)
"""
import glob
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

PIECES = list('{}()=,"#:-.<>/ \n\t') + ["def ", "rel ", "Cube", "Xform", "1e9", "9" * 400, "\x00", "é"]


def damage(text, rng):
    chars = list(text)
    for _ in range(rng.randint(1, 6)):
        pos = rng.randrange(len(chars) + 1)
        op = rng.choice("dit")
        if op == "d" and chars:
            del chars[min(pos, len(chars) - 1)]
        elif op == "i":
            chars.insert(pos, rng.choice(PIECES))
        else:
            chars = chars[:pos]
    return "".join(chars)


def random_program(rng):
    """A valid program with random buildings, zones and two routes."""
    def p3(lo, hi):
        return f"({rng.uniform(lo, hi):.1f}, {rng.uniform(0, 80):.1f}, {rng.uniform(lo, hi):.1f})"
    lines = ["#usda 1.0", 'def Scope "City"', "{"]
    for i in range(rng.randint(1, 5)):
        lines += [f'def Cube "B{i}" {{', f"double size = {rng.uniform(1, 30):.1f}",
                  f"float3 xformOp:translate = {p3(0, 200)}", "}"]
    lines += ["}", 'def Scope "Zones"', "{"]
    for i in range(rng.randint(1, 3)):
        lines += [f'def Sphere "Z{i}" {{', f"double radius = {rng.uniform(1, 40):.1f}",
                  f"float3 xformOp:translate = {p3(0, 200)}", "}"]
    lines += ["}", 'def Scope "Routes"', "{"]
    for r in range(2):
        lines += [f'def Xform "R{r}"', "{"]
        for w in range(rng.randint(2, 6)):
            lines.append(f'def Xform "W{w}" {{ float3 xformOp:translate = {p3(0, 200)} }}')
        lines.append("}")
    lines += ["}", 'def Scope "Drones"', "{"]
    for d in range(3):
        lines += [f'def Xform "D{d}"', "{", "double drone:maxAltitude = 120",
                  f"double drone:safetyMargin = {rng.choice([3, 5])}",
                  f"rel drone:route = </Routes/R{rng.randrange(2)}>", "}"]
    lines.append("}")
    return "\n".join(lines) + "\n"


def safety_errors(ir):
    from errors import CompileErrors
    from safety import check_safety
    try:
        check_safety(ir)
        return []
    except CompileErrors as es:
        return sorted(e.format("f") for e in es.errors)


def main():
    from errors import CompileError, CompileErrors
    from ir import lower
    from lexer import lex
    from main import run_phase
    from optimize import optimize
    from parser import parse
    from sema import analyze

    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rng = random.Random(1)
    seeds = []
    for path in glob.glob(os.path.join(HERE, "*", "*.usda")):
        try:
            with open(path, encoding="utf-8") as f:
                seeds.append(f.read())
        except UnicodeDecodeError:
            pass

    for i in range(n):
        src = damage(rng.choice(seeds), rng)
        for phase in ("lex", "parse", "sema", "ir"):
            try:
                run_phase(phase, src)
            except (CompileError, CompileErrors):
                pass
            except Exception as e:  # noqa: BLE001
                print(f"CRASH (iteration {i}, --phase {phase}): {type(e).__name__}: {e}\n--- input ---\n{src}")
                return 1

    differ = 0
    for i in range(n // 4):
        src = random_program(rng)
        tree = parse(lex(src))
        table = analyze(tree)
        plain = safety_errors(lower(table))
        optimized = safety_errors(optimize(lower(table)))
        if plain != optimized:
            differ += 1
            print(f"OPTIMIZATION CHANGED THE RESULT (program {i})\n{src}")
    if differ:
        return 1
    print(f"{n} damaged programs x 4 phases: no crash; "
          f"{n // 4} random programs: optimized and unoptimized results are identical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
