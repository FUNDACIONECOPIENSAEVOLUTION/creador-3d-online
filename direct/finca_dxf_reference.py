"""Private, non-destructive DXF -> layered wire reference (FCStd + BLEND + GLB).

This is a reference for reviewing the finca's actual plans, not reconstructed walls,
roof or construction drawings. The DXF unit header is provisional until reviewed.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

import ezdxf
from ezdxf.path import make_path

SUPPORTED = {'LINE','LWPOLYLINE','POLYLINE','ARC','CIRCLE','ELLIPSE','SPLINE'}
UNITS = {1:.0254,2:.3048,4:.001,5:.01,6:1.0}
MAX_ENTITIES = 20000
MAX_POINTS = 500000


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def extract(source):
    if not source.is_file() or source.suffix.lower()!='.dxf' or not 1<=source.stat().st_size<=256*1024*1024:
        raise ValueError('Expected a local DXF <= 256 MiB')
    sha=digest(source)
    doc=ezdxf.readfile(source)
    units=int(doc.header.get('$INSUNITS',0))
    if units not in UNITS: raise ValueError(f'DXF INSUNITS={units}: confirm units explicitly before visualization')
    scale=UNITS[units]
    roots=list(doc.modelspace())
    if len(roots)>MAX_ENTITIES: raise ValueError('Modelspace entity limit exceeded')
    inventory=Counter(e.dxftype() for e in roots)
    layers=Counter(e.dxf.get('layer','0') for e in roots)
    omitted=Counter(); records=[]; labels=[]; visited=0; total_points=0
    def collect(entity, identity, inherited=None, depth=0):
        nonlocal visited,total_points
        visited+=1
        if visited>MAX_ENTITIES or depth>8: raise ValueError('Expanded entity limit exceeded')
        kind=entity.dxftype(); layer=entity.dxf.get('layer','0')
        if layer=='0' and inherited is not None: layer=inherited
        if kind=='INSERT':
            # Nested blocks use effective layer; array inserts require explicit follow-up.
            if getattr(entity,'mcount',1)>1:
                omitted['INSERT_ARRAY']+=1; return
            try:
                children=entity.virtual_entities(skipped_entity_callback=lambda e,reason:omitted.update(['INSERT_VIRTUAL_SKIPPED']))
                for i,child in enumerate(children): collect(child,f'{identity}.{i+1}',layer,depth+1)
            except (ezdxf.DXFError,NotImplementedError,TypeError) as exc:
                omitted['INSERT_UNSUPPORTED']+=1
            return
        if kind in ('TEXT','MTEXT','ATTRIB','ATTDEF'):
            omitted[kind]+=1
            if len(labels)<500:
                labels.append({'id':identity,'layer':layer,'text':str(entity.dxf.get('text','') if kind!='MTEXT' else entity.text)[:200]})
            return
        if kind not in SUPPORTED:
            omitted[kind]+=1; return
        try:
            path=make_path(entity)
            pts=[]
            for v in path.flattening(distance=.005/scale,segments=4):
                point=[float(v.x)*scale,float(v.y)*scale,float(v.z)*scale]
                if not all(math.isfinite(x) and abs(x)<1e9 for x in point): raise ValueError('Invalid DXF coordinate')
                if not pts or math.dist(pts[-1],point)>1e-8: pts.append(point)
                if total_points+len(pts)>MAX_POINTS: raise RuntimeError('Point limit exceeded')
        except (ezdxf.DXFError,NotImplementedError,TypeError,ValueError):
            omitted[kind+'_FAILED']+=1; return
        if len(pts)<2:
            omitted[kind+'_DEGENERATE']+=1; return
        total_points+=len(pts)
        records.append({'id':identity,'layer':layer,'type':kind,'points_m':pts})
    for i,e in enumerate(roots): collect(e,str(e.dxf.get('handle',None) or f'R{i+1}'))
    if not records: raise ValueError('No supported geometry in modelspace')
    lo=[min(v[i] for r in records for v in r['points_m']) for i in range(3)]
    hi=[max(v[i] for r in records for v in r['points_m']) for i in range(3)]
    span=[b-a for a,b in zip(lo,hi)]
    origin=[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]
    for r in records: r['points_m']=[[x-o for x,o in zip(v,origin)] for v in r['points_m']]
    if digest(source)!=sha: raise RuntimeError('DXF changed during analysis')
    rendered_layers=Counter(r['layer'] for r in records)
    return {'status':'reference_only','unit_header':units,'scale_m_per_unit':scale,'dimensions_reviewed':False,'sha256':sha,'filename':source.name,'root_entities':len(roots),'types':dict(inventory),'layers':dict(layers),'expanded_paths':len(records),'expanded_layers':dict(rendered_layers),'omitted':dict(omitted),'labels':labels,'paper_space':list(doc.layout_names()),'source_bounds_m':[lo,hi],'span_m':span,'display_origin_m':origin,'curve_sampling_m':.005,'points':total_points,'records':records}


CAD_SCRIPT = r'''import FreeCAD as App, Part, json, pathlib
root=pathlib.Path(__file__).resolve().parent
r=json.loads((root/'reference.json').read_text(encoding='utf-8'))
doc=App.newDocument('FincaReference')
groups={}; count=0
for rec in r['records']:
    layer=rec['layer']
    if layer not in groups:
        g=doc.addObject('App::DocumentObjectGroup','Layer_%04d'%len(groups));g.Label=layer;groups[layer]=g
    pts=[App.Vector(*(v*1000 for v in point)) for point in rec['points_m']]
    shape=Part.makePolygon(pts)
    if shape.isNull() or not shape.isValid(): raise RuntimeError('Invalid reference wire '+rec['id'])
    obj=doc.addObject('Part::Feature','Ref_%05d'%count);obj.Label=rec['type']+' '+rec['id'];obj.Shape=shape
    obj.addProperty('App::PropertyString','SourceHandle','Source');obj.SourceHandle=rec['id']
    obj.addProperty('App::PropertyString','DXFLayer','Source');obj.DXFLayer=layer
    groups[layer].addObject(obj);count+=1
origin=doc.addObject('App::FeaturePython','ReferenceMetadata')
origin.addProperty('App::PropertyString','OriginMetres','Source');origin.OriginMetres=json.dumps(r['display_origin_m'])
origin.addProperty('App::PropertyString','OriginalSHA256','Source');origin.OriginalSHA256=r['sha256']
origin.addProperty('App::PropertyString','ReviewStatus','Source');origin.ReviewStatus='REFERENCE ONLY - dimensions not reviewed'
doc.recompute();doc.saveAs(str(root/'reference.FCStd'));App.closeDocument(doc.Name)
check=App.openDocument(str(root/'reference.FCStd'))
solids=[o for o in check.Objects if hasattr(o,'Shape') and hasattr(o,'SourceHandle')]
if len(solids)!=count:raise RuntimeError('FCStd reopen count mismatch')
for o in solids:
    if o.Shape.isNull() or not o.Shape.isValid():raise RuntimeError('FCStd reopen invalid wire')
bounds=[o.Shape.BoundBox for o in solids]
actual=[[min(getattr(b,k) for b in bounds)/1000 for k in ('XMin','YMin','ZMin')],[max(getattr(b,k) for b in bounds)/1000 for k in ('XMax','YMax','ZMax')]]
expected=[[v-o for v,o in zip(corner,r['display_origin_m'])] for corner in r['source_bounds_m']]
if any(abs(a-b)>1e-6 for row,want in zip(actual,expected) for a,b in zip(row,want)):raise RuntimeError('FCStd bounds mismatch')
(root/'cad-proof.json').write_text(json.dumps({'paths':count,'layers':len(groups),'units':'mm','reopen_verified':True,'bounds_m':actual,'status':'reference_only'}),encoding='utf-8')
App.closeDocument(check.Name)
'''

BLENDER_SCRIPT = r'''import bpy, pathlib, json, math, colorsys
from mathutils import Vector
root=pathlib.Path(__file__).resolve().parent
r=json.loads((root/'reference.json').read_text(encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
scene['reference_status']='REFERENCE ONLY - dimensions not reviewed';scene['source_origin_m']=r['display_origin_m'];scene['source_sha256']=r['sha256']
# Group display-only ribbons by layer for fewer draw calls, preserve source wire IDs in JSON/FreeCAD.
width=max(.003,min(.05,max(r['span_m'])*.0005))
by_layer={}
for rec in r['records']:
    verts,faces=by_layer.setdefault(rec['layer'],([],[]))
    for a,b in zip(rec['points_m'],rec['points_m'][1:]):
        a,b=Vector(a),Vector(b); d=b-a
        if d.length<1e-8: continue
        offset=d.cross(Vector((0,0,1)))
        if offset.length<1e-8: offset=d.cross(Vector((0,1,0)))
        offset.normalize();offset*=width/2
        i=len(verts);verts.extend([a+offset,a-offset,b-offset,b+offset]);faces.append((i,i+1,i+2,i+3))
for i,(layer,(verts,faces)) in enumerate(sorted(by_layer.items())):
    if not faces: continue
    mesh=bpy.data.meshes.new('DXF layer %04d'%i);mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new('DXF %04d - '%i+layer[:45],mesh);bpy.context.collection.objects.link(obj);obj['dxf_layer']=layer
    mat=bpy.data.materials.new('Layer %04d'%i);color=colorsys.hsv_to_rgb((i*.61803398875)%1,.65,.9);mat.diffuse_color=(*color,1);mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(*color,1);bsdf.inputs['Roughness'].default_value=.8;mat.use_backface_culling=False;obj.data.materials.append(mat)
if not bpy.context.scene.objects:raise RuntimeError('Empty display geometry')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'reference.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'demo.glb'),export_format='GLB',export_extras=True)
expected_layers=len(bpy.context.scene.objects)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'demo.glb'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if len(meshes)!=expected_layers:raise RuntimeError('GLB reimport layer count mismatch')
pts=[o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
actual=[[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]]
expected=[[v-o for v,o in zip(corner,r['display_origin_m'])] for corner in r['source_bounds_m']]
if any(abs(a-b)>width+max(1e-5,max(r['span_m'])*1e-6) for row,want in zip(actual,expected) for a,b in zip(row,want)):raise RuntimeError('GLB reimport bounds mismatch')
(root/'blender-proof.json').write_text(json.dumps({'paths':len(r['records']),'layers':len(meshes),'display_line_width_m':width,'reimport_verified':True,'bounds_m':actual,'units':'m','status':'reference_only'}),encoding='utf-8')
'''


def run_engine(command,stage,logname,timeout):
    start=time.monotonic()
    with (stage/logname).open('wb') as log:
        proc=subprocess.run(command,cwd=stage,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
    if proc.returncode: raise RuntimeError(f'Engine exit {proc.returncode}; see {stage/logname}')
    return round(time.monotonic()-start,3)


def proof(stage,report):
    cad=json.loads((stage/'cad-proof.json').read_text())
    visual=json.loads((stage/'blender-proof.json').read_text())
    if cad['paths']!=report['expanded_paths'] or visual['paths']!=report['expanded_paths'] or cad['layers']!=len(report['expanded_layers']) or visual['layers']!=cad['layers']:
        raise ValueError('Reference count mismatch')
    with zipfile.ZipFile(stage/'reference.FCStd') as z:
        if 'Document.xml' not in z.namelist(): raise ValueError('FCStd document invalid')
    with (stage/'reference.blend').open('rb') as f:
        if f.read(7)!=b'BLENDER': raise ValueError('BLEND invalid')
    glb=stage/'demo.glb'
    with glb.open('rb') as f:
        magic,ver,total,length,kind=struct.unpack('<4sIII4s',f.read(20))
        if (magic,ver,total,kind)!=(b'glTF',2,glb.stat().st_size,b'JSON') or not 2<=length<=min(total-20,16*1024*1024): raise ValueError('GLB invalid')
        g=json.loads(f.read(length))
        if len(g.get('meshes',[]))!=visual['layers']: raise ValueError('GLB layer count mismatch')
    return {'cad':cad,'blender':visual,'glb_bytes':glb.stat().st_size,'glb_meshes':len(g['meshes'])}


def build(source, root, blender, freecad):
    if not root.is_dir(): raise ValueError('Select the existing local Projects directory')
    report=extract(source)
    stage=Path(tempfile.mkdtemp(prefix='.finca-reference-',dir=root))
    try:
        (stage/'reference.json').write_text(json.dumps(report,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        (stage/'build_cad.py').write_text(CAD_SCRIPT,encoding='utf-8')
        (stage/'build_blender.py').write_text(BLENDER_SCRIPT,encoding='utf-8')
        times={}
        times['freecad_s']=run_engine([str(freecad),str(stage/'build_cad.py')],stage,'freecad.log',240)
        times['blender_s']=run_engine([str(blender),'--background','--factory-startup','--disable-autoexec','--threads','2','--python-exit-code','1','--python',str(stage/'build_blender.py')],stage,'blender.log',240)
        evidence=proof(stage,report)
        if digest(source)!=report['sha256']: raise RuntimeError('Original source changed')
        summary={k:v for k,v in report.items() if k not in ('records','labels')}
        summary.update({'evidence':evidence,'elapsed':times,'status':'reference_only','dimensions_reviewed':False})
        (stage/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
        (stage/'studio_project.json').write_text(json.dumps({'name':'Villa Katerin - referencia DXF (sin cotas aprobadas)','state':'active'}),encoding='utf-8')
        target=root/('job-finca-ref-'+stage.name.removeprefix('.finca-reference-'))
        stage.rename(target)
        summary['folder']=str(target);return summary
    except Exception as e:
        raise RuntimeError(f'Referencia no publicada; registros privados en {stage}: {e}') from e


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dxf',type=Path);p.add_argument('--projects',type=Path);p.add_argument('--blender',type=Path);p.add_argument('--freecad',type=Path);p.add_argument('--build-reference',action='store_true');p.add_argument('--selftest',action='store_true')
    a=p.parse_args()
    if a.selftest: return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if not a.dxf: p.error('--dxf required')
    source=a.dxf.resolve(strict=True)
    if a.build_reference:
        if not a.projects: p.error('--projects required')
        from windows_ready import engines
        root=a.projects.resolve(strict=True);e=engines([root.parent],(a.blender,a.freecad))
        if not all(e.values()):p.error('Blender and FreeCAD executables required')
        result=build(source,root,e['blender'],e['freecad'])
    else:
        result=extract(source);result.pop('records');result.pop('labels')
    print(json.dumps(result,indent=2,ensure_ascii=False));return 0


class Tests(unittest.TestCase):
    def test_reference_extract(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.dxf'; doc=ezdxf.new(units=6);m=doc.modelspace();m.add_line((1,2,0),(4,2,0),dxfattribs={'layer':'WALL'});m.add_circle((2,3),.5);m.add_text('fixture');doc.saveas(p)
            old=digest(p);r=extract(p)
            self.assertEqual(r['root_entities'],3);self.assertEqual(r['expanded_paths'],2);self.assertEqual(r['omitted']['TEXT'],1);self.assertEqual(r['sha256'],old);self.assertEqual(digest(p),old);self.assertFalse(r['dimensions_reviewed']);self.assertEqual(r['scale_m_per_unit'],1)
    def test_block_inherit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.dxf';doc=ezdxf.new(units=4);b=doc.blocks.new('B');b.add_line((0,0),(1000,0));doc.modelspace().add_blockref('B',(5000,5000),dxfattribs={'layer':'FLOOR'});doc.saveas(p);r=extract(p)
            self.assertEqual(r['expanded_layers'],{'FLOOR':1});self.assertAlmostEqual(r['span_m'][0],1);self.assertEqual(r['source_bounds_m'][0],[5,5,0])
    def test_unknown_units(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.dxf';doc=ezdxf.new(units=0);doc.modelspace().add_line((0,0),(1,0));doc.saveas(p)
            with self.assertRaises(ValueError): extract(p)


if __name__=='__main__':sys.exit(main())
