"""Transfer embedded, locally approved base maps and derive tileable PBR detail."""
import bpy
import math
import numpy as np
from pathlib import Path
import tempfile
from studio_pbr_blender_linux import read_glb


def bake(reference):
    doc,blob=read_glb(reference)
    slots={}
    for m in doc['materials']:
        idx=m.get('pbrMetallicRoughness',{}).get('baseColorTexture',{}).get('index')
        if idx is None:
            continue
        im=doc['images'][doc['textures'][idx]['source']]
        v=doc['bufferViews'][im['bufferView']]
        start=v.get('byteOffset',0)
        end=start+v['byteLength']
        if im.get('mimeType')!='image/png' or v['buffer']!=0 or not 0<=start<end<=len(blob) or end-start>8388608:
            raise ValueError('Embedded local PNG required')
        name=m['name']
        data=blob[start:end]
        if not data.startswith(b'\x89PNG\r\n\x1a\n') or max(int.from_bytes(data[i:i+4],'big') for i in (16,20))>2048:
            raise ValueError('Invalid texture')
        if name in slots and slots[name]!=data:
            raise ValueError('Ambiguous reference')
        slots[name]=data
    if not slots:
        raise ValueError('No base maps')
    scales={}
    mats={m for o in bpy.context.scene.objects if o.type=='MESH' for m in o.data.materials if m}
    with tempfile.TemporaryDirectory() as d:
        for i,m in enumerate(sorted(mats,key=lambda m:m.name)):
            name=m.name if m.name in slots else m.name.rsplit('.',1)[0]
            if name not in slots:
                continue
            tile={'Lino':.35,'Pavimento':.6,'Roble':1.8,'Alfombra':.7}.get(name,1.)
            scales[m.name]=tile
            path=Path(d)/('base%d.png'%i)
            path.write_bytes(slots[name])
            m.use_nodes=True
            tree=m.node_tree
            p=tree.nodes.get('Principled BSDF')
            def texture(img):
                img.pack()
                node=tree.nodes.new('ShaderNodeTexImage')
                node.image=img
                return node.outputs['Color']
            color=bpy.data.images.load(str(path),check_existing=False)
            tree.links.new(texture(color),p.inputs['Base Color'])
            # An original periodic relief field. Central differences are in metres.
            size=128
            y,x=np.mgrid[:size,:size]*2*math.pi/size
            wood=name=='Roble'
            h=.00032*np.sin(x*(25 if wood else 13)+np.sin(y*3))*np.cos(y*(2 if wood else 12))
            dx,dy=[(np.roll(h,-1,k)-np.roll(h,1,k))*size/(2*tile) for k in (1,0)]
            norm=np.stack((-dx,-dy,np.ones_like(h)),axis=2)
            norm/=np.linalg.norm(norm,axis=2,keepdims=True)
            rough=np.clip((.45 if wood else .72)+h*300,.15,.98)
            def make(suffix,pixels):
                img=bpy.data.images.new(name+'_'+suffix,width=size,height=size,alpha=False)
                img.colorspace_settings.name='Non-Color'
                rgba=np.ones((size,size,4),dtype=np.float32)
                rgba[:,:,:3]=pixels
                img.pixels.foreach_set(rgba.ravel())
                img.update()
                img.filepath_raw=str(Path(d)/(str(i)+suffix+'.png'))
                img.file_format='PNG'
                img.save()
                return texture(img)
            normal=tree.nodes.new('ShaderNodeNormalMap')
            tree.links.new(make('normal',.5+.5*norm),normal.inputs['Color'])
            tree.links.new(normal.outputs[0],p.inputs['Normal'])
            separate=tree.nodes.new('ShaderNodeSeparateColor')
            tree.links.new(make('orm',np.stack([np.ones_like(h),rough,np.zeros_like(h)],axis=2)),separate.inputs[0])
            tree.links.new(separate.outputs[1],p.inputs['Roughness'])
    if not scales:
        raise ValueError('Unmatched materials')
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or not any(m and m.name in scales for m in obj.data.materials):
            continue
        if obj.data.users>1:
            obj.data=obj.data.copy()
        mesh=obj.data
        if any(len(f.vertices)>4 for f in mesh.polygons):
            obj.modifiers.new('Tangentes glTF','TRIANGULATE')
        uv=mesh.uv_layers.active or mesh.uv_layers.new()
        uv.active_render=True
        for f in mesh.polygons:
            mat=mesh.materials[f.material_index]
            if not mat or mat.name not in scales:
                continue
            world_normal=obj.matrix_world.to_3x3().inverted_safe().transposed() @ f.normal
            axis=max(range(3),key=lambda k:abs(world_normal[k]))
            for j in f.loop_indices:
                v=obj.matrix_world @ mesh.vertices[mesh.loops[j].vertex_index].co
                uv.data[j].uv=tuple(v[k]/scales[mat.name] for k in range(3) if k!=axis)
    return scales
