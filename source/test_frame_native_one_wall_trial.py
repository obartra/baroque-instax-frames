import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import frame_native_one_wall_trial as trial


class OneWallTrial(unittest.TestCase):
    def test_other_overrides_never_reach_runner(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'config.json'
            for overrides in ({'wall_loops': '2'}, {'wall_loops': '1', 'nozzle_temperature': '300'}, {'wall_loops': 1}):
                p.write_text(json.dumps({'overrides': overrides}))
                with patch.object(trial.base, 'run') as child:
                    with self.assertRaisesRegex(ValueError, 'only wall_loops=1'):
                        trial.run(p, Path(td) / 'output')
                    child.assert_not_called()

    def test_allowed_scope_restored_after_native_failure(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'config.json'
            p.write_text(json.dumps({'overrides': {'wall_loops': '1'}}))
            original = trial.base.ALLOWED
            def fail(*args):
                self.assertIn('wall_loops', trial.base.ALLOWED)
                raise RuntimeError('retained native failure')
            with patch.object(trial.base, 'run', side_effect=fail):
                with self.assertRaisesRegex(RuntimeError, 'retained native failure'):
                    trial.run(p, Path(td) / 'output')
            self.assertIs(trial.base.ALLOWED, original)


if __name__ == '__main__':
    unittest.main()
