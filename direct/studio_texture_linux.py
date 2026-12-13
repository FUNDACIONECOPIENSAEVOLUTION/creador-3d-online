"""Non-destructive GLB base-color texture prototype for Casa 48; standard library only."""
import argparse, json, math, random, struct, zlib
from pathlib import Path

PALETTE = {'Floor': ((150,145,135),'stone'), 'Wall': ((219,211,195),'stone'),
 'Pavimento': ((170,153,129),'tile'), 'Roof': ((100,100,96),'tile'),
 'Roble': ((150,99,55),'wood'), 'Lino': ((212,199,170),'cloth'),
 'Salvia': ((90,135,117),'cloth'), 'Arcilla': ((175,88,51),'stone'),
 'Grafito': ((55,65,68),'stone'), 'Alfombra': ((141,112,78),'cloth')}

def png(rgb, style, n=512):
    rng=random.Random(48)
    rows=[]
    for y in range(n):
        row=bytearray([0])
        for x in range(n):
            a,b=2*math.pi*x/n,2*math.pi*y/n
            noise=rng.uniform(-4,4)
            if style=='wood': noise+=12*math.sin(32*a+2*math.sin(b)+.5*math.sin(3*b))+5*math.sin(67*a+math.sin(2*b))
            elif style=='cloth': noise+=5*math.cos(96*a)+5*math.cos(96*b)
            elif style=='tile': noise+=-22 if x<2 or y<2 or x>=n-2 or y>=n-2 else 3*math.sin(3*a+2*b)
            else: noise+=4*math.sin(11*a+7*b)*math.cos(9*b-3*a)
            row.extend(max(0,min(255,round(c+noise))) for c in rgb)
        rows.append(row)
    def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')

def apply(src,dst,n=512):
    src,dst=Path(src),Path(dst)
    if src.resolve()==dst.resolve(): raise ValueError('Preserve original')
    raw=src.read_bytes()
    if len(raw)<28 or struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('Invalid GLB')
    j,kind=struct.unpack_from('<I4s',raw,12)
    if kind!=b'JSON' or j%4 or 20+j+8>len(raw):raise ValueError('Invalid JSON chunk')
    d=json.loads(raw[20:20+j]); off=20+j
    k,kind=struct.unpack_from('<I4s',raw,off)
    if kind!=b'BIN\0' or k%4 or off+8+k!=len(raw):raise ValueError('Expected one BIN chunk')
    buffers=d.get('buffers',[])
    if len(buffers)!=1 or 'uri' in buffers[0] or not 0<=k-buffers[0]['byteLength']<=3:raise ValueError('Expected one embedded buffer')
    if d.get('images') or d.get('textures'):raise ValueError('Prototype accepts untextured source only')
    mats=d.get('materials',[])
    for mesh in d.get('meshes',[]):
        for p in mesh.get('primitives',[]):
            if p.get('material') is not None and mats[p['material']].get('name') in PALETTE and 'TEXCOORD_0' not in p.get('attributes',{}):raise ValueError('Missing UV0')
    bin_data=bytearray(raw[off+8:]); cache={}; changed=0
    for m in mats:
        name=m.get('name')
        if name not in PALETTE:continue
        if name not in cache:
            img=png(*PALETTE[name],n); views=d.setdefault('bufferViews',[]); images=d.setdefault('images',[]); textures=d.setdefault('textures',[])
            idx=len(views); views.append({'buffer':0,'byteOffset':len(bin_data),'byteLength':len(img)})
            bin_data.extend(img); bin_data.extend(b'\0'*(-len(bin_data)%4))
            images.append({'bufferView':idx,'mimeType':'image/png','name':name})
            cache[name]=len(textures);textures.append({'source':len(images)-1})
        p=m.setdefault('pbrMetallicRoughness',{});p['baseColorFactor']=[1,1,1,p.get('baseColorFactor',[1,1,1,1])[3]];p['baseColorTexture']={'index':cache[name]};changed+=1
    if not changed:raise ValueError('No matching materials')
    buffers[0]['byteLength']=len(bin_data)
    j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    result=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin_data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin_data),b'BIN\0')+bin_data
    with dst.open('xb') as f:f.write(result)
    return {'materials_updated':changed,'images':len(cache),'bytes':len(result),'output':str(dst),'limit':'Synthetic base color only; no normal maps, UV scale validation or BLEND synchronization.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output');p.add_argument('--size',type=int,choices=[256,512,1024],default=512);a=p.parse_args();print(json.dumps(apply(a.source,a.output,a.size),indent=2))
