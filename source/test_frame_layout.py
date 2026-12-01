import unittest
from shapely.geometry import Point, Polygon
from frame_layout import rectangle, even_mat, bounded_mat_cohort, core_coverage

class LayoutGuards(unittest.TestCase):
    def test_oversized_photo_aperture_is_rejected_before_render(self):
        outer=rectangle((0,0),(70,50));image=rectangle((0,0),(62,46))
        _,r=even_mat(outer,2,image)
        self.assertFalse(r['frontal_layout_pass'])
        result=bounded_mat_cohort(outer,image,[2,4,6])
        self.assertEqual(result['selected_index'],2)

    def test_curve_is_offset_instead_of_using_its_bounding_box(self):
        outer=Point(0,0).buffer(20,quad_segs=128)
        aperture,r=even_mat(outer,3,rectangle((0,0),(60,60)))
        self.assertTrue(r['frontal_layout_pass'])
        self.assertAlmostEqual(aperture.bounds[2],17,places=3)
        self.assertLess(aperture.area,35*35)

    def test_invalid_projection_is_not_silently_discarded(self):
        crossed=Polygon([(0,0),(2,2),(0,2),(2,0)])
        with self.assertRaisesRegex(ValueError,'valid architectural'): even_mat(crossed,.2,rectangle((0,0),(10,10)))

    def test_offcentre_room_stock_is_reported(self):
        _,r=core_coverage(rectangle((0,0),(90,60)),rectangle((-4,0),(86.3,54.3)))
        self.assertGreater(r['core_area_outside_artwork_mm2'],0)

    def test_invalid_wall_and_nonfinite_layout_are_rejected(self):
        outer=rectangle((0,0),(90,60));room=rectangle((-4,0),(86.3,54.3))
        for value in (-10,float('nan'),float('inf'),True):
            with self.subTest(wall=value),self.assertRaises(ValueError): core_coverage(outer,room,value)
        with self.assertRaises(ValueError): even_mat(outer,float('nan'),room)
        with self.assertRaises(ValueError): rectangle((0,0),(float('inf'),60))

if __name__=='__main__':unittest.main()
