# AI Usage Report

Team 15, Urban Drone Flight Zone Validator. A = dyd320, B = YeonjunNam.

## 1. Tools and where we used them

We used one AI assistant, **Claude** (Anthropic, claude.ai), in every phase. We decided the
topic (drones flying over a city described in USD) and the split of the work ourselves.

| Phase / part | What the AI did | What we did |
|--------------|-----------------|-------------|
| Planning | turned our idea into a language spec, an error-code list and a project guide | chose the topic, the four groups (`City`, `Zones`, `Routes`, `Drones`) and the A/B split |
| Lexer, parser (A) | wrote the first version of the regular expressions and the recursive-descent functions | checked the grammar is LL(1) (FIRST sets of `body`), checked tokens by hand on `tests/lex/medium.usda` |
| Symbol table, semantics (B) | wrote the schema table and the two-pass symbol table | checked every SEM code with its own test program |
| IR, optimization, safety | wrote the IR classes, the slab test and the two optimizations | checked the numbers of the example program by hand (section 4) |
| Backend (A) | wrote the USD and SVG writers | opened the scenes and checked them with Pixar's OpenUSD library |
| Tests and docs | wrote test programs, `run_tests.py`, `fuzz.py`, first drafts of the docs | ran everything on our own Windows computer and reported what failed; reviewed the docs |

## 2. An example where the AI helped

Our first idea was to check only the waypoints: "is a waypoint inside a building?". The AI
pointed out that two waypoints can both be outside a building while the straight flight
between them goes through it, so the check must be done on **segments**. It suggested the
slab method (clip the segment against the three pairs of parallel planes of the box), which
is now `seg_hits_box` in `src/geometry.py`. It also suggested how to use the bounding box of
a segment to throw away checks that can never fail; this became the dead-check elimination
in `src/optimize.py` (lecture 05).

## 3. Examples where the AI was wrong, and how we fixed them

1. **A file name that hides a Python module (twice).** The AI first called the AST module
   `src/ast.py`. Python's own `dataclasses` imports the standard `ast` module, got our file
   instead and crashed. We renamed it `ast_nodes.py`. Later we ran the tests on Python 3.8
   and every test failed: Python 3.8 and 3.9 have a built-in module called `parser`, which is
   imported before our `src/parser.py`. We renamed it `usd_parser.py` and now run the tests
   on Python 3.8, 3.9, 3.10 and 3.13.
2. **A test that did not test anything.** The AI's first test for SAF003 (entering a no-fly
   zone) put the route 67 m from the centre of a zone with radius 50 m, so the route never
   entered it and the "expected error" never appeared. `run_tests.py` failed; we computed the
   distance by hand, saw the mistake and moved the waypoint to (200, 30, 0), inside the zone.
3. **An optimization that changed the answer.** The AI first proposed merging two segments
   that lie on one straight line. But then an error on the second segment is reported at the
   first segment's waypoint, so the result is not the same as without optimization, and an
   optimization must never change the result. We replaced it with merging
   common checks (several drones that share a route test the same segment against the same
   obstacle only once, like common subexpression elimination), and `tests/fuzz.py` now
   checks on random programs that the optimized and unoptimized results are identical.
4. **Windows.** `run.sh` called `python3`, which does not exist with the python.org installer
   on Windows, and printing an emoji crashed on a Korean Windows (the console uses cp949).
   We found both by running on our own computers: `run.sh` now falls back to `python`, and
   `main.py` always prints UTF-8.

## 4. How we tested

- **By hand.** For `tests/sema/easy.usda` we computed the box of `BuildingA`: centre
  (60, 40, 20), size 1, scale (20, 80, 20) gives min (50, 0, 10) and max (70, 80, 30); the
  first segment (0,30,0)->(40,30,60) has length sqrt(40² + 60²) = 72.11. Both match the
  `--phase ir` output. We also checked that all 4 checks of that program are removed by the
  optimizer because no segment box touches an obstacle box.
- **Hand-written tests.** easy, medium and error programs for every phase, one test per error
  code, and the backend: `python tests/run_tests.py` (64 runs). It also checks that every
  code in `docs/errors.md` is produced by some test.
- **Generated tests.** `tests/fuzz.py` damages the test programs at random (deletes, inserts,
  cuts) 2000 times and runs every phase: the compiler must give an error, never crash. It
  also builds 500 random valid cities and checks that optimization never changes a result.
- **An outside checker.** `tests/check_usd.py` opens our `.usda` scenes with Pixar's OpenUSD
  library and compares the box OpenUSD computes for every building with the box in our IR.
- `ruff check .` for style, and `vulture` to make sure there is no unused code.

## 5. Files we can explain line by line

- **A (dyd320):** `src/lexer.py` and `src/usd_parser.py`.
- **B (YeonjunNam):** (B adds this line)
