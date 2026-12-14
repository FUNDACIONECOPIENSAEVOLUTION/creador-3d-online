"""Local Reality Painter: select prepared photographs, rectify and blend, then export.
Run on localhost only. No image upload to external services.
"""
import os, argparse, pathlib, json, re, tempfile, subprocess, sys, math, hashlib, stat, io
from PIL import Image, ImageOps, ImageChops, ImageFilter
from reality_v092 import validate, ROOT, surface_ids
Image.MAX_IMAGE_PIXELS=30_000_000
def prepare(path, corners=None, size=(1024,1024)):
    if len(size)!=2 or any(type(v) is not int or not 1<=v<=2048 for v in size):
        raise ValueError("Resolución fuera del perfil local (máximo 2048)")
    with Image.open(path) as src:
        if src.width*src.height>30_000_000: raise ValueError("Imagen demasiado grande")
        im=ImageOps.exif_transpose(src).convert("RGB")
    if corners is None: return im.resize(size,Image.Resampling.LANCZOS)
    if not isinstance(corners,(list,tuple)) or len(corners)!=4 or any(not isinstance(p,(list,tuple)) or len(p)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in p) for p in corners):
        raise ValueError("Cuatro esquinas normalizadas requeridas")
    # Image coordinates: clockwise TL, TR, BR, BL. Reject crossed,
    # concave and nearly collinear selections before projective solving.
    edges=[(corners[(i+1)%4][0]-corners[i][0],corners[(i+1)%4][1]-corners[i][1]) for i in range(4)]
    if any(edges[i][0]*edges[(i+1)%4][1]-edges[i][1]*edges[(i+1)%4][0]<=1e-6 for i in range(4)):
        raise ValueError("Esquinas cruzadas, invertidas o degeneradas; use TL TR BR BL")
    pts=[(x*im.width,y*im.height) for x,y in corners]
    # Solve projective transform output -> input, TL TR BR BL.
    W,H=size
    A=[]
    for (u,v),(x,y) in zip([(0,0),(W,0),(W,H),(0,H)],pts):
        A.extend([[u,v,1,0,0,0,-x*u,-x*v,x],[0,0,0,u,v,1,-y*u,-y*v,y]])
    for i in range(8):
        k=max(range(i,8),key=lambda j:abs(A[j][i]))
        A[i],A[k]=A[k],A[i]
        q=A[i][i]
        if abs(q)<1e-10: raise ValueError("Esquinas degeneradas")
        A[i]=[v/q for v in A[i]]
        for j in range(8):
            if j!=i:
                q=A[j][i];A[j]=[a-q*b for a,b in zip(A[j],A[i])]
    return im.transform(size,Image.Transform.PERSPECTIVE,[r[-1] for r in A],Image.Resampling.BICUBIC)
def photo_normal(image,strength=1.0,tile=False):
    """Approximate tangent-space detail, not measured physical relief.
    Use high-pass luminance and limit resolution for older CPUs.
    """
    if type(strength) not in (int,float) or not math.isfinite(strength) or not 0<=strength<=4:
        raise ValueError('Intensidad de relieve inválida')
    gray=image.convert('L')
    gray.thumbnail((512,512),Image.Resampling.LANCZOS)
    low=gray.filter(ImageFilter.GaussianBlur(6))
    height=ImageChops.subtract(gray,low,scale=1,offset=128)
    w,h=height.size
    pixels=height.load()
    result=bytearray(w*h*3)
    def bound(i,n):
        return i%n if tile else max(0,min(n-1,i))
    for y in range(h):
        ym,yp=bound(y-1,h),bound(y+1,h)
        for x in range(w):
            dx=(pixels[bound(x+1,w),y]-pixels[bound(x-1,w),y])*strength/255
            dy=(pixels[x,yp]-pixels[x,ym])*strength/255
            length=math.sqrt(1+dx*dx+dy*dy)
            i=(y*w+x)*3
            result[i:i+3]=bytes(round(127.5*(1+v/length)) for v in (-dx,dy,1))
    return Image.frombytes('RGB',(w,h),bytes(result))

def photo_roughness(image,base=.65,variation=.15):
    """Artist-controlled roughness proxy; not a measured optical property."""
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in (base,variation)):
        raise ValueError('Rugosidad o variación inválida')
    gray=image.convert('L')
    gray.thumbnail((512,512),Image.Resampling.LANCZOS)
    detail=ImageChops.difference(gray,gray.filter(ImageFilter.GaussianBlur(6)))
    lut=[round(255*max(0,min(1,base+variation*min(1,i/64)))) for i in range(256)]
    return detail.point(lut).convert('RGB')

def source_revision(p):
    glb=p/'demo.glb'
    if p.is_symlink() or glb.is_symlink() or not glb.is_file():
        raise ValueError('Modelo local no disponible')
    return str(glb.stat().st_mtime_ns)

def check_revision(p,expected):
    if expected is not None and source_revision(p)!=expected:
        raise ValueError('La revisión cambió; vuelva a seleccionar el proyecto')

