import copy, hashlib, json, tempfile, unittest
from pathlib import Path
import numpy as np
from manifold3d import Manifold
from frame_native_source_probe import observations

class NativeSourceProbeTests(unittest.TestCase):
    def extra_material(self,root,k,solid):
        mesh=solid.to_mesh64();p=root/'additional-material.npz'
        np.savez_compressed(p,vertices=np.asarray(mesh.vert_properties)[:,:3],faces=np.asarray(mesh.tri_verts))
        k['additional_source_meshes']=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}]
        return p

    def fixture(self,root,back_offset=0):
        def write(name,value):
            p=root/name;p.write_text(json.dumps(value));return p
        bind=lambda p:{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        project=root/'project.3mf';project.write_bytes(b'fixture project')
        sliced=root/'sliced.3mf';sliced.write_bytes(b'fixture sliced')
        gcode=root/'plate.gcode';gcode.write_text('G1 X16 Y25 E1\nG1 X11.5 Y20.5 E2\nG1 X10.5 Y20.5 E3\n')
        paths=root/'paths.npz';np.savez_compressed(paths,points=np.array([[15,25],[16,25],[10.5,20.5],[11.5,20.5],[11.5,20.5],[10.5,20.5]],float),offset=[0,2,4,6],line=[1,2,3],z=[.92,1,1],width=[.4,.4,.4],height=[.08,.08,.08],role=['Innerwall']*3)
        mesh=Manifold.cube([2,2,2]).translate([0,0,back_offset]).to_mesh64()
        source=root/'source.npz';np.savez_compressed(source,vertices=np.asarray(mesh.vert_properties)[:,:3],faces=np.asarray(mesh.tri_verts))
        audit=write('audit.json',{'project_sha256':bind(project)['sha256'],'sliced_sha256':bind(sliced)['sha256'],'gcode_sha256':bind(gcode)['sha256'],'embedded_gcode_equal':True})
        record=write('record.json',{'status':'COMPLETE','argv':['python','frame_native_parse.py','--project',str(project),'--sliced',str(sliced),'--gcode',str(gcode)],'outputs':[bind(paths),bind(audit)]})
        T=np.eye(4);T[:3,3]=[-10,-20,back_offset]
        k={**{name:bind(p)for name,p in [('paths',paths),('parse_audit',audit),('parse_record',record),('project',project),('sliced',sliced),('gcode',gcode),('source_mesh',source)]},'native_to_source_4x4':T.tolist(),'finite_ray_pitch_mm':.25,'bead_buffer_quad_segments':12,'source_crossing_numerical_epsilon_mm':1e-7,'targets':[{'id':'future-only','positive_line_range':[2,2]},{'id':'earlier-contact','positive_line_range':[3,3]}]}
        return k,write

    def test_source_solid_is_not_prior_material_and_future_does_not_anchor(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root)
            r=observations(write('config.json',k),root/'out.json');first,second=r['cases']
            self.assertEqual(first['contacts']['previous_layer']['target_overlap_mm2'],0)
            self.assertEqual(first['contacts']['strictly_earlier_same_height']['target_overlap_mm2'],0)
            self.assertGreater(first['contacts']['strictly_future_same_height']['target_overlap_mm2'],.4)
            self.assertGreater(second['contacts']['strictly_earlier_same_height']['target_overlap_mm2'],.4)
            self.assertTrue(all(x['source_contains_at_native_z'][0]['contains']is True for x in first['finite_centerline_source_rays']))
            self.assertIsNone(first['contacts']['strictly_earlier_same_height']['start_bead_gap_mm'])
            self.assertNotIn('PASS',r['status'])

    def test_back_z_transform_and_actual_source_void(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root,4.8)
            k['targets'][0]['source_probe_native_z_mm']=[.92,2.5]
            r=observations(write('config.json',k),root/'out.json')
            probes=r['cases'][0]['finite_centerline_source_rays']
            for sample in probes:
                self.assertAlmostEqual(sample['native_vertical_source_intervals_mm'][0][0],0)
                self.assertAlmostEqual(sample['native_vertical_source_intervals_mm'][0][1],2)
                self.assertEqual([q['contains']for q in sample['source_contains_at_native_z']],[True,False])

    def test_overlapping_normal_material_parts_are_union_not_xor(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root)
            self.extra_material(root,k,Manifold.cube([2,2,1]).translate([0,0,.5]))
            k['targets'][0]['source_probe_native_z_mm']=[.25,.5,.75,1.5,1.75,2.5]
            r=observations(write('config.json',k),root/'out.json')
            for sample in r['cases'][0]['finite_centerline_source_rays']:
                self.assertEqual([q['contains']for q in sample['source_contains_at_native_z']],[True,True,True,True,True,False])
                self.assertEqual(sample['native_vertical_source_intervals_mm'],[[0,2]])
                self.assertEqual(len(sample['material_members']),2)
                self.assertTrue(sample['interval_union_complete'])

    def test_union_preserves_cavity_except_exact_added_material(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root)
            solid=Manifold.cube([2,2,2])-Manifold.cube([.8,.8,.8]).translate([.6,.6,.6])
            mesh=solid.to_mesh64();source=Path(k['source_mesh']['path'])
            np.savez_compressed(source,vertices=np.asarray(mesh.vert_properties)[:,:3],faces=np.asarray(mesh.tri_verts))
            k['source_mesh']['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
            self.extra_material(root,k,Manifold.cube([.2,.2,.2]).translate([.9,.9,.9]))
            paths=Path(k['paths']['path']);a=dict(np.load(paths));a['points'][2:4]=[[10.95,20.95],[11.05,21.05]]
            np.savez_compressed(paths,**a);k['paths']['sha256']=hashlib.sha256(paths.read_bytes()).hexdigest()
            record=Path(k['parse_record']['path']);rd=json.loads(record.read_text());rd['outputs'][0]['sha256']=k['paths']['sha256']
            record.write_text(json.dumps(rd));k['parse_record']['sha256']=hashlib.sha256(record.read_bytes()).hexdigest()
            k['targets'][0]['source_probe_native_z_mm']=[.5,.8,.9,1,1.2,1.5]
            r=observations(write('config.json',k),root/'out.json')
            for sample in r['cases'][0]['finite_centerline_source_rays']:
                self.assertEqual([q['contains']for q in sample['source_contains_at_native_z']],[True,False,None,True,False,True])
                self.assertEqual(len(sample['native_vertical_source_intervals_mm']),3)

    def test_extra_material_invalid_hash_orientation_and_schema_fail_closed(self):
        for defect in ['hash','inverted','complex','string','schema','duplicate']:
            with self.subTest(defect=defect),tempfile.TemporaryDirectory()as td:
                root=Path(td);k,write=self.fixture(root)
                p=self.extra_material(root,k,Manifold.cube([1,1,1]))
                if defect=='hash':p.write_bytes(b'changed source')
                elif defect=='inverted':
                    a=dict(np.load(p));a['faces']=a['faces'][:,[0,2,1]];np.savez_compressed(p,**a)
                    k['additional_source_meshes'][0]['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
                elif defect in ['complex','string']:
                    a=dict(np.load(p));a['vertices']=a['vertices'].astype(complex)+.125j if defect=='complex'else a['vertices'].astype(str)
                    np.savez_compressed(p,**a);k['additional_source_meshes'][0]['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
                elif defect=='schema':k['additional_source_meshes']={}
                else:k['additional_source_meshes']=[k['source_mesh']]
                with self.assertRaises((ValueError,RuntimeError)):observations(write('config.json',k),root/'out.json')
                self.assertFalse((root/'out.json').exists())

    def test_source_at_print_top_does_not_imply_source_at_slice_midplane(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root)
            mesh=Manifold.cube([2,2,.1]).translate([0,0,.98]).to_mesh64()
            source=Path(k['source_mesh']['path'])
            np.savez_compressed(source,vertices=np.asarray(mesh.vert_properties)[:,:3],faces=np.asarray(mesh.tri_verts))
            k['source_mesh']['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
            # Previous logical top1.00, bottom.92: its geometric slice is.96.
            # The current target at1.08 has source at its own midpoint1.04,
            # yet no actual previous-layer material lies under that target.
            paths=Path(k['paths']['path']);arrays=dict(np.load(paths))
            arrays['z']=np.array([1,1.08,1.08]);np.savez_compressed(paths,**arrays)
            k['paths']['sha256']=hashlib.sha256(paths.read_bytes()).hexdigest()
            record=Path(k['parse_record']['path']);rj=json.loads(record.read_text())
            rj['outputs'][0]['sha256']=k['paths']['sha256'];record.write_text(json.dumps(rj))
            k['parse_record']['sha256']=hashlib.sha256(record.read_bytes()).hexdigest()
            k['targets'][0]['source_probe_native_z_mm']=[.96,1,1.04]
            r=observations(write('config.json',k),root/'out.json')
            self.assertAlmostEqual(r['cases'][0]['previous_logical_z_mm'],1)
            self.assertEqual(r['cases'][0]['contacts']['previous_layer']['target_overlap_mm2'],0)
            for sample in r['cases'][0]['finite_centerline_source_rays']:
                self.assertEqual([q['contains']for q in sample['source_contains_at_native_z']],[False,True,True])

    def test_side_edge_and_rotated_side_boundaries_are_unknown(self):
        for case in ['side','edge','rotated-side']:
            with self.subTest(case=case),tempfile.TemporaryDirectory()as td:
                root=Path(td);k,write=self.fixture(root)
                paths=Path(k['paths']['path']);a=dict(np.load(paths));source=Path(k['source_mesh']['path'])
                if case=='side':a['points'][2:4]=[[10,20.5],[10,21.5]]
                elif case=='edge':a['points'][2:4]=[[10,20],[10,21]]
                else:
                    c=2**-.5;rotation=np.array([[c,-c,0],[c,c,0],[0,0,1]])
                    mesh=dict(np.load(source));mesh['vertices']=mesh['vertices']@rotation.T
                    np.savez_compressed(source,**mesh)
                    a['points'][2:4]=[[10-.5*c,20+.5*c],[10-1.5*c,20+1.5*c]]
                    k['source_mesh']['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
                np.savez_compressed(paths,**a);k['paths']['sha256']=hashlib.sha256(paths.read_bytes()).hexdigest()
                record=Path(k['parse_record']['path']);d=json.loads(record.read_text())
                d['outputs'][0]['sha256']=k['paths']['sha256'];record.write_text(json.dumps(d))
                k['parse_record']['sha256']=hashlib.sha256(record.read_bytes()).hexdigest()
                r=observations(write('config.json',k),root/'out.json')
                self.assertTrue(all(q['contains']is None for sample in r['cases'][0]['finite_centerline_source_rays'] for q in sample['source_contains_at_native_z']))

    def test_inverted_source_and_fractional_faces_reject(self):
        for case in ['inverted','fractional']:
            with self.subTest(case=case),tempfile.TemporaryDirectory()as td:
                root=Path(td);k,write=self.fixture(root)
                p=Path(k['source_mesh']['path']);a=dict(np.load(p))
                if case=='inverted':a['faces']=a['faces'][:,[0,2,1]]
                else:a['faces']=a['faces'].astype(float)+.25
                np.savez_compressed(p,**a);k['source_mesh']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
                with self.assertRaises(ValueError):observations(write('config.json',k),root/'out.json')
                self.assertFalse((root/'out.json').exists())

    def test_proper_rotated_native_to_source_transform_preserves_interior(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root)
            k['native_to_source_4x4']=[[0,-1,0,21],[1,0,0,-10],[0,0,1,0],[0,0,0,1]]
            r=observations(write('config.json',k),root/'out.json')
            self.assertTrue(all(q['contains']is True for sample in r['cases'][0]['finite_centerline_source_rays'] for q in sample['source_contains_at_native_z']))

    def test_stale_parse_payload_or_native_invocation_rejected(self):
        for defect in ['paths','invocation']:
            with self.subTest(defect=defect),tempfile.TemporaryDirectory()as td:
                root=Path(td);k,write=self.fixture(root)
                if defect=='paths':
                    # Hash-bound but wrong arrays do not match the parse record.
                    q=root/'wrong.npz';q.write_bytes(b'not the recorded native arrays');k['paths']={'path':str(q),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()}
                else:
                    q=Path(k['parse_record']['path']);d=json.loads(q.read_text());d['argv'][-1]=str(root/'different.gcode');q.write_text(json.dumps(d));k['parse_record']['sha256']=hashlib.sha256(q.read_bytes()).hexdigest()
                with self.assertRaises(ValueError):observations(write('config.json',k),root/'out.json')
                self.assertFalse((root/'out.json').exists())

    def test_missing_target_and_invalid_transform_fail_before_output(self):
        for defect in ['missing','scaled','nan']:
            with self.subTest(defect=defect),tempfile.TemporaryDirectory()as td:
                root=Path(td);k,write=self.fixture(root)
                if defect=='missing':k['targets'][0]['positive_line_range']=[99,100]
                elif defect=='scaled':k['native_to_source_4x4'][0][0]=2
                else:k['native_to_source_4x4'][2][3]=float('nan')
                with self.assertRaises(ValueError):observations(write('config.json',k),root/'out.json')
                self.assertFalse((root/'out.json').exists())

if __name__=='__main__':unittest.main()
