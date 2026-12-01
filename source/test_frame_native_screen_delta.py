import unittest
from frame_native_screen_delta import location_delta


class NativeScreenCorrespondenceControls(unittest.TestCase):
    def row(self,**changes):
        return dict(z=.44,xy=[4,5],width=.42,role='Outer wall',line=100,stroke=8,**changes)

    def test_matching_location_retains_changed_commands(self):
        before=self.row();after={**before,'line':200,'stroke':12,'group_length_mm':2.1}
        d=location_delta([before],[after])
        self.assertEqual(d['location_pairs_all_raw_differences'][0]['all_differences'],
                         {'line':[100,200],'stroke':[8,12],'group_length_mm':[None,2.1]})

    def test_changed_width_is_removed_and_added_not_equivalent(self):
        a=self.row();b={**a,'width':.45};d=location_delta([a],[b])
        self.assertEqual(d['removed_flag_locations'],[a]);self.assertEqual(d['new_flag_locations'],[b])
        self.assertFalse(d['location_pairs_all_raw_differences'])

    def test_duplicate_locations_fail_closed(self):
        a=self.row()
        with self.assertRaises(ValueError):location_delta([a,a],[a])
        with self.assertRaises(ValueError):location_delta([a],[a,a])


if __name__=='__main__':unittest.main()
