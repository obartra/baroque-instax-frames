import unittest
import shapely
import frame_anatomical_return_bank as m
import frame_bank_grown_underbelly as core

class ReturnBankControls(unittest.TestCase):
    def run_plan(self, caps, bank, domain):
        self.raw=[]
        def emit(g,label,**kw):
            self.raw.append((g,label,kw));return len(self.raw)-1
        return m.route_group(caps,bank,domain,radius=.4,center_reserve=.01,
                             step=.16,angle_degrees=35,route_detour_margin_mm=1.6,core=core,emit=emit)
    def test_connected_branches_share_continuous_strip(self):
        bank=shapely.box(-1,-2,0,2);D=shapely.box(-1,-2,4,2)
        ts=[dict(id=i,cap=shapely.Point(2,y).buffer(.2),floor_z=.6) for i,y in [(1,-.25),(2,.25)]]
        r=self.run_plan(ts,bank,D)
        self.assertEqual(len(r['routes']),2)
        self.assertTrue(all(x['whole_centerline_bank_connected'] for x in r['routes']))
        self.assertEqual(len(shapely.get_parts(r['strip'])),1)
        self.assertGreater(r['strip'].intersection(bank).area,0)
    def test_hole_is_not_silently_crossed_by_permission_route(self):
        D=shapely.box(-1,-2,5,2).difference(shapely.box(.5,-.5,1.5,.5))
        r=self.run_plan([dict(id=1,cap=shapely.Point(3,0).buffer(.15),floor_z=.2)],shapely.box(-1,-2,0,2),D)
        row=r['routes'][0]
        self.assertEqual(row['route_kind'],'SHARED_GRAPH_WHOLE_SEGMENT_ROUTE')
        ribbon=self.raw[row['ribbon_ref']][0]
        self.assertTrue(ribbon.intersection(shapely.box(.5,-.5,1.5,.5)).is_empty)
    def test_outside_permission_is_explicit_not_clipped(self):
        D=shapely.box(1,-1,3,1);bank=shapely.box(-1,-1,0,1)
        r=self.run_plan([dict(id=1,cap=shapely.Point(2,0).buffer(.1),floor_z=.1)],bank,D)
        self.assertEqual(r['routes'][0]['route_kind'],'EXPLICIT_LOCAL_OUTSIDE_PERMISSION_PENDING_APPEARANCE')
        self.assertGreater(r['routes'][0]['outside_permission_area_mm2'],0)
        self.assertTrue(r['routes'][0]['whole_centerline_bank_connected'])
    def test_no_existing_bank_is_pending_not_fake_root(self):
        r=self.run_plan([dict(id=1,cap=shapely.Point(2,0).buffer(.1),floor_z=.1)],shapely.Polygon(),shapely.box(0,-1,3,1))
        self.assertEqual(r['routes'],[])
        self.assertEqual(r['placements'][0]['status'],'NO_ACTUAL_EXISTING_BANK')
    def test_preserved_tight_crop_negative_control(self):
        D=shapely.box(-1,-2,5,2).difference(shapely.box(.5,-.5,1.5,.5))
        raw=[]
        def emit(g,label,**kw):raw.append(g);return len(raw)-1
        r=m.route_group([dict(id=1,cap=shapely.Point(3,0).buffer(.15),floor_z=.2)],
                        shapely.box(-1,-2,0,2),D,radius=.4,center_reserve=.01,
                        step=.16,angle_degrees=35,route_detour_margin_mm=0,core=core,emit=emit)
        # The old overly tight crop cannot find the hole detour. It must retain
        # explicit outside cost, rather than label the real route impossible.
        self.assertEqual(r['routes'][0]['route_kind'],'EXPLICIT_LOCAL_OUTSIDE_PERMISSION_PENDING_APPEARANCE')
        self.assertGreater(r['routes'][0]['outside_permission_area_mm2'],0)

if __name__=='__main__':unittest.main()
