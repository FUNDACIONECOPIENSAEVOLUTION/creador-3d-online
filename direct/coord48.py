"""Anteproyecto Casa 48. Entrada de texto controlado o modelo paramétrico EcoBlend."""
import argparse, json, re, tempfile, subprocess, sys, os, math, html, shutil
from pathlib import Path
from house_access_linux import alternative
from architecture_plus_v092 import build
HERE=Path(__file__).resolve().parent
COLORS={'E':'#bc541b','A':'#1471be','S':'#793da7'}
def brief(text):
    phrase=' '.join(text.lower().strip(' .').split()).replace('ocho','8').replace('seis','6')
    m=re.fullmatch(r'(?:casa |vivienda )?(?:de )?8\s*(?:por|x|×)\s*6(?: metros)?(?: con (?:un )?baño)?',phrase)
    if not m: raise ValueError('Plantilla actual: casa de ocho por seis metros con baño. Revisa la transcripción.')
    s=alternative()
    s['openings'].extend([dict(side='F01',offset=.62,width=2.94,bottom=.71,height=1.64),
                          dict(side='F04',offset=.48,width=3.76,bottom=.76,height=1.66)])
    if 'baño' in phrase:
        s['partitions'].append(dict(id='M03',axis='y',x=1.83,y=3.12,length=2.68,thickness=.12,doors=[dict(offset=.34,width=.82,height=2.1)]))
        s['rooms'][2]['rect']=[1.95,3.12,2.05,2.68]
        s['rooms'].append(dict(id='I04',name='Baño',rect=[.2,3.12,1.63,2.68]))
    return s

def read_model(path):
    if path.stat().st_size>2000000: raise ValueError('Modelo demasiado grande')
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if data.get('units','m')!='m':raise ValueError('Se requieren metros')
    spec=data.get('spec',data)
    if not spec.get('rooms') or len(spec['rooms'])>50:raise ValueError('Revisa ambientes')
    build(spec)
    return spec

def networks(s):
    # Annotations only for a known template. Never infer services from arbitrary geometry.
    if s!=brief('8x6 con baño'):return {}
    return {'E1':[(5.2,.4,2.55),(5.2,3.65,2.55),(6.5,3.65,2.55)],
            'E2':[(5.2,2.35,2.55),(2.15,2.35,2.55),(2.15,1.6,2.55)],
            'E3':[(5.2,3.65,2.55),(5.2,4.75,2.55),(1,4.75,2.55)],
            'A1':[(.52,6.3,.45),(.52,5.56,.45),(4.94,5.56,.45),(4.94,5.4,.45)],
            'A2':[(.52,5.56,.45),(.52,3.68,.45)],
            'S1':[(4.94,5.4,-.32),(4.94,5.23,-.32),(.83,5.23,-.32),(.83,6.3,-.32)],
            'S2':[(.83,3.68,-.32),(.83,5.23,-.32)]}

def segments(lines):
    return [(key,a,b) for key,pts in lines.items() for a,b in zip(pts,pts[1:])]
def conflicts(lines):
    seg=segments(lines);hits=[]
    for j,(k,a,b) in enumerate(seg):
        for i,(h,c,d) in enumerate(seg[:j]):
            if k[0]!=h[0] and all(max(min(x,y),min(z,w))<=min(max(x,y),max(z,w)) for x,y,z,w in zip(a,b,c,d)):hits.append((i,j))
    return hits
def rust_check(lines,exe):
    body=''.join(k[0]+' '+' '.join(str(round(x*1000)) for x in (*a,*b))+'\n' for k,a,b in segments(lines))
    r=subprocess.run([str(exe)],input=body,capture_output=True,text=True,check=True,timeout=8)
    if [tuple(map(int,t.split())) for t in r.stdout.splitlines()]!=conflicts(lines):raise RuntimeError('Discrepancia Rust/Python')

