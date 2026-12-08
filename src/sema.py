"""Phase 3: semantic analysis (lecture 04).

The program is grammatically correct; now check that it makes sense.
  - symtab.build    : names, placement, duplicate paths      (SEM001, SEM005, SEM009)
  - check_symbol    : each prim's attributes against SCHEMA  (SEM001-SEM004, SEM006)
  - symtab.resolve  : every `rel drone:route` path            (SEM007, SEM008)
All errors are collected and raised together, sorted by position in main.py.
"""
from errors import CompileError, CompileErrors
from symtab import build, children_of, resolve_route

# kind -> {attribute: (type, required, default)}
BOX_SCHEMA = {
    "size": ("double", False, 2.0),
    "xformOp:translate": ("float3", True, None),
    "xformOp:scale": ("float3", False, (1.0, 1.0, 1.0)),
}
SCHEMA = {
    "building": BOX_SCHEMA,
    "zone:Cube": BOX_SCHEMA,
    "zone:Sphere": {"radius": ("double", True, None), "xformOp:translate": ("float3", True, None)},
    "waypoint": {"xformOp:translate": ("float3", True, None)},
    "drone": {"drone:maxAltitude": ("double", True, None), "drone:safetyMargin": ("double", True, None)},
    "group": {},
    "route": {},
}
POSITIVE = ("size", "radius", "drone:maxAltitude", "drone:safetyMargin")
TYPES = ("double", "float3")


def schema_key(sym):
    return f"zone:{sym.node.type}" if sym.kind == "zone" else sym.kind


def attribute_values(sym):
    """{name: value} with defaults filled in. Only called after the checks passed."""
    schema = SCHEMA[schema_key(sym)]
    values = {name: default for name, (_, _, default) in schema.items()}
    for a in sym.node.attrs:
        data = a.value[1]
        values[a.name] = tuple(data) if a.value[0] == "tuple" else data
    return values


def describe(value):
    kind, data = value
    return f"a tuple of {len(data)} numbers" if kind == "tuple" else "a number"


def type_problem(a, expected):
    """Return an error message if the attribute's type or value is wrong, else None."""
    if a.type not in TYPES:
        return f"unknown type '{a.type}' (allowed: {', '.join(TYPES)})"
    if a.type != expected:
        return f"'{a.name}' must be {expected}, got {a.type}"
    if expected == "double" and a.value[0] != "num":
        return f"'{a.name}' is double (1 number) but the value is {describe(a.value)}"
    if expected == "float3" and (a.value[0] != "tuple" or len(a.value[1]) != 3):
        return f"'{a.name}' is float3 (3 numbers) but the value is {describe(a.value)}"
    return None


def check_symbol(sym, table, err):
    p = sym.node
    schema = SCHEMA[schema_key(sym)]
    label = f"{sym.kind} '{p.name}'"
    seen = set()
    for a in p.attrs:
        if a.name in seen:
            err("SEM001", f"duplicate attribute '{a.name}' in {label}", a)
            continue
        seen.add(a.name)
        if a.name not in schema:
            err("SEM004", f"unknown attribute '{a.name}' for a {sym.kind}", a)
            continue
        problem = type_problem(a, schema[a.name][0])
        if problem:
            err("SEM002", problem, a)
        elif a.name in POSITIVE and a.value[1] <= 0:
            err("SEM003", f"'{a.name}' must be positive, got {a.value[1]:g}", a)
        elif a.name == "xformOp:scale" and min(a.value[1]) <= 0:
            err("SEM003", "'xformOp:scale' must be positive on every axis", a)
    for name, (_, required, _) in schema.items():
        if required and name not in seen:
            err("SEM006", f"{label} is missing '{name}'", p)

    rel_seen = set()
    for r in p.rels:
        if sym.kind != "drone" or r.name != "drone:route":
            err("SEM004", f"unknown relationship '{r.name}' for a {sym.kind}", r)
        elif r.name in rel_seen:
            err("SEM001", f"duplicate relationship '{r.name}' in {label}", r)
        rel_seen.add(r.name)
    if sym.kind == "drone" and "drone:route" not in rel_seen:
        err("SEM006", f"{label} is missing 'rel drone:route'", p)
    if sym.kind == "route" and len(children_of(sym, table)) < 2:
        err("SEM006", f"{label} needs at least 2 waypoints", p)


def analyze(prims):
    """Return the symbol table, or raise CompileErrors with every semantic error."""
    table, errors = build(prims)

    def err(code, msg, node):
        errors.append(CompileError(code, msg, node.line, node.col))

    for sym in table.values():
        check_symbol(sym, table, err)
    drones = [s for s in table.values() if s.kind == "drone"]
    if not drones:
        errors.append(CompileError("SEM006", "no drone: add a Drones group with at least one drone", 1, 1))
    for d in drones:                      # pass 2 of the symbol table
        for r in d.node.rels:
            if r.name == "drone:route":
                d.route = resolve_route(r, table, errors)
                break
    if errors:
        raise CompileErrors(errors)
    return table


def format_table(table, ir):
    """Output of --phase sema for a good program: the symbol table, then one OK line per drone."""
    width = max(len(path) for path in table) + 2
    lines = []
    for sym in table.values():
        line = f"{sym.path:<{width}}{sym.kind:<10}{sym.node.line}:{sym.node.col}"
        if sym.route is not None:
            line += f"   route -> {sym.route.path}"
        lines.append(line)
    for d in ir.drones:
        lines.append(f"OK: drone {d.name} can fly route {d.route.name}")
    return "\n".join(lines)
