#!/usr/bin/env python3
"""Compile reference-bound historical or original-design briefs by style.

This records draft requests. It neither researches the objects nor creates
images, operates Meshy, establishes reproduction fidelity, or approves a frame.
"""
import json
from pathlib import Path

from frame_factory import CLAIMS, MASTER_METHODS, bound, digest, load, save

FORMS = {'flower', 'foliage', 'scroll', 'shell', 'architectural',
         'geometric', 'figurative', 'other'}
EVIDENCE = {'observed', 'inferred', 'modern_adaptation'}


def reference_bindings(stage1, base):
    """Common identity/hash checks for drafting and the production intake."""
    claim = stage1.get('claim', 'period_inspired')
    if claim not in CLAIMS:
        raise ValueError('Unsupported claim.')
    historical = claim != 'original_design'
    refs = []
    references = stage1.get('references', [])
    if not isinstance(references, list):
        raise ValueError('References must be explicit object records.')
    for item in references:
        if not isinstance(item, dict) or not isinstance(item.get('image'), dict):
            raise ValueError('Reference requires an object record and image binding.')
        required = ('institution', 'object_id', 'date', 'url', 'inspected_detail', 'image') if historical else (
            'id', 'creator', 'object_id', 'date', 'url', 'inspected_detail', 'image')
        for key in required:
            if not item.get(key):
                raise ValueError('Reference missing ' + key)
        refs.append({**item, 'id': item.get('id', item['object_id']),
                     'image': bound(base, item['image'])})
    owner = 'institution' if historical else 'creator'
    if len({(x[owner], x['object_id']) for x in refs}) < 2:
        kind = 'institutional objects/designs' if historical else 'inspected design references'
        raise ValueError('Supply two distinct ' + kind + ' before concept prompts or master intake.')
    if len({x['id'] for x in refs}) != len(refs):
        raise ValueError('Reference IDs must be unique; use an explicit alias if needed.')
    return refs


def validate_stage1(s, base):
    """Validate the shared brief schema and claim bindings without writing files.

    This checks declared records and image identities, not their visual truth,
    historical attribution, reviewer qualification or master quality.
    """
    if not isinstance(s, dict):
        raise ValueError('Stage1 must be an explicit style brief object.')
    claim = s.get('claim', 'period_inspired')
    method = s.get('master_method', 'meshy')
    if claim not in CLAIMS or method not in MASTER_METHODS:
        raise ValueError('Unsupported claim or master method.')
    historical = claim != 'original_design'
    refs = reference_bindings(s, base)
    refids = {x['id'] for x in refs}
    required = ('style', 'region', 'date_range', 'architecture') if historical else (
        'style', 'design_intent', 'architecture')
    if not all(isinstance(s.get(k), str) and s[k].strip() for k in required):
        raise ValueError('Set style, architecture and named features, plus ' +
                         ('region and date range.' if historical else 'explicit original design_intent.'))
    features = s.get('features')
    if not isinstance(features, list) or not features:
        raise ValueError('Features must be a nonempty list of explicit reference-bound records.')
    ids = set()
    for f in features:
        if not isinstance(f, dict) or not all(isinstance(f.get(key), str) and f[key].strip() for key in
                ('id', 'description', 'form', 'evidence_kind', 'reverse_description')):
            raise ValueError('Each feature needs id, description, form, reference_ids, evidence_kind, reverse_description and morphology.')
        evidence = EVIDENCE if historical else EVIDENCE | {'original_design_choice'}
        if (f['id'] in ids or f['form'] not in FORMS or f['evidence_kind'] not in evidence or
                not isinstance(f.get('reference_ids'), list) or
                not all(isinstance(x, str) and x.strip() for x in f['reference_ids']) or
                not set(f['reference_ids']).issubset(refids) or
                type(f.get('inward_overlap')) is not bool):
            raise ValueError('Invalid feature ID/form/evidence/reference/overlap binding.')
        if f['evidence_kind'] == 'original_design_choice':
            if not isinstance(f.get('rationale'), str) or not f['rationale'].strip():
                raise ValueError('An original design choice needs an explicit rationale.')
        elif not f['reference_ids']:
            raise ValueError('Observed, inferred and adapted features need reference bindings.')
        ids.add(f['id'])
        if not isinstance(f.get('morphology'), dict) or not all(
                isinstance(f['morphology'].get(key), str) and f['morphology'][key].strip()
                for key in ('front_surface', 'edge_section', 'root_or_joint')):
            raise ValueError('Declare each feature morphology: front_surface, edge_section and root_or_joint.')
    if claim == 'identified_object_reproduction':
        primary = s.get('primary_reference_id')
        if not isinstance(primary, str) or primary not in refids or 'adaptations' not in s:
            raise ValueError('An identified-object reproduction needs its primary reference and explicit adaptations.')
        if not isinstance(s['adaptations'], list) or any(
                not isinstance(item, str) or not item.strip() for item in s['adaptations']):
            raise ValueError('Reproduction adaptations must be an explicit list of nonempty descriptions; [] means none.')
        if any(f['evidence_kind'] == 'observed' and primary not in f['reference_ids'] for f in features):
            raise ValueError('Observed reproduction features must bind the primary object; label additions as adaptations.')
    return {'claim': claim, 'master_method': method, 'historical': historical,
            'references': refs, 'features': features}


