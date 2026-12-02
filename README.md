# AirGuard: miniUSD-based Urban Drone Flight Zone Validator

**What the language is for.** A small subset of USD's text format (`.usda`) describes a city and a drone route.
The compiler checks whether the drone can fly that route: no collision with buildings, no flying too close,
no entering no-fly zones, no flying above the drone's maximum altitude. Each violation is reported with
file, line, column and an error code.

```
def Cube "BuildingA"                          # a building (centre + edge length)
{
    double size = 40
    float3 xformOp:translate = (30, 20, 0)
}
def Sphere "HospitalZone" { ... radius ... }  # a no-fly zone
def Xform "Drone1"                            # a drone: has maxAltitude, its Xform children are waypoints
{
    double maxAltitude = 120
    def Xform "WP1" { float3 xformOp:translate = (0, 20, 0) }
    def Xform "WP2" { float3 xformOp:translate = (60, 20, 0) }
}
```
miniUSD has no line primitive, so the route is only a list of waypoints. The segments between neighbouring waypoints
are derived in the IR.

## Run

```
./run.sh --phase lex   file.src     # tokens: line:col kind text
./run.sh --phase parse file.src     # tree
./run.sh --phase sema  file.src     # all checks; prints OK or the errors
./run.sh --phase ir    file.src     # IR (only for programs that pass sema)
```
Exit code 0 = good program, 2 = bad program (errors on stderr), 1 = compiler bug.
Only Python 3 is needed (no packages). All error codes: `docs/errors.md`.

## Grammar

```
file   = prim+
prim   = "def" IDENT STRING "{" ( attr | prim )* "}"
attr   = IDENT IDENT "=" value            # type name = value
value  = NUMBER | STRING | "(" NUMBER ("," NUMBER)* ")"
```
`#` starts a comment (so `#usda 1.0` on the first line is just a comment). Identifiers may contain `:`.

## Model (assumptions)

- Y is up. `Cube` = building: an axis-aligned box centred on `xformOp:translate`, edge length `size`.
- `Sphere` = no-fly zone. A `Xform` with `maxAltitude` = drone; its `Xform` children are the waypoints, in order.
- All positions are absolute. Nested transforms, rotation and scale are not supported.
- A route is a straight line between neighbouring waypoints. "Too close" means within 5 units of a building.

## Layout

```
src/lexer.py    text -> tokens           src/sema.py    basic checks, then safety
src/parser.py   tokens -> tree           src/ir.py      tree -> flat IR (BOX / ZONE / DRONE / SEG)
src/safety.py   geometry + safety rules  src/main.py    command line, exit codes
tests/cases     test programs            tests/run_tests.py, tests/fuzz.py
```

## Tests

```
python3 tests/run_tests.py     # every case + every documented error code is triggered
python3 tests/fuzz.py          # damaged programs must never crash the compiler
```
