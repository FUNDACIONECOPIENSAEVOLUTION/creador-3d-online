"""Casa 48 • dos cámaras. Usa un jardín previo o crea la base solo si falta."""
import argparse, os, subprocess, tempfile, sys, shutil
from pathlib import Path
from agent_v04 import locate
from house_access_linux import ROOT
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--base',type=Path,help='Copia de confianza creada por garden_linux.py')
p.add_argument('--job',default='job-studio-uy64pzow')
p.add_argument('--final',action='store_true')
a=p.parse_args()
here=Path(__file__).resolve().parent
blender=locate('blender')
if not blender: p.error('No se encontró Blender en la configuración de EcoBlend')
def valid(path):
    return path.is_file() and not path.is_symlink() and path.suffix=='.blend'
base=a.base
if not base:
    choices=[x for x in [*Path.home().glob('casa48-*/jardin.blend'),*Path.home().glob('luz48-*/jardin.blend')] if not x.parent.is_symlink() and valid(x)]
    if len(choices)>1:
        print(*choices,sep='\n')
        p.error('Hay varios jardines. Elige uno con --base RUTA')
    if choices: base=choices[0]
if base:
    if not valid(base):p.error('Revisa la ruta del jardín')
else:
    src=ROOT/a.job/'demo.blend'
    if not a.job.startswith('job-studio-') or src.resolve().parent.parent!=ROOT.resolve() or not valid(src):
        p.error('Falta la demo amueblada. Indica --job ID o --base RUTA')
dest=Path(tempfile.mkdtemp(prefix='luz48-',dir=Path.home()))
print('Salida',dest,flush=True)
def run(source,script,width,samples):
    log=dest/(script+'.log')
    print('Generando',script,'desde',source,flush=True)
    with log.open('w') as f:
        r=subprocess.run([blender,'--background','--factory-startup','--disable-autoexec',str(source.resolve()),'--threads','2','--python-exit-code','1','--python',str(here/script),'--',str(dest),str(width),str(samples)],stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:sys.exit('Revisa '+str(log))
if not base:
    run(src,'casa48_garden.py',480,4)
    base=dest/'jardin.blend'
run(base,'casa48_luz.py',*([1280,160] if a.final else [720,24]))
for name in ('luz.blend','sala.png','fachada.png'):
    path=dest/name
    if not path.is_file() or not path.stat().st_size:sys.exit('Falta '+name)
    print(path)
if shutil.which('xdg-open') and (os.getenv('DISPLAY') or os.getenv('WAYLAND_DISPLAY')):
    subprocess.run(['xdg-open',str(dest)])
