"""Parser: tokens -> tree of Prim / Attr nodes (recursive descent)."""
import math
from dataclasses import dataclass, field

from common import CompileError, num

MAX_DEPTH = 50


@dataclass
class Attr:
    type: str
    name: str
    value: tuple          # ("int"|"float", number) | ("string", text) | ("tuple", [numbers])
    line: int
    col: int


@dataclass
class Prim:
    type: str
    name: str
    line: int
    col: int
    attrs: list = field(default_factory=list)
    children: list = field(default_factory=list)

    def attr(self, name):
        return next((a for a in self.attrs if a.name == name), None)

    @property
    def is_drone(self):
        return self.type == "Xform" and self.attr("maxAltitude") is not None

    @property
    def waypoints(self):
        return [c for c in self.children if c.type == "Xform"]


def describe(tok):
    return "end of file" if tok.kind == "EOF" else f"'{tok.text}'"


class Parser:
    def __init__(self, tokens):
        self.toks, self.i = tokens, 0

    def peek(self):
        return self.toks[self.i]

    def next(self):
        tok = self.toks[self.i]
        if tok.kind != "EOF":
            self.i += 1
        return tok

    def expect(self, kind, what):
        tok = self.peek()
        if tok.kind != kind:
            raise CompileError("PAR001", f"expected {what} but found {describe(tok)}", tok.line, tok.col)
        return self.next()

    def prim(self, depth):
        d = self.expect("DEF", "'def'")
        if depth > MAX_DEPTH:
            raise CompileError("PAR002", f"nesting deeper than {MAX_DEPTH} levels", d.line, d.col)
        typ = self.expect("IDENT", "a prim type")
        name = self.expect("STRING", "a prim name in quotes")
        self.expect("LBRACE", "'{'")
        prim = Prim(typ.text, name.text[1:-1], d.line, d.col)
        while self.peek().kind != "RBRACE":
            tok = self.peek()
            if tok.kind == "DEF":
                prim.children.append(self.prim(depth + 1))
            elif tok.kind == "IDENT":
                prim.attrs.append(self.attr())
            else:
                raise CompileError("PAR001", f"expected an attribute, 'def' or '}}' but found {describe(tok)}",
                                   tok.line, tok.col)
        self.next()
        return prim

    def attr(self):
        typ = self.next()
        name = self.expect("IDENT", "an attribute name")
        self.expect("EQUALS", "'='")
        return Attr(typ.text, name.text, self.value(), typ.line, typ.col)

    def number(self, tok):
        value = float(tok.text)
        if not math.isfinite(value):
            raise CompileError("PAR001", "number is too large", tok.line, tok.col)
        return value

    def value(self):
        tok = self.next()
        if tok.kind == "NUMBER":
            return ("float" if "." in tok.text else "int", self.number(tok))
        if tok.kind == "STRING":
            return ("string", tok.text[1:-1])
        if tok.kind == "LPAREN":
            items = [self.number(self.expect("NUMBER", "a number"))]
            while self.peek().kind == "COMMA":
                self.next()
                items.append(self.number(self.expect("NUMBER", "a number")))
            self.expect("RPAREN", "')'")
            return ("tuple", items)
        raise CompileError("PAR001", f"expected a value but found {describe(tok)}", tok.line, tok.col)


def parse(tokens):
    p = Parser(tokens)
    prims = []
    while p.peek().kind != "EOF":
        prims.append(p.prim(1))
    return prims


def format_value(v):
    kind, data = v
    if kind == "string":
        return f'"{data}"'
    if kind == "tuple":
        return "(" + ", ".join(num(x) for x in data) + ")"
    return repr(data) if kind == "float" else num(data)


def dump_tree(prims, indent=0):
    pad, lines = "  " * indent, []
    for p in prims:
        lines.append(f'{pad}Prim {p.type} "{p.name}"')
        lines += [f"{pad}  Attr {a.type} {a.name} = {format_value(a.value)}" for a in p.attrs]
        if p.children:
            lines.append(dump_tree(p.children, indent + 1))
    return "\n".join(lines)
