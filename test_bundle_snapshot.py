import tempfile, unittest, os
from pathlib import Path
from unittest.mock import patch
import bundle_import
from capture_bundle import capture
from scalar_history import read_scalars

class SnapshotTests(unittest.TestCase):
    def test_replaced_path_does_not_change_verified_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); src=root/'src'; src.mkdir(); path=root/'a.zip'; other=root/'b.zip'
            meta=dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo')
            header='asset,point,timestamp,unit,metric,value,synthetic\n'
            for target,value in [(path,1),(other,9)]:
                (src/'a.csv').write_text(header+f'A,H,2026-11-26T10:00:00Z,mm/s,rms,{value},true\n')
                capture(src,meta,target)
            original=bundle_import.verify
            def swap(stream):
                result=original(stream)
                try: os.replace(other,path)
                except PermissionError: self.skipTest('Sistema impede substituição de arquivo aberto')
                return result
            db=root/'db'
            with patch.object(bundle_import,'verify',side_effect=swap):
                bundle_import.import_scalar(path,'exports/a.csv',db)
            self.assertEqual(read_scalars(db,True)[0]['value'],1)
            self.assertEqual(bundle_import.inventory(path)['files'][0]['text_kind'],'neutral_scalar_csv')
