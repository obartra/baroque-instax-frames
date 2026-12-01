"""Install a bound finite-pose config guard, then run unchanged residual math."""
from pathlib import Path
import argparse
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_paired_subject_adapter_v1 as adapter
import frame_native_residual_command_positive_subset_v1 as frozen


def run(phase, path, out, inventory=None, projection=None):
    c = m.read(m.binding(path))
    m.require(c['execution_entry'] == m.binding(__file__), 'Changed residual subject entry')
    m.require(c['producer'] == m.binding(frozen.__file__), 'Changed residual calculation')
    subject = m.read(c['subject_contract'])
    front = m.read(c['base_FRONT_report'])
    front_contract = m.read(front['contract'])
    m.require(front_contract['subject_contract'] == c['subject_contract'],
              'Subject pose guard differs from actual selected FRONT')
    m.require(subject['front_config'] == c['config'] and
              subject['front_source_mesh'] == c['source'] and
              subject['front_commands'] == c['expected_commands'] and
              subject['front_groups'] == c['expected_groups'], 'Wrong subject inventory/config')
    guard = adapter.install_config_guard(subject)
    if phase == 'inventory':
        frozen.inventory(path, out)
    elif phase == 'project':
        frozen.project(path, m.binding(inventory), out)
    else:
        frozen.evaluate(path, m.binding(projection), out)
    report = m.read(m.binding(out / 'REPORT.json'))
    report['execution_entry'] = m.binding(__file__)
    report['finite_pose_config_guard'] = dict(subject_contract=c['subject_contract'],
                                              adapter=m.binding(adapter.__file__), proof=guard)
    m.atom(out / 'REPORT.json', report)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('phase', choices=['inventory', 'project', 'evaluate'])
    p.add_argument('--contract', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--inventory', type=Path)
    p.add_argument('--projection', type=Path)
    a = p.parse_args()
    run(a.phase, a.contract.resolve(), a.output.resolve(), a.inventory, a.projection)
