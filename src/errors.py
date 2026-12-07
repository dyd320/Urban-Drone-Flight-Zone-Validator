"""Error classes shared by every phase.

Every error is printed as  file:line:col: error[CODE]: message
"""


class CompileError(Exception):
    """One error. The lexer and the parser raise this directly."""

    def __init__(self, code, message, line, col):
        super().__init__(message)
        self.code, self.message, self.line, self.col = code, message, line, col

    def format(self, path):
        return f"{path}:{self.line}:{self.col}: error[{self.code}]: {self.message}"


class CompileErrors(Exception):
    """Several errors. Semantic analysis and safety checks collect them and raise once.

    output: what the backend still produced (a scene with the unsafe parts in red), or None.
    """

    def __init__(self, errors, output=None):
        super().__init__(f"{len(errors)} errors")
        self.errors, self.output = errors, output
