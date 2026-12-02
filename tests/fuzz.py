"""Feed randomly damaged programs to the compiler. It must never crash.

A bad input must give a CompileError or a list of errors; any other exception is a bug.
Usage: python3 tests/fuzz.py [iterations]
"""
import glob
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from common import CompileError  # noqa: E402
from main import compile_phase  # noqa: E402

ALPHABET = list('{}()=,"#:-.@ \n\t') + ["def ", "Cube", "Sphere", "Xform", "1e9", "99999999999", "\x00", "é"]


def damage(text, rng):
    chars = list(text)
    for _ in range(rng.randint(1, 6)):
        pos = rng.randrange(len(chars) + 1)
        op = rng.choice("dit")
        if op == "d" and chars:
            del chars[min(pos, len(chars) - 1)]
        elif op == "i":
            chars.insert(pos, rng.choice(ALPHABET))
        else:
            chars = chars[:pos]
    return "".join(chars)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rng = random.Random(1)
    seeds = [open(p, encoding="utf-8", errors="replace").read() for p in glob.glob(os.path.join(HERE, "cases", "*.src"))]
    for i in range(n):
        src = damage(rng.choice(seeds), rng)
        try:
            compile_phase("ir", src)
        except CompileError:
            pass
        except Exception as e:  # noqa: BLE001
            print(f"CRASH on iteration {i}: {type(e).__name__}: {e}\n--- input ---\n{src}")
            return 1
    print(f"{n} damaged programs, no crashes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
