"""Phase 2: syntax analysis (lecture 03), a recursive-descent LL(1) parser.

Grammar (docs/language.md). One function per nonterminal; the next token alone
(its FIRST set) decides which rule to use, so the parser never backtracks.

    program    -> HEADER prim_list
    prim_list  -> prim prim_list | e
    prim       -> DEF IDENT STRING LBRACE body RBRACE
    body       -> item body | e
    item       -> attr | rel_decl | prim
    attr       -> IDENT IDENT EQUALS value
    rel_decl   -> REL IDENT EQUALS PATH
    value      -> NUMBER | LPAREN NUMBER num_tail RPAREN
    num_tail   -> COMMA NUMBER num_tail | e

Not called parser.py: Python 3.8 and 3.9 have a built-in module "parser" that would be
imported instead of this file.

Each function also builds the AST node for its rule (syntax-directed translation, lecture 04):
braces, quotes, '=' and commas are dropped, only the meaning is kept.
"""
import math

from ast_nodes import Attr, Prim, Rel
from errors import CompileError

MAX_DEPTH = 100   # deeper nesting would hit Python's recursion limit

DESCRIBE = {"IDENT": "a name", "STRING": "a name in quotes", "NUMBER": "a number", "PATH": "a path like </Routes/R1>",
            "DEF": "'def'", "REL": "'rel'", "LBRACE": "'{'", "RBRACE": "'}'", "LPAREN": "'('",
            "RPAREN": "')'", "COMMA": "','", "EQUALS": "'='"}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def error(self, tok, expected):
        if tok.kind == "EOF":
            return CompileError("PAR002", f"unexpected end of file, expected {expected}", tok.line, tok.col)
        return CompileError("PAR001", f"expected {expected} but found '{tok.text}'", tok.line, tok.col)

    def expect(self, kind):
        tok = self.peek()
        if tok.kind != kind:
            raise self.error(tok, DESCRIBE[kind])
        return self.advance()

    # program -> HEADER prim_list
    def parse_program(self):
        self.expect("HEADER")
        prims = []
        while self.peek().kind != "EOF":          # prim_list: FIRST = {DEF}, FOLLOW = {EOF}
            if self.peek().kind != "DEF":
                raise self.error(self.peek(), "'def'")
            prims.append(self.parse_prim(1))
        return prims

    # prim -> DEF IDENT STRING LBRACE body RBRACE
    def parse_prim(self, depth):
        d = self.expect("DEF")
        if depth > MAX_DEPTH:
            raise CompileError("PAR001", f"nesting deeper than {MAX_DEPTH} levels", d.line, d.col)
        typ = self.expect("IDENT")
        name = self.expect("STRING")
        self.expect("LBRACE")
        prim = Prim(typ.text, name.text[1:-1], d.line, d.col)
        self.parse_body(prim, depth)
        self.expect("RBRACE")
        return prim

    # body -> item body | e     (the tail recursion is written as a loop)
    def parse_body(self, prim, depth):
        while True:
            tok = self.peek()
            if tok.kind == "IDENT":            # FIRST(attr)
                prim.attrs.append(self.parse_attr())
            elif tok.kind == "REL":            # FIRST(rel_decl)
                prim.rels.append(self.parse_rel())
            elif tok.kind == "DEF":            # FIRST(prim)
                prim.children.append(self.parse_prim(depth + 1))
            elif tok.kind == "RBRACE":         # FOLLOW(body): choose e
                return
            else:
                raise self.error(tok, "an attribute, 'rel', 'def' or '}'")

    # attr -> IDENT IDENT EQUALS value
    def parse_attr(self):
        typ = self.expect("IDENT")
        name = self.expect("IDENT")
        self.expect("EQUALS")
        return Attr(typ.text, name.text, self.parse_value(), typ.line, typ.col)

    # rel_decl -> REL IDENT EQUALS PATH
    def parse_rel(self):
        r = self.expect("REL")
        name = self.expect("IDENT")
        self.expect("EQUALS")
        path = self.expect("PATH")
        return Rel(name.text, path.text[1:-1], r.line, r.col)

    # value -> NUMBER | LPAREN NUMBER num_tail RPAREN
    def parse_value(self):
        tok = self.peek()
        if tok.kind == "NUMBER":
            return ("num", self.number(self.advance()))
        if tok.kind == "LPAREN":
            self.advance()
            items = [self.number(self.expect("NUMBER"))]
            while self.peek().kind == "COMMA":   # num_tail -> COMMA NUMBER num_tail
                self.advance()
                items.append(self.number(self.expect("NUMBER")))
            self.expect("RPAREN")                # num_tail -> e  (FOLLOW = {RPAREN})
            return ("tuple", items)
        raise self.error(tok, "a number or '('")

    def number(self, tok):
        value = float(tok.text)
        if not math.isfinite(value):
            raise CompileError("PAR001", "number is too large", tok.line, tok.col)
        return value


def parse(tokens):
    """Return the list of top-level Prim nodes."""
    return Parser(tokens).parse_program()


def show_num(x):
    return format(x, ".15g")


def show_value(value):
    kind, data = value
    if kind == "tuple":
        return "(" + ", ".join(show_num(x) for x in data) + ")"
    return show_num(data)


def format_tree(prims):
    """Indented tree: nesting in the source = indentation in the output."""
    lines = ["Program"]

    def visit(p, depth):
        pad = "  " * depth
        lines.append(f'{pad}Prim {p.type} "{p.name}"  {p.line}:{p.col}')
        for a in p.attrs:
            lines.append(f"{pad}  Attr {a.type} {a.name} = {show_value(a.value)}")
        for r in p.rels:
            lines.append(f"{pad}  Rel {r.name} -> {r.path}")
        for c in p.children:
            visit(c, depth + 1)

    for p in prims:
        visit(p, 1)
    return "\n".join(lines)
