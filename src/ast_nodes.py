"""AST nodes. The parser builds these; semantic analysis reads them.

(Named ast_nodes.py, not ast.py, so it does not hide Python's own `ast` module.)
"""
from dataclasses import dataclass, field


@dataclass
class Attr:
    type: str      # "double", "float3"
    name: str      # "size", "xformOp:translate"
    value: tuple   # ("num", 1.0) or ("tuple", [60.0, 40.0, 20.0])
    line: int
    col: int


@dataclass
class Rel:
    name: str      # "drone:route"
    path: str      # "/Routes/R1"
    line: int
    col: int


@dataclass
class Prim:
    type: str      # "Scope", "Cube", "Sphere", "Xform"
    name: str      # "BuildingA"
    line: int
    col: int
    attrs: list = field(default_factory=list)
    rels: list = field(default_factory=list)
    children: list = field(default_factory=list)