def composition_layout(stage1, base, features):
    """Bind declared layout inputs, not their visual/geometric truth.

    Missing layout permits concept drafting; it blocks a new master brief.
    This does not rewrite or revoke earlier exact master approvals.
    """
    item = stage1.get('composition_layout')
    if item is None:
        return None
    descriptions = ('coordinate_registration', 'sight_edge', 'mat_aperture',
                    'visible_outer_mat', 'mat_width_definition', 'photo_image_region')
    if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip() for k in descriptions):
        raise ValueError('Composition layout needs registered sight/mat/image descriptions and an explicit mat-width definition.')
    if not isinstance(item.get('registered_guide'), dict):
        raise ValueError('Composition layout requires an explicit registered-guide file binding.')
    guide = bound(base, item['registered_guide'])
    targets = item.get('overlap_targets')
    if not isinstance(targets, list):
        raise ValueError('Declare separate mat/photo overlap targets; [] is valid for no inward ornament.')
    known = {f['id']: f for f in features}
    seen = set()
    for target in targets:
        if (not isinstance(target, dict) or target.get('feature_id') not in known
                or target['feature_id'] in seen
                or type(target.get('mat_overlap')) is not bool
                or type(target.get('photo_overlap')) is not bool):
            raise ValueError('Invalid or duplicate composition feature overlap target.')
        fid = target['feature_id']; seen.add(fid)
        if (target['photo_overlap'] and not target['mat_overlap']) or (
                target['mat_overlap'] != known[fid]['inward_overlap']):
            raise ValueError('Mat/photo targets must agree with the declared inward-overlap feature contract.')
    if any(f['inward_overlap'] and f['id'] not in seen for f in features):
        raise ValueError('Every inward-overlap feature needs a separate mat/photo target.')
    return {**{k: item[k] for k in descriptions}, 'registered_guide': guide,
            'overlap_targets': targets,
            'scope': 'Bound declarations only; guide correspondence, composition and actual geometry require independent review.'}


