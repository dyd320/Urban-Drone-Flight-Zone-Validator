"""Semantic analysis. Two levels:
  1. basic checks on the tree (names, types, values, required attributes);
  2. only if those pass, lower to IR and run the safety rules on it.
"""
from common import CompileError, num
from ir import lower
from safety import check_safety

PRIM_TYPES = ("Xform", "Scope", "Cube", "Sphere")
NUMERIC = ("double", "float", "int")
VALUE_OK = {
    "double": lambda v: v[0] in ("int", "float"),
    "float": lambda v: v[0] in ("int", "float"),
    "int": lambda v: v[0] == "int",
    "string": lambda v: v[0] == "string",
    "float3": lambda v: v[0] == "tuple" and len(v[1]) == 3,
}
EXPECTED_TYPE = {"size": NUMERIC, "radius": NUMERIC, "maxAltitude": NUMERIC,
                 "xformOp:translate": ("float3",)}
POSITIVE = ("size", "radius", "maxAltitude")
REQUIRED = {"Cube": ("size", "xformOp:translate"), "Sphere": ("radius", "xformOp:translate")}


def describe(value):
    kind, data = value
    if kind == "tuple":
        return f"a tuple of {len(data)} numbers"
    return {"int": "an integer", "float": "a decimal number", "string": "a string"}[kind]


def check_attrs(p, err):
    seen = set()
    for a in p.attrs:
        if a.name in seen:
            err("SEM001", f"duplicate attribute '{a.name}' in '{p.name}'", a)
            continue
        seen.add(a.name)
        if a.type not in VALUE_OK:
            err("SEM002", f"unknown attribute type '{a.type}'", a)
        elif a.name in EXPECTED_TYPE and a.type not in EXPECTED_TYPE[a.name]:
            err("SEM002", f"'{a.name}' must be {' or '.join(EXPECTED_TYPE[a.name])}, not {a.type}", a)
        elif not VALUE_OK[a.type](a.value):
            err("SEM002", f"'{a.name}' is declared {a.type} but its value is {describe(a.value)}", a)
        elif a.name in POSITIVE and a.value[1] <= 0:
            err("SEM003", f"'{a.name}' must be positive, got {num(a.value[1])}", a)
    for name in REQUIRED.get(p.type, ()):
        if name not in seen:
            err("SEM004", f"{p.type} '{p.name}' is missing required attribute '{name}'", p)
    if p.is_drone:
        if len(p.waypoints) < 2:
            err("SEM004", f"drone '{p.name}' needs at least 2 waypoints", p)
        for w in p.waypoints:
            if w.attr("xformOp:translate") is None:
                err("SEM004", f"waypoint '{w.name}' is missing required attribute 'xformOp:translate'", w)


def check(prims):
    errors = []

    def err(code, msg, node):
        errors.append(CompileError(code, msg, node.line, node.col))

    def walk(siblings):
        names = set()
        for p in siblings:
            if p.name in names:
                err("SEM001", f"duplicate prim name '{p.name}'", p)
            names.add(p.name)
            if p.type not in PRIM_TYPES:
                err("SEM005", f"unknown prim type '{p.type}'", p)
            check_attrs(p, err)
            walk(p.children)

    walk(prims)
    return errors


def analyze(prims):
    """Returns (errors, ir). ir is None when basic checks fail."""
    errors = check(prims)
    if errors:
        return errors, None
    prog = lower(prims)
    return check_safety(prog), prog
