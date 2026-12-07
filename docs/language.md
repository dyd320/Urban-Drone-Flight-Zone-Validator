# Input language

A subset of USD text (`.usda`). The first line must be `#usda 1.0`. After that, `#` starts a comment.
Units are meters, y is up, the ground is y = 0. All positions are world coordinates (parents add nothing).

Example: `tests/sema/easy.usda`.

## Top-level groups

Only these four `Scope`s may appear at the top level, each at most once, in any order.
`Drones` with at least one drone is required.

| Group    | Children                                   | Meaning         |
|----------|--------------------------------------------|-----------------|
| `City`   | `Cube`                                     | building        |
| `Zones`  | `Cube` or `Sphere`                         | no-fly zone     |
| `Routes` | `Xform` (route), its children `Xform` (waypoint) | route and waypoints |
| `Drones` | `Xform`                                    | drone           |

## Attributes

| On                     | Attribute             | Type     | Required | Default   |
|------------------------|-----------------------|----------|----------|-----------|
| `Cube` (building/zone) | `size`                | `double` | no       | 2         |
| `Cube`                 | `xformOp:translate`   | `float3` | yes      |           |
| `Cube`                 | `xformOp:scale`       | `float3` | no       | (1, 1, 1) |
| `Sphere` (zone)        | `radius`              | `double` | yes      |           |
| `Sphere`               | `xformOp:translate`   | `float3` | yes      |           |
| waypoint `Xform`       | `xformOp:translate`   | `float3` | yes      |           |
| drone `Xform`          | `drone:maxAltitude`   | `double` | yes      |           |
| drone `Xform`          | `drone:safetyMargin`  | `double` | yes      |           |
| drone `Xform`          | `rel drone:route`     | path     | yes      |           |

Group `Scope`s and route `Xform`s have no attributes. Any other attribute name is an error (SEM004).

## Other rules

- A box has centre `translate` and half size `size / 2 * scale` on each axis. No rotation.
- Waypoints are flown in file order. A route needs at least 2 waypoints.
- Several drones may share one route. Each drone is checked separately.
- Numbers: integers or decimals, may be negative (`-5`, `0.5`). No exponent (`1e3`).
- Prim names (inside quotes) use only `[A-Za-z_][A-Za-z0-9_]*`, because they become paths (SEM009).
- Not supported: `xformOpOrder`, `uniform`, arrays `[ ]`, `displayColor`.

## Tokens

| Token      | Regular expression                  | Example                     |
|------------|-------------------------------------|-----------------------------|
| `HEADER`   | `#usda 1\.0` (first line)           | `#usda 1.0`                 |
| `DEF`,`REL`| keywords `def`, `rel`               | `def`                       |
| `IDENT`    | `[A-Za-z_][A-Za-z0-9_:]*`           | `Cube`, `xformOp:translate` |
| `STRING`   | `"[^"\n]*"`                         | `"BuildingA"`               |
| `PATH`     | `<(/[A-Za-z_][A-Za-z0-9_]*)+>`      | `</Routes/R1>`              |
| `NUMBER`   | `-?[0-9]+(\.[0-9]+)?`               | `-5`, `0.5`                 |
| symbols    | `{ } ( ) , =`                       | `LBRACE` ... `EQUALS`       |

`def` and `rel` are read as `IDENT` first and then looked up in the keyword table (longest match).

## Grammar (LL(1))

```
program    -> HEADER prim_list
prim_list  -> prim prim_list | e
prim       -> DEF IDENT STRING LBRACE body RBRACE
body       -> item body | e
item       -> attr | rel_decl | prim
attr       -> IDENT IDENT EQUALS value
rel_decl   -> REL IDENT EQUALS PATH
value      -> NUMBER | LPAREN NUMBER num_tail RPAREN
num_tail   -> COMMA NUMBER num_tail | e
```

In `body` one token decides the rule: `IDENT` -> attr, `REL` -> rel_decl, `DEF` -> prim,
`RBRACE` -> e. The FIRST sets do not overlap, so the grammar is LL(1).
