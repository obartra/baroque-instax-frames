"""Complete-parent and immutable-source boundaries for array-only prospects."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from frame_native_copy_prospect import build, digest


class CompleteCopy(unittest.TestCase):
    def fixture(self, root):
        a={'points':np.array([[0.,0.],[3.,0.],[0.,0.],[3.,0.],
                             [0.,0.],[1.,1.],[2.,0.],[2.,0.],[3.,0.]]),
           'offset':np.array([0,2,4,7,9]),'line':np.array([10,20,30,31]),
           'z':np.array([.2,.28,.36,.36]),'width':np.array([.4]*4),
           'height':np.array([.2,.08,.08,.08]),'tool':np.array([0,0,1,1]),
           'role':np.array(['Outer wall']*4),'stroke':np.array([1,2,3,3]),
           'volume':np.array([1.,.1,.2,.3])}
        src=root/'source.npz';np.savez_compressed(src,**a)
        rows=[]
        for i in [2,3]:
            rows.append({**{q:a[f][i].item() for q,f in [
                ('line','line'),('parent','stroke'),('TOP','z'),('width','width'),
                ('height','height'),('volume','volume'),('role','role'),('tool','tool')]},
                'index':i,'XY':a['points'][a['offset'][i]:a['offset'][i+1]].tolist(),
                'proposed_TOP':.28})
        mp=root/'mapping.json';mp.write_text(json.dumps({'additions':rows}))
        review=root/'bound-geometric-review.json';review.write_text('{"scope":"fixture only"}')
        B=lambda p:{'path':str(p),'sha256':digest(p)}
        cfg={'scope':'ARRAY_ONLY_COMPLETE_PARENT_COPY_PROSPECT','paths':B(src),
             'addition_mapping':B(mp),'geometric_reviews':[B(review)],'addition_list_key':'additions'}
        cp=root/'config.json';cp.write_text(json.dumps(cfg));return a,rows,mp,cp,cfg

    def test_complete_copy_preserves_multi_point_paths_and_original_sequence(self):
        with tempfile.TemporaryDirectory() as td:
            r=Path(td);a,rows,mp,cp,cfg=self.fixture(r)
            report=build(cp,r/'prospect');b=np.load(r/'prospect/ACTUAL-PATHS.npz')
            m=np.load(r/'prospect/ORIGINAL-COPY-ROW-MAPPING.npz')
            self.assertEqual(m['original_command_index'].tolist(),[0,1,2,3,2,3])
            self.assertEqual(m['is_added_copy'].tolist(),[False,False,True,True,False,False])
            self.assertEqual(b['stroke'].tolist(),[1,2,4,4,3,3])
            self.assertTrue(np.array_equal(b['points'][b['offset'][2]:b['offset'][3]],a['points'][4:7]))
            self.assertTrue(np.array_equal(b['z'],[.2,.28,.28,.28,.36,.36]))
            self.assertEqual(report['added_commanded_volume_mm3'],.5)
            self.assertTrue(report['original_points_and_all_metadata_retained_in_order'])
            self.assertFalse(any(p.suffix in ('.gcode','.3mf','.stl') for p in (r/'prospect').iterdir()))

    def test_partial_parent_and_stale_bindings_fail_before_output(self):
        with tempfile.TemporaryDirectory() as td:
            r=Path(td);a,rows,mp,cp,cfg=self.fixture(r)
            mp.write_text(json.dumps({'additions':rows[:1]}))
            with self.assertRaisesRegex(ValueError,'Stale'):
                build(cp,r/'stale')
            self.assertFalse((r/'stale').exists())
            cfg['addition_mapping']['sha256']=digest(mp);cp.write_text(json.dumps(cfg))
            with self.assertRaisesRegex(ValueError,'incomplete'):
                build(cp,r/'partial')
            self.assertFalse((r/'partial').exists())


if __name__=='__main__':unittest.main()
