"""Small identity/camera controls only; no renderer or real CAD launched."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import frame_factory_view_coverage as c


POLICY = dict(front_cone_degrees=15, flank_min_lateral=.45,
              flank_max_abs_front=.8, opposed_flank_min_degrees=50,
              low_min_down=.7, low_max_abs_front=.6, rear_min_back=.25)
BASIS = np.eye(3).tolist()


def camera(e, a):
    e, a = np.deg2rad([e, a])
    eye = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)])
    u = np.array([-np.sin(a), np.cos(a), 0])
    return np.stack([u, np.cross(eye, u), eye], axis=1).tolist()


class Coverage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        p = Path(self.tmp.name)
        def file(name):
            q = p/name; q.write_text(name); return c.binding(q)
        self.part = dict(id='front', mesh=file('mesh-fixture'), to_world_4x4=np.eye(4).tolist())
        self.subject = dict(id='source-only', parts=[self.part])
        self.expected = copy.deepcopy([self.subject])
        self.manifest = dict(schema='frame-view-coverage/v1', subjects=[self.subject],
            provenance=dict(producer=file('producer'), helpers=[file('camera-helper')], manifests=[file('render-manifest')]),
            views=[dict(id=str(i), subject_id='source-only', image=file('image'+str(i)),
                camera=dict(projection='orthographic', convention='row-vector-world-to-camera', matrix_3x3=camera(e,a)))
                for i,(e,a) in enumerate([(90,-90),(25,-125),(25,-55),(15,-90),(-25,-90)])])

    def review(self, m=None, expected=None, basis=None, policy=None):
        return c.validate_coverage(m or self.manifest, expected or self.expected, basis or BASIS, policy or POLICY)

    def test_valid_diagonal_low_and_rear_not_fixed_pole(self):
        r=self.review(); self.assertEqual(r['status'],'PASS',r)
        self.assertEqual(r['coverage']['source-only']['roles']['rear'],['4'])
        self.assertGreater(r['coverage']['source-only']['opposed_flank_pairs'][0]['separation_degrees'],60)

    def test_relight_rename_same_camera_cannot_supply_roles(self):
        m=copy.deepcopy(self.manifest)
        for i,v in enumerate(m['views']):
            v['id']=['FRONT','LEFT','RIGHT','BOTTOM','REVERSE'][i]
            v['light_direction']=[i,1,1]
            v['camera']['matrix_3x3']=camera(90,-90)
        r=self.review(m); self.assertEqual(r['status'],'FAIL')
        self.assertIn('rear',r['coverage']['source-only']['missing'])
        self.assertIn('sufficiently_opposed_flanks',r['coverage']['source-only']['missing'])

    def test_individual_lateral_roles_still_require_opposition(self):
        p=copy.deepcopy(POLICY);p['opposed_flank_min_degrees']=120
        r=self.review(policy=p); self.assertEqual(r['status'],'FAIL')
        self.assertEqual(r['coverage']['source-only']['missing'],['sufficiently_opposed_flanks'])

    def test_stale_image_mesh_and_helper_fail(self):
        for target in ['image','mesh','helper']:
            with self.subTest(target=target):
                m=copy.deepcopy(self.manifest)
                rec={'image':m['views'][0]['image'],'mesh':m['subjects'][0]['parts'][0]['mesh'],
                     'helper':m['provenance']['helpers'][0]}[target]
                rec['sha256']='0'*64
                self.assertEqual(self.review(m)['status'],'FAIL')

    def test_changed_back_pose_or_unexpected_part_fails(self):
        m=copy.deepcopy(self.manifest)
        m['subjects'][0]['parts'][0]['to_world_4x4'][2][3]=-.04
        self.assertEqual(self.review(m)['status'],'FAIL')
        m=copy.deepcopy(self.manifest);extra=copy.deepcopy(m['subjects'][0]['parts'][0]);extra['id']='unrequested-back'
        m['subjects'][0]['parts'].append(extra)
        self.assertEqual(self.review(m)['status'],'FAIL')

    def test_unknown_legacy_camera_and_helper_are_ie(self):
        for kind in ('camera','helper','schema','pose'):
            with self.subTest(kind=kind):
                m=copy.deepcopy(self.manifest)
                if kind=='camera':
                    for v in m['views']:del v['camera']['matrix_3x3']
                elif kind=='helper':m['provenance']['helpers']=[]
                elif kind=='schema':del m['schema']
                else:del m['subjects'][0]['parts'][0]['to_world_4x4']
                self.assertEqual(self.review(m)['status'],'IE')

    def test_column_convention_and_rotated_object_basis(self):
        m=copy.deepcopy(self.manifest)
        angle=np.deg2rad(70);rotation=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
        for v in m['views']:
            matrix=rotation@np.array(v['camera']['matrix_3x3'])
            v['camera'].update(matrix_3x3=matrix.T.tolist(),convention='column-vector-world-to-camera')
        self.assertEqual(self.review(m,basis=rotation.tolist())['status'],'PASS')

    def test_nonfinite_singular_mirrored_camera_and_bad_policy_fail(self):
        for matrix in [np.zeros((3,3)),np.diag([1,1,-1]),np.full((3,3),np.nan)]:
            m=copy.deepcopy(self.manifest);m['views'][0]['camera']['matrix_3x3']=matrix.tolist()
            self.assertEqual(self.review(m)['status'],'FAIL')
        p=copy.deepcopy(POLICY);del p['rear_min_back']
        self.assertEqual(self.review(policy=p)['status'],'FAIL')

    def test_subjects_cannot_pool_views(self):
        m=copy.deepcopy(self.manifest);s=copy.deepcopy(self.subject);s['id']='installed';m['subjects'].append(s)
        for v in m['views'][1:]:v['subject_id']='installed'
        r=self.review(m,expected=self.expected+[s]);self.assertEqual(r['status'],'FAIL')
        self.assertIn('front',r['coverage']['installed']['missing'])
        self.assertIn('rear',r['coverage']['source-only']['missing'])

    def test_declared_crop_fails_but_absent_bounds_not_geometry_claim(self):
        m=copy.deepcopy(self.manifest);m['views'][0]['viewport']={'limits':[[0,0],[1,1]],'projected_bounds':[[-1,-1],[1,1]]}
        self.assertEqual(self.review(m)['status'],'FAIL')
        self.assertEqual(self.review()['views'][0]['viewport_scope'],'NOT_CHECKED_NO_GEOMETRY_QUERY')

    def test_cli_callable_emits_bound_report_without_overwrite(self):
        p=Path(self.tmp.name);config=p/'config.json';output=p/'report.json'
        config.write_text(json.dumps(dict(manifest=self.manifest,expected_subjects=self.expected,object_basis=BASIS,policy=POLICY)))
        r=c.run(config,output);self.assertEqual(r['status'],'PASS');self.assertEqual(r['config'],c.binding(config))
        self.assertFalse(r['print_authorized'])
        with self.assertRaises(FileExistsError):c.run(config,output)


if __name__ == '__main__': unittest.main()
