"""Derive conventional exchanges from one evaluated revision. No external services."""
import html
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent


def sections(scene):
    for p in scene['components']:
        lo,hi=p['min'],p['max']
        if p['layer'] not in ('roof','landscape','services') and lo[2]<=1.20 and hi[2]>.04:
            yield p['id'],p['layer'],lo[0],lo[1],hi[0]-lo[0],hi[1]-lo[1]


def plan(scene,out,dxf=False):
    # Footprints with architectural section at 1.20 m. Millimetres in CAD.
    rows=list(sections(scene))
    if not rows:
        raise ValueError('No floor plan section')
    x=min(r[2] for r in rows)
    y=min(r[3] for r in rows)
    w=max(r[2]+r[4] for r in rows)-x
    h=max(r[3]+r[5] for r in rows)-y
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x-1} {-y-h-1} {w+2} {h+2}">',
           '<style>text{font:0.14px sans-serif;fill:#133945}rect{stroke:#103b43;stroke-width:.012}</style>',
           f'<rect x="{x-1}" y="{-y-h-1}" width="{w+2}" height="{h+2}" fill="#fff"/>',
           f'<text x="{x}" y="{-y-h-.55}">{html.escape(scene["revision_id"])} · {w:.2f} × {h:.2f} m · Planta conceptual</text>',
           '<g transform="scale(1 -1)">']
    if dxf:
        import ezdxf
        doc=ezdxf.new('R2013')
        doc.units=ezdxf.units.MM
        space=doc.modelspace()
        for i,layer in enumerate(['wall','door','window','interior','floor','net_E','net_A','net_S']):
            doc.layers.add(layer,color=[7,3,4,8,9,30,5,6][i])
        space.add_text(scene['revision_id']+' / mm / conceptual',dxfattribs={'height':120,'insert':(x*1000,(y-.5)*1000)})
    for key,kind,a,b,u,v in rows:
        fill={'wall':'#183843','window':'#6dd5ea','door':'#ad7a4d'}.get(kind,'#d6e4df')
        lines.append(f'<rect x="{a}" y="{b}" width="{u}" height="{v}" fill="{fill}"><title>{html.escape(key)}</title></rect>')
        if dxf:
            space.add_lwpolyline([(i*1000,j*1000) for i,j in [(a,b),(a+u,b),(a+u,b+v),(a,b+v)]],close=True,dxfattribs={'layer':kind})
    for key,pts in scene.get('networks',{}).items():
        color=dict(E='#c45713',A='#146bcd',S='#8b40a9')[key[0]]
        xy=' '.join(f'{i},{j}' for i,j,_ in pts)
        lines.append(f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width=".026"/>')
        if dxf:
            space.add_polyline3d([tuple(v*1000 for v in point) for point in pts],dxfattribs={'layer':'net_'+key[0]})
    lines.append('</g>')
    for room in scene.get('rooms',[]):
        a,b,u,v=room['rect']
        lines.append(f'<text x="{a+.08}" y="{-b-.17}">{html.escape(room["name"])} · {u*v:.2f} m²</text>')
    lines.append(f'<text x="{x}" y="{-y+.68}">Corte 1,20 m · Huellas de mobiliario · E electricidad · A agua · S saneamiento</text></svg>')
    (out/'plan.svg').write_text('\n'.join(lines),encoding='utf-8')
    if dxf:
        path=out/'plan.dxf'
        doc.saveas(path)
        check=ezdxf.readfile(path)
        if check.units!=ezdxf.units.MM or check.audit().has_errors or len(check.modelspace().query('LWPOLYLINE'))!=len(rows):
            raise ValueError('DXF readback mismatch')


def bim(scene,out):
    """IFC4 in metres, spatial structure and world-space mesh per non-landscape element."""
    import ifcopenshell as ifc
    data=json.loads((out/'triangles.json').read_text())
    f=ifc.file(schema='IFC4')
    uid=ifc.guid.new
    f.header.file_name.name='model.ifc'
    f.header.file_name.author=('EcoBlend',)
    f.header.file_name.organization=('Studio',)
    origin=f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.,0.,0.)))
    ctx=f.createIfcGeometricRepresentationContext(None,'Model',3,1.e-6,origin)
    units=f.createIfcUnitAssignment([f.createIfcSIUnit(None,'LENGTHUNIT',None,'METRE')])
    parent=f.createIfcProject(uid(),None,scene['revision_id'],None,None,None,None,[ctx],units)
    for typ in ('IfcSite','IfcBuilding','IfcBuildingStorey'):
        child=f.create_entity(typ,GlobalId=uid(),Name=typ[3:],CompositionType='ELEMENT')
        f.createIfcRelAggregates(uid(),None,None,None,parent,[child])
        parent=child
    elements=[]
    types={'wall':'IfcWall','roof':'IfcRoof','window':'IfcWindow','door':'IfcDoor','floor':'IfcSlab',
           'services':'IfcFlowSegment','interior':'IfcBuildingElementProxy'}
    for obj in scene['components']:
        name=obj['id']
        if name not in data:
            continue
        verts,faces=data[name]
        points=f.createIfcCartesianPointList3D(verts)
        mesh=f.createIfcTriangulatedFaceSet(points,None,None,faces,None)
        shape=f.createIfcShapeRepresentation(ctx,'Body','Tessellation',[mesh])
        rep=f.createIfcProductDefinitionShape(None,None,[shape])
        typ=types[obj['layer']]
        if name.startswith(('Marco','Dintel')):
            typ='IfcMember'
        obj=f.create_entity(typ,GlobalId=uid(),Name=name,Representation=rep,
                            ObjectPlacement=f.createIfcLocalPlacement(None,origin))
        elements.append(obj)
    if not elements:
        raise ValueError('Empty BIM')
    f.createIfcRelContainedInSpatialStructure(uid(),None,None,None,elements,parent)
    path=str(out/'model.ifc')
    f.write(path)
    checked=ifc.open(path)
    if {p.Name for p in checked.by_type('IfcElement')}!=set(data) or len(checked.by_type('IfcTriangulatedFaceSet'))!=len(data):
        raise ValueError('IFC readback mismatch')
    return len(elements)


def step(out):
    from agent_v04 import locate
    executable=locate('freecad')
    if not executable:
        raise RuntimeError('FreeCAD CLI unavailable')
    # The macro has fixed code and reads scene.json relative to its private copy.
    macro=out/'export.FCMacro'
    macro.write_text("ROOT="+repr(str(out))+"\n"+(HERE/'integral_step_linux.py').read_text())
    with (out/'step.log').open('wb') as log:
        subprocess.run([executable,str(macro)],cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
    if not (out/'step-audit.json').is_file() or not (out/'model.step').is_file():
        raise ValueError('STEP readback missing')
    macro.unlink()
