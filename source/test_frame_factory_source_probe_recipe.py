"""Exercise actual finite observations, cache identity and retained failures."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from manifold3d import Manifold
import test_frame_native_source_probe as controls
from frame_factory import digest,load,run_stage
from frame_factory_source_probe_recipe import prepare


class SourceProbeFactory(unittest.TestCase):
    def fixture(self,root):
        k,write=controls.NativeSourceProbeTests().fixture(root)
        k['design_id']='fixture'
        for key in ('paths','parse_audit','parse_record','project','sliced','gcode','source_mesh'):
            k[key]['path']=Path(k[key]['path']).name
        return k,write

    def test_actual_diagnostic_freezes_producer_and_caches_without_approval(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root);config=write('config.json',k)
            recipe=Path(prepare(config,root/'run',Path(sys.executable))['recipe'])
            r=load(recipe);self.assertFalse(r['print_authorized'])
            stage=r['stages'][0]
            self.assertEqual(Path(stage['script']['path']).parent,recipe.parent/'executed')
            self.assertEqual(len(stage['inputs']),8)
            for key in ('paths','parse_audit','parse_record','project','sliced','gcode','source_mesh'):
                self.assertTrue(Path(load(recipe.parent/'SOURCE-PROBE-CONFIG.json')[key]['path']).is_absolute())
            self.assertEqual(run_stage(recipe,'source-native-probe')['status'],'COMPLETE')
            report=load(recipe.parent/'OBSERVATIONS.json')
            self.assertEqual(report['status'],'FINITE_DIAGNOSTIC_ONLY_NO_APPROVAL')
            self.assertEqual(report['cases'][0]['contacts']['previous_layer']['target_overlap_mm2'],0)
            self.assertFalse(report['print_authorized'])
            self.assertEqual(run_stage(recipe,'source-native-probe')['status'],'CACHE_HIT')
            before=digest(recipe.parent/'OBSERVATIONS.json')
            (root/'paths.npz').write_bytes((root/'paths.npz').read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'Stale'):run_stage(recipe,'source-native-probe')
            self.assertEqual(digest(recipe.parent/'OBSERVATIONS.json'),before)
            with self.assertRaisesRegex(ValueError,'Preserve existing'):prepare(config,recipe.parent,Path(sys.executable))

    def test_failed_source_control_is_not_a_successful_cached_stage(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root);source=root/'source.npz';a=dict(np.load(source))
            a['faces']=a['faces'][:,[0,2,1]];np.savez_compressed(source,**a);k['source_mesh']['sha256']=digest(source)
            recipe=Path(prepare(write('config.json',k),root/'run',Path(sys.executable))['recipe'])
            with self.assertRaisesRegex(ValueError,'Stage failed'):run_stage(recipe,'source-native-probe')
            self.assertFalse((recipe.parent/'OBSERVATIONS.json').exists())
            self.assertEqual(load(recipe.parent/'.factory-cache/source-native-probe.json')['status'],'FAILED')
            with self.assertRaisesRegex(ValueError,'Prior stage failed'):run_stage(recipe,'source-native-probe')

    def test_missing_binding_fails_before_creating_directory(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root);k['gcode']['sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'Stale'):prepare(write('config.json',k),root/'run',Path(sys.executable))
            self.assertFalse((root/'run').exists())

    def test_additional_material_is_executed_and_stale_input_cannot_hit_cache(self):
        with tempfile.TemporaryDirectory()as td:
            root=Path(td);k,write=self.fixture(root)
            extra=controls.NativeSourceProbeTests().extra_material(root,k,Manifold.cube([2,2,1]).translate([0,0,.5]))
            k['additional_source_meshes'][0]['path']=extra.name
            recipe=Path(prepare(write('config.json',k),root/'run',Path(sys.executable))['recipe'])
            self.assertEqual(len(load(recipe)['stages'][0]['inputs']),9)
            self.assertEqual(run_stage(recipe,'source-native-probe')['status'],'COMPLETE')
            report=load(recipe.parent/'OBSERVATIONS.json')
            self.assertTrue(all(sample['source_contains_at_native_z'][0]['contains']is True
                                for sample in report['cases'][0]['finite_centerline_source_rays']))
            self.assertEqual(len(report['inputs']['additional_source_meshes']),1)
            self.assertEqual(run_stage(recipe,'source-native-probe')['status'],'CACHE_HIT')
            before=digest(recipe.parent/'OBSERVATIONS.json');extra.write_bytes(extra.read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'Stale'):run_stage(recipe,'source-native-probe')
            self.assertEqual(digest(recipe.parent/'OBSERVATIONS.json'),before)
            with self.assertRaisesRegex(ValueError,'Stale'):prepare(root/'config.json',root/'other-run',Path(sys.executable))
            self.assertFalse((root/'other-run').exists())


if __name__=='__main__':unittest.main()
