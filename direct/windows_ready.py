"""EcoBlend Windows: additive preflight, verified Sculta install and private finca inventory.

No changes to the stable engine, launchers, Git checkout, PATH or project files.
Run --install-sculta explicitly to add the pinned native CLI to the user profile.
"""
import argparse
from collections import Counter
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

HERE = Path(__file__).resolve().parent
SCULTA_SHA = '9cba7fc88b806b938131be514e0370b28c3f49d01be3ac9f7ffba17a9acfed4f'
PROJECT_EXTS = {'.dwg','.dxf','.pdf','.fcstd','.step','.stp','.blend','.glb','.gltf','.csv','.jpg','.jpeg','.webp','.png','.mp4','.mov','.mkv'}


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def windows_peak_mib(process):
    """Query peak working set while the CPython Popen process handle remains open."""
    if sys.platform != 'win32':
        return None
    class MemoryCounters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [(key, ctypes.c_size_t) for key in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    try:
        info = MemoryCounters()
        info.cb = ctypes.sizeof(info)
        query = ctypes.WinDLL('psapi', use_last_error=True).GetProcessMemoryInfo
        query.argtypes = [wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD]
        query.restype = wintypes.BOOL
        if query(wintypes.HANDLE(int(process._handle)), ctypes.byref(info), info.cb):
            return round(info.PeakWorkingSetSize / (1024 * 1024), 2)
    except (AttributeError, OSError, ValueError):
        pass
    return None


def probe(exe, args, timeout=45):
    if exe is None:
        return {'ok': False, 'reason': 'not_found'}
    start = time.perf_counter()
    try:
        with tempfile.TemporaryFile() as log:
            child = subprocess.Popen([str(exe), *args], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            try:
                child.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait()
                return {'ok': False, 'reason': 'timeout', 'path': str(exe)}
            peak = windows_peak_mib(child)
            log.seek(0)
            lines = log.read(4096).decode('utf-8', errors='replace').strip().splitlines()
            return {'ok': child.returncode == 0, 'exit': child.returncode, 'path': str(exe), 'output': lines[:8], 'wall_ms': round((time.perf_counter()-start)*1000, 1), 'peak_working_set_mib': peak}
    except OSError as error:
        return {'ok': False, 'path': str(exe), 'reason': str(error)}


def first_file(candidates):
    for p in candidates:
        if p and Path(p).is_file():
            return Path(p).resolve()
    return None


def engines(roots, overrides):
    blender, freecad = [], []
    for root in roots:
        blender += sorted((root/'Software'/'Blender').glob('**/blender.exe'))
        freecad += sorted((root/'Software'/'FreeCAD').glob('**/bin/freecadcmd.exe'))
    programs = Path(os.environ.get('ProgramFiles', r'C:\Program Files'))
    return {
        'blender': first_file([overrides[0], os.getenv('ECOBLEND_BLENDER'), *blender, r'D:\amazonlibro\blender 3d\blender.exe', shutil.which('blender.exe'), *programs.glob('Blender Foundation/Blender */blender.exe')]),
        'freecad': first_file([overrides[1], os.getenv('ECOBLEND_FREECAD'), *freecad, r'D:\freecad\programa instalado\bin\freecadcmd.exe', shutil.which('FreeCADCmd.exe'), *programs.glob('FreeCAD*/bin/FreeCADCmd.exe')]),
    }


def service(port, route):
    url = f'http://127.0.0.1:{port}{route}'
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=4) as response:
            body = response.read(256 * 1024 + 1)
            result = {'http': response.status, 'ok': response.status == 200}
        if route == '/health':
            data = json.loads(body)
            result.update({k:data.get(k) for k in ('version','receiver','persistent','status','last_success')})
            result['recognized'] = isinstance(data.get('receiver'), bool)
        elif route == '/api/projects':
            data = json.loads(body)
            rows = data if isinstance(data, list) else data.get('projects')
            result['recognized'] = isinstance(rows, list)
            result['projects'] = len(rows) if isinstance(rows, list) else None
        return result
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return {'ok': False, 'reason': str(exc)}


def inventory(folder):
    """Bounded walk under the explicitly selected finca directory; no symlink/junction traversal."""
    folder = folder.resolve()
    counts = Counter(); files = []; truncated = False
    if not folder.is_dir():
        return {'exists':False, 'path':str(folder), 'counts':{}, 'files':[]}
    visited = 0
    for base, dirs, names in os.walk(folder, followlinks=False):
        current = Path(base)
        visited += 1
        if visited > 1500:
            truncated=True; break
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (current/d).is_symlink() and not getattr(current/d,'is_junction',lambda:False)())
        if len(current.relative_to(folder).parts) >= 5: dirs[:]=[]
        for name in sorted(names):
            p = current/name
            kind = p.suffix.lower()
            if kind not in PROJECT_EXTS or p.is_symlink(): continue
            try:
                if not p.resolve().is_relative_to(folder) or not p.is_file(): continue
                stat = p.stat()
            except OSError: continue
            counts[kind] += 1
            if len(files) < 2000:
                files.append({'path':str(p.relative_to(folder)), 'bytes':stat.st_size})
            else:
                truncated=True; break
        if truncated: break
    return {'exists':True,'path':str(folder),'counts':dict(counts),'files':files,'truncated':truncated}


