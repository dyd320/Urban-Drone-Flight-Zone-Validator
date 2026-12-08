"""Pure geometry used by ir.py, optimize.py and safety.py.

A point is a 3-tuple (x, y, z). A box is a pair (lo, hi) of points, axis-aligned.
A segment is the straight line p -> q, i.e. p + t * (q - p) for 0 <= t <= 1.
All tests treat touching as inside: for a safety check it is better to warn too often.
"""
import math


def box_of(center, size, scale):
    """Box with this center whose half size is size / 2 * scale on each axis."""
    half = [size / 2 * s for s in scale]
    return (tuple(c - h for c, h in zip(center, half)), tuple(c + h for c, h in zip(center, half)))


def sphere_box(center, r):
    """Smallest box that contains the sphere."""
    return (tuple(c - r for c in center), tuple(c + r for c in center))


def inflate(box, m):
    """The box grown by m on every side."""
    lo, hi = box
    return (tuple(x - m for x in lo), tuple(x + m for x in hi))


def seg_box(p, q):
    """Smallest box that contains the segment p -> q."""
    return (tuple(min(a, b) for a, b in zip(p, q)), tuple(max(a, b) for a, b in zip(p, q)))


def boxes_overlap(a, b):
    """Do two boxes share at least one point?"""
    return all(a[0][k] <= b[1][k] and b[0][k] <= a[1][k] for k in range(3))


def seg_hits_box(p, q, box):
    """Does the segment p -> q touch the box? (slab method)

    On each axis, find the interval of t where the segment is between the two faces.
    The segment touches the box when the three intervals still overlap.
    """
    lo, hi = box
    t0, t1 = 0.0, 1.0
    for k in range(3):
        d = q[k] - p[k]
        if d == 0:                          # no movement on this axis
            if p[k] < lo[k] or p[k] > hi[k]:
                return False
        else:
            a, b = (lo[k] - p[k]) / d, (hi[k] - p[k]) / d
            t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
            if t0 > t1:
                return False
    return True


def seg_point_distance(p, q, c):
    """Shortest distance from point c to the segment p -> q."""
    d = [b - a for a, b in zip(p, q)]
    length2 = sum(x * x for x in d)
    t = 0.0 if length2 == 0 else sum((ci - pi) * di for ci, pi, di in zip(c, p, d)) / length2
    t = max(0.0, min(1.0, t))
    return math.dist([pi + t * di for pi, di in zip(p, d)], c)


def length(p, q):
    return math.dist(p, q)
