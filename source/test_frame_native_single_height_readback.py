import unittest
import numpy as np
from frame_native_single_height_readback import model_schedule, event_record


class NativeHeightPolicyControls(unittest.TestCase):
    def test_one_event_and_actual_sequence(self):
        self.assertEqual(model_schedule([.2, .28, .36, .44, .52], np.array([0,0,0,1,1]), .36, .44),
                         {'0':[.2,.36], '1':[.44,.52]})

    def test_color_return_and_wrong_boundary_reject(self):
        for z, tools in [([.2,.28,.36,.44,.52],[0,0,1,1,1]),
                         ([.2,.28,.36,.44,.52,.6],[0,0,0,1,0,1]),
                         ([.2,.28,.36,.4,.44],[0,0,0,1,1]),
                         ([.2,.28,.36,.44,.44],[0,0,0,1,0])]:
            with self.subTest(tools=tools), self.assertRaises(ValueError):
                model_schedule(z, np.array(tools), .36, .44)

    def test_duplicate_or_altered_event_reject(self):
        expected=dict(top_z='0.44',type='2',extruder='2',color='#181818',extra='',gcode='tool_change')
        tag='<layer '+ ' '.join(f'{k}="{v}"' for k,v in expected.items())+'/>'
        def document(content):
            return '<custom_gcodes_per_layer><plate>'+content+'<mode value="MultiAsSingle"/></plate></custom_gcodes_per_layer>'
        self.assertEqual(event_record(document(tag), expected)['layer'], expected)
        for content in [tag+tag, tag.replace('top_z="0.44"', 'top_z="0.52"'), tag+'<gcode/>']:
            with self.subTest(content=content), self.assertRaises(ValueError):
                event_record(document(content), expected)


if __name__ == '__main__':
    unittest.main()
