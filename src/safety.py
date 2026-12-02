"""Safety rules, checked on the IR. Routes are straight segments between waypoints."""
import math

from common import CompileError, num

MARGIN = 5.0   # a route must stay at least this far from every building


def seg_hits_box(a, b, lo, hi):
    """Does the segment a->b touch the axis-aligned box lo..hi? (slab method)"""
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if d == 0:
            if a[i] < lo[i] or a[i] > hi[i]:
                return False
        else:
            ta, tb = (lo[i] - a[i]) / d, (hi[i] - a[i]) / d
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1:
                return False
    return True


def seg_point_distance(a, b, c):
    """Shortest distance from point c to the segment a->b."""
    d = [b[i] - a[i] for i in range(3)]
    length2 = sum(x * x for x in d)
    t = 0.0 if length2 == 0 else sum((c[i] - a[i]) * d[i] for i in range(3)) / length2
    t = max(0.0, min(1.0, t))
    return math.dist([a[i] + t * d[i] for i in range(3)], c)


def check_safety(prog):
    errors = []

    def err(code, msg, wp):
        errors.append(CompileError(code, msg, wp.line, wp.col))

    for d in prog.drones:
        for w in d.waypoints:
            if w.pos[1] > d.max_alt:
                err("SEM006", f"waypoint '{w.name}' altitude {num(w.pos[1])} exceeds "
                              f"max altitude {num(d.max_alt)} of drone '{d.name}'", w)
    for s in prog.segs:
        route = f"route segment {s.a.name}->{s.b.name}"
        for z in prog.zones:
            if seg_point_distance(s.a.pos, s.b.pos, z.center) <= z.r:
                err("SEM007", f"{route} enters no-fly zone '{z.name}'", s.b)
        for b in prog.boxes:
            if seg_hits_box(s.a.pos, s.b.pos, b.lo, b.hi):
                err("SEM008", f"{route} passes through building '{b.name}'", s.b)
            elif seg_hits_box(s.a.pos, s.b.pos,
                              [x - MARGIN for x in b.lo], [x + MARGIN for x in b.hi]):
                err("SEM009", f"{route} comes within {num(MARGIN)} of building '{b.name}'", s.b)
    return errors
