"""Read-only comparison of sibling render revisions from the same source snapshot."""
import argparse
import json
import re
from pathlib import Path
from integral_queue_linux import PROJECT, REV, checksum
from integral_runner_linux import catalog, photographic_metrics, RENDER_PROFILES

def evidence_file(root,project,name,limit):
    if not PROJECT.fullmatch(project) or name not in ('manifest.json','render.png'):
        raise ValueError('Ruta de evidencia inválida')
    folder=root/project
    path=folder/name
    if folder.is_symlink() or folder.resolve().parent!=root.resolve() or path.is_symlink() or not path.is_file():
        raise ValueError('Evidencia local no disponible')
    if not 0<path.stat().st_size<=limit:
        raise ValueError('Evidencia fuera de límites')
    return path

def load(root,project,revision):
    if not PROJECT.fullmatch(project) or not REV.fullmatch(revision) or (project,revision) not in catalog(root):
        raise ValueError('Revisión no disponible')
    folder=root/project
    manifest=evidence_file(root,project,'manifest.json',1048576)
    if manifest.stat().st_size>1048576:
        raise ValueError('Manifiesto demasiado grande')
    data=json.loads(manifest.read_text(encoding='utf-8'))
    if (data.get('job'),data.get('revision'),data.get('action'))!=(project,revision,'render'):
        raise ValueError('Se requiere una revisión de render individual')
    profile=data['render']['profile']
    width,height,samples,_=RENDER_PROFILES[profile['quality']]
    if (profile['width'],profile['height'],profile['samples'])!=(width,height,samples):
        raise ValueError('Perfil inconsistente')
    source=data['inputs']['blend']
    if not isinstance(source,str) or not re.fullmatch('[0-9a-f]{64}',source):
        raise ValueError('Huella de origen inválida')
    png=evidence_file(root,project,'render.png',64*1024*1024)
    if checksum(png)!=data['files']['render.png']:
        raise ValueError('Render alterado')
    metrics=photographic_metrics(png,width,height)
    if checksum(png)!=data['files']['render.png']:
        raise ValueError('Render cambiado durante lectura')
    return {'project':project,'revision':revision,'source':source,'parent':data['parent'],
            'profile':profile,'metrics':metrics}

def exposure_hint(metrics,lighting):
    warnings=set(metrics['warnings'])
    if not metrics.get('opaque_fraction') or metrics['opaque_fraction']<.95:
        return {'delta_ev':None,'reason':'transparencia requiere revisión'}
    dark='large_dark_region' in warnings
    bright='large_bright_region' in warnings
    if dark and bright:
        return {'delta_ev':None,'reason':'contraste extremo; revisar iluminación'}
    if dark and lighting!='night':
        return {'delta_ev':.5,'reason':'ensayo de exposición, no corrección automática'}
    if bright:
        return {'delta_ev':-.5,'reason':'ensayo de exposición, no corrección automática'}
    return {'delta_ev':None,'reason':'sin ajuste de exposición recomendado automáticamente'}

def compare(a,b):
    if a['project']==b['project']:
        raise ValueError('Seleccione dos revisiones distintas')
    keys=('active_camera','width','height','samples','engine')
    if (a['parent'],a['source'])!=(b['parent'],b['source']) or any(a['profile'].get(k)!=b['profile'].get(k) for k in keys):
        raise ValueError('Comparación requiere mismo origen, cámara y calidad')
    if not a['profile'].get('active_camera') or a['profile'].get('engine')!='CYCLES CPU':
        raise ValueError('Falta cámara o motor Cycles CPU verificable')
    fields=('mean_luma_8bit','dark_fraction','bright_fraction','contrast_range')
    delta={k:round(b['metrics'][k]-a['metrics'][k],4) for k in fields if k in a['metrics'] and k in b['metrics']}
    return {'baseline':a,'candidate':b,'delta_candidate_minus_baseline':delta,
            'same_lighting':a['profile'].get('lighting','original')==b['profile'].get('lighting','original'),
            'candidate_exposure_hint':exposure_hint(b['metrics'],b['profile'].get('lighting','original')),
            'execution_authorized':False,'scope':'heuristic photometric comparison; no realism ranking'}

def main():
    import os
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',help='project@revision')
    parser.add_argument('candidate',help='project@revision')
    args=parser.parse_args()
    root=Path(os.environ.get('ECOBLEND_PROJECTS',Path(__file__).resolve().parent.parent/'projects')).resolve()
    try:
        a=load(root,*args.baseline.split('@'))
        b=load(root,*args.candidate.split('@'))
        print(json.dumps(compare(a,b),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        parser.error(str(exc))

if __name__=='__main__':
    main()
