"""Local worker. A queue authorization binds the source and every material input."""
import json
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from agent_v04 import locate
from integral_queue_linux import checksum, fingerprints, project_file, RENDER_PROFILES
from integral_exports_linux import plan, bim, step
from studio_material_audit_linux import audit

HERE=Path(__file__).resolve().parent


def dump(path,data):
    with path.open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2)


def validate_glb(out,scene):
    glb=out/'demo.glb'
    report=audit(glb)
    with glb.open('rb') as f:
        f.seek(12)
        n=struct.unpack('<I',f.read(4))[0]
        f.read(4)
        data=json.loads(f.read(n))
    if not report['meshes'] or any('uri' in item for name in ('images','buffers') for item in data.get(name,[])):
        raise ValueError('GLB vacío o con recursos externos')
    seen={n.get('extras',{}).get('component_id') for n in data['nodes'] if 'mesh' in n}
    if seen!={r['id'] for r in scene['components']}:
        raise ValueError('Los componentes de GLB y BLEND no coinciden')
    if scene.get('tile_m'):
        materials=[m for m in data['materials'] if m.get('name') in scene['tile_m']]
        complete=[m for m in materials if 'normalTexture' in m and
                  {'baseColorTexture','metallicRoughnessTexture'}<=m.get('pbrMetallicRoughness',{}).keys()]
        if len(complete)!=len(materials) or not complete:
            raise ValueError('Mapas PBR incompletos')
    dump(out/'materials_report.json',report)
    return str(glb.stat().st_mtime_ns)


def photographic_metrics(path,width,height):
    """Decode bounded PNG and report display-referred luminance, not artistic quality."""
    from PIL import Image
    if path.is_symlink() or path.stat().st_size>64*1024*1024:
        raise ValueError('PNG excede límites de auditoría')
    with Image.open(path) as im:
        if im.format!='PNG' or im.size!=(width,height):
            raise ValueError('PNG incompatible')
        im.verify()
    with Image.open(path) as im:
        im.load()
        rgba=im.convert('RGBA')
        alpha=rgba.getchannel('A')
        mask=alpha.point(lambda v:255 if v>=250 else 0)
        opaque=mask.histogram()[255]
        total=width*height
        if not opaque:
            return {'opaque_fraction':0.0,'warnings':['no_opaque_pixels']}
        hist=rgba.convert('RGB').convert('L').histogram(mask=mask)
        mean=sum(i*n for i,n in enumerate(hist))/opaque
        def percentile(p):
            count=0
            for i,n in enumerate(hist):
                count+=n
                if count>=opaque*p:
                    return i
            return 255
        dark=sum(hist[:16])/opaque
        bright=sum(hist[240:])/opaque
        spread=percentile(.95)-percentile(.05)
        warnings=[]
        if dark>.45: warnings.append('large_dark_region')
        if bright>.25: warnings.append('large_bright_region')
        if spread<35: warnings.append('low_luminance_contrast')
        if opaque/total<.95: warnings.append('transparency_excluded')
        return {'opaque_fraction':round(opaque/total,4),'mean_luma_8bit':round(mean,2),
                'dark_fraction':round(dark,4),'bright_fraction':round(bright,4),
                'p05':percentile(.05),'p95':percentile(.95),'contrast_range':spread,
                'warnings':warnings}

def render_evidence(out,scene,job):
    """Verify PNG header dimensions and requested camera/profile before publication."""
    quality=job.get('quality','preview')
    camera=job.get('camera','active')
    width,height,samples,_=RENDER_PROFILES[quality]
    profile=scene.get('render_profile',{})
    expected={'quality':quality,'camera':camera,'width':width,'height':height,'samples':samples,'threads':2,'engine':'CYCLES CPU'}
    if any(profile.get(k)!=v for k,v in expected.items()):
        raise ValueError('Perfil de render no coincide con solicitud')
    if profile.get('lighting','original')!=job.get('lighting','original'):
        raise ValueError('Iluminación no coincide con solicitud')
    if not profile.get('active_camera') or (camera!='active' and profile['active_camera']!='Vista_'+camera):
        raise ValueError('Cámara de render no coincide')
    views=list(scene['cameras']) if job['action']=='integral' else ['render']
    if not views or any(v not in ('render','fachada','jardin','sala','cocina','dormitorio','estudio','bano') for v in views):
        raise ValueError('Vistas de render inválidas')
    if job['action']=='integral' and set(views)!={'fachada','jardin','sala','cocina','dormitorio','estudio','bano'}:
        raise ValueError('Faltan vistas integrales')
    for view in views:
        path=out/(view+'.png')
        if path.is_symlink() or path.stat().st_size<=100:
            raise ValueError('Render incompleto')
        with path.open('rb') as f:
            header=f.read(24)
        if len(header)!=24 or header[:16]!=bytes.fromhex('89504e470d0a1a0a0000000d49484452') or struct.unpack('>II',header[16:])!=(width,height):
            raise ValueError('PNG o resolución de render inválida')
    return {'profile':profile,'views':views,'verification':'PNG header and dimensions'}

