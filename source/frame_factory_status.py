#!/usr/bin/env python3
"""Compact current-index summary; not an artifact audit or quality approval."""
import argparse
import hashlib
import json
from pathlib import Path


def summarize(path, design_id=None):
    path = Path(path).resolve()
    raw = path.read_bytes()
    data = json.loads(raw)
    designs = data['designs']
    ids = [item['design_id'] for item in designs]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate design IDs; reconcile the authoritative index.')
    if design_id is not None and design_id not in ids:
        raise ValueError(f'Unknown design {design_id!r}; choose from: {", ".join(ids)}')
    rows = []
    for item in designs:
        if design_id is not None and item['design_id'] != design_id:
            continue
        row = {key: item[key] for key in (
            'design_id', 'revision', 'status', 'digital_factory_complete',
            'gain', 'remaining',
            'current_candidate', 'current_candidate_handoff',
            'current_development_front', 'current_development_front_scope',
            'current_development_back', 'current_development_native_packet',
            'current_native_film_mask', 'current_native_film_mask_scope',
            'current_bounded_mask_and_saved_expansion',
            'latest_underflower_architecture_evidence',
            'latest_affected_appearance_review', 'latest_historian_review',
            'latest_manufacturing_review',
            'latest_unadopted_development_trial',
            'current_digital_handoff', 'digital_factory_audit',
        ) if key in item}
        # The older alias is retained in the index for chronology. It must not
        # override the explicitly authoritative state after a new revision.
        state_key = ('authoritative_current_state'
                     if item.get('authoritative_current_state')
                     else 'current_artifact_state')
        if item.get(state_key):
            row['current_artifact_state'] = item[state_key]
            row['current_artifact_state_index_field'] = state_key
        if item.get('handoff'):
            historical = (item.get('handoff_is_historical_baseline_only') is True
                          or item.get('digital_factory_complete') is not True)
            row['historical_handoff' if historical else 'handoff'] = item['handoff']
            if historical:
                row['historical_handoff_scope'] = (
                    'Retained earlier evidence; does not approve the current candidate.')
        rows.append(row)
    return {
        'scope': __doc__,
        'index': {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()},
        'updated_utc': data.get('updated_at', data.get('updated_utc')),
        'design_count': len(designs),
        'selected_design_count': len(rows),
        'index_declared_digital_packages': sum(
            item.get('digital_factory_complete') is True for item in designs),
        'index_declared_physical_pairs': data.get('physically_validated_current_pairs'),
        'designs': rows,
        'limits': 'Canonical controls and explicitly scoped development fields. Does not rehash referenced artifacts, '
                  'run their audits, infer missing approvals or dispatch a print.',
    }


def brief(summary):
    """Human-sized intake; the full report remains the artifact-binding authority."""
    lines = [
        f"{summary['index_declared_digital_packages']}/{summary['design_count']} digital packages; "
        f"{summary['index_declared_physical_pairs']} physically validated pairs.",
        f"Index SHA256: {summary['index']['sha256']}",
    ]
    for row in summary['designs']:
        trial = row.get('latest_unadopted_development_trial')
        state = ('digital package complete' if row.get('digital_factory_complete') is True
                 else 'unadopted trial: ' + trial['status'] if trial and trial.get('status')
                 else row.get('status', 'status missing'))
        lines.append(f"{row['design_id']}: {state}")
        if summary['selected_design_count'] == 1:
            # Completed deliveries supersede historical trial instructions.
            # Keep those records in the full index, but never route a resume
            # through their obsolete `next` action after adoption.
            if row.get('digital_factory_complete') is True:
                handoff = row.get('current_digital_handoff') or row.get('handoff')
                if isinstance(handoff, dict):
                    lines.append('  Current digital handoff:')
                    lines.extend(f"  {key}: {handoff[key]}" for key in ('path', 'sha256')
                                 if key in handoff)
                elif handoff:
                    lines.append(f'  Current digital handoff: {handoff}')
                else:
                    lines.append('  Current handoff missing; reconcile the index before resuming.')
                lines.append(f"  Remaining: {row.get('remaining', 'Inspect the current handoff for its scope and holds.')}")
                continue
            current = row.get('current_development_front', row.get('current_candidate', {}))
            if 'current_development_front' in row:
                lines.append('  Latest development front; canonical controls retained separately:')
            if isinstance(current, dict):
                lines.extend(f"  {key}: {current[key]}" for key in ('path', 'sha256')
                             if key in current)
            if trial:
                lines.append('  Primary artifact bindings above remain separate from this unadopted trial.')
                lines.append(f"  Trial finding: {trial.get('finding', 'Not recorded; inspect index.')}")
            lines.append(f"  Remaining: {(trial or {}).get('next', row.get('remaining', 'Not recorded; inspect index.'))}")
    lines.append('Index summary only; no artifact revalidation, print or publication approval.')
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index', required=True, type=Path)
    parser.add_argument('--design', help='Read only this exact current design, not every historical branch.')
    parser.add_argument('--brief', action='store_true',
                        help='Compact intake; add --design for its exact current artifact and blocker.')
    args = parser.parse_args()
    report = summarize(args.index, args.design)
    print(brief(report) if args.brief else json.dumps(report, indent=2, ensure_ascii=False))
