"""Shared pieces: the error every phase raises, and number formatting."""


class CompileError(Exception):
    def __init__(self, code, message, line, col):
        super().__init__(message)
        self.code, self.message, self.line, self.col = code, message, line, col

    def format(self, path):
        return f"{path}:{self.line}:{self.col}: error[{self.code}]: {self.message}"


def num(x):
    """Print 40.0 as 40 and 0.5 as 0.5."""
    return format(x, ".15g")
