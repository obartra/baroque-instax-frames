"""Mathematical controls only; no claim of stitched mesh/physical validation."""
import unittest
import numpy as np
from frame_overhang_projection import project_triangles


def triangle_for_normal(theta, azimuth=0.0):
    th, ph = np.deg2rad([theta, azimuth])
    n = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)])
    u = np.array([np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), -np.sin(th)])
    v = np.cross(n, u)
    return np.array([np.zeros(3), u, v]) + [12.0, -7.0, 4.0]


def angles(t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    return np.rad2deg(np.arccos(np.clip(n[:, 2], -1, 1)))


class ProjectionTests(unittest.TestCase):
    def test_exact_downward_pole(self):
        t = np.array([[[0., 0., 3.], [0., 2., 3.], [3., 0., 3.]]])
        out, changed = project_triangles(t)
        self.assertTrue(changed[0])
        np.testing.assert_allclose(angles(out), [150.], atol=1e-10)

    def test_downward_counterexample_170(self):
        t = triangle_for_normal(170, 37)[None]
        out, _ = project_triangles(t)
        np.testing.assert_allclose(angles(out), [150.], atol=1e-10)

    def test_nonviolating_faces_exact(self):
        t = np.array([triangle_for_normal(x, 73) for x in [0, 30, 90, 120, 140]])
        out, changed = project_triangles(t)
        np.testing.assert_array_equal(out, t)
        self.assertFalse(changed.any())

    def test_rigid_invariants_and_batched_angles(self):
        t = np.array([triangle_for_normal(x, ph) for x in range(0, 181, 10)
                      for ph in [0, 47, 179, 300]])
        before = t.copy()
        out, changed = project_triangles(t)
        np.testing.assert_array_equal(t, before)
        self.assertTrue(np.all(angles(out) <= 150. + 1e-10))
        np.testing.assert_allclose(out.mean(axis=1), t.mean(axis=1), atol=1e-12)
        old_edges = np.linalg.norm(np.roll(t, -1, axis=1) - t, axis=2)
        new_edges = np.linalg.norm(np.roll(out, -1, axis=1) - out, axis=2)
        np.testing.assert_allclose(new_edges, old_edges, atol=1e-12)
        old_area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)
        new_area = np.linalg.norm(np.cross(out[:, 1]-out[:, 0], out[:, 2]-out[:, 0]), axis=1)
        np.testing.assert_allclose(new_area, old_area, atol=1e-12)
        np.testing.assert_array_equal(out[~changed], t[~changed])

    def test_angle_convention_60_above_bed(self):
        out, _ = project_triangles(triangle_for_normal(170)[None], 60.)
        np.testing.assert_allclose(angles(out), [120.], atol=1e-10)

    def test_invalid_inputs_stop(self):
        valid = triangle_for_normal(170)[None]
        for a in [0, -1, 91, float('nan'), float('inf')]:
            with self.assertRaises(ValueError): project_triangles(valid, a)
        for t in [np.zeros((1,3,3)), np.empty((0,3,3)), np.ones((3,3)),
                  np.full((1,3,3), np.nan)]:
            with self.assertRaises(ValueError): project_triangles(t)

    def test_finite_skinny_face_must_not_return_collapsed_output(self):
        # Independent review's representability counterexample: the input has
        # nonzero area, but its third vertex is lost after centroid translation.
        t = np.array([[[0., 0., 0.], [1., 1., 0.], [1e-20, -1e-20, 0.]]])
        self.assertGreater(np.linalg.norm(np.cross(t[0, 1], t[0, 2])), 0.)
        with self.assertRaisesRegex(ValueError, 'collapsed'):
            project_triangles(t)

    def test_nonzero_but_distorted_skinny_output_stops(self):
        for size in [1e-16, 1e-15]:
            t = np.array([[[0.,0.,0.], [1.,1.,0.], [size,-size,0.]]])
            with self.assertRaisesRegex(ValueError, 'invariants'):
                project_triangles(t)

    def test_large_translation_that_loses_rigidity_stops(self):
        t = triangle_for_normal(170, 31)[None] + 1e14
        with self.assertRaises(ValueError): project_triangles(t)

    def test_unresolvable_tiny_cone_stops(self):
        t = np.array([[[0.,0.,0.], [0.,2.,0.], [3.,0.,0.]]])
        with self.assertRaisesRegex(ValueError, 'cone'):
            project_triangles(t, 1e-10)

    def test_large_common_centroid_drift_stops_even_with_rigid_edges(self):
        t = np.array([[[0.,0.,3.], [1.,1.,3.], [4.,0.,3.]]]) + 1e14
        with self.assertRaisesRegex(ValueError, 'Centroid'):
            project_triangles(t, 90.)


if __name__ == '__main__':
    unittest.main()
