import ast,json,tempfile,unittest,math
from pathlib import Path
from frame_diagnostic_json import diagnostic_payload,write_diagnostic_json

class DiagnosticJSON(unittest.TestCase):
 def test_complete_mock_component_and_all_nonfinites_retained(self):
  x={'all_course_rows':[{'raw':{'source-minus-native':{'components':[{'bounds_mm':[float('inf'),float('-inf'),float('nan')],'faces':0,'volume_mm3':0.},{'bounds_mm':[1.,2.,3.,4.,5.,6.],'faces':12,'volume_mm3':1.}]}}}]}
  with self.assertRaises(ValueError):json.dumps(x,allow_nan=False)
  y=diagnostic_payload(x);json.dumps(y,allow_nan=False)
  self.assertEqual(len(y['all_course_rows'][0]['raw']['source-minus-native']['components']),2)
  self.assertEqual([z['json_pointer']for z in y['_nonfinite_diagnostic_scalars']],['/all_course_rows/0/raw/source-minus-native/components/0/bounds_mm/'+str(i)for i in range(3)])
  self.assertEqual([z['represented_value']for z in y['_nonfinite_diagnostic_scalars']],['inf','-inf','nan'])
  self.assertEqual(y['all_course_rows'][0]['raw']['source-minus-native']['components'][1],x['all_course_rows'][0]['raw']['source-minus-native']['components'][1])
  self.assertTrue(math.isinf(x['all_course_rows'][0]['raw']['source-minus-native']['components'][0]['bounds_mm'][0]))
 def test_finite_content_and_signed_zero_unchanged(self):
  x={'a':[0.,-0.,1e-30,-7.2],'label':'not a pass','nested':{'a/b~c':True}}
  y=diagnostic_payload(x);self.assertEqual({k:y[k]for k in x},x);self.assertEqual(math.copysign(1,y['a'][1]),-1);self.assertEqual(y['_nonfinite_diagnostic_scalars'],[])
 def test_json_pointer_escapes_and_reserved_keys(self):
  self.assertEqual(diagnostic_payload({'a/b~c':float('inf')})['_nonfinite_diagnostic_scalars'][0]['json_pointer'],'/a~1b~0c')
  with self.assertRaises(ValueError):diagnostic_payload({'_nonfinite_diagnostic_scalars':[]})
 def test_full_batch_snapshot_survives_subsequent_writer_failure(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'raw.json';x={'measurements':[{'components':[{'bounds_mm':[float('inf')]}]}],'shared':{'all_course_ids':[0,1]}}
   write_diagnostic_json(p,x)
   with self.assertRaises(ValueError):json.dumps(x,allow_nan=False)
   y=json.loads(p.read_text());self.assertEqual(len(y['measurements']),1);self.assertEqual(y['shared'],x['shared']);self.assertEqual(len(y['_nonfinite_diagnostic_scalars']),1)
 def test_all_measurement_functions_ast_identical_to_frozen_v1(self):
  R=Path(__file__).resolve().parent
  old=ast.parse((R/'frame_native_feature_courses.py').read_text());new=ast.parse((R/'frame_native_feature_courses_v2.py').read_text())
  functions=lambda tree:{n.name:ast.dump(n,include_attributes=False)for n in tree.body if isinstance(n,ast.FunctionDef)}
  a,b=functions(old),functions(new);self.assertEqual(set(a),set(b))
  for name in a:
   if name!='run':self.assertEqual(a[name],b[name],name)

if __name__=='__main__':unittest.main()
