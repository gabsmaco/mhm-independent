import json, tempfile, unittest
from pathlib import Path
from diagnostics import VERSION
from release_manifest import create
from release_acceptance import validate

class ReleaseAcceptance(unittest.TestCase):
    def test_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); dist=root/'dist'; dist.mkdir(); binary=dist/'app.exe'; binary.write_bytes(b'synthetic'); create(dist)
            core=root/'core.json'; gui=root/'gui.json'
            a={'version':VERSION,'status':'ok','benchmark':{'system':'Windows','synthetic':True,'records':3,'samples_per_record':1024}}
            b={'version':VERSION,'status':'ok','check':'gui_mapped','synthetic':True,'system':'Windows'}
            def save():
                core.write_text(json.dumps(a)); gui.write_text(json.dumps(b))
            save(); self.assertEqual(validate(dist,core,gui),1)
            for key,value in [('version','old'),('status','failed'),('system','Linux'),('synthetic',False)]:
                old=b[key]; b[key]=value; save()
                with self.assertRaises(ValueError): validate(dist,core,gui)
                b[key]=old
            a['benchmark']['system']='Linux'; save()
            with self.assertRaises(ValueError): validate(dist,core,gui)
            a['benchmark']['system']='Windows'; save(); binary.write_bytes(b'changed')
            with self.assertRaises(ValueError): validate(dist,core,gui)