def sheet(s,lines):
    pieces,_=build(s);w=s['width'];d=s['depth'];k=min(720/w,540/d)
    X=lambda x:88+x*k
    Y=lambda y:672-y*k
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="800" viewBox="0 0 1120 800" font-family="sans-serif" fill="#183a40"><rect width="1120" height="800" fill="#faf9f5"/>']
    def label(x,y,t,size=15,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}">{html.escape(str(t))}</text>')
    label(45,45,'E C O B L E N D     /     A R Q U I T E C T U R A',13)
    label(45,83,'Planta de coordinación' if lines else 'Planta arquitectónica',29)
    label(1060,65,'A–01',24,'end')
    for room in s['rooms']:
        x,y,u,v=room['rect']
        out.append(f'<rect x="{X(x)}" y="{Y(y+v)}" width="{u*k}" height="{v*k}" fill="#e5efeb"/>')
    for p in pieces:
        x,y,z=p['xyz'];a,b,c=p['size']
        if z<=1.2<z+c:out.append(f'<rect x="{X(x)}" y="{Y(y+b)}" width="{a*k}" height="{b*k}"/>')
    for o in s["openings"]:
        if o["bottom"]<=0:continue
        side=o["side"];off=o["offset"];end=off+o["width"];t=s["wall"]
        if side in ("F01","F02"):
            x,y=X(off),Y(t/2 if side=="F01" else d-t/2);dx,dy=k*(end-off),0
        else:
            x,y=X(t/2 if side=="F03" else w-t/2),Y(t+off);dx,dy=0,-k*(end-off)
        out.append(f'<path d="M{x} {y}l{dx} {dy}" stroke="#398882" stroke-width="5"/>')
    out.append('<rect x="850" y="580" width="26" height="5" fill="#398882"/>')
    label(890,588,"Ventanal")
    for key,pts in lines.items():
        color=COLORS[key[0]]
        points=' '.join(f'{X(x)},{Y(y)}' for x,y,z in pts)
        out.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="8 4"/>')
        for x,y,z in (pts[0],pts[-1]):out.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="5" fill="{color}"/>')
    for room in s['rooms']:
        x,y,u,v=room['rect'];cx=X(x+u/2);cy=Y(y+v/2)
        if lines and room['id']=='I02':cx-=65;cy+=8
        if lines and room['id']=='I04':cx+=23;cy+=12
        label(cx,cy,room['name'],15,'middle');label(cx,cy+21,f'{u*v:.2f} m²',13,'middle')
    out.append(f'<path d="M88 700H{X(w)} M88 693v14 M{X(w)} 693v14 M65 672V{Y(d)} M58 672h14 M58 {Y(d)}h14" stroke="#183a40" fill="none"/>')
    label(X(w/2),723,f'{w:g} m',15,'middle');label(32,Y(d/2),f'{d:g} m',14,'middle')
    label(850,164,'SUPERFICIE BRUTA',13);label(850,205,f'{w*d:.2f} m²',27)
    label(850,265,'CAPAS',13)
    if lines:
        for j,(key,name) in enumerate(zip(COLORS,['Electricidad','Agua','Desagüe'])):
            y=310+40*j;out.append(f'<rect x="850" y="{y-12}" width="26" height="9" fill="{COLORS[key]}"/>');label(890,y,name)
        label(850,470,'Rutas indicativas',16);label(850,496,'Sin dimensionamiento',14)
    else:label(850,310,'Solo arquitectura')
    label(45,767,'ANTEPROYECTO   /   Sin escala de impresión   ·   Cotas en metros   ·   Requiere revisión profesional antes de obra',14)
    return ''.join(out)+'</svg>'
def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--texto');g.add_argument('--modelo',type=Path);p.add_argument('--rust',action='store_true');p.add_argument('--blender',action='store_true')
    a=p.parse_args();s=brief(a.texto) if a.texto else read_model(a.modelo)
    build(s);lines=networks(s)
    dest=Path(tempfile.mkdtemp(prefix='eco48-',dir=Path.cwd()))
    report=dict(units='m',spec=s,networks=lines,axis_intersections=conflicts(lines),rust_checked=False,status='Solo ejes entre redes distintas. Sin revisión de muros, diámetros, pendientes ni cargas.')
    if a.rust and lines and shutil.which('rustc'):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/'check'
            subprocess.run(['rustc','--edition=2021',str(HERE/'coord48.rs'),'-o',str(exe)],check=True)
            rust_check(lines,exe);rust_check({'E':[(0,0,0),(2,0,0)],'A':[(1,-1,0),(1,1,0)]},exe)
            report['rust_checked']=True
    (dest/'modelo.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    (dest/'planta.svg').write_text(sheet(s,lines))
    print(dest,flush=True)
    if a.blender:
        from agent_v04 import locate
        subprocess.run([locate('blender') or 'blender','-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1','-P',str(HERE/'coord48_blender.py'),'--',str(dest)],check=True)
if __name__=='__main__':main()