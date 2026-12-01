import hashlib,json,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
from frame_restore_embedded_artifact import restore

def sha(b):return hashlib.sha256(b).hexdigest()

class RestoreEmbeddedTests(unittest.TestCase):
    def test_exact_restore_idempotency_and_no_overwrite(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d).resolve();data=b'G1 X12 E3\n';archive=root/'engine.3mf';target=root/'plate.gcode'
            with ZipFile(archive,'w')as z:z.writestr('Metadata/plate_1.gcode',data)
            record={'duplicates':[{'retired':{'path':str(target),'sha256':sha(data),'bytes':len(data)},'retained_embedded':{'path':str(archive),'sha256':sha(data),'zip_member':'Metadata/plate_1.gcode','container_sha256':sha(archive.read_bytes())}}]}
            p=root/'retirement.json';p.write_text(json.dumps(record))
            self.assertEqual(restore(p,target)['status'],'RESTORED_EXACT_DUPLICATE')
            self.assertEqual(target.read_bytes(),data)
            self.assertEqual(restore(p,target)['status'],'ALREADY_PRESENT')
            target.write_bytes(b'new user work')
            with self.assertRaisesRegex(ValueError,'never overwrite'):restore(p,target)
            self.assertEqual(target.read_bytes(),b'new user work')
    def test_unrecorded_target_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'record.json';p.write_text('{"duplicates":[]}')
            with self.assertRaisesRegex(ValueError,'Exactly one'):restore(p,Path(d)/'unrecorded')

if __name__=='__main__':unittest.main()
