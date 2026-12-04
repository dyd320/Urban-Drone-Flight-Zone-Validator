"""Phase 4: intermediate representation (lecture 04, three-address code idea).

The AST is lowered to flat, numbered lists that the safety checker can compute on:
  OBS / ZONE  : obstacles as world-space boxes or spheres (translate, scale, size computed)
  WP / SEG    : waypoints and the straight segments between neighbours, with lengths
  ROUTE       : a route as the ordered list of its segments
  DRONE       : `rel drone:route` resolved through the symbol table to a ROUTE number
  CHECK       : one instruction per (segment, obstacle) pair to test. The loop
                "every drone x every segment x every obstacle" is written out, like a
                loop turned into explicit instructions in three-address code.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from geometry import box_of, length, sphere_box
from sema import attribute_values
from symtab import children_of


@dataclass
class Obs:          # OBS line: a building
    id: int
    name: str
    box: tuple      # (lo, hi), world coordinates
    line: int
    col: int


@dataclass
class Zone:         # ZONE line: a no-fly zone
    id: int
    name: str
    shape: str      # "box" or "sphere"
    box: tuple      # the box itself, or the box around the sphere
    center: tuple | None
    r: float | None
    line: int
    col: int


@dataclass
class Wp:           # WP line: a waypoint
    id: int
    name: str
    pos: tuple
    line: int
    col: int


@dataclass
class Seg:          # SEG line: the straight flight a -> b
    id: int
    a: Wp
    b: Wp
    length: float


@dataclass
class Route:        # ROUTE line
    id: int
    name: str
    wps: list[Wp]
    segs: list[Seg]


@dataclass
class Drone:        # DRONE line
    id: int
    name: str
    route: Route
    max_alt: float
    margin: float


@dataclass
class Check:        # CHECK line: test one segment against one obstacle
    id: int
    seg: Seg
    target: object  # Obs or Zone
    margin: float   # the drones' safety margin (used for buildings only)
    drones: list[Drone]


@dataclass
class IR:
    obstacles: list[Obs] = field(default_factory=list)
    zones: list[Zone] = field(default_factory=list)
    wps: list[Wp] = field(default_factory=list)
    segs: list[Seg] = field(default_factory=list)
    routes: list[Route] = field(default_factory=list)
    drones: list[Drone] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def lower(table):
    """AST + symbol table -> IR. Only called on programs that passed semantic analysis."""
    ir = IR()
    route_of = {}                                   # route path -> Route
    for sym in table.values():
        p = sym.node
        if sym.kind == "building":
            v = attribute_values(sym)
            box = box_of(v["xformOp:translate"], v["size"], v["xformOp:scale"])
            ir.obstacles.append(Obs(len(ir.obstacles), p.name, box, p.line, p.col))
        elif sym.kind == "zone":
            v = attribute_values(sym)
            if p.type == "Sphere":
                c, r = v["xformOp:translate"], v["radius"]
                ir.zones.append(Zone(len(ir.zones), p.name, "sphere", sphere_box(c, r), c, r, p.line, p.col))
            else:
                box = box_of(v["xformOp:translate"], v["size"], v["xformOp:scale"])
                ir.zones.append(Zone(len(ir.zones), p.name, "box", box, None, None, p.line, p.col))
        elif sym.kind == "route":
            wps = []
            for w in children_of(sym, table):
                pos = attribute_values(w)["xformOp:translate"]
                wps.append(Wp(len(ir.wps), w.node.name, pos, w.node.line, w.node.col))
                ir.wps.append(wps[-1])
            segs = []
            for i in range(1, len(wps)):
                a, b = wps[i - 1], wps[i]
                segs.append(Seg(len(ir.segs), a, b, length(a.pos, b.pos)))
                ir.segs.append(segs[-1])
            route = Route(len(ir.routes), p.name, wps, segs)
            ir.routes.append(route)
            route_of[sym.path] = route
    for sym in table.values():
        if sym.kind == "drone":
            v = attribute_values(sym)
            ir.drones.append(Drone(len(ir.drones), sym.node.name, route_of[sym.route.path],
                                   v["drone:maxAltitude"], v["drone:safetyMargin"]))
    make_checks(ir)
    return ir


def make_checks(ir):
    """One CHECK per drone x segment of its route x obstacle (buildings, then zones)."""
    ir.checks = []
    for d in ir.drones:
        for s in d.route.segs:
            for t in ir.obstacles + ir.zones:
                ir.checks.append(Check(len(ir.checks), s, t, d.margin, [d]))


# ---- printing -------------------------------------------------------------

def num(x):
    """At most two decimals, no trailing zeros: 72.111 -> 72.11, 80.0 -> 80."""
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def pt(p):
    return "(" + ",".join(num(x) for x in p) + ")"


def ref(t):
    return f"OBS{t.id}" if isinstance(t, Obs) else f"ZONE{t.id}"


def format_ir(ir):
    names = [o.name for o in ir.obstacles + ir.zones] or [""]
    w = max(len(n) for n in names) + 2
    lines = ["; Flight IR (world coordinates, meters)"]
    for o in ir.obstacles:
        lines.append(f"OBS   {o.id:<3}{o.name:<{w}}box min={pt(o.box[0])} max={pt(o.box[1])}")
    for z in ir.zones:
        if z.shape == "sphere":
            lines.append(f"ZONE  {z.id:<3}{z.name:<{w}}sphere c={pt(z.center)} r={num(z.r)}")
        else:
            lines.append(f"ZONE  {z.id:<3}{z.name:<{w}}box min={pt(z.box[0])} max={pt(z.box[1])}")
    for p in ir.wps:
        lines.append(f"WP    {p.id:<3}{pt(p.pos):<20}; {p.name}")
    for s in ir.segs:
        lines.append(f"SEG   {s.id:<3}WP{s.a.id} -> WP{s.b.id}  len={num(s.length)}")
    for r in ir.routes:
        lines.append(f"ROUTE {r.id:<3}{r.name}  " + " ".join(f"SEG{s.id}" for s in r.segs))
    for d in ir.drones:
        lines.append(f"DRONE {d.id:<3}{d.name}  route=ROUTE{d.route.id}  max_alt={num(d.max_alt)}  margin={num(d.margin)}")
    for c in ir.checks:
        drones = ",".join(f"DRONE{d.id}" for d in c.drones)
        lines.append(f"CHECK {c.id:<3}SEG{c.seg.id} {ref(c.target)}  drones={drones}")
    lines += [f"; optimize: {n}" for n in ir.notes]
    return "\n".join(lines)
