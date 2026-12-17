import io
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import app
import core
import providers

EX = app.OFFICE/'VIII0C/examples'


class Studio(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=app.BASE)
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        for k,v in [('BASE',self.folder),('DB',self.folder/'data/test.sqlite')]:
            m=patch.object(app,k,v)
            m.start()
            self.addCleanup(m.stop)
        app.init()
        with sqlite3.connect(app.DB) as db:
            self.project=json.loads(db.execute("select data from records where kind='project'").fetchone()[0])

    def test_roundtrip(self):
        p=self.project
        self.assertEqual(p['characters'],app.read(app.SOURCE/'Characters.json')['characters'])
        p['characters'][0]['future_field']={'value':7}
        dest=Path(app.export(p)['path'])
        self.assertEqual(app.read(dest/'Characters.json')['characters'],p['characters'])
        self.assertEqual(app.read(dest/'Objects.json'),app.read(app.SOURCE/'Objects.json'))
        self.assertEqual(app.read(dest/'Studio.json'),p)

    def test_save_and_conflict(self):
        p=self.project
        p['characters'][0]['name']='Test'
        change=dict(kind='project',rev=0,value=p)
        self.assertEqual(app.store(change)['rev'],1)
        app.init()
        with self.assertRaises(ValueError):
            app.store(change)
        with sqlite3.connect(app.DB) as db:
            self.assertEqual(json.loads(db.execute("select data from records where kind='project'").fetchone()[0]),p)

    def test_invalid(self):
        p=self.project
        p['characters'][1]['secrets'].append('missing')
        with self.assertRaises(ValueError):
            app.validate(p)
        p['characters'][1]['id']=p['characters'][0]['id']
        with self.assertRaisesRegex(ValueError,'duplicati'):
            app.validate(p)

    def test_mock(self):
        result=list(providers.MockProvider().generate({'messages':[dict(content='Test')]}))
        self.assertIn('Simulazione',result[0]['reply'])
        self.assertNotIn('ms',result[0])

    def test_truncated(self):
        chunk={'choices':[dict(delta={'content':'{"reply":"X'},finish_reason='length')]}
        with patch.object(app.llama,'available',return_value=True),patch.object(providers.local,'open',return_value=io.BytesIO(('data: '+json.dumps(chunk)+'\n').encode())):
            t=list(app.llama.generate({}))[-1]
        self.assertIn('Limite token',t['error'])
        self.assertIn('X',t['raw'])

    def test_contract(self):
        provider=core.MeridianCoreProvider()
        values=[{'id':'overlay'},{'ok':True},app.read(EX/'session_create.response.json'),
                {'status':'ready'},app.read(EX/'turn_ask.accepted.json'),app.read(EX/'turn_ask.result.json'),{}]
        with patch.object(provider,'call',side_effect=values) as calls,patch.object(core.local,'open',return_value=io.BytesIO((EX/'turn_ask.stream.sse.txt').read_bytes())):
            items=list(provider.generate(dict(files={},seed=1905,turn=app.read(EX/'turn_ask.request.json'))))
        self.assertEqual(items[-1]['reply'],values[-2]['answer'])
        self.assertEqual(items[-1]['validated'],'ok')
        self.assertEqual(sum('delta' in row for row in items),2)
        self.assertEqual(calls.call_args_list[4].args[0],'/sessions/s01/turns')

    def test_action(self):
        provider=core.MeridianCoreProvider()
        with patch.object(provider,'call',side_effect=[{'status':'ready'},{'accepted':True,'witnesses':['arthur']}]):
            result=list(provider.generate(dict(sid='s01',action={'verb':'apri','object':'drawer'})))
        self.assertEqual(result[-1]['action']['witnesses'],['arthur'])

    def test_no_path_escape(self):
        with self.assertRaises(ValueError):
            core.identifier('../admin')
