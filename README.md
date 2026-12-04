# Urban Drone Flight Zone Validator

A compiler for a small subset of USD text (`.usda`). It reads a city map, flight routes
and drones from one file and checks whether each drone can fly its route
(no collision with buildings, no flying too close, no entering no-fly zones,
no flying above the maximum altitude).

## Run

```
./run.sh --phase lex   file.usda   # tokens: line:col kind text
./run.sh --phase parse file.usda   # AST
./run.sh --phase sema  file.usda   # symbol table and "OK", or the errors
./run.sh --phase ir    file.usda   # optimized IR
```

Exit code: 0 = good program, 2 = bad program (errors on stderr), 1 = compiler bug.
Only Python 3 is needed. Language: `docs/language.md`. Error codes: `docs/errors.md`.

## Example

See `tests/sema/easy.usda`.
