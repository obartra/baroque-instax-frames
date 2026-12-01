"""End-to-end raster controls: known masking and visible-film counterexample."""
from pathlib import Path
import tempfile
import unittest
import json
import contextlib
import io
import numpy as np
import trimesh as tm
from shapely.geometry import box
from frame_film_screen import screen,sha,validate

class FilmControls(unittest.TestCase):
    def test_actual_closed_stock_distinguishes_mask_from_exposed_border(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            back=tm.creation.box([100,80,2.4]);back.apply_translation([0,0,-2.4])
            bp=root/'back.npz';np.savez_compressed(bp,vertices=back.vertices,faces=back.faces)
            config={'room_mm':[86.3,54.3,1.2],'sheet_xy_mm':[86,54],'image_xy_mm':[62,46],
                'sheet_center_xy':[-4,0],'image_center_xy':[0,0],'floor_z':-1.2,
                'thickness_probes_mm':[1.16,.8],'poses':[[0,0,0]],
                'epsilon_floor_controls_mm':[.001,.01],'views':[['Front',90,-90],['Bottom15',15,-90]],
                'width_px':180,'back':{'path':str(bp),'sha256':sha(bp)}}
            results=[]
            for label,window in [('mask',[56,40]),('exposed',[80,50])]:
                aperture=box(-window[0]/2,-window[1]/2,window[0]/2,window[1]/2)
                front=tm.creation.extrude_polygon(box(-50,-40,50,40).difference(aperture),4,engine='earcut')
                fp=root/(label+'.npz');np.savez_compressed(fp,vertices=front.vertices,faces=front.faces)
                k={**config,'front':{'path':str(fp),'sha256':sha(fp)}};p=root/(label+'.json');p.write_text(json.dumps(k))
                with contextlib.redirect_stdout(io.StringIO()):results.append(screen(p,root/(label+'-result')))
            self.assertEqual(results[0]['decision'],'PASS_BOUNDED_DIGITAL_MASKING_ONLY')
            self.assertTrue(results[0]['exposure_controls_detected'])
            self.assertGreater(sum(r['visible_white_pixels'] for r in results[1]['rows']),0)
            self.assertEqual(results[1]['decision'],'REVISE_OR_INSUFFICIENT_EVIDENCE')
            bad={**config,'poses':[[.5,0,0]]}
            with self.assertRaisesRegex(ValueError,'exceeds'):validate(bad)
            for delta in ({'floor_z':float('nan')},{'views':[]},{'poses':[]},
                          {'views':[['bad',float('inf'),0]]},
                          {'epsilon_floor_controls_mm':[.001,.01,float('nan')]}):
                with self.subTest(delta=delta),self.assertRaises(ValueError):validate({**config,**delta})

if __name__=='__main__':unittest.main()
