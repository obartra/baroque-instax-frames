import copy, json, tempfile, unittest
from pathlib import Path
import numpy as np
import frame_mesh_print_pose as p


class PrintPoseControls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.v = np.array([[0.,0.,-3.6], [1.,0.,-3.6], [0.,1.,-3.6], [0.,0.,4.4]])
        self.f = np.array([[0,2,1], [0,1,3], [1,2,3], [2,0,3]])
        src = self.root/'source.npz'; np.savez_compressed(src, vertices=self.v, faces=self.f)
        self.k = dict(schema='frame-mesh-print-pose/v1', source_units='mm',
                      source_mesh=dict(path=str(src), sha256=p.a.sha(src)),
                      source_to_print_4x4=[[1,0,0,0],[0,1,0,0],[0,0,1,3.6],[0,0,0,1]],
                      required_minimum_print_z_mm=0)
    def tearDown(self): self.tmp.cleanup()
    def test_actual_transport_and_faces(self):
        out=self.root/'output';r=p.execute(self.k,out)
        with np.load(r['print_mesh']['path']) as a:
            expected=self.v.copy();expected[:,2]+=3.6
            self.assertTrue(np.array_equal(a['vertices'],expected))
            self.assertTrue(np.array_equal(a['faces'],self.f))
        self.assertFalse(r['native_executed'])
        with self.assertRaises(FileExistsError):p.execute(self.k,out)
    def test_stale_source_rejected(self):
        k=copy.deepcopy(self.k);k['source_mesh']['sha256']='0'*64
        with self.assertRaises(p.a.ContractError):p.execute(k,self.root/'output')
        self.assertFalse((self.root/'output').exists())
    def test_scaled_hardware_rejected(self):
        k=copy.deepcopy(self.k);k['source_to_print_4x4'][0][0]=1.02
        with self.assertRaises(p.a.ContractError):p.execute(k,self.root/'output')
    def test_floating_bed_rejected(self):
        k=copy.deepcopy(self.k);k['source_to_print_4x4'][2][3]=4.6
        with self.assertRaises(p.a.ContractError):p.execute(k,self.root/'output')
    def test_redefined_bed_rejected(self):
        k=copy.deepcopy(self.k);k['required_minimum_print_z_mm']=1
        k['source_to_print_4x4'][2][3]=4.6
        with self.assertRaises(p.a.ContractError):p.execute(k,self.root/'output')


if __name__=='__main__':unittest.main()
