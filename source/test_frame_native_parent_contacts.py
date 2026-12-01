import unittest
import numpy as np
from frame_native_parent_contacts import measure, validate_flags


def fixture(commands):
    points, offsets = [], [0]
    for _, _, _, xy in commands:
        points.extend(xy); offsets.append(len(points))
    return {'points': np.asarray(points, dtype=float), 'offset': np.asarray(offsets),
            'line': np.arange(1, len(commands)+1),
            'z': np.asarray([q[0] for q in commands]),
            'width': np.asarray([q[1] for q in commands]),
            'stroke': np.asarray([q[2] for q in commands]),
            'role': np.asarray(['Outer wall'] * len(commands))}


class ParentContactsTests(unittest.TestCase):
    def test_late_anchor_does_not_erase_unanchored_start(self):
        a = fixture([(.2,.4,1,[(8,0),(10,0)]),(.28,.4,2,[(0,0),(10,0)])])
        r = measure(a, [2])[0]
        self.assertTrue(r['previous_contact'])
        self.assertFalse(r['coverage']['previous']['start_contact'])
        self.assertTrue(r['coverage']['previous']['end_contact'])
        self.assertGreater(r['coverage']['previous']['uncovered_centerline_mm'], 7)

    def test_strict_order_excludes_later_current_material(self):
        early = fixture([(.2,.4,1,[(20,0),(21,0)]),
                         (.28,.4,2,[(0,0),(1,0)]),(.28,.4,3,[(0,0),(5,0)])])
        later = fixture([(.2,.4,1,[(20,0),(21,0)]),
                         (.28,.4,3,[(0,0),(5,0)]),(.28,.4,2,[(0,0),(1,0)])])
        self.assertTrue(measure(early,[3])[0]['strictly_earlier_contact'])
        r = measure(later,[3])[0]
        self.assertFalse(r['previous_contact'])
        self.assertFalse(r['strictly_earlier_contact'])
        self.assertAlmostEqual(r['coverage']['previous_or_earlier']['uncovered_centerline_mm'],5)

    def test_each_support_width_bounds_search_not_arbitrary_radius(self):
        a = fixture([(.2,12.,1,[(0,6),(1,6)]),(.28,.4,2,[(0,0),(1,0)])])
        self.assertTrue(measure(a,[2])[0]['previous_contact'])

    def test_variable_width_complete_parent_and_tiny_geometry_retained(self):
        a=fixture([(.2,.001,1,[(1,0),(1.1,0)]),
                   (.28,.001,2,[(0,0),(1,0)]),(.28,.4,2,[(1,0),(2,0)])])
        r=measure(a,[2])[0]
        self.assertEqual(r['commands'],2)
        self.assertGreater(r['previous_overlap_mm2'],0)
        self.assertEqual(len(r['coverage']['previous']['per_command']),2)

    def test_arc_polyline_not_endpoint_chord(self):
        a=fixture([(.2,.2,1,[(1,1),(1,1.2)]),
                   (.28,.2,2,[(0,0),(1,1),(2,0)])])
        r=measure(a,[2])[0]
        self.assertTrue(r['previous_contact'])
        self.assertAlmostEqual(r['coverage']['previous']['centerline_mm'],2*np.sqrt(2))

    def test_invalid_or_noncontiguous_parent_fails(self):
        a=fixture([(.2,.4,1,[(0,0),(1,0)]),(.28,.4,2,[(0,0),(1,0)])])
        a['points'][0,0]=np.nan
        with self.assertRaises(ValueError):measure(a,[2])
        b=fixture([(.2,.4,1,[(0,0),(1,0)]),(.28,.4,2,[(0,0),(1,0)]),(.28,.4,3,[(2,0),(3,0)]),(.28,.4,2,[(1,0),(2,0)])])
        with self.assertRaises(ValueError):measure(b,[2])
        with self.assertRaises(ValueError):measure(fixture([(.2,.4,1,[(0,0),(1,0)])]),[999])

    def test_unsigned_order_complex_and_nonsequential_layers_rejected(self):
        for kind in ('unsigned_line','complex_points','backward_layer','unsigned_offset'):
            a=fixture([(.2,.4,1,[(0,0),(1,0)]),(.28,.4,2,[(0,0),(1,0)])])
            if kind=='unsigned_line':a['line']=np.array([2,1],dtype=np.uint64)
            if kind=='complex_points':a['points']=a['points'].astype(complex)
            if kind=='backward_layer':a['z']=np.array([.28,.2])
            if kind=='unsigned_offset':a['offset']=np.array([0,5,4],dtype=np.uint64)
            with self.subTest(kind=kind),self.assertRaises(ValueError):measure(a,[2])

    def test_xy_disconnected_parent_cannot_inherit_remote_anchor(self):
        a=fixture([(.2,.4,1,[(100,0),(101,0)]),
                   (.28,.4,2,[(0,0),(1,0)]),(.28,.4,2,[(100,0),(101,0)])])
        with self.assertRaises(ValueError):measure(a,[2])

    def test_flag_must_join_exact_command_including_internal_width_group(self):
        a=fixture([(.2,.4,1,[(0,0),(1,0)]),
                   (.28,.4,2,[(0,0),(1,0)]),(.28,.5,2,[(1,0),(2,0)])])
        flag={'stroke':2,'line':3,'z':.28,'xy':[1,0],'width':.5,'role':'Outer wall'}
        validate_flags(a,[flag])
        for key,value in [('stroke',99),('line',999),('z',99),('xy',[0,0]),
                          ('width',.4),('role','Bridge'),('line',True)]:
            changed=dict(flag);changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_flags(a,[changed])


if __name__ == '__main__':unittest.main()