def inspect_dxf(path):
    """ASCII DXF inventory only: do not infer dimensions, layers' intent, or geometry."""
    section = None; previous = None; units = None; record = None
    entities, layers = Counter(), Counter()
    if not path.is_file() or path.suffix.lower() != '.dxf' or path.stat().st_size > 256*1024*1024:
        raise ValueError('DXF no disponible o supera 256 MiB')
    with path.open('rb') as test:
        if test.read(22).startswith(b'AutoCAD Binary DXF'):
            raise ValueError('DXF binario: requiere conversor compatible')
    with path.open(encoding='latin1') as stream:
        while True:
            code_line = stream.readline()
            if not code_line: break
            value_line = stream.readline()
            if not value_line: raise ValueError('DXF truncado')
            code, value = int(code_line.strip()), value_line.strip()
            if previous == (0,'SECTION') and code == 2: section = value
            if previous == (9,'$INSUNITS') and code == 70: units = int(value)
            if code == 0 and value in ('ENDSEC','EOF'): section=None
            if section == 'ENTITIES':
                if code == 0 and value not in ('SECTION','ENDSEC','EOF','SEQEND'):
                    record=value; entities[value] += 1
                elif code == 8 and record: layers[value] += 1
            previous = code,value
    if previous != (0,'EOF') or not entities:
        raise ValueError('DXF sin EOF o sin entidades en espacio ENTITIES')
    return {'bytes':path.stat().st_size, 'sha256':sha256(path),'insunits':units,'units_need_confirmation':True,'entities':sum(entities.values()),'types':dict(entities),'layers':dict(layers)}


def inspect_glb(path):
    if not path.is_file() or path.suffix.lower() != '.glb' or not 20 <= path.stat().st_size <= 128*1024*1024:
        raise ValueError('GLB no disponible o fuera de los limites de inventario')
    with path.open('rb') as f:
        magic, version, size, chunk, kind = struct.unpack('<4sIII4s', f.read(20))
        if (magic,version,size,kind) != (b'glTF',2,path.stat().st_size,b'JSON') or not 2 <= chunk <= min(size-20,16*1024*1024):
            raise ValueError('Cabecera GLB invalida')
        doc=json.loads(f.read(chunk))
    return {'bytes':size,'sha256':sha256(path),'nodes':len(doc.get('nodes',[])),'meshes':len(doc.get('meshes',[])),'materials':len(doc.get('materials',[])),'note':'Inventario de cabecera JSON; no verifica cotas ni fidelidad visual'}


