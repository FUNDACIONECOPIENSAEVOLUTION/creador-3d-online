"""Geometry checks in metres. They are design probes, never code compliance."""
from collections import deque
import math
import re


def overlap(a, b):
    return all(min(x, y) - max(u, v) > 1e-5 for u, x, v, y in zip(a[0], a[1], b[0], b[1]))


def partitions(rows):
    return sorted(key for key, bounds in rows.items()
                  if not key.startswith('M03_')
                  and any(overlap(bounds, wall) for k, wall in rows.items() if k.startswith('M03_')))


def layer(name):
    if re.match(r'^(F0[1-4]|M\d\d)_', name):
        return 'wall'
    if name.startswith('C01'):
        return 'roof'
    if name.startswith('RED_'):
        return 'services'
    if name == 'P01' or re.match('^I0[1-4]-P', name):
        return 'floor'
    if name.startswith(('Ventana', 'Marco ventana')):
        return 'window'
    if name.startswith(('Hoja puerta', 'Puerta entrada','Marco entrada','Dintel entrada')):
        return 'door'
    if name.startswith(('Jardin','Cone','Cube','Text')):
        return 'landscape'
    return 'interior'


def circulation(rows, radius):
    # Flood fill at 5 cm, conservative rectangular footprint including furniture.
    occupied = set()
    for key, (lo, hi) in rows.items():
        if layer(key) in ('floor','services','landscape') or hi[2] <= .05 or lo[2] >= 1.85:
            continue
        xs, ys = [range(math.ceil((lo[i]-radius)*20),math.floor((hi[i]+radius)*20)+1) for i in (0,1)]
        occupied.update((x,y) for x in xs for y in ys)
    start=(118,-9)
    seen=set()
    todo=deque([start])
    while todo:
        p=todo.popleft()
        x,y=p
        if p in occupied or p in seen or not (0<=x<=160 and -9<=y<=120):
            continue
        if y<0 and x!=118:
            continue
        seen.add(p)
        todo.extend([(x+1,y),(x-1,y),(x,y+1),(x,y-1)])
    targets={'living':(6.10,1.0),'kitchen':(5.5,4.45),'bedroom':(3.40,1.6),
             'study':(3.50,3.95),'bath':(1.30,3.90)}
    return {k:(round(x*20),round(y*20)) in seen for k,(x,y) in targets.items()}


def correction_loop(inspect, repair):
    """Only one deterministic change is allowed per approved job."""
    before=inspect()
    if not before:
        return {'attempts':0,'before':[],'after':[]}
    repair()
    after=inspect()
    result={'attempts':1,'before':before,'after':after}
    if after:
        raise ValueError('Residual interference: '+', '.join(after))
    return result