def compile_prompts(path, out):
    path = Path(path).resolve(); out = Path(out).resolve()
    recipe = load(path); s = recipe['stage1']
    if out.exists():
        raise ValueError('Preserve earlier prompts; choose a new output revision.')
    validated = validate_stage1(s, path.parent)
    claim, method, historical = (validated[k] for k in ('claim', 'master_method', 'historical'))
    refs, features = validated['references'], validated['features']
    layout = composition_layout(s, path.parent, features)
    layout_status = 'LAYOUT_DECLARED_NOT_VISUALLY_VERIFIED' if layout else 'BLOCKED_LAYOUT_UNRESOLVED'
    layout_input = ('Registered composition declarations (inspect against the actual guide):\n'
                    + json.dumps(layout, ensure_ascii=False, indent=2) + '\n') if layout else (
                    'COMPOSITION UNRESOLVED: develop a registered sight/mat/photo guide and explicit overlap targets. '
                    'This concept draft does not authorize a new master generation.\n')
    owner = 'institution' if historical else 'creator'
    if claim == 'period_inspired':
        identity = (f"a modern miniature inspired by {s['style']}, {s['region']}, {s['date_range']}. "
                    'A composite/adaptation, not an authenticated antique or a reproduction of one object')
    elif claim == 'identified_object_reproduction':
        primary = s.get('primary_reference_id')
        identity = (f"a proposed miniature reproduction of identified reference {primary}, "
                    f"with these declared modern adaptations: {json.dumps(s['adaptations'], ensure_ascii=False)}. "
                    'It is not an authenticated antique; fidelity remains for independent review')
    else:
        identity = (f"an original modern design in the requested design language: {s['style']}. "
                    f"Design intent: {s['design_intent']}. "
                    'References inform explicitly mapped design decisions; no historical attribution, '
                    'antique authenticity or reproduction of an identified object is claimed')
    reftext = '\n'.join(f"- {x['id']}: {x[owner]} {x['object_id']} ({x['date']}): {x['inspected_detail']}" for x in refs)
    targets = json.dumps(features, ensure_ascii=False, indent=2)
    overlapping = [f['id'] for f in features if f['inward_overlap']]
    overlap_text = (f"Only these specified features intentionally project inward over the future mat: {overlapping}. "
                    if overlapping else 'Do not invent inward ornament overlaps. ')
    layout_text = (
        'Resolve the carved sight edge, future mat opening and actual installed photograph as separate boundaries in a registered placement guide before a paid master. '
        'Mat overlap does not establish actual-photo overlap; use only the feature contract\'s explicit image-occlusion targets and measure the generated result. '
        'For an oval layout, specify the true aperture shape independently from the irregular carving and distinguish constant normal mat width from an accepted visual approximation. '
        'The guide is a layout target, not a guarantee of generated CAD dimensions or geometry to include in the sculptural master. ')
    common = (f"Architecture: {s['architecture']}. Preserve documented sight-edge, hierarchy, quiet ground, complete forms and named voids. "
              'Observed details, inferred hidden construction, original choices and modern adaptations must remain distinct. '
              + overlap_text + layout_text +
              'Resolve each declared front surface, edge section, root/joint and reverse exactly as specified. '
              'Do not infer unlisted anatomy, depth, reverse shape or overlap from a motif or style name. '
              'Flat relief and rear stock are permitted where specified; do not invent additional ornament. '
              'Do not flatten, crop, repeat-stamp or inflate motifs to force printability, or substitute extruded silhouettes for sculpted forms. ')
    concept = (f"Create ONE complete straight-on concept for {recipe['design_id']}, {identity}.\n"
               f"Inspected references:\n{reftext}\nReference-bound feature contract:\n{targets}\n" + layout_input + common +
               'Entire object visible at true proportions, neutral untextured clay, readable light, plain contrasting background through an open picture aperture. '
               'No photo, mat, glass, back, hardware, stand, labels or dimension text. This is a proposed concept, not measured fit or printable geometry.\n')
    meshy = (f"Create exactly ONE separate untextured sculptural master for {recipe['design_id']} from the reviewed attached concept.\n"
             f"Identity: {identity}.\nFeature contract:\n{targets}\n" + layout_input + common +
             'Keep a real open picture aperture. Do not generate a mat, photo, glass, back, hardware, stand or arbitrary outside apron. '
             'The coherent functional rear is engineered locally. Preserve the reviewed sculptural shape and complete forms.\n')
    meshy_operator = (
        'OPERATOR CHECKLIST — not a model-generation prompt.\n'
        'Use the reviewed concept/master bindings and the actual supported Meshy route. '
        'Do not submit or spend on a BLOCKED_LAYOUT_UNRESOLVED master brief. Bind and inspect the composition guide and its sight/mat/photo targets first. '
        'For an image-only operation, submit the reviewed image; do not claim this text brief or extra views conditioned the model. '
        'If the operation accepts text, record the exact geometry brief actually submitted. '
        'Before a paid action, read the current authorization and shared credit ledger, inspect the actual model/resolution, '
        'consumed images and full quote, then reserve that quote using the budget tool. '
        'Proceed within existing authorization; ask only if a new charge exceeds it or required information is missing. '
        'Use textures OFF and low-poly OFF unless the resolved brief says otherwise. '
        'Save the actual submitted payload, task ID, settings, charged credits and untouched downloaded output. '
        'A draft prompt is not evidence of submission, and attached views are not evidence they were consumed. '
        'Separately generated angles are not verified rotations. No unbudgeted extra repairs, textures or retries. '
        'No print or publication dispatch is authorized by this checklist.\n')
    direct = (f"Construct ONE separate parametric master for {recipe['design_id']}.\n"
              f"Identity: {identity}.\nInspected references:\n{reftext}\nFeature contract:\n{targets}\n" + layout_input + common +
              'Use explicit editable profiles, dimensions and transforms; preserve a real open picture aperture. '
              'Do not silently derive dimensions from a perspective reference or rescale the working hardware. '
              'Record every unresolved dimension before modeling. The mat, uncut-photo room, matching back, '
              'hardware, support-free underside and material partition belong to the separately resolved manufacturing stage. '
              'No Meshy task or credit spending is part of this route. Render actual triangles for whole-object and detail review. '
              'This brief is not generated CAD, measured fit, reviewer approval or print authorization.\n')
    out.mkdir(parents=True)
    (out / 'CONCEPT-PROMPT.txt').write_text(concept)
    stem = 'MESHY-PROMPT' if method == 'meshy' else 'DIRECT-CAD-BRIEF'
    master_name = stem + ('.txt' if layout else '-BLOCKED.txt')
    block = '' if layout else 'BLOCKED_LAYOUT_UNRESOLVED — planning draft only; do not submit or execute a master.\n'
    (out / master_name).write_text(block + (meshy if method == 'meshy' else direct))
    if method == 'meshy':
        (out / 'MESHY-OPERATOR-CHECKLIST.txt').write_text(meshy_operator)
    save(out / 'PROMPT-INPUTS.json', {'recipe_sha256': digest(path), 'references': refs,
        'features': features, 'claim': claim, 'master_method': method,
        'composition_layout': layout, 'layout_status': layout_status,
        'compiler_sha256': digest(__file__),
        'factory_helper_sha256': digest(Path(__file__).with_name('frame_factory.py')),
        'status': 'DRAFT_NOT_SUBMITTED_NOT_REVIEWED', 'paid_action': False,
        'concept_prompt_sha256': digest(out / 'CONCEPT-PROMPT.txt'),
        'master_brief': {'path': master_name, 'sha256': digest(out / master_name)},
        **({'meshy_prompt_sha256': digest(out / master_name),
            'meshy_operator_checklist': {'path': 'MESHY-OPERATOR-CHECKLIST.txt',
                'sha256': digest(out / 'MESHY-OPERATOR-CHECKLIST.txt')},
            'meshy_payload_scope': 'Draft geometry text only; actual route/consumed inputs must be recorded at submission.'}
           if method == 'meshy' else {})})
    return {'output': str(out), 'layout_status': layout_status,
            'status': ('PROMPTS_PREPARED_NOT_IMAGES_OR_APPROVAL' if layout else
                       'CONCEPT_DRAFT_PREPARED_MASTER_BLOCKED_LAYOUT_UNRESOLVED')}
