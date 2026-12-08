"""Phase 6: safety checks on the optimized IR.

  SAF001  a segment passes through a building
  SAF002  a segment stays outside a building but comes closer than the drone's margin
  SAF003  a segment enters a no-fly zone
  SAF004  a waypoint is above the drone's maximum altitude
  SAF005  a waypoint is closer to the ground than the drone's margin
Segment errors point at the segment's first waypoint, waypoint errors at the waypoint.
The backend (backend.py) uses the same list to colour unsafe parts red.
"""
from __future__ import annotations

from dataclasses import dataclass

from errors import CompileError
from geometry import inflate, seg_hits_box, seg_point_distance
from ir import Drone, Obs, Seg, Wp


def num(x):
    return f"{x:g}"


@dataclass
class Violation:
    code: str
    what: str               # the reason, e.g. "hits building 'BuildingA'"
    drone: Drone
    seg: Seg | None = None  # set for SAF001-SAF003
    wp: Wp | None = None    # set for SAF004-SAF005

    def error(self):
        if self.seg:
            where, at = f"segment {self.seg.a.name} -> {self.seg.b.name}", self.seg.a
        else:
            where, at = f"waypoint {self.wp.name}", self.wp
        return CompileError(self.code, f"drone '{self.drone.name}': {where} {self.what}", at.line, at.col)


def check_segment(c):
    """Return (code, reason) if the CHECK fails, else None."""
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


def find_violations(ir):
    """Run every CHECK instruction and every waypoint test; return the list of Violations."""
    found = []
    for c in ir.checks:
        failed = check_segment(c)
        if failed:
            found += [Violation(*failed, d, seg=c.seg) for d in c.drones]
    for d in ir.drones:
        for w in d.route.wps:
            y = w.pos[1]
            if y > d.max_alt:
                found.append(Violation("SAF004", f"at {num(y)} m exceeds max altitude {num(d.max_alt)} m",
                                       d, wp=w))
            if y - d.margin < 0:
                found.append(Violation("SAF005", f"at {num(y)} m is closer than {num(d.margin)} m to the ground",
                                       d, wp=w))
    return found
