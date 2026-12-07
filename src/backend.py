"""Phase 7 (backend): turn the checked flight plan into files you can open.

  --phase usd   a standard OpenUSD scene (.usda) of the buildings, the no-fly zones and the
                path of every drone; opens in usdview, Blender or any other USD viewer.
  --phase svg   a top view of the same scene (x to the right, z downwards) for a web browser.

Safe segments and waypoints are green, the ones that failed a safety check are red and carry
the reason. The backend reads only the optimized IR and the violations from safety.py.
"""
from xml.sax.saxutils import escape

from ir import Obs, num, pt

SAFE, UNSAFE = (0.1, 0.7, 0.2), (0.9, 0.1, 0.1)
GREY, ORANGE = (0.6, 0.6, 0.65), (1, 0.5, 0.1)


def problems(violations):
    """(drone id, "seg" or "wp", id) -> reasons, for everything that failed a check."""
    bad = {}
    for v in violations:
        key = (v.drone.id, "seg", v.seg.id) if v.seg else (v.drone.id, "wp", v.wp.id)
        bad.setdefault(key, []).append(f"{v.code} {v.what}")
    return bad


def center_and_size(box):
    lo, hi = box
    return tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi))


# ---- OpenUSD scene ------------------------------------------------------------------

def prim(kind, name, body):
    return [f'def {kind} "{name}"', "{"] + [f"    {line}" for line in body] + ["}"]


def look(rgb, opacity=None, reasons=None):
    lines = [f"color3f[] primvars:displayColor = [{pt(rgb)}]"]
    if opacity is not None:
        lines.append(f"float[] primvars:displayOpacity = [{num(opacity)}]")
    if reasons is not None:
        lines.append(f'custom string validator:status = "{"; ".join(reasons) or "ok"}"')
    return lines


def cube(name, box, rgb, opacity=None):
    c, size = center_and_size(box)
    return prim("Cube", name, ["double size = 1",
                               f"float3 xformOp:translate = {pt(c)}",
                               f"float3 xformOp:scale = {pt(size)}",
                               'uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]',
                               *look(rgb, opacity)])


def sphere(name, center, r, rgb, opacity=None, reasons=None):
    return prim("Sphere", name, [f"double radius = {num(r)}",
                                 f"float3 xformOp:translate = {pt(center)}",
                                 'uniform token[] xformOpOrder = ["xformOp:translate"]',
                                 *look(rgb, opacity, reasons)])


def curve(name, seg, reasons):
    return prim("BasisCurves", name, ['uniform token type = "linear"',
                                      "int[] curveVertexCounts = [2]",
                                      f"point3f[] points = [{pt(seg.a.pos)}, {pt(seg.b.pos)}]",
                                      'float[] widths = [1.5] (interpolation = "constant")',
                                      *look(UNSAFE if reasons else SAFE, reasons=reasons)])


def to_usda(ir, violations):
    bad = problems(violations)
    zones = []
    for z in ir.zones:
        if z.shape == "sphere":
            zones += sphere(z.name, z.center, z.r, ORANGE, opacity=0.3)
        else:
            zones += cube(z.name, z.box, ORANGE, opacity=0.3)
    flights = []
    for d in ir.drones:
        path, points = [], []
        for i, s in enumerate(d.route.segs):
            path += curve(f"Seg{i}_{s.a.name}_{s.b.name}", s, bad.get((d.id, "seg", s.id), []))
        for w in d.route.wps:
            reasons = bad.get((d.id, "wp", w.id), [])
            points += sphere(w.name, w.pos, 2, UNSAFE if reasons else SAFE, reasons=reasons)
        flights += prim("Xform", d.name, prim("Scope", "Path", path) + prim("Scope", "Waypoints", points))
    city = [line for o in ir.obstacles for line in cube(o.name, o.box, GREY)]
    world = prim("Scope", "City", city) + prim("Scope", "Zones", zones) + prim("Scope", "Flights", flights)
    head = ["#usda 1.0", "(", '    defaultPrim = "World"', "    metersPerUnit = 1", '    upAxis = "Y"', ")", ""]
    return "\n".join(head + prim("Xform", "World", world))


# ---- SVG top view ---------------------------------------------------------------------

def hexcolor(rgb):
    return "#" + "".join(f"{round(x * 255):02x}" for x in rgb)


ZONE_FILL = f'fill="{hexcolor(ORANGE)}" fill-opacity="0.3"'


def to_svg(ir, violations, width=800, pad=40):
    bad = problems(violations)
    corners = [o.box for o in ir.obstacles + ir.zones] + [(w.pos, w.pos) for w in ir.wps]
    lo_x, lo_z = min(b[0][0] for b in corners), min(b[0][2] for b in corners)
    span_x, span_z = max(b[1][0] for b in corners) - lo_x, max(b[1][2] for b in corners) - lo_z
    k = (width - 2 * pad) / max(span_x, span_z, 1)          # pixels per meter

    def xy(p):
        return pad + (p[0] - lo_x) * k, pad + (p[2] - lo_z) * k

    shapes = []
    for o in ir.obstacles + ir.zones:
        (x0, y0), (x1, y1) = xy(o.box[0]), xy(o.box[1])
        if isinstance(o, Obs) or o.shape == "box":
            fill = f'fill="{hexcolor(GREY)}"' if isinstance(o, Obs) else ZONE_FILL
            shapes.append(f'<rect x="{num(x0)}" y="{num(y0)}" width="{num(x1 - x0)}" height="{num(y1 - y0)}" {fill}/>')
        else:
            cx, cy = xy(o.center)
            shapes.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(o.r * k)}" {ZONE_FILL}/>')
        shapes.append(f'<text x="{num(x0)}" y="{num(y0 - 4)}">{o.name}</text>')

    safe, unsafe = [], []           # the red parts are drawn last, on top of a shared green route
    for d in ir.drones:
        for s in d.route.segs:
            red = (d.id, "seg", s.id) in bad
            (x0, y0), (x1, y1) = xy(s.a.pos), xy(s.b.pos)
            colour = hexcolor(UNSAFE if red else SAFE)
            (unsafe if red else safe).append(f'<line x1="{num(x0)}" y1="{num(y0)}" x2="{num(x1)}" y2="{num(y1)}" '
                                             f'stroke="{colour}" stroke-width="3"/>')
        for w in d.route.wps:
            red = (d.id, "wp", w.id) in bad
            x, y = xy(w.pos)
            colour = hexcolor(UNSAFE if red else SAFE)
            (unsafe if red else safe).append(f'<circle cx="{num(x)}" cy="{num(y)}" r="4" fill="{colour}"/>')
            shapes.append(f'<text x="{num(x + 6)}" y="{num(y - 6)}">{w.name}</text>')
    shapes += safe + unsafe

    notes = [v.error().message for v in violations] or ["all checks passed"]
    top = pad + span_z * k + 20
    for i, text in enumerate(["top view (x right, z down), green = safe, red = failed check", *notes]):
        shapes.append(f'<text x="{pad}" y="{num(top + 18 * (i + 1))}">{escape(text)}</text>')
    height = num(top + 18 * (len(notes) + 2))
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'font-family="sans-serif" font-size="12">')
    return "\n".join([head, f'<rect width="{width}" height="{height}" fill="white"/>', *shapes, "</svg>"])
