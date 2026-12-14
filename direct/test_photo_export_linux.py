"""Isolated end-to-end test of the existing photo-to-BLEND/GLB pipeline."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent

def run():
    with tempfile.TemporaryDirectory(prefix='ecoblend-photo-e2e-') as tmp:
        root=Path(tmp)
        env={**os.environ,'ECOBLEND_PROJECTS':str(root),'ECOBLEND_THREADS':'2','ECOBLEND_TEXTURE_PX':'256'}
        def execute(script,*args):
            result=subprocess.run([sys.executable,str(HERE/script),*map(str,args)],env=env,capture_output=True,text=True,timeout=360)
            if result.returncode:
                print(result.stdout[-8000:])
                print(result.stderr[-8000:],file=sys.stderr)
                for log in root.glob('job-*/*.log'):
                    print(log.name,log.read_text(errors='replace')[-6000:],file=sys.stderr)
                raise RuntimeError(script+' failed')
            return result.stdout
        execute('architecture_plus_v092.py','--demo','--engine','blender')
        projects=list(root.glob('job-*'))
        if len(projects)!=1: raise RuntimeError('Expected one isolated source')
        source=projects[0]
        from reality_painter_v092 import file_digest, source_revision
        from PIL import Image
        before={n:file_digest(source/n) for n in ('demo.blend','demo.glb','surface_inventory.json')}
        photos=source/'photo_references';photos.mkdir()
        im=Image.new('RGB',(128,128))
        for y in range(128):
            for x in range(128):
                im.putpixel((x,y),(100+(x//8%2)*60,80+(y//8%2)*40,65))
        im.save(photos/'sample.png')
        manifest=photos/'manifest.json'
        entry={'source':'synthetic','mode':'tile','repeat_m':1,'roughness':.55,'relief_strength':1,'roughness_variation':.2,'references':[{'image':'sample.png'}]}
        manifest.write_text(json.dumps({'F01':entry,'P01':entry}))
        output=execute('reality_painter_v092.py','--project',source.name,'--manifest',manifest,'--revision',source_revision(source))
        report=json.loads(output.strip().splitlines()[-1])
        dest=Path(report['folder'])
        if not dest.resolve().is_relative_to(root) or dest==source or not report['ok']:raise RuntimeError('Invalid output')
        assert not report['audit']['missing_requested_maps']
        assert {'Reality_F01','Reality_P01'}<=set(report['audit']['textured_materials'])
        assert report['audit']['embedded']
        assert before=={n:file_digest(source/n) for n in before}
        verify=root/'verify.py'
        verify.write_text("""import bpy
for name in ('Reality_F01','Reality_P01'):
    mat=bpy.data.materials[name]
    bs=mat.node_tree.nodes.get('Principled BSDF')
    assert all(bs.inputs[k].is_linked for k in ('Base Color','Normal','Roughness'))
    images=[n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(images)==3 and all(i.packed_file for i in images)
print('BLEND PBR VERIFIED')
""")
        from agent_v04 import locate
        check=subprocess.run([locate('blender'),'--background','--factory-startup','--disable-autoexec',str(dest/'demo.blend'),'--threads','2','--python-exit-code','1','--python',str(verify)],capture_output=True,text=True,timeout=180)
        if check.returncode or 'BLEND PBR VERIFIED' not in check.stdout:
            print(check.stdout[-6000:]);print(check.stderr[-6000:]);raise RuntimeError('BLEND verification failed')
        print(json.dumps({'ok':True,'surfaces':report['surfaces'],'audit':report['audit'],'blend_pbr':True,'originals_preserved':True,'isolated':True},ensure_ascii=False))
if __name__=='__main__':run()
