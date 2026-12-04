"""Phase 6: safety checks on the optimized IR.

  SAF001  a segment passes through a building
  SAF002  a segment stays outside a building but comes closer than the drone's margin
  SAF003  a segment enters a no-fly zone
  SAF004  a waypoint is above the drone's maximum altitude
  SAF005  a waypoint is closer to the ground than the drone's margin
Segment errors point at the segment's first waypoint, waypoint errors at the waypoint.
"""
from errors import CompileError, CompileErrors
from geometry import inflate, seg_hits_box, seg_point_distance
from ir import Obs


def num(x):
    return f"{x:g}"


def check_segment(c):
    """Return (code, message) if the CHECK fails, else None."""
    p, q = c.seg.a.pos, c.seg.b.pos
    t = c.target
    if isinstance(t, Obs):
        if seg_hits_box(p, q, t.box):
            return "SAF001", f"hits building '{t.name}'"
        if seg_hits_box(p, q, inflate(t.box, c.margin)):
            return "SAF002", f"passes within {num(c.margin)} m of building '{t.name}'"
        return None
    if t.shape == "sphere":
        inside = seg_point_distance(p, q, t.center) <= t.r
    else:
        inside = seg_hits_box(p, q, t.box)
    return ("SAF003", f"enters no-fly zone '{t.name}'") if inside else None


def check_safety(ir):
    errors = []
    for c in ir.checks:
        found = check_segment(c)
        if found:
            code, what = found
            a, b = c.seg.a, c.seg.b
            for d in c.drones:
                errors.append(CompileError(code, f"drone '{d.name}': segment {a.name} -> {b.name} {what}",
                                           a.line, a.col))
    for d in ir.drones:
        for w in d.route.wps:
            y = w.pos[1]
            if y > d.max_alt:
                errors.append(CompileError("SAF004", f"drone '{d.name}': waypoint {w.name} at {num(y)} m "
                                                     f"exceeds max altitude {num(d.max_alt)} m", w.line, w.col))
            if y - d.margin < 0:
                errors.append(CompileError("SAF005", f"drone '{d.name}': waypoint {w.name} at {num(y)} m "
                                                     f"is closer than {num(d.margin)} m to the ground",
                                           w.line, w.col))
    if errors:
        raise CompileErrors(errors)
