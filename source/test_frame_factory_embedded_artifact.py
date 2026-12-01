"""Exercise embedded output identity without weakening whole-file bindings."""
import hashlib,tempfile,unittest,warnings
import json
from pathlib import Path
from zipfile import ZipFile
from frame_factory import bound
from frame_factory import ARTIFACTS
from frame_factory_handoff_draft import build

def sha(b):return hashlib.sha256(b).hexdigest()

class EmbeddedArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        self.p=self.root/'actual.3mf';self.data=b'G1 X1 Y2 E.3\n'
        with ZipFile(self.p,'w')as z:z.writestr('Metadata/plate_1.gcode',self.data)
        self.item={'path':str(self.p),'sha256':sha(self.data),'zip_member':'Metadata/plate_1.gcode','container_sha256':sha(self.p.read_bytes())}
    def tearDown(self):self.tmp.cleanup()
    def test_exact_member_and_whole_container(self):
        self.assertEqual(bound(self.root,self.item),self.item)
        ordinary={'path':str(self.p),'sha256':sha(self.p.read_bytes())}
        self.assertEqual(bound(self.root,ordinary),ordinary)
    def test_changed_container_rejected_even_with_same_member(self):
        with ZipFile(self.p,'a')as z:z.writestr('other',b'changed')
        with self.assertRaisesRegex(ValueError,'container hash'):bound(self.root,self.item)
    def test_member_hash_and_missing_member_rejected(self):
        for item in [dict(self.item,sha256='0'*64),dict(self.item,zip_member='missing')]:
            with self.assertRaises(ValueError):bound(self.root,item)
    def test_duplicate_member_rejected(self):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with ZipFile(self.p,'a')as z:z.writestr(self.item['zip_member'],self.data)
        self.item['container_sha256']=sha(self.p.read_bytes())
        with self.assertRaisesRegex(ValueError,'ambiguous'):bound(self.root,self.item)
    def test_draft_keeps_embedded_output_identity_without_extracting(self):
        inventory={'design_id':'fixture','revision':'r01','source':str(self.p),
                   'config':str(self.p),'nominal_mat':{},
                   'artifacts':{k:str(self.p)for k in ARTIFACTS}}
        inventory['artifacts']['front_gcode']=self.item
        p=self.root/'inventory.json';p.write_text(json.dumps(inventory))
        out=self.root/'draft.json';build(p,out)
        result=json.loads(out.read_text())
        self.assertEqual(result['artifacts']['front_gcode'],self.item)
        self.assertTrue(all(v['decision']=='INSUFFICIENT EVIDENCE'for v in result['checks'].values()))
        self.assertFalse(any(q.suffix=='.gcode'for q in self.root.iterdir()))
        with ZipFile(self.p,'a')as z:z.writestr('other',b'changed')
        with self.assertRaisesRegex(ValueError,'container hash'):build(p,self.root/'stale.json')

if __name__=='__main__':unittest.main()
