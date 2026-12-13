"""Export a conceptual EcoBlend floor plan to editable DXF, in millimetres."""
import argparse
import math
from pathlib import Path
import ezdxf
from ezdxf import units


def export_plan(spec, pieces, output):
    output = Path(output)
    if output.suffix.lower() != '.dxf':
        raise ValueError('Expected .dxf output')
    doc = ezdxf.new('R2013')
    doc.units = units.MM
    msp = doc.modelspace()
    for name, color in [('WALLS', 7), ('ROOMS', 4), ('LABELS', 3)]:
        doc.layers.new(name, dxfattribs={'color': color})

    def rect(x, y, w, h, layer):
        if not all(math.isfinite(v) for v in (x, y, w, h)) or min(w, h) <= 0:
            raise ValueError('Invalid rectangle')
        msp.add_lwpolyline([(1000*a, 1000*b) for a,b in
                            [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]],
                           close=True, dxfattribs={'layer': layer})

    for p in pieces:
        x,y,z = p['xyz']
        w,h,d = p['size']
        if z <= 1.2 < z+d:
            rect(x,y,w,h,'WALLS')
    for room in spec['rooms']:
        x,y,w,h = room['rect']
        rect(x,y,w,h,'ROOMS')
        name = str(room['name']).replace('\n',' ').replace('\r',' ')
        msp.add_text(f'{name} | {w*h:.2f} m2', dxfattribs={
            'layer':'LABELS','height':100,'insert':(1000*(x+w/2),1000*(y+h/2))})
    if not len(msp.query('LWPOLYLINE[layer=="WALLS"]')):
        raise ValueError('No wall sections at cut plane')
    msp.add_text('CONCEPTUAL - NOT FOR CONSTRUCTION | CUT 1200 mm',
                 dxfattribs={'layer':'LABELS','height':120,'insert':(0,-400)})
    if doc.audit().has_errors:
        raise ValueError('DXF audit failed')
    with output.open('x', encoding='utf-8') as stream:
        doc.write(stream)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    from house_access_linux import alternative, build
    spec = alternative()
    pieces, _ = build(spec)
    print(export_plan(spec, pieces, args.output))

if __name__ == '__main__':
    main()
