"""Blender -b coordinacion.blend -P acabados_blender.py -- acabados.json"""
import bpy,json,re,sys,tempfile
from pathlib import Path
path=Path(sys.argv[-1])
if path.stat().st_size>16000:raise ValueError('Archivo grande')
d=json.loads(path.read_text(encoding='utf8'))
rooms={o.name[:-2]:o for o in bpy.context.scene.objects if re.fullmatch(r'I[0-9]{2,4}-P',o.name)}
if d.get('version')!=1 or not rooms or not isinstance(d.get('floors'),dict) or set(rooms)!=set(d['floors']):raise ValueError('Ambientes incompatibles')
if any(not re.fullmatch('#[a-fA-F0-9]{6}',v) for v in d['floors'].values()):raise ValueError('Color inválido')
def linear(v):
    x=v/255
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
for key,obj in rooms.items():
    rgb=tuple(map(linear,bytes.fromhex(d['floors'][key][1:])))
    mat=bpy.data.materials.new('Acabado '+key);mat.use_nodes=True
    mat.diffuse_color=(*rgb,1)
    node=mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*rgb,1)
    node.inputs['Roughness'].default_value=.55
    obj.data=obj.data.copy();obj.data.materials.clear();obj.data.materials.append(mat)
out=Path(tempfile.mkdtemp(prefix='acabados-',dir=path.resolve().parent))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'acabados.blend'))
bpy.ops.export_scene.gltf(filepath=str(out/'acabados.glb'),export_format='GLB')
print(out)