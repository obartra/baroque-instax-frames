#!/usr/bin/env python3
"""Read one complete normal mesh with one explicit native height-color event.

Reuses the existing strict single-part decoder without weakening its one-tool
entry point. This separate policy checks the two-tool model chronology. It does
not approve morphology, native anchorage, mechanical fit or physical output.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import xml.etree.ElementTree as ET
import numpy as np
import frame_native_single_part_readback as single


def require(ok, message):
    if not ok:
        raise ValueError(message)


def model_schedule(z, tool, gray_last, black_first):
    z, tool = np.asarray(z), np.asarray(tool)
    require(z.ndim == tool.ndim == 1 and len(z) == len(tool) and len(z) > 1,
            'Nonempty corresponding model Z/tool vectors required.')
    require(np.isfinite(z).all() and np.all(z > 0) and np.all(np.diff(z) >= 0),
            'Finite positive ordered model courses required.')
    require(np.issubdtype(tool.dtype, np.integer) and set(tool) == {0, 1},
            'Exactly Gray tool0 and Black tool1 required.')
    require(np.isfinite([gray_last, black_first]).all() and 0 < gray_last < black_first,
            'Explicit finite ordered Gray/Black courses required.')
    # These are exact native decimal TOP values, not a physical tolerance.
    require(float(z[tool == 0].max()) == gray_last and float(z[tool == 1].min()) == black_first,
            'Observed material boundary differs from the frozen course policy.')
    require(np.all(tool[z <= gray_last] == 0) and np.all(tool[z >= black_first] == 1)
            and not np.any((z > gray_last) & (z < black_first)),
            'Mixed or intervening model material course.')
    require(np.count_nonzero(np.diff(tool)) == 1, 'Extra model tool transitions.')
    return {str(t): [float(z[tool == t].min()), float(z[tool == t].max())]
            for t in (0, 1)}


def event_record(data, expected):
    root = ET.fromstring(data)
    plates = root.findall('plate')
    require(root.tag == 'custom_gcodes_per_layer' and len(plates) == 1,
            'One explicit native event plate required.')
    plate = plates[0]
    require(all(x.tag in ('plate_info', 'layer', 'mode') for x in plate),
            'Unknown height-event command.')
    layers, modes = plate.findall('layer'), plate.findall('mode')
    require(len(layers) == 1 and dict(layers[0].attrib) == expected,
            'Unexpected number or content of native height events.')
    require(len(modes) == 1 and modes[0].attrib == {'value': 'MultiAsSingle'},
            'Native MultiAsSingle mode required.')
    return dict(layer=dict(layers[0].attrib), mode=dict(modes[0].attrib))


def readback(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    require(not output.exists(), 'Preserve previous evidence.')
    k = json.loads(config.read_text())
    require(k['schema'] == 'frame-native-single-height-readback/v1'
            and k['diagnostic_only'] is True, 'Explicit bounded diagnostic schema required.')
    files = {name: single.bound(config.parent, k[name])
             for name in ('project', 'sliced', 'gcode', 'paths', 'parse_audit', 'source')}
    audit = json.loads(files['parse_audit'].read_text())
    for name, key in [('project', 'project_sha256'), ('sliced', 'sliced_sha256'), ('gcode', 'gcode_sha256')]:
        require(single.digest(files[name]) == audit[key], 'Stale parser binding: ' + name)
    with np.load(files['source'], allow_pickle=False) as a:
        v, f = a['vertices'].copy(), a['faces'].copy()
    single.validate_arrays(v, f)
    spec = k['part']
    require(spec.get('source_mesh') == k['source'],
            'Part/source bindings must identify the same exact mesh.')
    require(spec['extruder'] == 1 and spec['filament_type'] == 'PLA',
            'One initial Gray PLA normal resource required.')
    rows, settings, events = [], [], []
    for stage, name in [('editable', 'project'), ('sliced', 'sliced')]:
        row, cfg, embedded, members = single.decode(files[name], spec, (v, f), stage,
                                                    k['serialization_abs_limit_mm'])
        require(not members if stage == 'editable' else
                len(members) == 1 and embedded == files['gcode'].read_bytes(),
                'Unexpected or different embedded G-code.')
        for key, value in k['required_settings'].items():
            require(cfg.get(key) == value, stage + ': unexpected setting ' + key)
        rows.append(row)
        settings.append(cfg)
        with ZipFile(files[name]) as z:
            events.append(dict(stage=stage, **event_record(
                z.read('Metadata/custom_gcode_per_layer.xml'), k['expected_event'])))
    with np.load(files['paths'], allow_pickle=False) as a:
        z, tool, role = a['z'], a['tool'], a['role']
        ranges = model_schedule(z, tool, k['gray_last_top_mm'], k['black_first_top_mm'])
        counts = {str(t): int(np.count_nonzero(tool == t)) for t in (0, 1)}
        require(counts == audit['tools'] and ranges == audit['tool_model_z_ranges'],
                'Bound actual paths differ from parser tool evidence.')
        require(sum(audit['roles'].values()) == len(z), 'Model role counts differ.')
        require(not any('support' in str(r).lower() or 'tower' in str(r).lower() for r in set(role)),
                'Support or tower model role present.')
    bad_heat = []
    for item in audit['heat_commands']:
        command = item['command']
        values = [float(s[1:]) for s in command[1:] if s.startswith('S')]
        allowed = k['allowed_nozzle_temperatures_c'] if command[0] in ('M104', 'M109') else (
            k['allowed_bed_temperatures_c'] if command[0] in ('M140', 'M190') else None)
        if allowed is not None and values and values[0] not in allowed:
            bad_heat.append(item)
    require(not bad_heat, 'Unexpected actual nozzle or bed heating command.')
    report = dict(status='BOUNDED_SINGLE_NORMAL_HEIGHT_SOURCE_READBACK_NOT_APPROVAL',
                  producer=single.bind(__file__), strict_decoder=single.bind(single.__file__),
                  config=single.bind(config), inputs={n: single.bind(p) for n, p in files.items()},
                  parts=rows, events=events, model_tool_counts=counts, model_tool_ranges=ranges,
                  one_model_tool_transition=True, no_support_tower_model_roles=True,
                  heat_allowed_values_verified=True, editable_settings=settings[0],
                  sliced_settings_differences={key: [settings[0].get(key), settings[1].get(key)]
                      for key in settings[0].keys() | settings[1].keys()
                      if settings[0].get(key) != settings[1].get(key)},
                  limits=['No equivalence to retired material partitions is asserted.',
                          'All collapsed source faces remain inventoried for separate semantic review.',
                          'Nominal source/material chronology is not anchorage, fit, fine-feature, physical or print approval.'],
                  print_authorized=False, publication_authorized=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    return single.bind(output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(readback(args.config, args.output), indent=2))
