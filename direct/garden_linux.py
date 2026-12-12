"""Generar el exterior conceptual de la demo EcoBlend Casa 48 en una carpeta nueva."""
import argparse, os, subprocess, tempfile
from pathlib import Path
from agent_v04 import locate
from house_access_linux import ROOT
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('job')
p.add_argument('--final',action='store_true')
a=p.parse_args()
src=ROOT/a.job/'demo.blend'
if not a.job.startswith('job-studio-') or src.resolve().parent.parent!=ROOT.resolve() or not src.is_file() or src.is_symlink():
    p.error('Indica el ID de una demo local Casa 48')
blender=locate('blender')
if not blender: p.error('No se encontró Blender en la configuración actual')
folder=Path(tempfile.mkdtemp(prefix='casa48-',dir=Path.home()))
print('Destino',folder,flush=True)
script=Path(__file__).with_name('casa48_garden.py').resolve()
with (folder/'render.log').open('w') as log:
    r=subprocess.run([blender,'--background','--factory-startup','--disable-autoexec',str(src.resolve()),'--threads','2','--python-exit-code','1','--python',str(script),'--',str(folder),*(['1440','128'] if a.final else ['800','20'])],stdout=log,stderr=subprocess.STDOUT)
if r.returncode or not (folder/'jardin.png').is_file(): raise SystemExit('Revisa '+str(folder/'render.log'))
print(folder/'jardin.png')
if os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'):
    subprocess.run(['xdg-open',str(folder/'jardin.png')])