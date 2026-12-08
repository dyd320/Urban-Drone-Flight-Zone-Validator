# Error codes

Every error is one line on stderr, and the compiler exits with code 2:

```
file:line:col: error[CODE]: message
```

Lexer and parser stop at the first error. Semantic analysis reports every error it finds,
sorted by position. Safety checks run only when there is no semantic error.
With `--phase usd` or `--phase svg` a program with safety errors still prints its scene on
stdout (the unsafe parts in red) before the errors, and exits with 2.
Every code below is produced by a test in `tests/` (checked by `tests/run_tests.py`).

| Code   | Phase  | Meaning | Example that triggers it | Test |
|--------|--------|---------|--------------------------|------|
| LEX000 | lexer  | the file cannot be read as UTF-8 text | a binary file | `tests/robust/binary.usda` |
| LEX001 | lexer  | a character that no token can start with | `double size = $1` | `tests/lex/error_LEX001.usda` |
| LEX002 | lexer  | a string is not closed on its line | `def Scope "City` | `tests/lex/error_LEX002.usda` |
| LEX003 | lexer  | the first line is not `#usda 1.0` (also: empty file) | a file without the header | `tests/lex/error_LEX003.usda` |
| PAR001 | parser | a token that the grammar does not allow here; a number too large; nesting deeper than 100 | `double size 1` (missing `=`) | `tests/parse/error_PAR001.usda` |
| PAR002 | parser | the file ends before the program is complete | a missing `}` | `tests/parse/error_PAR002.usda` |
| SEM001 | semantic | the same name twice: two prims in one group, or one attribute or relationship twice | `double size` written twice | `tests/sema/error_SEM001.usda` |
| SEM002 | semantic | wrong type: unknown type name, or a value that does not fit the type | `float3 xformOp:translate = 5` | `tests/sema/error_SEM002.usda` |
| SEM003 | semantic | `size`, `radius`, `drone:maxAltitude`, `drone:safetyMargin` or a scale axis is not positive | `double radius = -3` | `tests/sema/error_SEM003.usda` |
| SEM004 | semantic | an attribute or relationship this kind of prim does not have (often a typo) | `double hieght = 1` on a building | `tests/sema/error_SEM004.usda` |
| SEM005 | semantic | a prim in a place the language does not allow, an unknown prim type, or an unknown top-level group | `def Sphere` inside `City` | `tests/sema/error_SEM005.usda` |
| SEM006 | semantic | something required is missing: a required attribute, `rel drone:route`, a second waypoint, or any drone | a drone without `drone:maxAltitude` | `tests/sema/error_SEM006.usda` |
| SEM007 | semantic | `rel drone:route` points to a path that is not declared | `</Routes/R9>` | `tests/sema/error_SEM007.usda` |
| SEM008 | semantic | `rel drone:route` points to something that is not a route | `</City/BuildingA>` | `tests/sema/error_SEM008.usda` |
| SEM009 | semantic | a prim name with characters other than letters, digits and `_` | `def Cube "Tower-1"` | `tests/sema/error_SEM009.usda` |
| SAF001 | safety | a route segment passes through a building | WP01 -> WP02 crosses BuildingA | `tests/sema/error_SAF001.usda` |
| SAF002 | safety | a segment misses a building but comes closer than the drone's safety margin | segment 2 m from a wall, margin 5 | `tests/sema/error_SAF002.usda` |
| SAF003 | safety | a segment enters a no-fly zone | route through the Airport sphere | `tests/sema/error_SAF003.usda` |
| SAF004 | safety | a waypoint is above the drone's maximum altitude | waypoint at 150 m, maximum 120 m | `tests/sema/error_SAF004.usda` |
| SAF005 | safety | a waypoint is closer to the ground than the safety margin | waypoint at 3 m, margin 5 m | `tests/sema/error_SAF005.usda` |