def file_digest(path,limit=1024*1024*1024):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Archivo local inválido')
    h=hashlib.sha256()
    with path.open('rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>limit:
            raise ValueError('Archivo fuera del límite local')
        total=0
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            total+=len(chunk)
            if total>limit: raise ValueError('Archivo fuera del límite local')
            h.update(chunk)
        after=os.fstat(stream.fileno())
    if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise ValueError('Archivo modificado durante lectura')
    return h.hexdigest()

def input_fingerprints(p,folder,data):
    if p.is_symlink() or folder.is_symlink():
        raise ValueError('Carpeta local inválida')
    models={n:file_digest(p/n) for n in ('demo.blend','demo.glb','surface_inventory.json')}
    photos={}
    for entry in data.values():
        for ref in entry['references']:
            name=ref['image']
            if not isinstance(name,str) or pathlib.Path(name).name!=name or pathlib.Path(name).suffix.lower() not in ('.jpg','.jpeg','.png'):
                raise ValueError('Referencia local inválida')
            photos[name]=file_digest(folder/name,32*1024*1024)
    return {'models':models,'photos':photos}

def run(project, manifest, expected_revision=None, expected_inputs=None):
    if not re.fullmatch(r"job-[A-Za-z0-9_-]+",project): raise ValueError("Proyecto invalido")
    p=ROOT/project
    if not p.resolve().is_relative_to(ROOT.resolve()) or not (p/"surface_inventory.json").is_file(): raise ValueError("Proyecto sin inventario")
    check_revision(p,expected_revision)
    inv=json.loads((p/"surface_inventory.json").read_text(encoding="utf-8"));spec=inv["spec"]
    data=json.loads(manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(data,dict) or not data or set(data)-set(surface_ids(spec)): raise ValueError("Superficies invalidas")
    inputs=input_fingerprints(p,manifest.parent,data)
    if expected_inputs is not None and inputs!=expected_inputs:
        raise ValueError('Los archivos cambiaron desde la autorización local')
    with tempfile.TemporaryDirectory(prefix="ecoblend-painter-") as tmp:
        out=pathlib.Path(tmp);mapping={}
        for side,entry in data.items():
            if entry.get("source") not in ("photo","ai","synthetic"): raise ValueError("Indique procedencia")
            refs=entry["references"]
            if not 1<=len(refs)<=10: raise ValueError("Entre 1 y 10 referencias por superficie")
            mode=entry.get("mode","facade")
            if mode not in ("facade","tile"): raise ValueError("Modo invalido")
            w=spec["width"];d=spec["depth"];h=spec["height"];t=spec["wall"]
            ratio=1 if mode=="tile" else (w/d if side=="P01" else (w if side in ("F01","F02") else d-2*t)/h)
            if mode!='tile' and side.startswith('M'):
                ratio=next(m['length'] for m in spec['partitions'] if m['id']==side.split('-')[0])/h
            if mode!='tile' and side.endswith('-IN'):
                ratio=(w if side[:3] in ('F01','F02') else d-2*t)/h
            if mode!='tile' and side.startswith('I') and side.endswith('-P'):
                rect=next(r['rect'] for r in spec['rooms'] if r['id']==side.split('-')[0])
                ratio=rect[2]/rect[3]
            if mode!='tile' and side.startswith('C01'):
                oh=spec['roof']['overhang'];ratio=(w+2*oh)/(d+2*oh)
            size=(max(64,round(min(2048,max(64,int(os.environ.get('ECOBLEND_TEXTURE_PX','1536'))))*min(1,ratio))),max(64,round(min(2048,max(64,int(os.environ.get('ECOBLEND_TEXTURE_PX','1536'))))*min(1,1/ratio))))
            acc=None;total=0
            for ref in refs:
                f=(manifest.parent/ref["image"]).resolve()
                if not f.is_relative_to(manifest.parent.resolve()) or f.suffix.lower() not in (".png",".jpg",".jpeg") or f.stat().st_size>32*1024*1024: raise ValueError("Referencia invalida")
                weight=ref.get("weight",1)
                if type(weight) not in (int,float) or not math.isfinite(weight) or not 0<weight<=100: raise ValueError("Peso invalido")
                with f.open('rb') as stream:
                    raw=stream.read(32*1024*1024+1)
                if len(raw)>32*1024*1024 or hashlib.sha256(raw).hexdigest()!=inputs['photos'][ref['image']]:
                    raise ValueError('La fotografía cambió')
                im=prepare(io.BytesIO(raw),ref.get("corners"),size)
                acc=im if acc is None else Image.blend(acc,im,weight/(total+weight))
                total+=weight
            name=side+".png";acc.save(out/name)
            mapping[side]={"image":name,"mode":mode,"repeat_m":entry.get("repeat_m",1),"source":entry["source"],"roughness":entry.get("roughness",.65)}
            relief=entry.get('relief_strength',0)
            if type(relief) not in (int,float) or not math.isfinite(relief) or not 0<=relief<=4:
                raise ValueError('Intensidad de relieve inválida')
            if relief:
                normal_name=side+'_normal.png'
                photo_normal(acc,relief,mode=='tile').save(out/normal_name)
                mapping[side]['normal']=normal_name
            variation=entry.get('roughness_variation',0)
            if type(variation) not in (int,float) or not math.isfinite(variation) or not 0<=variation<=1:
                raise ValueError('Variación de rugosidad inválida')
            if variation:
                rough_name=side+'_roughness.png'
                photo_roughness(acc,mapping[side]['roughness'],variation).save(out/rough_name)
                mapping[side]['roughness_map']=rough_name
        validate(mapping,out,surface_ids(spec))
        m=out/"mapping.json";m.write_text(json.dumps(mapping),encoding="utf-8")
        check_revision(p,expected_revision)
        if input_fingerprints(p,manifest.parent,data)!=inputs:
            raise ValueError('Los archivos cambiaron antes de ejecutar Blender')
        proc=subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name("reality_v092.py")),"--project",project,"--mapping",str(m)],check=True,capture_output=True,text=True,timeout=300)
        report=json.loads(proc.stdout.strip().splitlines()[-1]); dest=pathlib.Path(report["folder"])
        if not dest.resolve().is_relative_to(ROOT.resolve()) or not report["ok"]: raise RuntimeError("Exportacion no validada")
        (dest/"painter_source.json").write_text(json.dumps({"project":project,"revision":expected_revision,"surfaces":list(data),"inputs_sha256":inputs},indent=2),encoding="utf-8")
        (dest/"painter_manifest.json").write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(report))
