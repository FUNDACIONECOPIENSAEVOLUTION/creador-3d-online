"""Read-only foot contact drift metric; no Blender dependency for the math.
Explicit contact intervals supplied by reviewer, not inferred. All positions in metres.
"""
import math

def contact_drift(samples):
    """Samples are (time_seconds, x_m, y_m, z_m); Z is the vertical axis."""
    if len(samples)<2:
        raise ValueError("At least two contact samples required")
    rows=[]
    for row in samples:
        if len(row)!=4 or not all(math.isfinite(v) for v in row):
            raise ValueError("Invalid sample")
        if rows and row[0]<=rows[-1][0]:
            raise ValueError("Times must strictly increase")
        rows.append(tuple(row))
    start=rows[0]
    distance=lambda a,b:math.hypot(a[1]-b[1],a[2]-b[2])
    duration=rows[-1][0]-start[0]
    travel=sum(distance(a,b) for a,b in zip(rows,rows[1:]))
    return dict(samples=len(rows),duration_s=duration,
                horizontal_peak_m=max(distance(start,p) for p in rows),
                horizontal_path_m=travel,horizontal_end_m=distance(start,rows[-1]),
                vertical_range_m=max(p[3] for p in rows)-min(p[3] for p in rows),
                average_speed_m_s=travel/duration)
