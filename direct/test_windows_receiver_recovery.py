"""Regression tests: local receiver never executes jobs or blocks UI while polling."""
import copy
import http.client
import importlib.util
import io
import json
import os
import pathlib
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode

SANDBOX = tempfile.TemporaryDirectory()
ROOT = pathlib.Path(SANDBOX.name)
(ROOT/'projects').mkdir()
ENV={'ECOBLEND_LOGS':str(ROOT/'logs'),'ECOBLEND_PROJECTS':str(ROOT/'projects')}
with patch.dict(os.environ,ENV):
    spec=importlib.util.spec_from_file_location('receiver_under_test',pathlib.Path(__file__).with_name('panel_v0925.py'))
    panel=importlib.util.module_from_spec(spec);spec.loader.exec_module(panel)

JOB={'id':'test-only','engine':'blender','action':'demo','size':2}
INITIAL=copy.deepcopy(panel.STATE)

class ReceiverTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,ENV);env.start();self.addCleanup(env.stop)
        with panel.LOCK:
            panel.STATE.clear();panel.STATE.update(copy.deepcopy(INITIAL));panel.set_receive(True)
        panel.WAKE.clear()
    def fake_response(self):return io.BytesIO(json.dumps(JOB).encode())
    def test_dns_then_recovery(self):
        with patch.object(panel.urllib.request,'urlopen',side_effect=URLError(socket.gaierror(11001,'failure'))) as url:
            self.assertFalse(panel.fetch()); self.assertIn('DNS',panel.health()['last_error'])
            self.assertTrue(panel.health()['receiver']); self.assertFalse(panel.health()['connected']); self.assertGreater(panel.health()['retry_seconds'],0)
            self.assertFalse(panel.fetch());self.assertEqual(url.call_count,1)
        with patch.object(panel.urllib.request,'urlopen',return_value=self.fake_response()):
            self.assertTrue(panel.fetch(manual=True));self.assertIsNone(panel.health()['last_error']);self.assertTrue(panel.health()['connected']);self.assertEqual(panel.STATE['pending'],JOB)
    def test_pending_preserved(self):
        original=dict(JOB,id='private-pending')
        panel.STATE.update(pending=original,inbox='Encargo local validado')
        with patch.object(panel.urllib.request,'urlopen',side_effect=URLError(socket.gaierror(11001,'failure'))):self.assertFalse(panel.fetch())
        self.assertIs(panel.STATE['pending'],original)
        with patch.object(panel.urllib.request,'urlopen',return_value=self.fake_response()):self.assertTrue(panel.fetch(manual=True))
        self.assertIs(panel.STATE['pending'],original);self.assertEqual(panel.STATE['inbox'],'Encargo local validado')
    def test_disconnect_invalidates_inflight(self):
        def disconnect(*args,**kwargs):
            with panel.LOCK:
                panel.set_receive(False);panel.STATE['receiver_epoch']+=1
            return self.fake_response()
        with patch.object(panel.urllib.request,'urlopen',side_effect=disconnect):self.assertFalse(panel.fetch())
        self.assertIsNone(panel.STATE['pending']);self.assertFalse(panel.health()['receiver'])
    def test_invalid_payload(self):
        with patch.object(panel.urllib.request,'urlopen',return_value=io.BytesIO(b'{"command":"test"}')):
            self.assertFalse(panel.fetch());self.assertIn('no valida',panel.health()['last_error']);self.assertIsNone(panel.STATE['pending'])
    def test_backoff_bounded(self):
        with patch.object(panel.urllib.request,'urlopen',side_effect=URLError(socket.gaierror(11001,'failure'))):
            for _ in range(7):self.assertFalse(panel.fetch(manual=True))
        self.assertEqual(panel.health()['retry_seconds'],60)
    def test_health_and_persist_http(self):
        server=panel.ThreadingHTTPServer(('127.0.0.1',0),panel.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        port=server.server_port;conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
        try:
            with patch.object(panel.urllib.request,'urlopen',side_effect=AssertionError('UI must not open network')) as url:
                body=urlencode({'action':'persist','token':panel.TOKEN})
                conn.request('POST','/',body,{'Content-Type':'application/x-www-form-urlencoded','Origin':f'http://127.0.0.1:{port}'})
                r=conn.getresponse();self.assertEqual(r.status,303);r.read();self.assertEqual(url.call_count,0)
                conn.request('GET','/health');r=conn.getresponse();self.assertEqual(r.status,200);self.assertIn('application/json',r.getheader('content-type'));data=json.loads(r.read());self.assertTrue(data['persistent']);self.assertFalse(data['connected'])
        finally:
            conn.close();server.shutdown();server.server_close();thread.join(3)

if __name__=='__main__': unittest.main()
