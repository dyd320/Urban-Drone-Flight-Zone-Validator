"""Phase 1: lexical analysis (lecture 02).

Turns the source text into a list of tokens. Each token keeps its kind, its text,
and the line and column where it starts, so every later error can point at the source.

Every token kind is described by a regular expression (lecture 02: regular definitions).
The expressions are combined into one pattern; at each position the lexer takes the
longest match, then turns IDENT into a keyword if the text is in KEYWORDS.
"""
import re
from collections import namedtuple

from errors import CompileError

Token = namedtuple("Token", "kind text line col")

HEADER = "#usda 1.0"
KEYWORDS = {"def": "DEF", "rel": "REL"}
SYMBOLS = {"{": "LBRACE", "}": "RBRACE", "(": "LPAREN", ")": "RPAREN", ",": "COMMA", "=": "EQUALS"}

# Order matters only when two patterns match the same length: PATH and NUMBER start with
# characters no other pattern accepts, and keywords are found after IDENT matches.
TOKEN_RE = re.compile(r"""
    (?P<WS>[ \t\r\n]+)
  | (?P<COMMENT>\#[^\n]*)
  | (?P<PATH><(?:/[A-Za-z_][A-Za-z0-9_]*)+>)
  | (?P<NUMBER>-?[0-9]+(?:\.[0-9]+)?)
  | (?P<IDENT>[A-Za-z_][A-Za-z0-9_:]*)
  | (?P<STRING>"[^"\n]*")
  | (?P<SYMBOL>[{}(),=])
""", re.VERBOSE)


def lex(src):
    """Return the list of tokens of `src`, ending with an EOF token."""
    first_line = src.split("\n", 1)[0].rstrip(" \t\r")
    if first_line != HEADER:
        raise CompileError("LEX003", f"missing header '{HEADER}' on the first line", 1, 1)
    tokens = [Token("HEADER", HEADER, 1, 1)]
    pos = len(src.split("\n", 1)[0])           # continue right after the header line
    line, line_start = 1, 0
    while pos < len(src):
        col = pos - line_start + 1
        m = TOKEN_RE.match(src, pos)
        if m is None:
            if src[pos] == '"':
                raise CompileError("LEX002", "unterminated string", line, col)
            raise CompileError("LEX001", f"unexpected character {src[pos]!r}", line, col)
        kind, text = m.lastgroup, m.group()
        if kind == "WS":
            newlines = text.count("\n")
            if newlines:
                line += newlines
                line_start = pos + text.rindex("\n") + 1
        elif kind != "COMMENT":
            if kind == "IDENT":
                kind = KEYWORDS.get(text, "IDENT")
            elif kind == "SYMBOL":
                kind = SYMBOLS[text]
            tokens.append(Token(kind, text, line, col))
        pos = m.end()
    tokens.append(Token("EOF", "", line, pos - line_start + 1))
    return tokens


def format_tokens(tokens):
    """One token per line: line:col  KIND  text   (the EOF token is not printed)."""
    return "\n".join(f"{f'{t.line}:{t.col}':<8}{t.kind:<9}{t.text}" for t in tokens if t.kind != "EOF")
