"""Small actual-file controls for raw same-pose intake; no quality gate tests."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import trimesh

from frame_raw_same_pose_intake import pose_matrix, run, transform_points_exact


class RawSamePoseIntakeTests(unittest.TestCase):
    def fixture(self, root):
        scene = trimesh.Scene()
        mesh = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0],
                                       [3, 0, 0], [4, 0, 0], [3, 1, 0]],
                               faces=[[0, 1, 2], [3, 4, 5], [0, 0, 1], [0, 1, 2]],
                               process=False)
        scene.add_geometry(mesh, geom_name='two_components', node_name='instance_a',
                           transform=trimesh.transformations.translation_matrix([10, 0, 0]))
        scene.graph.update(frame_to='parent', matrix=trimesh.transformations.translation_matrix([0, 20, 0]))
        scene.graph.update(frame_from='parent', frame_to='instance_b', geometry='two_components',
                           matrix=trimesh.transformations.translation_matrix([0, 0, 30]))
        raw = root / 'source.glb'
        raw.write_bytes(scene.export(file_type='glb'))
        matrix = [[0, -2, 0, 1], [2, 0, 0, 2], [0, 0, 2, 3], [0, 0, 0, 1]]
        config = {'raw_glb': {'path': raw.name, 'sha256': hashlib.sha256(raw.read_bytes()).hexdigest()},
                  'raw_to_posed_4x4': matrix, 'raw_units_declared': None,
                  'posed_units_declared': 'mm'}
        path = root / 'config.json'
        path.write_text(json.dumps(config))
        return path, config

    def test_instances_components_and_nested_transforms_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, _ = self.fixture(root)
            result = run(config, root / 'fresh')
            report = json.loads(Path(result['path']).read_text())
            self.assertEqual(report['geometry_instance_count'], 2)
            self.assertEqual(report['faces'], 8)
            self.assertEqual(report['vertices'], 12)
            self.assertEqual(len(report['expected_original_scene_instances']), 2)
            self.assertEqual(report['raw_units_declared'], None)
            self.assertEqual(report['posed_units_declared'], 'mm')
            world = np.load(report['raw_scene_world']['path'])
            posed = np.load(report['posed_source']['path'])
            # Independent explicit scalar pose, including both disconnected triangles
            # at both instances, plus duplicate and degenerate faces. No welding
            # or component/area selection.
            v = world['vertices']
            expected = np.column_stack((1 - 2*v[:, 1], 2 + 2*v[:, 0], 3 + 2*v[:, 2]))
            np.testing.assert_array_equal(posed['vertices'], expected)
            np.testing.assert_array_equal(posed['faces'], world['faces'])
            self.assertEqual(sorted(set(v[:, 2])), [0, 30])
            self.assertEqual(sorted(set(v[:, 1])), [0, 1, 20, 21])
            self.assertTrue(report['all_active_scene_triangles_and_instances_retained'])

    def test_invalid_pose_rejected_before_output(self):
        invalid = [np.eye(3), np.diag([1, 2, 1, 1]), np.diag([-1, 1, 1, 1]),
                   np.zeros((4, 4)), np.eye(4) + np.diag([float('nan'), 0, 0, 0])]
        projective = np.eye(4); projective[3, 0] = .1; invalid.append(projective)
        tiny_projective = np.eye(4); tiny_projective[3, 0] = 1e-13; invalid.append(tiny_projective)
        shear = np.eye(4); shear[0, 1] = .2; invalid.append(shear)
        for matrix in invalid:
            with self.subTest(matrix=matrix):
                with self.assertRaises(ValueError):
                    pose_matrix(matrix)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); path, data = self.fixture(root)
            data['raw_to_posed_4x4'] = np.diag([1, 2, 1, 1]).tolist()
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'uniform'):
                run(path, root/'fresh')
            self.assertFalse((root/'fresh').exists())

    def test_small_explicit_transform_is_not_rounded_to_identity(self):
        matrix = np.eye(4); matrix[0, 3] = 1e-9
        actual = transform_points_exact(np.array([[1., 2., 3.]]), pose_matrix(matrix))
        np.testing.assert_array_equal(actual, [[1. + 1e-9, 2., 3.]])

    def test_stale_raw_and_reference_reject_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); path, data = self.fixture(root)
            raw = root / data['raw_glb']['path']
            raw.write_bytes(raw.read_bytes() + b'changed after config freeze')
            with self.assertRaisesRegex(ValueError, 'Stale'):
                run(path, root/'stale-raw')
            self.assertFalse((root/'stale-raw').exists())
            path, data = self.fixture(root)
            reference = root/'pose.json'; reference.write_text('{}')
            data['matrix_reference'] = {'path': reference.name,
                                        'sha256': hashlib.sha256(reference.read_bytes()).hexdigest()}
            path.write_text(json.dumps(data))
            reference.write_text('{"changed":true}')
            with self.assertRaisesRegex(ValueError, 'Stale'):
                run(path, root/'stale-reference')
            self.assertFalse((root/'stale-reference').exists())

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); config, _ = self.fixture(root)
            output = root/'existing'; output.mkdir(); sentinel=output/'keep'
            sentinel.write_text('unchanged')
            with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                run(config, output)
            self.assertEqual(sentinel.read_text(), 'unchanged')
            self.assertEqual(list(output.iterdir()), [sentinel])


if __name__ == '__main__':
    unittest.main()
