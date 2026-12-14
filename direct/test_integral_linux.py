"""Offline protocol, consent and revision regression suite. No external access."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch,Mock
import os
import io
import integral_queue_linux as api
import integral_panel_linux as ui
import integral_rules_linux as rules
import integral_runner_linux as runner


class Integral(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.state=self.root/'state'
        self.device=api.installation(self.state)
        self.queue=api.Queue(self.state,self.root,self.device)
        src=self.root/'job-test'
        src.mkdir()
        self.blend=src/'demo.blend'
        self.blend.write_bytes(b'original')
        self.glb=src/'demo.glb'
        self.glb.write_bytes(b'glb')
        self.job=dict(id='case-1',protocol=api.PROTOCOL,device=self.device,action='audit',
                      project=src.name,revision=str(self.glb.stat().st_mtime_ns))

    def approve(self,job):
        self.queue.put(job)
        self.queue.decide(job['id'],api.digest(job),True)

    def test_private_project_label(self):
        pair=(self.job['project'],self.job['revision'])
        with patch.object(ui,'catalog',return_value=[pair]):
            ui.rename_project(self.queue,*pair,'Casa de prueba <A>')
            self.assertEqual(ui.project_labels(self.queue)[pair[0]],'Casa de prueba <A>')
            cards=ui.project_cards(self.queue,[pair],ui.project_labels(self.queue),'')
            self.assertIn('Casa de prueba &lt;A&gt;',cards)
            self.assertIn('demo.blend',cards)
            self.assertIn('rev='+pair[1],cards)
            with self.assertRaises(ValueError):
                ui.rename_project(self.queue,pair[0],'1','Revisión obsoleta')
            with self.assertRaises(ValueError):
                ui.rename_project(self.queue,*pair,'')
        self.assertEqual(self.blend.read_bytes(),b'original')
        self.assertEqual(self.glb.read_bytes(),b'glb')

    def test_render_evidence_revision_and_hash(self):
        import hashlib
        import gallery_v0926_review as gallery
        jid=self.job['project']
        rev=self.job['revision']
        folder=self.root/jid
        png=folder/'render.png'
        raw=b'\x89PNG\r\n\x1a\n'+b'x'*32
        png.write_bytes(raw)
        digest=hashlib.sha256(raw).hexdigest()
        (folder/'manifest.json').write_text(json.dumps(dict(job=jid,revision=rev,action='render',files={'render.png':digest})))
        with patch.object(gallery,'ROOT',self.root):
            self.assertEqual(gallery.render_evidence(jid,rev),{'render.png':digest})
            with self.assertRaises(ValueError):
                gallery.render_evidence(jid,'1')
            png.write_bytes(raw+b'changed')
            self.assertEqual(gallery.render_evidence(jid,rev),{})
            png.unlink()
            png.symlink_to(self.blend)
            self.assertEqual(gallery.render_evidence(jid,rev),{})

    def test_identity(self):
        self.assertEqual(self.device,api.installation(self.state))
        self.assertNotEqual(self.device,api.installation(self.root/'elsewhere'))

    def test_action_contracts(self):
        for k,v in [('device','windows'),('device','linux-'+'a'*32),('protocol','1'),('project','job-../x'),
                    ('revision',3),('action','shell'),('id','../'),('approved','true'),('command','foo')]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                self.queue.put({**self.job,k:v})

    def test_render_profiles(self):
        legacy=dict(self.job,action='render')
        self.assertEqual(api.validate(legacy,self.device),legacy)
        proposal=dict(legacy,quality='final',camera='fachada')
        self.assertEqual(self.queue.put(proposal),'pending')
        for changes in ({'quality':'unlimited'},{'camera':'../../x'},{'action':'audit'}):
            with self.assertRaises(ValueError):
                api.validate(dict(proposal,**changes),self.device)
        self.assertEqual(api.RENDER_PROFILES['preview'],(640,360,12,4))

    def test_ecoia_queue_requires_consent(self):
        from prompt_execute import enqueue_integral
        pair=(self.job['project'],self.job['revision'])
        with patch.object(runner,'catalog',return_value=[pair]):
            result=enqueue_integral(self.queue,'render',*pair,options={'quality':'preview','camera':'active'})
        self.assertEqual(result['state'],'pending')
        self.assertFalse(result['execution_authorized'])
        action=Mock(return_value={'ok':True})
        self.assertFalse(self.queue.process(action))
        action.assert_not_called()
        row=self.queue.rows()[0]
        job=json.loads(row['payload'])
        self.assertEqual(job['action'],'render')
        self.queue.decide(job['id'],row['digest'],True)
        self.assertTrue(self.queue.process(action))
        action.assert_called_once()

    def test_ecoia_queue_rejects_invalid_proposals(self):
        from prompt_execute import enqueue_integral
        pair=(self.job['project'],self.job['revision'])
        with patch.object(runner,'catalog',return_value=[pair]):
            for action,project,revision,options in [
                ('shell',*pair,{}),('render',*pair,{'quality':'unlimited'}),
                ('audit',*pair,{'approved':'true'}),('audit',pair[0],'1',{}),
                ('materials',*pair,{'reference':'job-other','reference_revision':'1'})]:
                with self.subTest(action=action,options=options),self.assertRaises(ValueError):
                    enqueue_integral(self.queue,action,project,revision,options=options)
        self.assertEqual(self.queue.rows(),[])

    def test_ecoia_panel_proposal(self):
        pair=(self.job['project'],self.job['revision'])
        data={'action':'integral-ecoia','source':'@'.join(pair),'phrase':'Renderizar fachada en previa'}
        with patch.object(ui,'queue',return_value=self.queue),patch.object(ui,'catalog',return_value=[pair]),patch.object(runner,'catalog',return_value=[pair]):
            page=ui.section('')
            self.assertIn('integral-ecoia',page)
            ui.submit(lambda key: data.get(key,''))
            page=ui.section('')
            self.assertIn('Autorizar una vez',page)
        row=self.queue.rows()[0]
        job=json.loads(row['payload'])
        self.assertEqual(row['state'],'pending')
        self.assertEqual((job['action'],job['camera'],job['quality']),('render','fachada','preview'))
        self.assertEqual((job['project'],job['revision']),pair)
        run=Mock()
        self.assertFalse(self.queue.process(run))
        run.assert_not_called()

    def test_ecoia_panel_invalid_instruction(self):
        pair=(self.job['project'],self.job['revision'])
        with patch.object(ui,'queue',return_value=self.queue),patch.object(runner,'catalog',return_value=[pair]):
            for source,phrase in [('@'.join(pair),'no renderizar fachada'),(pair[0]+'@1','auditar'),('','auditar')]:
                data={'action':'integral-ecoia','source':source,'phrase':phrase}
                with self.assertRaises(ValueError):
                    ui.submit(lambda key: data.get(key,''))
        self.assertEqual(self.queue.rows(),[])

    def test_render_output_profile(self):
        import struct
        job=dict(self.job,action='render',quality='preview',camera='fachada')
        profile=dict(quality='preview',camera='fachada',active_camera='Vista_fachada',width=640,height=360,samples=12,threads=2,engine='CYCLES CPU')
        scene={'render_profile':profile}
        png=self.root/'render.png'
        header=bytes.fromhex('89504e470d0a1a0a0000000d49484452')
        png.write_bytes(header+struct.pack('>II',640,360)+b'x'*100)
        self.assertEqual(runner.render_evidence(self.root,scene,job)['views'],['render'])
        for key,value in [('active_camera','Vista_sala'),('samples',40),('width',2400)]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                runner.render_evidence(self.root,{'render_profile':dict(profile,**{key:value})},job)
        png.write_bytes(header+struct.pack('>II',640,480)+b'x'*100)
        with self.assertRaises(ValueError):
            runner.render_evidence(self.root,scene,job)

    def test_integral_render_requires_seven_views(self):
        job=dict(self.job,action='integral')
        profile=dict(quality='preview',camera='active',active_camera='Vista_fachada',width=640,height=360,samples=12,threads=2,engine='CYCLES CPU')
        with self.assertRaises(ValueError):
            runner.render_evidence(self.root,{'render_profile':profile,'cameras':{'fachada':{}}},job)

    def test_photographic_metrics_dark_and_bright(self):
        from PIL import Image
        png=self.root/'test.png'
        for level,warning in [(0,'large_dark_region'),(255,'large_bright_region'),(128,'low_luminance_contrast')]:
            Image.new('RGB',(32,32),(level,)*3).save(png)
            result=runner.photographic_metrics(png,32,32)
            self.assertIn(warning,result['warnings'])
            self.assertEqual(result['mean_luma_8bit'],level)
        with self.assertRaises(ValueError):
            runner.photographic_metrics(png,64,32)

    def test_photographic_metrics_transparency(self):
        from PIL import Image
        png=self.root/'test.png'
        im=Image.new('RGBA',(32,32),(255,255,255,0))
        im.paste((100,100,100,255),(0,0,16,32))
        im.save(png)
        result=runner.photographic_metrics(png,32,32)
        self.assertEqual(result['opaque_fraction'],.5)
        self.assertEqual(result['mean_luma_8bit'],100)
        self.assertIn('transparency_excluded',result['warnings'])
        Image.new('RGBA',(32,32),(0,0,0,0)).save(png)
        self.assertIn('no_opaque_pixels',runner.photographic_metrics(png,32,32)['warnings'])

    def test_render_comparison_and_exposure_hint(self):
        from render_compare_linux import compare
        profile=dict(active_camera='Vista_fachada',width=640,height=360,samples=12,engine='CYCLES CPU',lighting='day')
        base=dict(project='job-a',revision='1',source='a'*64,parent='job-parent',profile=profile,
                  metrics=dict(opaque_fraction=1,mean_luma_8bit=150,contrast_range=142,dark_fraction=0,bright_fraction=0,warnings=[]))
        candidate=dict(base,project='job-b',metrics=dict(base['metrics'],mean_luma_8bit=40,dark_fraction=.6,warnings=['large_dark_region']))
        result=compare(base,candidate)
        self.assertEqual(result['delta_candidate_minus_baseline']['mean_luma_8bit'],-110)
        self.assertEqual(result['candidate_exposure_hint']['delta_ev'],.5)
        self.assertFalse(result['execution_authorized'])
        candidate['profile']=dict(profile,lighting='night')
        self.assertIsNone(compare(base,candidate)['candidate_exposure_hint']['delta_ev'])
        for change in ({'source':'b'*64},{'parent':'job-other'},{'profile':dict(profile,active_camera='Vista_sala')},{'project':'job-a'}):
            with self.assertRaises(ValueError):
                compare(base,dict(candidate,**change))

    def test_render_comparison_requires_engine_provenance(self):
        from render_compare_linux import compare
        for engine in (None,'EEVEE'):
            profile=dict(active_camera='Vista_fachada',width=640,height=360,samples=12,engine=engine)
            a=dict(project='job-a',source='a'*64,parent='job-parent',profile=profile,metrics={})
            with self.assertRaisesRegex(ValueError,'motor'):
                compare(a,dict(a,project='job-b'))

    def test_render_comparison_page(self):
        import gallery_v0926_review as gallery
        from unittest.mock import patch
        profile=dict(active_camera='Vista_fachada',width=640,height=360,samples=12,engine='CYCLES CPU',lighting='day')
        a=dict(project='job-a',revision='1',source='a'*64,parent='job-parent',profile=profile,
               metrics=dict(opaque_fraction=1,mean_luma_8bit=150,warnings=[]))
        b=dict(a,project='job-b',revision='2',profile=dict(profile,lighting='night'))
        with patch.object(gallery,'catalog',return_value=[]),patch('render_compare_linux.load',side_effect=[a,b]),patch.object(gallery,'render_evidence',return_value={'render.png':'a'*64}):
            page=gallery.comparison_page('job-a@1','job-b@2')
            self.assertIn('/renders/job-a/render.png?rev=1',page)
            self.assertIn('/renders/job-b/render.png?rev=2',page)
            self.assertIn('Propuesta de exposición',page)
        with patch.object(gallery,'catalog',return_value=[]),patch('render_compare_linux.load',side_effect=ValueError('<script>')):
            page=gallery.comparison_page('job-a@1','job-b@2')
            self.assertIn('&lt;script&gt;',page)
            self.assertNotIn('<script>',page)

    def test_render_comparison_verified_files(self):
        from PIL import Image
        from render_compare_linux import load
        from integral_queue_linux import checksum
        png=self.root/'job-test'/'render.png'
        Image.new('RGB',(640,360),(128,128,128)).save(png)
        profile=dict(quality='preview',width=640,height=360,samples=12,active_camera='Vista_fachada')
        manifest=dict(job='job-test',revision=self.job['revision'],action='render',parent='job-parent',inputs={'blend':'a'*64},render={'profile':profile},files={'render.png':checksum(png)})
        (png.parent/'manifest.json').write_text(json.dumps(manifest))
        with patch('render_compare_linux.catalog',return_value=[('job-test',self.job['revision'])]):
            result=load(self.root,'job-test',self.job['revision'])
            self.assertEqual(result['metrics']['mean_luma_8bit'],128)
            Image.new('RGB',(640,360),(0,0,0)).save(png)
            with self.assertRaises(ValueError):
                load(self.root,'job-test',self.job['revision'])

    def test_render_lighting_contract(self):
        job=dict(self.job,action='render')
        for preset in api.RENDER_LIGHTING:
            proposal=dict(job,lighting=preset)
            self.assertEqual(api.validate(proposal,self.device),proposal)
        for proposal in (dict(job,lighting='custom'),dict(self.job,lighting='day')):
            with self.assertRaises(ValueError):
                api.validate(proposal,self.device)

    def test_reference_required(self):
        with self.assertRaises(ValueError):
            self.queue.put(dict(self.job,action='materials'))

    def test_recolor(self):
        proposal=dict(self.job,action='recolor',piece='Silla.01',color='047ABC')
        self.assertEqual(self.queue.put(proposal),'pending')
        with self.assertRaises(ValueError):
            self.queue.put(dict(proposal,id='other',color='notvalid'))

    def test_original_not_followed(self):
        self.blend.unlink()
        self.blend.symlink_to(self.glb)
        with self.assertRaises(ValueError):
            self.approve(self.job)

    def test_rejected(self):
        self.queue.put(self.job)
        with self.assertRaises(ValueError):
            self.queue.decide('case-1','wrong',True)
        self.queue.decide('case-1',api.digest(self.job),False)
        action=Mock()
        self.assertFalse(self.queue.process(action))
        action.assert_not_called()

    def test_stale_revision(self):
        with self.assertRaises(ValueError):
            self.approve(dict(self.job,revision='1'))

    def test_input_changed_after_approval(self):
        self.approve(self.job)
        self.blend.write_bytes(b'changed')
        action=Mock()
        self.queue.process(action)
        action.assert_not_called()
        self.assertEqual(self.queue.rows()[0]['state'],'blocked')

    def test_idempotency_and_restart(self):
        for jid in ('first','second'):
            self.approve(dict(self.job,id=jid))
        q=api.Queue(self.state,self.root,self.device)
        calls=[]
        def run(job,root,inputs):
            calls.append(job['id'])
            return {'files':['audit.json']}
        q.process(run)
        self.assertEqual(q.put(dict(self.job,id='first')),'done')
        with self.assertRaises(ValueError):
            q.put(dict(self.job,id='first',action='step'))
        q.process(run)
        self.assertFalse(q.process(run))
        self.assertEqual(calls,['first','second'])
        self.assertEqual(self.blend.read_bytes(),b'original')

    def test_crash_does_not_replay(self):
        self.approve(self.job)
        with self.queue.db() as db:
            db.execute("UPDATE jobs SET state='running'")
        self.queue.recover()
        self.assertEqual(self.queue.rows()[0]['state'],'interrupted')
        self.assertFalse(self.queue.process(Mock()))

    def test_failed_runner_does_not_retry(self):
        self.approve(self.job)
        self.queue.process(Mock(side_effect=RuntimeError("No engine")))
        self.assertFalse(self.queue.ready())
        self.assertIn('No engine',self.queue.rows()[0]['receipt'])

    def test_inbox_routing(self):
        with patch.object(ui,'queue',return_value=self.queue):
            with self.assertRaises(ValueError):
                ui.import_batch(dict(protocol=api.PROTOCOL,jobs=[self.job,dict(self.job,device='windows')]))
            self.assertFalse(self.queue.rows())
            ui.import_batch(dict(protocol=api.PROTOCOL,jobs=[self.job]))
            self.assertEqual(self.queue.rows()[0]['state'],'pending')

    def test_linux_inbox_only(self):
        import panel_v0925 as p
        self.assertTrue(p.URL.endswith('/jobs-linux.json'))
        msg=dict(id='vivienda-windows-60-v01',action='demo',engine='blender',size=3)
        with patch.dict(p.STATE,pending=None,ticket='current'),patch.object(p.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(msg).encode())):
            with self.assertRaises(ValueError):
                p.receive('current')
            self.assertIsNone(p.STATE['pending'])

    def test_one_repair_max(self):
        fix=Mock()
        with self.assertRaises(ValueError):
            rules.correction_loop(lambda:['Desk'],fix)
        fix.assert_called_once()
        self.assertEqual(rules.correction_loop(lambda:[],fix)['attempts'],0)
        self.assertEqual(fix.call_count,1)

    def test_contact_is_not_penetration(self):
        a=((0,0,0),(1,1,1))
        b=((1,0,0),(2,1,1))
        self.assertFalse(rules.overlap(a,b))
        self.assertEqual(rules.partitions({'M03_1':a,'piece':a,'touch':b}),['piece'])

    def test_no_duplicate_tabs(self):
        import studio_launcher_integrated_linux as launcher
        with patch.object(launcher.webbrowser,'open') as op,patch.object(launcher.sys,'argv',['launcher']):
            launcher.reopen()
            op.assert_not_called()
            launcher.reopen(first=True)
            self.assertEqual(op.call_count,2)

    def test_blocked_export_leaves_original(self):
        with patch.object(runner,'locate',return_value=None),self.assertRaises(RuntimeError):
            runner.execute(self.job,self.root,api.fingerprints(self.job,self.root))
        self.assertEqual(len(list(self.root.glob('job-*'))),1)
        self.assertEqual(self.blend.read_bytes(),b'original')
        self.assertEqual(len(list(self.root.glob('.working-*/blocked-reason.json'))),1)


if __name__=='__main__':
    unittest.main()
