"""Casa 48 Linux: transfer embedded base-color images to a copy of the original BLEND.
Run Blender background with --disable-autoexec, original BLEND and this script.
Arguments after --: textured GLB, new output directory.
"""
import bpy
import json
import struct
import sys
import tempfile
from pathlib import Path

def read_glb(path):
    raw=Path(path).read_bytes()
    if len(raw)<28 or struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):
        raise ValueError('Invalid GLB')
    n,kind=struct.unpack_from('<I4s',raw,12)
    if kind!=b'JSON' or n%4 or 20+n+8>len(raw): raise ValueError('Invalid JSON chunk')
    doc=json.loads(raw[20:20+n])
    k,kind=struct.unpack_from('<I4s',raw,20+n)
    if kind!=b'BIN\0' or 28+n+k!=len(raw): raise ValueError('Invalid BIN chunk')
    return doc,raw[28+n:]

def main():
    src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
    if not bpy.data.filepath: raise ValueError('Open original BLEND first')
    if out.exists(): raise FileExistsError(out)
    doc,blob=read_glb(src)
    source={}
    for mat in doc['materials']:
        p=mat.get('pbrMetallicRoughness',{})
        slot=p.get('baseColorTexture')
        if not slot: continue
        idx=doc['textures'][slot['index']]['source']
        name=mat['name']
        if name in source and source[name][0]!=idx: raise ValueError('Ambiguous material '+name)
        source[name]=(idx,p)
    used={m for o in bpy.context.scene.objects if o.type=='MESH' for m in o.data.materials if m}
    def key(m):
        return m.name if m.name in source else m.name.rsplit('.',1)[0]
    matches=[m for m in used if key(m) in source]
    if set(map(key,matches))!=set(source): raise ValueError('Material sets differ; inspect source revision')
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and any(m in matches for m in o.data.materials):
            if not o.data.uv_layers or len(o.data.uv_layers)==0: raise ValueError('Missing UV: '+o.name)
    out.mkdir(parents=True,exist_ok=False)
    rough={'Floor':.75,'Wall':.82,'Pavimento':.38,'Roof':.72,'Roble':.48,'Lino':.9,'Salvia':.85,'Arcilla':.62,'Grafito':.4,'Alfombra':.95}
    loaded={}
    with tempfile.TemporaryDirectory() as tmp:
        for mat in sorted(matches,key=lambda m:m.name):
            name=key(mat); idx,p=source[name]
            if idx not in loaded:
                im=doc['images'][idx]
                if im.get('mimeType')!='image/png': raise ValueError('PNG required')
                v=doc['bufferViews'][im['bufferView']]
                start=v.get('byteOffset',0); end=start+v['byteLength']
                if v['buffer']!=0 or not 0<=start<end<=len(blob): raise ValueError('Invalid image view')
                f=Path(tmp)/('%d.png'%idx); f.write_bytes(blob[start:end])
                img=bpy.data.images.load(str(f),check_existing=False)
                img.name='Casa48_'+name; img.pack(); loaded[idx]=img
            mat.use_nodes=True
            tree=mat.node_tree
            shader=tree.nodes.get('Principled BSDF')
            if shader is None: raise ValueError('Unsupported shader '+mat.name)
            tex=tree.nodes.new('ShaderNodeTexImage');tex.image=loaded[idx];tex.label='Casa48 embedded base color'
            tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
            shader.inputs['Roughness'].default_value=rough.get(name,.6)
            shader.inputs['Metallic'].default_value=.35 if name=='Grafito' else 0
    scene=bpy.context.scene
    scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=2
    bpy.ops.wm.save_as_mainfile(filepath=str((out/'demo.blend').resolve()))
    bpy.ops.export_scene.gltf(filepath=str((out/'demo.glb').resolve()),export_format='GLB',export_extras=True,export_apply=True)
    report={'materials_updated':len(matches),'packed_images':len(loaded),'source_glb':src.name,
            'limitations':'Synthetic base color and scalar PBR only; no normal maps, physical UV scale or visual QA.'}
    (out/'materials_report.json').write_text(json.dumps(report,indent=2))
    print('CASA48_PBR_REPORT',json.dumps(report))

if __name__=='__main__': main()
