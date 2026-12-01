"""Bounded construction controls, not sculpture or manufacturing approval."""
import tempfile
import unittest
from pathlib import Path
import json
from unittest.mock import patch

import numpy as np
from shapely.geometry import Polygon, box

import frame_owned_rear_contacts as contacts


class OwnedContactTests(unittest.TestCase):
    def test_positive_uniform_similarity_and_invalid_transforms(self):
        good = np.eye(4)
        good[:3, :3] *= 77.80763211887945
        contacts.positive_similarity(good)
        for name in ["nan", "nonaffine", "nonuniform", "reflection"]:
            bad = good.copy()
            if name == "nan": bad[0, 0] = np.nan
            if name == "nonaffine": bad[3, 0] = .1
            if name == "nonuniform": bad[0, 0] *= 2
            if name == "reflection": bad[0, 0] *= -1
            with self.subTest(name=name), self.assertRaises(ValueError):
                contacts.positive_similarity(bad)

    def test_bad_face_ids_and_duplicate_tables(self):
        for ids in [np.array([-1]), np.array([2]), np.array([0, 0]), np.array([.5]), np.array([[0]]), np.array([], dtype=int)]:
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                contacts.face_indices(ids, 2, "test", unique=True)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            contacts.patch_table([dict(id="p"), dict(id="p")], "test")
        for array in [np.zeros((2, 4)), np.full((2, 3), np.inf), np.zeros((2, 3), dtype=complex)]:
            with self.assertRaises(ValueError): contacts.real_array(array, (3,), "test")

    def test_roof_must_be_complete_exact_owned_source_refinement(self):
        datum = 2.2288650254100832
        source = np.array([[[0, 0, datum + .2], [2, 0, datum + .2], [0, 2, datum + .2]]])
        ids = np.array([0])
        roof, provenance = contacts.reconstruct_roof(source, ids, datum)
        field = dict(P_wkt=Polygon(source[0, :, :2]).wkt, fullP_holes=0)
        contacts.validate_patch(source, ids, datum, field, roof)
        self.assertTrue(np.all(provenance == 0))
        for altered in [roof + [0, 0, .1], roof + [3, 0, 0], roof[:1], roof[:, ::-1]]:
            with self.assertRaisesRegex(ValueError, "refinement/domain"):
                contacts.validate_patch(source, ids, datum, field, altered)
        one_ulp_above = roof.copy()
        one_ulp_above[0, 0, 2] = np.nextafter(one_ulp_above[0, 0, 2], np.inf)
        with self.assertRaisesRegex(ValueError, "refinement/domain"):
            contacts.validate_patch(source, ids, datum, field, one_ulp_above)
        # No alternate decimal coordinate is accepted via codec comparison.
        alternate = dict(field)
        alternate["P_wkt"] = "POLYGON ((0 0, 2 0, 0 2.0000000000000001, 0 0))"
        with self.assertRaisesRegex(ValueError, "including holes"):
            contacts.validate_patch(source, ids, datum, alternate, roof)

    def test_full_triangles_inside_or_crossing_holes_and_outside_P_rejected(self):
        datum = 2.2288650254100832
        for xy in [np.array([[0, 0], [.1, 0], [0, .1]]), np.array([[-1, -1], [1, -1], [0, 1]]), np.array([[3, 0], [3.1, 0], [3, .1]])]:
            source = np.array([np.column_stack([xy, np.full(3, datum + .2)])])
            roof, _ = contacts.reconstruct_roof(source, np.array([0]), datum)
            domain = Polygon(box(-2, -2, 2, 2).exterior.coords, [box(-.5, -.5, .5, .5).exterior.coords])
            with self.assertRaisesRegex(ValueError, "including holes"):
                contacts.validate_patch(source, np.array([0]), datum, dict(P_wkt=domain.wkt, fullP_holes=1), roof)

    def test_material_targets_are_finite_and_layer_consistent(self):
        good = dict(gray_last_native_target_mm=.36, first_black_native_target_mm=.44, native_first_layer_mm=.2, native_detail_layer_mm=.08)
        contacts.material_targets(good)
        for key, value in [("gray_last_native_target_mm", np.nan), ("first_black_native_target_mm", .1), ("native_detail_layer_mm", -.08), ("gray_last_native_target_mm", .37)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                contacts.material_targets({**good, key: value})

    def test_late_invalid_patch_rejected_before_first_prism(self):
        # Full build gate must validate every patch before starting earlier stock.
        with tempfile.TemporaryDirectory() as temporary:
            path = make_fixture(Path(temporary))
            config = json.loads(path.read_text())
            sample_path = Path(config["inputs"]["roof_samples"]["path"])
            arrays = dict(np.load(sample_path))
            arrays["second-refined-roof-triangles"] = arrays["first-refined-roof-triangles"] + [0, 0, 1]
            np.savez(sample_path, **arrays)
            config["inputs"]["roof_samples"] = contacts.binding(sample_path)
            path.write_text(json.dumps(config))
            with patch.object(contacts, "prism", side_effect=AssertionError("construction reached")) as constructor:
                with self.assertRaisesRegex(ValueError, "refinement/domain"):
                    contacts.build(path, Path(temporary) / "output")
                constructor.assert_not_called()

    def test_full_patch_hole_changes_floor_without_closing_hole(self):
        patch = Polygon(box(-2, -2, 2, 2).exterior.coords,
                        [box(-.5, -.5, .5, .5).exterior.coords])
        roof = np.array([[[.55, 0, .2], [.65, 0, .2], [.55, .1, .2]]])
        with_hole = contacts.cap_floor_samples(roof, patch, 0)
        outer_only = contacts.cap_floor_samples(roof, Polygon(patch.exterior), 0)
        self.assertAlmostEqual(with_hole[0, 0], .15)
        self.assertLess(outer_only[0, 0], 0)
        solid = contacts.prism(np.column_stack([roof[0], with_hole[0]]), 2.2288650254100832)
        actual = contacts.geometry.tri(solid)
        self.assertGreaterEqual(actual.vertices[:, 0].min(), .5)
        self.assertEqual(len(patch.interiors), 1)

    def test_narrow_variable_cap_reaches_bed_when_constant_H_does_not(self):
        patch = box(-1, -.2, 1, .2)
        roof = np.array([[[-.8, 0, .3], [-.79, 0, .31], [-.8, .01, .3]]])
        floor = contacts.cap_floor_samples(roof, patch, 1)
        self.assertLessEqual(floor[0, 0], 0)
        constant_H_floor = 2.1 - 2 * .2
        self.assertGreater(constant_H_floor, .3)
        solid = contacts.prism(np.column_stack([roof[0], floor[0]]), 2.2288650254100832)
        self.assertEqual(contacts.geometry.tri(solid).vertices[:, 2].min(), 0)

    def test_zero_height_ties_are_finite_closed_and_no_positive_piece_deleted(self):
        poly = np.array([[0, 0, 1e-16, -1e-16], [1, 0, .2, -.1], [0, 1, .2, .1]])
        solid = contacts.prism(poly, 2.2288650254100832)
        actual = contacts.geometry.tri(solid)
        self.assertTrue(actual.is_watertight)
        self.assertTrue(np.isfinite(actual.vertices).all())
        self.assertGreater(solid.volume(), 0)
        zero_depth = np.array([[0, 0, .1, .1], [1, 0, .1, .1], [0, 1, .1, .1]])
        self.assertIsNone(contacts.prism(zero_depth, 2.2288650254100832))

    def test_no_stock_above_actual_affine_roof(self):
        poly = np.array([[0, 0, .1, 0], [1, 0, .4, .1], [0, 1, .2, .05]])
        solid = contacts.prism(poly, 2.2288650254100832)
        vertices = contacts.geometry.tri(solid).vertices
        roof = .1 + .3 * vertices[:, 0] + .1 * vertices[:, 1]
        self.assertTrue(np.all(vertices[:, 2] <= roof))
        self.assertGreaterEqual(vertices[:, 2].min(), 0)
        poly[0, 3] = .2
        with self.assertRaisesRegex(ValueError, "exceeds roof"):
            contacts.prism(poly, 2.2288650254100832)

    def test_stale_input_hash_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "input.bin"
            path.write_bytes(b"original")
            record = contacts.binding(path)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Stale input"):
                contacts.bound_file(record, Path(temporary))


def make_fixture(directory):
    """Two valid authored flat cap patches; callers corrupt one declared input."""
    datum = 2.2288650254100832
    vertices = np.array([[0, 0, datum + .2], [2, 0, datum + .2], [0, 2, datum + .2], [3, 0, datum + .3], [5, 0, datum + .3], [3, 2, datum + .3]])
    faces = np.array([[0, 2, 1], [3, 5, 4]])
    np.savez(directory / "source.npz", vertices=vertices, faces=faces)
    np.savez(directory / "control.npz", vertices=vertices - [0, 0, datum], faces=faces)
    np.savez(directory / "owned.npz", first=np.array([0]), second=np.array([1]))
    fields, preflight, samples = [], [], {}
    for name, ids in [("first", np.array([0])), ("second", np.array([1]))]:
        roof, _ = contacts.reconstruct_roof(vertices[faces], ids, datum)
        domain = Polygon(vertices[faces[ids[0]], :2])
        fields.append(dict(id=name, P_wkt=domain.wkt, fullP_holes=0))
        preflight.append(dict(id=name, L_actual_cap_gradient=0.))
        samples[name + "-refined-roof-triangles"] = roof
        samples[name + "-unclamped-G-at-vertices"] = contacts.cap_floor_samples(roof, domain, 0.)
    np.savez(directory / "samples.npz", **samples)
    for name, data in [("fields", dict(patches=fields)), ("preflight", dict(patches=preflight)), ("positive", {}), ("cross", {})]:
        (directory / (name + ".json")).write_text(json.dumps(data))
    roles = dict(source_control="control.npz", original_roof_source="source.npz", owned_face_ids="owned.npz", full_patch_data="fields.json", roof_samples="samples.npz", preflight="preflight.json", positive_roof_overlap="positive.json", cross_patch_overlap="cross.json")
    config = dict(schema_version=contacts.SCHEMA_VERSION, formula=contacts.FORMULA, closure_zero_depth_ulps=8, preserve_all_components=True, patch_ids=["first", "second"], rearclip_original_z_mm=datum, raw_to_installed_4x4=np.diag([77.8, 77.8, 77.8, 1]).tolist(), coordinate_frame_id="synthetic-test", gray_last_native_target_mm=.36, first_black_native_target_mm=.44, native_first_layer_mm=.2, native_detail_layer_mm=.08, inputs={role: contacts.binding(directory / name) for role, name in roles.items()})
    frame = {key: config[key] for key in ["coordinate_frame_id", "raw_to_installed_4x4", "rearclip_original_z_mm", "gray_last_native_target_mm", "first_black_native_target_mm", "native_first_layer_mm", "native_detail_layer_mm"]}
    frame.update({role: config["inputs"][role] for role in ["source_control", "original_roof_source"]})
    (directory / "frame.json").write_text(json.dumps(frame))
    config["inputs"]["frame_contract"] = contacts.binding(directory / "frame.json")
    path = directory / "CONFIG.json"
    path.write_text(json.dumps(config))
    return path


if __name__ == "__main__":
    unittest.main()
