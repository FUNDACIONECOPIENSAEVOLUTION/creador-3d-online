"""FreeCAD macro body. Prismatic envelope in mm, without bevels and furniture."""
import json
from pathlib import Path
import FreeCAD as App
import Part

folder=Path(ROOT)
scene=json.loads((folder/'scene.json').read_text())
shapes=[]
ids=[]
for item in scene['components']:
    if item['layer'] not in ('wall','floor','roof','window','door'):
        continue
    dimensions=[(v-u)*1000 for u,v in zip(item['min'],item['max'])]
    if min(dimensions)<=.001:
        continue
    pos=App.Vector(*(v*1000 for v in item['min']))
    shapes.append(Part.makeBox(*dimensions,pos))
    ids.append(item['id'])
if not shapes:
    raise ValueError('No architectural solids')
path=str(folder/'model.step')
compound=Part.makeCompound(shapes)
compound.exportStep(path)
check=Part.read(path)
if not check.isValid() or len(check.Solids)!=len(shapes) or abs(check.Volume-compound.Volume)>max(compound.Volume*1e-6,.001):
    raise ValueError('STEP verification failed')
(folder/'step-audit.json').write_text(json.dumps(dict(revision=scene['revision_id'],units='mm',solids=ids,
    purpose='Prismatic envelopes only',volume_mm3=check.Volume)))
