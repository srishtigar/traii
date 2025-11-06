# stitch_counter.py
"""
Stitch counting logic (exact algorithm as original).
"""

import math
from stitch_types import WILCOM_STITCH_COLORS

DPI = 96.0
PX_TO_MM = 25.4 / DPI
MAX_STITCH_LEN_MM = 4.0

def split_segment_to_stitches(p1, p2, max_len_mm=MAX_STITCH_LEN_MM):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    seglen_px = math.hypot(dx, dy)
    seglen_mm = seglen_px * PX_TO_MM
    if seglen_mm <= max_len_mm:
        return [(x2, y2)]
    n = max(1, int(math.ceil(seglen_mm / max_len_mm)))
    return [(int(x1 + dx*(i/(n))), int(y1 + dy*(i/(n)))) for i in range(1, n+1)]

def count_stitches(stroke_segments, allowed_stitches=None):
    stitch_counts = {}
    for (p1, p2, stype) in stroke_segments:
        if allowed_stitches is not None and len(allowed_stitches) == 0:
            # explicit rule: empty selection → zero (but we handle earlier)
            continue
        if allowed_stitches is not None and stype not in allowed_stitches:
            continue
        pts = split_segment_to_stitches(p1, p2)
        stitch_counts[stype] = stitch_counts.get(stype, 0) + len(pts)

    stitches_json = []
    for stype, count in sorted(stitch_counts.items(), key=lambda x: x[1], reverse=True):
        color_name, _ = WILCOM_STITCH_COLORS.get(stype, ("unknown", (0,0,0)))
        stitches_json.append({
            "stitch_type": stype,
            "color_name": color_name,
            "stitch_count": int(count)
        })

    return {
        "stitches": stitches_json,
        "total_estimated_stitches": sum(s["stitch_count"] for s in stitches_json)
    }
