"""Vista de coordinación 3D de la planta sin cubierta. Radios simbólicos."""
import sys,json,bpy
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coord48 import build,COLORS
dest=Path(sys.argv[-1])
data=json.loads((dest/'modelo.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
def assign(o,group,rgb):
    c=bpy.data.collections.get(group)
    if c is None:
        c=bpy.data.collections.new(group);scene.collection.children.link(c)
    for parent in list(o.users_collection):parent.objects.unlink(o)
    c.objects.link(o)
    m=bpy.data.materials.get(group) or bpy.data.materials.new(group)
    m.diffuse_color=(*rgb,1);m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(*rgb,1)
    o.data.materials.append(m)
for p in build(data['spec'])[0]:
    if p['id']=='C01':continue
    bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(p['xyz'])+Vector(p['size'])/2)
    o=bpy.context.object;o.dimensions=p['size'];o.name=p['id']
    assign(o,'Pisos' if p['id']=='P01' or p['id'].endswith('-P') else 'Muros',p['color'])
for k,pts in data['networks'].items():
    rgb=[(x/255)**2.2 for x in bytes.fromhex(COLORS[k[0]][1:])]
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        a,b=Vector(a),Vector(b)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.037,depth=(b-a).length,location=(a+b)/2)
        o=bpy.context.object;o.name=f'{k}_{i}';o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        assign(o,{'E':'Electricidad','A':'Agua','S':'Desague'}[k[0]],rgb)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'coordinacion.blend'))
bpy.ops.export_scene.gltf(filepath=str(dest/'coordinacion.glb'),export_format='GLB')