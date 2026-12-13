"""Exportación de coordinación. Unidades en metros, ejes simbólicos."""
from pathlib import Path
import argparse,math
from coord48 import read_model,build,networks,segments
def export(src):
    import ezdxf
    from ezdxf import units
    dest=src.with_suffix('.dxf')
    if dest.exists():raise FileExistsError(dest)
    s=read_model(src)
    doc=ezdxf.new('R2010',setup=True);doc.units=units.M
    space=doc.modelspace()
    for name,index in [('A-MURO',7),('A-TEXTO',7),('A-COTA',8),('E-LUZ',30),('P-AGUA',5),('P-DESAGUE',6)]:
        doc.layers.add(name,color=index)
    for p in build(s)[0]:
        x,y,z=p['xyz'];a,b,c=p['size']
        if z<=1.2<z+c:
            space.add_lwpolyline([(x,y),(x+a,y),(x+a,y+b),(x,y+b)],close=True,dxfattribs={'layer':'A-MURO'})
    for room in s['rooms']:
        x,y,a,b=room['rect']
        space.add_text(room['name'],height=.14,dxfattribs={'layer':'A-TEXTO'}).set_placement((x+.16,y+b*.42))
    for key,a,b in segments(networks(s)):
        layer={'E':'E-LUZ','S':'P-DESAGUE','A':'P-AGUA'}[key[0]]
        space.add_line(a,b,dxfattribs={'layer':layer})
    for base,p2,angle in [((0,-.5),(s['width'],0),0),((-.5,0),(0,s['depth']),90)]:
        dim=space.add_linear_dim(base=base,p1=(0,0),p2=p2,angle=angle,dimstyle='Standard',override={'dimtxt':.14,'dimasz':.12,'dimdec':2},dxfattribs={'layer':'A-COTA'})
        dim.render()
    space.add_text('ANTEPROYECTO / m / Redes conceptuales sin dimensionar / No construir',height=.13,dxfattribs={'layer':'A-TEXTO'}).set_placement((0,-1))
    if doc.audit().has_errors:raise ValueError('Fallo de auditoría DXF')
    with dest.open('x',encoding='utf-8') as f:doc.write(f)
    copy=ezdxf.readfile(dest)
    if copy.units!=units.M or copy.audit().has_errors or len(copy.modelspace().query('DIMENSION'))!=2:raise ValueError('Fallo de relectura')
    print(dest)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('modelo',type=Path)
    export(p.parse_args().modelo)