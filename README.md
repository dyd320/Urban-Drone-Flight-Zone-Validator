# Urban Drone Flight Zone Validator

EC3204 Programming Languages and Compilers, term project, Team 15.

A compiler for a small subset of OpenUSD text (`.usda`). One file describes a city
(buildings), no-fly zones, flight routes and drones. The compiler checks that the file is a
correct program and that every drone can fly its route: it must not hit a building, come
closer to one than its safety margin, enter a no-fly zone, fly above its maximum altitude or
fly too close to the ground. A backend then writes the checked plan as a 3D USD scene and
as an SVG map, with unsafe segments in red.

## Requirements

Python 3.8 or newer. No packages are needed. (`usd-core` is used only by the optional
test `tests/check_usd.py`.) On Windows, run the commands in **Git Bash**.

## Run

```
./run.sh --phase lex   file.usda   # tokens:  line:col  KIND  text
./run.sh --phase parse file.usda   # the AST
./run.sh --phase sema  file.usda   # symbol table and "OK: drone ... can fly route ...", or the errors
./run.sh --phase ir    file.usda   # the optimized IR
./run.sh --phase usd   file.usda   # backend: a 3D OpenUSD scene of the checked flight plan
./run.sh --phase svg   file.usda   # backend: a top-view map of the same scene
```

| Exit code | Meaning |
|-----------|---------|
| 0 | good program (and every flight is safe) |
| 2 | bad program: errors on stderr as `file:line:col: error[CODE]: message` |
| 1 | a bug in the compiler (should never happen; tested by `tests/fuzz.py`) |

`sh run.sh ...` and `python src/main.py ...` do the same thing.

### Example

```
$ ./run.sh --phase sema tests/sema/easy.usda
...
/Drones/D1       drone     35:5   route -> /Routes/R1
OK: drone D1 can fly route R1

$ ./run.sh --phase sema tests/sema/error_SAF001.usda
tests/sema/error_SAF001.usda:27:9: error[SAF001]: drone 'D1': segment WP01 -> WP02 hits building 'BuildingA'
```

### Backend (bonus)

```
./run.sh --phase usd tests/sema/easy.usda > city.usda   # open in usdview, Blender, ...
./run.sh --phase svg tests/sema/easy.usda > city.svg    # open in a web browser
```

The `.usda` file is a standard OpenUSD scene (`World` with `City`, `Zones` and `Flights`,
y up, meters). Buildings are grey cubes, no-fly zones are transparent orange, every drone's
path is a curve per segment plus a small sphere per waypoint. A part that failed a safety
check is red and has a `validator:status` attribute with the reason. For a program with
safety errors the scene is still written (exit code 2), so you can see where the problem is.
Use Git Bash for `>`: Windows PowerShell 5 writes UTF-16 files that USD cannot read.

## Tests

```
python tests/run_tests.py          # every test in tests/, compared with its .expected file
python tests/fuzz.py               # 2000 damaged programs x 6 phases: no crash;
                                   # 500 random programs: optimization never changes a result
python tests/check_usd.py          # optional: our .usda scenes opened with Pixar's OpenUSD
ruff check .                       # lint
```

| Folder | What it tests |
|--------|---------------|
| `tests/lex`, `tests/parse`, `tests/sema`, `tests/ir` | easy, medium and error programs for each phase |
| `tests/usd`, `tests/svg` | the backend (a safe and an unsafe flight) |
| `tests/robust` | empty, binary, garbage and emoji files: every phase must exit 0 or 2, never 1 |

A test whose name starts with `error` must exit with 2. `run_tests.py` also checks that every
error code in `docs/errors.md` is produced by some test.

## How it works

| Phase | File | Course topic |
|-------|------|--------------|
| 1. Lexer | `src/lexer.py` | lecture 02: regular expressions, longest match, keyword table |
| 2. Parser | `src/usd_parser.py`, `src/ast_nodes.py` | lecture 03: LL(1) grammar, recursive descent |
| 3. Semantic analysis | `src/symtab.py`, `src/sema.py` | lecture 04: symbol table (two passes), types, scopes |
| 4. IR | `src/ir.py`, `src/geometry.py` | lecture 04: flat numbered instructions (three-address-code idea) |
| 5. Optimization | `src/optimize.py` | lecture 05: dead code elimination, common subexpression elimination |
| 6. Safety checks | `src/safety.py` | run on the optimized IR |
| 7. Backend | `src/backend.py` | code generation: IR -> OpenUSD scene / SVG |

`src/main.py` runs the phases in order; `src/errors.py` holds the error classes.
The input language is described in `docs/language.md`, every error code in `docs/errors.md`,
and how we used AI in `docs/AI_USAGE.md`.

```
run.sh                 entry point
src/                   the compiler (one file per phase)
tests/                 test programs, .expected outputs and the test scripts
docs/language.md       input language: groups, attributes, tokens, grammar
docs/errors.md         every error code, with a test that triggers it
docs/AI_USAGE.md       AI usage report
```

## Team

| Member | Parts |
|--------|-------|
| Park Jaeyong (dyd320) | lexer, parser, AST, `main.py`, optimization, backend, test scripts, README, language spec |
| Nam Yeonjun (YeonjunNam) | symbol table, semantic analysis, geometry, IR, safety checks, `docs/errors.md` |
