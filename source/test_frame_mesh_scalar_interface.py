import unittest
import numpy as np
import trimesh
from frame_mesh_scalar_interface import extract_interface


class ScalarInterfaceControls(unittest.TestCase):
    def test_cube_has_full_closed_interior_section(self):
        mesh = trimesh.creation.box(extents=[2, 2, 2])
        row = extract_interface(mesh.vertices, mesh.faces, mesh.vertices[:, 2] - .23)
        self.assertTrue(row['closed_transverse_graph'])
        self.assertEqual(len(row['loops']), 1)
        self.assertTrue(np.all(row['degree'] == 2))
        np.testing.assert_allclose(row['points'][:, 2], .23)
        self.assertEqual(len(row['crossed_source_face_ids']), 8)
        poly = row['points'][row['loops'][0], :2]
        area = abs(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1)
                          - poly[:, 1] * np.roll(poly[:, 0], -1))) / 2
        self.assertAlmostEqual(area, 4)

    def test_open_and_zero_graphs_report_failures_without_repair(self):
        mesh = trimesh.creation.box(extents=[2, 2, 2])
        scalar = mesh.vertices[:, 2] - .23
        crossed = extract_interface(mesh.vertices, mesh.faces, scalar)['crossed_source_face_ids']
        opened = extract_interface(mesh.vertices, np.delete(mesh.faces, crossed[0], axis=0), scalar)
        self.assertFalse(opened['closed_transverse_graph'])
        self.assertTrue(np.any(opened['degree'] != 2))
        zero = extract_interface(mesh.vertices, mesh.faces, mesh.vertices[:, 2] + 1)
        self.assertFalse(zero['closed_transverse_graph'])
        self.assertGreater(len(zero['zero_incident_source_face_ids']), 0)

    def test_nonfinite_scalar_rejected(self):
        mesh = trimesh.creation.box()
        scalar = np.ones(len(mesh.vertices)); scalar[0] = np.nan
        with self.assertRaises(ValueError):
            extract_interface(mesh.vertices, mesh.faces, scalar)


if __name__ == '__main__':
    unittest.main()
