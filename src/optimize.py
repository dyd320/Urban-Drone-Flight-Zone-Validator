"""Phase 5: optimization (lecture 05). IR -> smaller IR with exactly the same safety result.

1. remove_dead_checks: a CHECK can only fail if the box around its segment overlaps the
   box around its obstacle (grown by the safety margin for buildings). When the boxes are
   apart the answer is known to be "safe" without the exact test, so the instruction is
   dead code and is removed.
2. merge_common_checks: two CHECKs that test the same segment against the same obstacle
   with the same margin always give the same answer (drones sharing a route). They are
   merged into one CHECK that reports to every drone, like common subexpression elimination.
"""
from geometry import boxes_overlap, inflate, seg_box
from ir import Obs, ref


def target_box(c):
    if isinstance(c.target, Obs):
        return inflate(c.target.box, c.margin)
    return c.target.box


def remove_dead_checks(ir):
    before = len(ir.checks)
    ir.checks = [c for c in ir.checks if boxes_overlap(seg_box(c.seg.a.pos, c.seg.b.pos), target_box(c))]
    ir.notes.append(f"dead checks removed: {before} -> {len(ir.checks)}")


def merge_common_checks(ir):
    before = len(ir.checks)
    kept = {}
    for c in ir.checks:
        key = (c.seg.id, ref(c.target), c.margin if isinstance(c.target, Obs) else None)
        if key in kept:
            kept[key].drones.extend(c.drones)
        else:
            kept[key] = c
    ir.checks = list(kept.values())
    ir.notes.append(f"common checks merged: {before} -> {len(ir.checks)}")


def optimize(ir):
    remove_dead_checks(ir)
    merge_common_checks(ir)
    return ir