def get_sculta(install):
    dest = Path.home()/'.ecoblend-light'/'windows'/'bin'/'sculta.exe'
    if install and not dest.exists():
        result = subprocess.run([sys.executable,str(HERE/'install_light_engines.py'),'--engine','sculta','--install'],cwd=HERE,check=False,timeout=180)
        if result.returncode: return {'ok':False,'reason':'installer_failed'}
    if not dest.is_file(): return {'ok':False,'reason':'not_installed'}
    if sha256(dest) != SCULTA_SHA:
        return {'ok':False,'reason':'sha256_mismatch_preserved','path':str(dest)}
    result = probe(dest,['--version']); result['sha256_verified']=True
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', action='append',type=Path,help='Raiz existente de EcoBlend; se puede repetir')
    p.add_argument('--finca',action='append',type=Path,help='Carpeta privada de Villa Katerin; se puede repetir')
    p.add_argument('--dxf',type=Path,help='DXF aprobado para inventario de solo lectura')
    p.add_argument('--glb',type=Path,help='Modelo existente de Villa Katerin para inventario de solo lectura')
    p.add_argument('--blender',type=Path); p.add_argument('--freecad',type=Path)
    p.add_argument('--install-sculta',action='store_true'); p.add_argument('--selftest',action='store_true')
    a=p.parse_args()
    if a.selftest:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if sys.platform != 'win32': p.error('Este preflight es exclusivamente Windows')
    roots = [r.resolve() for r in (a.root or [Path(r'C:\EcoBlend-Studio'),Path(r'D:\EcoBlend-Studio'),Path(r'F:\EcoBlend-Studio'),Path(r'D:\programas creados\conector-blender-freecad')]) if r.is_dir()]
    e=engines(roots,(a.blender,a.freecad))
    report={'platform':sys.platform,'python':sys.version.split()[0], 'profile':{'threads':2,'preview_texture_px':1024,'parallel_jobs':1}, 'roots':[str(r) for r in roots], 'tools':{}, 'services':{}, 'finca':[]}
    report['tools']['blender']=probe(e['blender'],['--background','--factory-startup','--version'])
    report['tools']['freecad']=probe(e['freecad'],['--version'])
    try: report['tools']['sculta']=get_sculta(a.install_sculta)
    except (OSError,ValueError,subprocess.SubprocessError) as exc: report['tools']['sculta']={'ok':False,'reason':str(exc)}
    for name,args in (('dwg2dxf',['--version']),('ffmpeg',['-version']),('node',['--version'])):
        report['tools'][name]=probe(first_file([shutil.which(name+'.exe'), shutil.which(name)]), args)
    report['services']={'panel':service(8787,'/health'),'viewer':service(8788,'/api/projects'),'materials':service(8789,'/')}
    candidates = a.finca or [r/'Projects'/n for r in roots for n in ('Villa_Katerin','Villa Katerin','Finca Ecopiensa Sede Campestre')]
    for folder in dict.fromkeys(x.resolve() for x in candidates):
        if folder.is_dir(): report['finca'].append(inventory(folder))
    # A unique previously extracted Base DXF is a useful inventory target, not an approved design.
    base_dxfs = [Path(v['path'])/f['path'] for v in report['finca'] for f in v['files'] if Path(f['path']).suffix.lower()=='.dxf' and 'base' in Path(f['path']).stem.lower()]
    chosen_dxf = a.dxf or (base_dxfs[0] if len(base_dxfs)==1 else None)
    if chosen_dxf:
        try: report['dxf']={**inspect_dxf(chosen_dxf.resolve()),'path':str(chosen_dxf)}
        except (OSError,ValueError) as exc: report['dxf']={'error':str(exc)}
    if a.glb:
        try: report['glb']={**inspect_glb(a.glb.resolve()),'path':str(a.glb)}
        except (OSError,ValueError,struct.error) as exc: report['glb']={'error':str(exc)}
    # Reports stay private and never overwrite an existing report.
    out=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'EcoBlend'/'Diagnostics'; out.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',suffix='.json',prefix='windows-',dir=out,delete=False) as f:
        json.dump(report,f,indent=2,ensure_ascii=False); dest=f.name
    summary={'report':dest,'tools':{name:{key:v[key] for key in ('ok','wall_ms','peak_working_set_mib','reason','output') if key in v} for name,v in report['tools'].items()},'services':{name:{key:v[key] for key in ('ok','http','recognized','version','receiver','projects') if key in v} for name,v in report['services'].items()},'finca':[{'path':v['path'],'counts':v['counts'],'truncated':v['truncated'],'cad_files':[f['path'] for f in v['files'] if Path(f['path']).suffix.lower() in ('.dwg','.dxf','.fcstd','.blend','.glb')][:30]} for v in report['finca']], 'dxf':{k:v for k,v in report.get('dxf',{}).items() if k in ('insunits','entities','error','units_need_confirmation','path')},'glb':report.get('glb')}
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    return 0 if all(report['tools'][key]['ok'] for key in ('blender','freecad','sculta')) else 2


class Tests(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'sub').mkdir(); (root/'sub'/'a.dxf').write_bytes(b'123'); (root/'x.blend').write_bytes(b'123'); (root/'ignored.txt').write_bytes(b'abc')
            r=inventory(root); self.assertEqual(r['counts'],{'.blend':1,'.dxf':1}); self.assertEqual(len(r['files']),2)
    def test_dxf(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'p.dxf'; p.write_text('0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nWALLS\n0\nENDSEC\n0\nEOF\n')
            r=inspect_dxf(p); self.assertEqual(r['insunits'],4); self.assertEqual(r['entities'],1); self.assertEqual(r['layers'],{'WALLS':1}); self.assertTrue(r['units_need_confirmation'])
            p.write_text('0\nSECTION\n'); self.assertRaises(ValueError,inspect_dxf,p)
    def test_glb(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'existing.glb'; chunk=b'{"nodes":[{}],"meshes":[{}]} '
            chunk += b' ' * (-len(chunk)%4)
            p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(chunk),len(chunk),b'JSON')+chunk)
            self.assertEqual(inspect_glb(p)['meshes'],1)
            p.write_bytes(b'bad'); self.assertRaises(ValueError,inspect_glb,p)
    def test_no_exe(self): self.assertFalse(probe(None,[])['ok'])
    def test_probe(self): self.assertTrue(probe(Path(sys.executable),['-c','print(123)'])['ok'])
    def test_first_file(self):
        self.assertEqual(first_file([None,Path(sys.executable)]),Path(sys.executable).resolve())
    def test_sha256(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x'; p.write_bytes(b'abc'); self.assertEqual(sha256(p),hashlib.sha256(b'abc').hexdigest())


if __name__=='__main__': sys.exit(main())