def selftest():
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/"test.png";Image.new("RGB",(200,100),(120,80,40)).save(p)
        im=prepare(p,[[0,0],[1,0],[1,1],[0,1]],(100,50))
        assert im.size==(100,50) and im.getpixel((50,25))==(120,80,40)
        try: prepare(p,[[0,0]]*4,(100,50))
        except ValueError: pass
        else: raise AssertionError("Degenerate corners accepted")
        for invalid in ([[0,0],[1,1],[1,0],[0,1]], [[0,0],[0,1],[1,1],[1,0]], [[0,0],[1,0],[.2,.2],[0,1]], [[0,0],[True,0],[1,1],[0,1]]):
            try: prepare(p,invalid,(100,50))
            except ValueError: pass
            else: raise AssertionError("Invalid quadrilateral accepted")
        try: prepare(p,None,(4096,4096))
        except ValueError: pass
        else: raise AssertionError("Oversized output accepted")
        folder=pathlib.Path(t)/'job-test';folder.mkdir()
        (folder/'demo.glb').write_bytes(b'test')
        rev=source_revision(folder)
        check_revision(folder,rev)
        try: check_revision(folder,'0')
        except ValueError: pass
        else: raise AssertionError('Stale revision accepted')
        (folder/'demo.blend').write_bytes(b'blend')
        (folder/'surface_inventory.json').write_text('{}')
        refs={'F01':{'references':[{'image':'test.png'}]}}
        original=input_fingerprints(folder,pathlib.Path(t),refs)
        (folder/'demo.blend').write_bytes(b'changed')
        assert original!=input_fingerprints(folder,pathlib.Path(t),refs)
        photo=pathlib.Path(t)/'test.png'
        photo.unlink()
        photo.symlink_to(folder/'demo.blend')
        try: input_fingerprints(folder,pathlib.Path(t),refs)
        except ValueError: pass
        else: raise AssertionError('Symlink accepted')
        flat=photo_normal(Image.new('RGB',(16,16),(80,80,80)),1)
        assert flat.getpixel((8,8))==(128,128,255)
        stripes=Image.new('RGB',(32,32))
        for x in range(32):
            for y in range(32):
                stripes.putpixel((x,y),(255,255,255) if x>=16 else (0,0,0))
        normal=photo_normal(stripes,2)
        assert normal.getpixel((15,16))[0]<128
        assert photo_normal(stripes,0).getpixel((15,16))==(128,128,255)
        try: photo_normal(stripes,5)
        except ValueError: pass
        else: raise AssertionError('Invalid relief accepted')
        rough=photo_roughness(Image.new('RGB',(16,16),(80,80,80)),.5,.2)
        assert rough.getpixel((8,8))==(128,128,128)
        assert photo_roughness(stripes,.5,.3).getpixel((15,16))[0]>128
        assert photo_roughness(stripes,.5,0).getpixel((15,16))==(128,128,128)
        assert photo_roughness(stripes,1,1).getpixel((15,16))==(255,255,255)
        try: photo_roughness(stripes,.5,float('nan'))
        except ValueError: pass
        else: raise AssertionError('Invalid roughness accepted')
    print("SELFTEST OK: perspective, revision, fingerprints, normals and roughness")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--project");p.add_argument("--manifest",type=pathlib.Path);p.add_argument("--selftest",action="store_true");p.add_argument("--revision");p.add_argument("--fingerprints",type=pathlib.Path);a=p.parse_args()
    if a.selftest:selftest()
    elif a.project and a.manifest:run(a.project,a.manifest.resolve(),a.revision,json.loads(a.fingerprints.read_text()) if a.fingerprints else None)
    else:p.error("Use --selftest or --project and --manifest")
