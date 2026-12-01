#!/usr/bin/env python3
"""One strictly bounded two-wall -> one-wall native branch counterfactual.

Uses the unchanged process packaging adapter. It never starts a printer. This
separate wrapper preserves the older adapter bytes and their evidence hashes.
"""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import frame_native_process_trial as base


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    request = json.loads(config.read_text())
    if request.get('overrides') != {'wall_loops': '1'}:
        raise ValueError('Only the single two-to-one wall count is permitted')
    project = Path(request['base_project']['path'])
    if not project.is_absolute():
        project = config.parent / project
    if base.digest(project) != request['base_project']['sha256']:
        raise ValueError('Stale base project')
    with ZipFile(project) as archive:
        settings = json.loads(archive.read('Metadata/project_settings.config'))
    if settings.get('wall_loops') != '2':
        raise ValueError('Wall-count baseline must be two before any native run')
    # Scope this process's existing validation to this one extra policy. The
    # original adapter on disk is immutable and still validates every resource.
    base.ALLOWED = base.ALLOWED | {'wall_loops'}
    report = base.run(config, output)
    if report['setting_delta'] != {'wall_loops': ['2', '1']}:
        raise ValueError('Unexpected policy baseline or effective delta')
    report['wall_count_adapter'] = {
        'path': str(Path(__file__).resolve()),
        'sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    (output / 'PROCESS-TRIAL.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.output), indent=2))
