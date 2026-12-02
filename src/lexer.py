"""Lexer: source text -> list of tokens (kind, text, line, column)."""
import re
from collections import namedtuple

from common import CompileError

Token = namedtuple("Token", "kind text line col")

TOKEN_RE = re.compile(r"""
    (?P<WS>[ \t\r\n]+)
  | (?P<COMMENT>\#[^\n]*)
  | (?P<NUMBER>-?\d+(?:\.\d+)?)
  | (?P<IDENT>[A-Za-z_][A-Za-z0-9_:]*)
  | (?P<STRING>"[^"\n]*")
  | (?P<PUNCT>[{}(),=])
""", re.VERBOSE)

PUNCT = {"{": "LBRACE", "}": "RBRACE", "(": "LPAREN", ")": "RPAREN",
         ",": "COMMA", "=": "EQUALS"}


def lex(src):
    tokens, pos, line, line_start = [], 0, 1, 0
    while pos < len(src):
        col = pos - line_start + 1
        m = TOKEN_RE.match(src, pos)
        if not m:
            if src[pos] == '"':
                raise CompileError("LEX002", "unterminated string", line, col)
            raise CompileError("LEX001", f"unexpected character {ascii(src[pos])}", line, col)
        kind, text = m.lastgroup, m.group()
        if kind == "WS":
            if "\n" in text:
                line += text.count("\n")
                line_start = pos + text.rindex("\n") + 1
        elif kind != "COMMENT":
            if kind == "PUNCT":
                kind = PUNCT[text]
            elif text == "def":
                kind = "DEF"
            tokens.append(Token(kind, text, line, col))
        pos = m.end()
    if not tokens:
        raise CompileError("LEX003", "file contains no tokens", line, pos - line_start + 1)
    tokens.append(Token("EOF", "", line, pos - line_start + 1))
    return tokens
