"""Linux-only private SQLite spool. Input data never names an executable or a path."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import tempfile
import time
from contextlib import contextmanager

ACTIONS={'projects':'Consultar proyectos','audit':'Auditar geometría','inspect':'Inspeccionar modelo',
         'materials':'Aplicar mapas PBR','recolor':'Cambiar acabado de pieza','plan':'Generar planta SVG',
         'bim':'Generar BIM IFC4','services':'Coordinar redes · Casa 48','render':'Render de cámara',
         'blend':'Exportar BLEND','glb':'Exportar GLB','dxf':'Exportar DXF','ifc':'Exportar IFC',
         'step':'Exportar STEP conceptual','walk':'Recorrido y GLB para RA','repair':'Corregir baño · Casa 48',
         'integral':'Casa 48 · corrección, jardín, PBR, redes, planos, BIM, STEP y siete vistas'}
PROJECT=re.compile(r'job-[A-Za-z0-9_-]{1,120}')
REV=re.compile(r'[0-9]{1,30}')
ID=re.compile(r'[a-zA-Z0-9_-]{1,96}')
DEVICE=re.compile(r'linux-[0-9a-f]{32}')
PROTOCOL='ecoblend.linux/1'
# Width, height, samples, bounce limit; legacy preview remains unchanged.
RENDER_PROFILES={'preview':(640,360,12,4),'medium':(1400,788,40,6),'final':(2400,1350,96,8)}
RENDER_CAMERAS=('active','fachada','jardin','sala','cocina','dormitorio','estudio','bano')
RENDER_LIGHTING=('original','day','sunset','night','interior')


def installation(root=None):
    base=root or Path.home()/'.local/state/ecoblend'
    base.mkdir(mode=0o700,parents=True,exist_ok=True)
    if base.is_symlink() or base.stat().st_uid!=os.getuid():
        raise ValueError('Directorio de estado inválido')
    target=base/'linux-id'
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=base) as tmp:
            tmp.write(('linux-'+secrets.token_hex(16)).encode())
            tmp.flush()
            try: os.link(tmp.name,target)
            except FileExistsError: pass
    if target.is_symlink() or not target.is_file() or target.stat().st_size!=38:
        raise ValueError('Identidad local inválida')
    value=target.read_text()
    if not DEVICE.fullmatch(value):
        raise ValueError('Identidad local inválida')
    return value


def digest(job):
    return hashlib.sha256(json.dumps(job,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def validate(job,device):
    if not isinstance(job,dict) or not all(isinstance(v,str) for v in job.values()):
        raise ValueError('Se requieren campos de texto')
    if job.get('protocol')!=PROTOCOL or not DEVICE.fullmatch(device) or job.get('device')!=device:
        raise ValueError('Destino o versión incompatible')
    if not ID.fullmatch(job.get('id','')) or job.get('action') not in ACTIONS:
        raise ValueError('Operación o ID inválido')
    fields={'protocol','device','id','action','project','revision'}
    if job['action']=='projects':
        if (job.get('project'),job.get('revision'))!=('catalog','0'):
            raise ValueError('Catálogo inválido')
    elif not PROJECT.fullmatch(job.get('project','')) or not REV.fullmatch(job.get('revision','')):
        raise ValueError('Identificar el proyecto y la revisión')
    if job['action'] in ('materials','integral'):
        fields.update(('reference','reference_revision'))
        if not PROJECT.fullmatch(job.get('reference','')) or not REV.fullmatch(job.get('reference_revision','')):
            raise ValueError('Falta referencia PBR')
        if job['project']==job['reference']:
            raise ValueError('La referencia debe ser una revisión separada')
    if job['action']=='recolor':
        fields.update(('color','piece'))
        if not re.fullmatch('[a-fA-F0-9]{6}',job.get('color','')) or not re.fullmatch(r'[\w .-]{1,100}',job.get('piece','')):
            raise ValueError('Pieza o color inválido')
    if job['action']=='render':
        if 'lighting' in job:
            fields.add('lighting')
            if job['lighting'] not in RENDER_LIGHTING: raise ValueError('Iluminación inválida')
        if 'quality' in job:
            fields.add('quality')
            if job['quality'] not in RENDER_PROFILES: raise ValueError('Calidad inválida')
        if 'camera' in job:
            fields.add('camera')
            if job['camera'] not in RENDER_CAMERAS: raise ValueError('Cámara inválida')
    if set(job)!=fields:
        raise ValueError('Campos inesperados')
    return job


def project_file(root,project,name):
    if not PROJECT.fullmatch(project) or name not in ('demo.glb','demo.blend'):
        raise ValueError('Ruta inválida')
    folder=root/project
    path=folder/name
    if folder.is_symlink() or path.is_symlink() or not path.is_file() or folder.resolve().parent!=root.resolve():
        raise ValueError('Falta archivo local autorizado')
    if not 0<path.stat().st_size<=256*1024*1024:
        raise ValueError('Archivo fuera del límite local')
    return path


def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()


def fingerprints(job,root):
    if job['action']=='projects':
        return {}
    files={}
    for field,revision in [('project','revision'),('reference','reference_revision')]:
        if field not in job:
            continue
        p=project_file(root,job[field],'demo.glb')
        if str(p.stat().st_mtime_ns)!=job[revision]:
            raise ValueError('La revisión cambió')
        files[field]=checksum(p)
    files['blend']=checksum(project_file(root,job['project'],'demo.blend'))
    return files


class Queue:
    def __init__(self,state,root,device):
        if sys.platform!='linux':
            raise RuntimeError('Linux only')
        state.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.path=state/'integral-linux.sqlite3'
        self.root=root
        self.device=device
        if state.is_symlink() or self.path.is_symlink():
            raise ValueError('Estado enlazado')
        fd=os.open(self.path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        os.close(fd)
        with self.db() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS jobs
                (id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL, state TEXT NOT NULL,
                 created INTEGER, approved INTEGER, inputs TEXT, receipt TEXT, finished INTEGER)''')

    @contextmanager
    def db(self):
        con=sqlite3.connect(self.path,timeout=5)
        con.row_factory=sqlite3.Row
        try:
            with con:
                con.execute('BEGIN IMMEDIATE')
                yield con
        finally:
            con.close()

    def recover(self):
        # Owner holds the single-instance worker lock. Never replay a crashed operation.
        with self.db() as db:
            db.execute("UPDATE jobs SET state='interrupted',finished=? WHERE state='running'",(time.time_ns(),))

    def put(self,job):
        validate(job,self.device)
        key=digest(job)
        with self.db() as db:
            old=db.execute('SELECT * FROM jobs WHERE id=?',(job['id'],)).fetchone()
            if old:
                if old['digest']!=key:
                    raise ValueError('ID utilizado con otro contenido')
                return old['state']
            if db.execute("SELECT count(*) FROM jobs WHERE state='pending'").fetchone()[0]>=100:
                raise ValueError('Cola llena')
            db.execute('INSERT INTO jobs(id,payload,digest,state,created) VALUES(?,?,?,?,?)',
                       (job['id'],json.dumps(job),key,'pending',time.time_ns()))
        return 'pending'

    def decide(self,jid,key,allow):
        with self.db() as db:
            row=db.execute("SELECT * FROM jobs WHERE id=? AND state='pending'",(jid,)).fetchone()
            if not row or not secrets.compare_digest(row['digest'],key):
                raise ValueError('La solicitud cambió')
            job=validate(json.loads(row['payload']),self.device)
            if digest(job)!=key:
                raise ValueError('Contenido distinto')
            files=fingerprints(job,self.root) if allow else {}
            db.execute('UPDATE jobs SET state=?,approved=?,inputs=? WHERE id=?',
                       ('approved' if allow else 'rejected',time.time_ns() if allow else None,json.dumps(files),jid))

    def ready(self):
        with self.db() as db:
            return bool(db.execute("SELECT 1 FROM jobs WHERE state='approved' LIMIT 1").fetchone())

    def rows(self):
        with self.db() as db:
            return [dict(r) for r in db.execute("""SELECT * FROM jobs
              ORDER BY state IN ('pending','approved','running') DESC,created DESC LIMIT 120""")]

    def process(self,runner):
        with self.db() as db:
            if db.execute("SELECT 1 FROM jobs WHERE state='running'").fetchone():
                return False
            row=db.execute("SELECT * FROM jobs WHERE state='approved' ORDER BY approved LIMIT 1").fetchone()
            if row is None:
                return False
            db.execute("UPDATE jobs SET state='running' WHERE id=?",(row['id'],))
        try:
            job=validate(json.loads(row['payload']),self.device)
            if not row['approved'] or digest(job)!=row['digest'] or fingerprints(job,self.root)!=json.loads(row['inputs']):
                raise ValueError('Entrada modificada tras autorización')
            receipt=runner(job,self.root,json.loads(row['inputs']))
            result='done'
        except Exception as e:
            result='blocked'
            receipt={'reason':type(e).__name__,'detail':str(e)[:400]}
        with self.db() as db:
            db.execute('UPDATE jobs SET state=?,receipt=?,finished=? WHERE id=?',
                       (result,json.dumps(receipt,ensure_ascii=False),time.time_ns(),row['id']))
        return True
