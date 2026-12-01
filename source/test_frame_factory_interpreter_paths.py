"""Recipes must launch the selected venv, including its private packages."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import venv

from frame_factory import digest, load, stage_contract
from frame_factory_native_recipe import prepare as native, prepare_trial
from frame_factory_optical_recipe import prepare as optical
from frame_factory_source_probe_recipe import prepare as probe


class InterpreterSelection(unittest.TestCase):
    def test_compilers_keep_symlinked_venv_launch_context(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env = root / 'selected-env'
            venv.EnvBuilder(with_pip=False, symlinks=True).create(env)
            executable = env / 'bin/python'
            self.assertTrue(executable.is_symlink(), 'Control needs a symlinked venv.')
            site = Path(subprocess.check_output(
                [str(executable), '-c', 'import sysconfig; print(sysconfig.get_path("purelib"))'],
                text=True).strip())
            (site / 'frame_venv_only_control.py').write_text('VALUE = 73\n')
            fixture = root / 'bound-input'; fixture.write_bytes(b'compiler binding fixture')
            binding = {'path': fixture.name, 'sha256': digest(fixture)}
            keys = ('project', 'sliced', 'gcode', 'base_project', 'slicer',
                    'front', 'back', 'paths', 'parse_audit', 'parse_record', 'source_mesh')
            config = root / 'config.json'
            config.write_text(json.dumps({'design_id': 'venv-context-control',
                                          **{key: binding for key in keys}}))
            for name, compile_recipe in [('native', native), ('trial', prepare_trial),
                                         ('optical', optical), ('probe', probe)]:
                with self.subTest(compiler=name):
                    recipe = Path(compile_recipe(config, root / name, executable)['recipe'])
                    data = load(recipe)
                    contract = stage_contract(recipe, data['stages'][0]['id'])
                    self.assertEqual(contract['execution_policy']['execution_scope'], 'diagnostic')
                    self.assertFalse(contract['execution_policy']['production_master_intake_checked'])
                    self.assertFalse(contract['execution_policy']['approval_granted'])
                    # Execute the compiler's selected interpreter. Package lookup,
                    # rather than a string assertion, detects the original failure.
                    argv0 = load(recipe)['stages'][0]['argv'][0]
                    result = subprocess.run([argv0, '-c',
                        'import json, sys, frame_venv_only_control as m; '
                        'print(json.dumps([sys.prefix, m.VALUE]))'],
                        capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    prefix, value = json.loads(result.stdout)
                    self.assertEqual(Path(prefix).resolve(), env.resolve())
                    self.assertEqual(value, 73)


if __name__ == '__main__':
    unittest.main()
