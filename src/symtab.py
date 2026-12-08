"""Symbol table (lecture 04): path -> Symbol, kept in a hash table (a dict).

Built in two passes over the AST:
  pass 1 (addEntry): register every prim under its path, e.g. /City/BuildingA,
                     and decide its kind from where it stands (SEM001, SEM005, SEM009);
  pass 2 (lookup):   resolve every drone's `rel drone:route` path (SEM007, SEM008).
Two passes let a drone refer to a route that is written later in the file.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ast_nodes import Prim
from errors import CompileError

NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
PRIM_TYPES = ("Scope", "Xform", "Cube", "Sphere")
GROUPS = ("City", "Zones", "Routes", "Drones")

# (kind of the parent, child prim type) -> kind of the child
CHILD_KIND = {
    ("City", "Cube"): "building",
    ("Zones", "Cube"): "zone",
    ("Zones", "Sphere"): "zone",
    ("Routes", "Xform"): "route",
    ("Drones", "Xform"): "drone",
    ("route", "Xform"): "waypoint",
}
ALLOWED = {"City": "Cube", "Zones": "Cube, Sphere", "Routes": "Xform", "Drones": "Xform", "route": "Xform"}


@dataclass
class Symbol:
    path: str                         # "/Routes/R1"
    kind: str                         # group, building, zone, route, waypoint, drone
    node: Prim
    route: Symbol | None = None  # drones only: the route found in pass 2


def kind_of(parent, prim):
    """Return (kind, error message). `parent` is None at the top level,
    a group name ("City", ...) inside a group, or a symbol kind ("route", ...)."""
    if prim.type not in PRIM_TYPES:
        return None, f"unknown prim type '{prim.type}' (allowed: {', '.join(PRIM_TYPES)})"
    if parent is None:
        if prim.type == "Scope" and prim.name in GROUPS:
            return "group", None
        if prim.type != "Scope":
            return None, f"{prim.type} is not allowed at the top level (allowed: Scope City, Zones, Routes, Drones)"
        return None, f"unknown group '{prim.name}' (allowed: City, Zones, Routes, Drones)"
    kind = CHILD_KIND.get((parent, prim.type))
    if kind:
        return kind, None
    where = f"a {parent}" if parent in ("building", "zone", "waypoint", "drone", "route") else parent
    return None, f"{prim.type} is not allowed in {where} (allowed: {ALLOWED.get(parent, 'nothing')})"


def build(prims):
    """Pass 1. Returns (table, errors). Prims that break a placement rule are not entered."""
    table, errors = {}, []

    def err(code, msg, node):
        errors.append(CompileError(code, msg, node.line, node.col))

    def visit(p, parent_path, parent):
        if not NAME_RE.fullmatch(p.name):
            err("SEM009", f"invalid name '{p.name}' (use letters, digits and _)", p)
        path = f"{parent_path}/{p.name}"
        if path in table:
            err("SEM001", f"duplicate name '{p.name}' in {parent_path or '/'}", p)
            return
        kind, problem = kind_of(parent, p)
        if problem:
            err("SEM005", problem, p)
            return
        table[path] = Symbol(path, kind, p)
        child_parent = p.name if kind == "group" else kind
        for c in p.children:
            visit(c, path, child_parent)

    for p in prims:
        visit(p, "", None)
    return table, errors


def resolve_route(rel, table, errors):
    """Pass 2 for one drone: look the path up in the symbol table."""
    sym = table.get(rel.path)
    if sym is None:
        errors.append(CompileError("SEM007", f"undefined path '{rel.path}'", rel.line, rel.col))
    elif sym.kind != "route":
        errors.append(CompileError("SEM008", f"'{rel.path}' is a {sym.kind}, not a route", rel.line, rel.col))
        sym = None
    return sym


def children_of(sym, table):
    """Symbols of the direct children of `sym`, in source order."""
    out = []
    for c in sym.node.children:
        child = table.get(f"{sym.path}/{c.name}")
        if child is not None and child.node is c:
            out.append(child)
    return out
