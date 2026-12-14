"""Opt-in real Blender/Cycles smoke test; synthetic geometry, temporary state only."""
import json
from pathlib import Path
import subprocess
import tempfile
from agent_v04 import locate
from integral_queue_linux import Queue, installation, PROTOCOL, digest, checksum
from integral_runner_linux import execute, catalog

FIXTURE = """import bpy as b
import sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
b.ops.wm.read_factory_settings(use_empty=True)
scene=b.context.scene
b.ops.mesh.primitive_cube_add(size=2,location=(0,0,1))
cube=b.context.object
cube.name='SyntheticCube'
mat=b.data.materials.new('Test terracotta')
mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.5,.12,.06,1)
cube.data.materials.append(mat)
b.ops.mesh.primitive_plane_add(size=12)
b.context.object.name='SyntheticGround'
for name,pos in [('Vista_fachada',(5,-7,4)),('Vista_sala',(-5,-7,4))]:
    b.ops.object.camera_add(location=pos)
    camera=b.context.object
    camera.name=name
    camera.rotation_euler=(Vector((0,0,1))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=45
scene.camera=b.data.objects['Vista_sala']
b.ops.object.light_add(type='AREA',location=(2,-3,5))
lamp=b.context.object
lamp.rotation_euler=(Vector((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
lamp.data.energy=850
lamp.data.size=3
scene.world=b.data.worlds.new('SyntheticWorld')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.25
b.ops.wm.save_as_mainfile(filepath=str(out/'demo.blend'))
b.ops.export_scene.gltf(filepath=str(out/'demo.glb'),export_format='GLB')
"""

def run(lighting='original'):
    from integral_queue_linux import RENDER_LIGHTING
    if lighting not in RENDER_LIGHTING: raise ValueError('Unknown lighting')
    from PIL import Image, ImageStat
    blender=locate('blender')
    if not blender:
        raise RuntimeError('Blender unavailable')
    with tempfile.TemporaryDirectory(prefix='ecoblend-render-e2e-') as tmp:
        root=Path(tmp)
        src=root/'job-synthetic'
        src.mkdir()
        script=root/'fixture.py'
        script.write_text(FIXTURE)
        result=subprocess.run([blender,'--background','--factory-startup','--disable-autoexec','--threads','2','--python-exit-code','1','--python',str(script),'--',str(src)],capture_output=True,text=True,timeout=180)
        if result.returncode:
            raise RuntimeError(result.stdout[-4000:]+result.stderr[-4000:])
        before={n:checksum(src/n) for n in ('demo.blend','demo.glb')}
        pair=(src.name,str((src/'demo.glb').stat().st_mtime_ns))
        assert pair in catalog(root)
        state=root/'state'
        device=installation(state)
        queue=Queue(state,root,device)
        job=dict(id='synthetic-render',protocol=PROTOCOL,device=device,action='render',project=pair[0],revision=pair[1],quality='preview',camera='fachada',lighting=lighting)
        assert queue.put(job)=='pending'
        assert not queue.process(execute)
        # Explicit consent for synthetic test data only; never the real project store.
        queue.decide(job['id'],digest(job),True)
        assert queue.process(execute)
        row=queue.rows()[0]
        if row['state']!='done':
            for log in root.glob('.working-*/blender.log'):
                print(log.read_text(errors='replace')[-5000:])
            raise RuntimeError(row['receipt'])
        receipt=json.loads(row['receipt'])
        dest=root/receipt['job']
        manifest=json.loads((dest/'manifest.json').read_text())
        profile=manifest['render']['profile']
        assert profile['active_camera']=='Vista_fachada'
        assert profile['quality']=='preview'
        assert profile['lighting']==lighting
        if lighting!='original':
            details=profile['lighting_details']
            assert details['atmosphere']==('constant' if lighting=='night' else 'nishita')
            assert details['view_transform']=='AgX'
            assert details['exposure_ev']=={'day':-.5,'sunset':0,'night':0,'interior':.5}[lighting]
            assert details['geographic'] is False
            verify=root/'verify_atmosphere.py'
            verify.write_text("""import bpy, sys
preset=sys.argv[sys.argv.index('--')+1]
scene=bpy.context.scene
assert scene.view_settings.view_transform=='AgX'
assert scene.view_settings.exposure=={'day':-.5,'sunset':0,'night':0,'interior':.5}[preset]
nodes=[n for n in scene.world.node_tree.nodes if n.type=='TEX_SKY']
if preset=='night':
    assert not nodes
else:
    assert len(nodes)==1 and nodes[0].sky_type=='NISHITA' and not nodes[0].sun_disc
    assert nodes[0].outputs['Color'].is_linked
assert len([o for o in scene.objects if o.type=='LIGHT' and o.get('ecoblend_preset_sun')])==1
print('ECOBLEND_ATMOSPHERE_OK')
""")
            check=subprocess.run([blender,'--background','--factory-startup','--disable-autoexec',str(dest/'demo.blend'),'--threads','2','--python-exit-code','1','--python',str(verify),'--',lighting],capture_output=True,text=True,timeout=180)
            if check.returncode or 'ECOBLEND_ATMOSPHERE_OK' not in check.stdout:
                raise RuntimeError(check.stdout[-4000:]+check.stderr[-4000:])
        with Image.open(dest/'render.png') as image:
            image.verify()
        with Image.open(dest/'render.png') as image:
            image.load()
            assert image.size==(640,360)
            deviation=max(ImageStat.Stat(image.convert('RGB')).stddev)
            assert deviation>2, 'Blank or near-uniform render'
        assert manifest['files']['render.png']==checksum(dest/'render.png')
        photo=json.loads((dest/'photographic_report.json').read_text())
        metrics=photo['views']['render']
        assert metrics==manifest['render']['photographic_metrics']['render']
        assert metrics['opaque_fraction']>0
        assert 0<=metrics['mean_luma_8bit']<=255
        assert manifest['files']['photographic_report.json']==checksum(dest/'photographic_report.json')
        assert before=={n:checksum(src/n) for n in before}
        assert (dest.name,receipt['revision']) in catalog(root)
        print(json.dumps({'ok':True,'lighting':lighting,'atmosphere':profile.get('lighting_details',{}),'camera':profile['active_camera'],'resolution':[640,360],'samples':profile['samples'],'cpu_threads':profile['threads'],'photographic_metrics':metrics,'png_decoded':True,'nonuniform_pixels':True,'originals_preserved':True,'isolated':True}))

if __name__=='__main__':
    import argparse
    from integral_queue_linux import RENDER_LIGHTING
    parser=argparse.ArgumentParser()
    parser.add_argument('--lighting',choices=RENDER_LIGHTING,default='original')
    run(parser.parse_args().lighting)
