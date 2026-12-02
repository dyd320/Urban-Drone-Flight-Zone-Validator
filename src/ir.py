"""IR: the checked tree lowered to flat lists of obstacles, drones and route segments.

What the IR does that the tree does not:
  1. nesting is flattened: every building/zone is one entry, however deep it sat;
  2. a Cube (centre + size) becomes a BOX with min/max corners already computed;
  3. a route (list of waypoints) becomes explicit SEG entries between neighbours;
  4. names are replaced by ids (B0, Z0, D0, S0).
"""
from dataclasses import dataclass, field

from common import num


@dataclass
class Box:
    id: str
    name: str
    lo: tuple
    hi: tuple


@dataclass
class Zone:
    id: str
    name: str
    center: tuple
    r: float


@dataclass
class Waypoint:
    name: str
    pos: tuple
    line: int
    col: int


@dataclass
class Drone:
    id: str
    name: str
    max_alt: float
    waypoints: list


@dataclass
class Seg:
    id: str
    drone: str
    a: Waypoint
    b: Waypoint


@dataclass
class Program:
    boxes: list = field(default_factory=list)
    zones: list = field(default_factory=list)
    drones: list = field(default_factory=list)
    segs: list = field(default_factory=list)


def lower(prims):
    prog = Program()

    def visit(p):
        v = {a.name: a.value[1] for a in p.attrs}
        if p.type == "Cube":
            c, h = v["xformOp:translate"], v["size"] / 2
            prog.boxes.append(Box(f"B{len(prog.boxes)}", p.name,
                                  tuple(x - h for x in c), tuple(x + h for x in c)))
        elif p.type == "Sphere":
            prog.zones.append(Zone(f"Z{len(prog.zones)}", p.name,
                                   tuple(v["xformOp:translate"]), v["radius"]))
        elif p.is_drone:
            wps = [Waypoint(w.name, tuple(w.attr("xformOp:translate").value[1]), w.line, w.col)
                   for w in p.waypoints]
            drone = Drone(f"D{len(prog.drones)}", p.name, v["maxAltitude"], wps)
            prog.drones.append(drone)
            for a, b in zip(wps, wps[1:]):
                prog.segs.append(Seg(f"S{len(prog.segs)}", drone.id, a, b))
        for child in p.children:
            visit(child)

    for p in prims:
        visit(p)
    return prog


def tup(t):
    return "(" + ", ".join(num(x) for x in t) + ")"


def dump_ir(prog):
    lines = [f"BOX    {b.id} min={tup(b.lo)} max={tup(b.hi)}    ; {b.name}" for b in prog.boxes]
    lines += [f"ZONE   {z.id} center={tup(z.center)} r={num(z.r)}    ; {z.name}" for z in prog.zones]
    lines += [f"DRONE  {d.id} max_alt={num(d.max_alt)}    ; {d.name}" for d in prog.drones]
    lines += [f"SEG    {s.id} {s.drone} {tup(s.a.pos)} -> {tup(s.b.pos)}    ; {s.a.name}->{s.b.name}"
              for s in prog.segs]
    return "\n".join(lines)
