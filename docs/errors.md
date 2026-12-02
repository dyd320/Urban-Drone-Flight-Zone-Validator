# Error codes

Every error is printed as `file:line:col: error[CODE]: message` on stderr, and the compiler exits with code 2.
Each code below is triggered by at least one test in `tests/cases` (checked by `tests/run_tests.py`).

| Code | Phase | Meaning | Example test |
|---|---|---|---|
| IO001 | input | the file cannot be read | `run.sh --phase ir does_not_exist.src` |
| LEX001 | lexer | unexpected character | `lex_bad_char.src`, `lex_garbage.src` |
| LEX002 | lexer | unterminated string | `lex_bad_string.src` |
| LEX003 | lexer | file contains no tokens (empty, or only comments) | `empty.src`, `header_only.src` |
| PAR001 | parser | unexpected token (expected X but found Y), or a number too large to represent | `parse_bad_missing_eq.src`, `parse_bad_unclosed.src`, `parse_bad_toplevel.src`, `parse_number_too_large.src` |
| PAR002 | parser | prims nested deeper than 50 levels | `parse_too_deep.src` |
| SEM001 | semantic | duplicate prim name (same parent) or duplicate attribute | `sema_dup_name.src` |
| SEM002 | semantic | type problem: unknown type, value does not match declared type, known attribute has wrong type | `sema_bad_type.src` |
| SEM003 | semantic | `size`, `radius` or `maxAltitude` is not positive | `sema_negative.src` |
| SEM004 | semantic | missing required attribute (`size`, `radius`, `xformOp:translate`) or drone with fewer than 2 waypoints | `sema_missing_attr.src` |
| SEM005 | semantic | unknown prim type (allowed: Xform, Scope, Cube, Sphere) | `sema_unknown_type.src` |
| SEM006 | safety | waypoint altitude (y) is above the drone's `maxAltitude` | `sema_altitude.src` |
| SEM007 | safety | route segment enters a no-fly zone (Sphere) | `sema_zone.src` |
| SEM008 | safety | route segment passes through a building (Cube) | `sema_building.src` |
| SEM009 | safety | route segment comes within 5 units of a building | `sema_too_close.src` |

Lexer and parser stop at the first error. Semantic analysis reports all errors it finds, sorted by position.
Safety checks (SEM006-SEM009) run only when the basic checks (SEM001-SEM005) pass, because they need valid values.
Safety errors point at the end waypoint of the offending segment.
