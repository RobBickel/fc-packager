"""Per-title ladder selection (docs/architecture.md §1.1).

Each candidate encode is a Point (height, kbps, VMAF at display resolution). The hull keeps, for every bitrate, only the
resolution that looks best: low resolutions win at low bitrates, high resolutions at high ones. Rungs are then picked
along the hull at least one JND (~6 VMAF) apart, stopping at the first rung that reaches the visibility cap (VMAF ~95),
because bits beyond that are invisible to viewers and only cost CDN egress.
"""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Point:
    height: int
    kbps: int
    vmaf: float

    def to_dict(self):
        return asdict(self)


def convex_hull(points):
    """Upper quality frontier: points ordered by bitrate where each one beats every cheaper point's quality."""
    best = {}
    for p in points:  # one point per bitrate: the best-looking resolution
        if p.kbps not in best or p.vmaf > best[p.kbps].vmaf:
            best[p.kbps] = p
    hull, top = [], float("-inf")
    for p in sorted(best.values(), key=lambda p: p.kbps):
        if p.vmaf > top:
            hull.append(p)
            top = p.vmaf
    return hull


def select_ladder(hull, min_step=6.0, max_vmaf=95.0, max_rungs=6):
    """Cheapest rung always (bad networks), then rungs >= min_step VMAF apart, stopping at the visibility cap."""
    if not hull:
        return []
    ladder = [hull[0]]
    for p in hull[1:]:
        if ladder[-1].vmaf >= max_vmaf or len(ladder) >= max_rungs:
            break
        if p.vmaf - ladder[-1].vmaf >= min_step:
            ladder.append(p)
    # A title that never reaches the cap still offers its best quality to fast networks.
    top = hull[-1]
    if ladder[-1].vmaf < max_vmaf and top.vmaf > ladder[-1].vmaf and len(ladder) < max_rungs and top not in ladder:
        ladder.append(top)
    return ladder
