"""Bounded one-wall policy diagnostic using the unchanged native-process runner.

Keeps older runner/code hashes valid. This entry point allows only wall_loops=1;
it cannot change geometry, temperatures, materials or feature thresholds.
"""
import argparse
import json
from pathlib import Path

import frame_native_process_trial as base


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    data = json.loads(config.read_text())
    if data.get('overrides') != {'wall_loops': '1'}:
        raise ValueError('This bounded diagnostic permits only wall_loops=1.')
    # The allow-list belongs to this isolated CLI process. Restore it even if
    # the child fails; no shared helper file or prior recipe is changed.
    previous = base.ALLOWED
    try:
        base.ALLOWED = previous | {'wall_loops'}
        report = base.run(config, output)
    finally:
        base.ALLOWED = previous
    record = {'scope': __doc__, 'entry_point': {
        'path': str(Path(__file__).resolve()), 'sha256': base.digest(__file__)},
        'unchanged_runner': {'path': str(Path(base.__file__).resolve()),
                             'sha256': base.digest(base.__file__)},
        'process_report': {'path': str(output / 'PROCESS-TRIAL.json'),
                           'sha256': base.digest(output / 'PROCESS-TRIAL.json')},
        'print_authorized': False}
    (output / 'ONE-WALL-ENTRY-POINT.json').write_text(json.dumps(record, indent=2) + '\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    run(a.config, a.output)