def catalog(root):
    rows=[]
    for p in sorted(root.glob('job-*')):
        try:
            f=project_file(root,p.name,'demo.glb')
            meta=p/'studio_project.json'
            if meta.is_symlink() or (meta.exists() and json.loads(meta.read_text()).get('state')!='active'):
                continue
            with f.open('rb') as stream:
                if struct.unpack('<4sII',stream.read(12))!=(b'glTF',2,f.stat().st_size):
                    continue
            rows.append((p.name,str(f.stat().st_mtime_ns)))
        except (OSError,ValueError,AttributeError,struct.error):
            continue
    return rows


def execute(job,root,inputs):
    if job['action']=='projects':
        return {'projects':catalog(root)}
    src=project_file(root,job['project'],'demo.blend')
    root=root.resolve()
    out=Path(tempfile.mkdtemp(prefix='.working-',dir=root))
    action=job['action']
    output='job-integral-'+out.name.split('-',1)[1]
    try:
        if not locate('blender'):
            raise RuntimeError('Blender no disponible')
        if action in ('step','integral') and not locate('freecad'):
            raise RuntimeError('Se requiere el adaptador FreeCAD')
        if action in ('integral','bim','ifc'):
            import ifcopenshell
        if action in ('integral','dxf'):
            import ezdxf
        dump(out/'request.json',{**job,'output':output})
        for key,p,name in [('blend',src,'input.blend'),('reference',None,'reference.glb')]:
            if key not in inputs:
                continue
            source=p or project_file(root,job[key],'demo.glb')
            shutil.copyfile(source,out/name)
            if checksum(out/name)!=inputs[key]:
                raise ValueError('La copia local no coincide')
        argv=[locate('blender'),'--background','--factory-startup','--disable-autoexec',
              str(out/'input.blend'),'--threads','2','--python-exit-code','1','--python',
              str(HERE/'integral_scene_linux.py'),'--',str(out)]
        with (out/'blender.log').open('wb') as log:
            subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=2700,
                           env={**os.environ,'OPENBLAS_NUM_THREADS':'2','OMP_NUM_THREADS':'2'})
        (out/'input.blend').unlink()
        (out/'reference.glb').unlink(missing_ok=True)
        receipt={'job':output,'parent':job['project'],'action':action,'inputs':inputs,'units':'m'}
        if action not in ('audit','inspect'):
            scene=json.loads((out/'scene.json').read_text())
            revision=validate_glb(out,scene)
            url='http://127.0.0.1:8788/?job='+output+'&rev='+revision
            receipt.update(revision=revision,viewer=url,components=len(scene['components']))
            if action in ('integral','plan','dxf','repair','services'):
                plan(scene,out,action in ('dxf','integral'))
            if action in ('integral','bim','ifc'):
                receipt['ifc_elements']=bim(scene,out)
                (out/'triangles.json').unlink()
            if action in ('integral','step'):
                step(out)
            if action in ('integral','walk','repair','services'):
                from integral_view_linux import portable
                receipt['portable']=portable(out,output,revision,scene)
                if not receipt['portable']:
                    (out/'recorrido.html').write_text('<!doctype html><meta charset="utf-8"><a href="'+url.replace('&','&amp;')+'&amp;walk=1">Abrir recorrido local de la revisión '+output+'</a>')
            if action in ('integral','render'):
                receipt['render']=render_evidence(out,scene,job)
                profile=receipt['render']['profile']
                metrics={view:photographic_metrics(out/(view+'.png'),profile['width'],profile['height']) for view in receipt['render']['views']}
                dump(out/'photographic_report.json',{'method':'opaque display-referred 8-bit luma histogram','thresholds':'heuristic, not realism or exposure certification','views':metrics})
                receipt['render']['photographic_metrics']=metrics
            for k in ('correction','checks','partition_service_crossings'):
                if k in scene:
                    receipt[k]=scene[k]
        if not (out/'audit.json').is_file() or fingerprints(job,root)!=inputs:
            raise ValueError('Revisión alterada durante el trabajo')
        receipt['files']={p.name:checksum(p) for p in out.iterdir() if p.suffix!='.log'}
        dump(out/'manifest.json',receipt)
        (out/'request.json').chmod(0o600)
        if (root/output).exists():
            raise FileExistsError('Destino ocupado')
        out.rename(root/output)
        return {'job':output,'revision':receipt.get('revision'),'viewer':receipt.get('viewer'),
                'evidence':checksum(root/output/'manifest.json'),'files':list(receipt['files'])}
    except Exception as e:
        # Incomplete revisions never appear in the viewer. No automatic retries of a job.
        for name in ('input.blend','reference.glb'):
            (out/name).unlink(missing_ok=True)
        text=(type(e).__name__ if isinstance(e,subprocess.SubprocessError) else str(e)[:240])
        dump(out/'blocked-reason.json',{'id':job['id'],'reason':text})
        raise RuntimeError(out.name+' · '+text) from e
