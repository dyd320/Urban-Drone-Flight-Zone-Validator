"""Check the usd backend with Pixar's own OpenUSD library (pip install usd-core).

Every scene made by `--phase usd` (from the test programs and from random programs) must
open in OpenUSD, and the box OpenUSD computes for every building and no-fly zone must be
the box in our IR. So the backend is checked by a program we did not write.

Usage: python tests/check_usd.py [random programs]   (or python3)
"""
import glob
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))


def compare(src, label):
    """Return the problems found for one program (an empty list if OpenUSD agrees with us)."""
    from pxr import Sdf, Usd, UsdGeom

    from backend import to_usda
    from ir import lower
    from lexer import lex
    from optimize import optimize
    from safety import find_violations
    from sema import analyze
    from usd_parser import parse

    ir = optimize(lower(analyze(parse(lex(src)))))
    layer = Sdf.Layer.CreateAnonymous(".usda")
    if not layer.ImportFromString(to_usda(ir, find_violations(ir))):
        return [f"{label}: OpenUSD cannot read the scene"]
    stage = Usd.Stage.Open(layer)
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default"])
    problems = []
    for scope, items in (("City", ir.obstacles), ("Zones", ir.zones)):
        for o in items:
            box = bounds.ComputeWorldBound(stage.GetPrimAtPath(f"/World/{scope}/{o.name}")).ComputeAlignedRange()
            got = (tuple(box.GetMin()), tuple(box.GetMax()))
            if any(abs(a - b) > 0.01 for g, w in zip(got, o.box) for a, b in zip(g, w)):
                problems.append(f"{label}: {o.name} is {got} in OpenUSD but {o.box} in our IR")
    return problems


def main():
    try:
        import pxr  # noqa: F401
    except ImportError:
        print("OpenUSD is not installed: pip install usd-core")
        return 1
    from fuzz import random_program

    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    problems = []
    for path in sorted(glob.glob(os.path.join(HERE, "usd", "*.usda"))):
        with open(path, encoding="utf-8") as f:
            problems += compare(f.read(), os.path.basename(path))
    rng = random.Random(2)
    for i in range(n):
        problems += compare(random_program(rng), f"random program {i}")
    for p in problems:
        print("FAIL", p)
    print(f"{n} random programs and the tests in tests/usd: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
