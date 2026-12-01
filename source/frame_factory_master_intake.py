#!/usr/bin/env python3
"""Verify a selected concept/master handoff; never create a quality approval.

The runner can require this contract for production stages. Diagnostic stages
remain possible without it, but cannot claim that the master was approved.
Actual image/mesh quality and reviewer qualification remain external judgments.
"""
from pathlib import Path

from frame_factory import CLAIMS, bound, canonical, load
from frame_style_prompts import validate_stage1


def validate_intake(recipe_path, recipe=None):
    recipe_path = Path(recipe_path).resolve()
    recipe = load(recipe_path) if recipe is None else recipe
    base = recipe_path.parent
    record = recipe.get('master_intake')
    if not isinstance(record, dict):
        raise ValueError('Production stage requires an explicit reviewed master intake.')
    intake_file = bound(base, record)
    path = Path(intake_file['path'])
    k = load(path)
    if not isinstance(k, dict) or k.get('schema') != 'frame-reviewed-master-intake/v1':
        raise ValueError('Unsupported master intake schema.')
    claim = recipe['stage1'].get('claim', 'period_inspired')
    if claim not in CLAIMS or k.get('claim') != claim:
        raise ValueError('Master intake claim differs from the style brief.')
    if k.get('design_id') != recipe.get('design_id'):
        raise ValueError('Master intake belongs to another design.')
    brief = canonical(recipe['stage1'])
    if k.get('style_brief_sha256') != brief:
        raise ValueError('Style brief changed after master intake.')
    validated_brief = validate_stage1(recipe['stage1'], base)
    references = validated_brief['references']
    author = k.get('artifact_author_id')
    if not isinstance(author, str) or not author.strip():
        raise ValueError('Declare the concept/master author identity.')
    author = author.strip()
    files = [intake_file]
    subjects = {'style_brief': brief}
    for key in ('concept', 'master', 'feature_contract'):
        item = bound(path.parent, k[key])
        files.append(item)
        subjects[key] = item['sha256']
    if not isinstance(recipe.get('source'), dict):
        raise ValueError('Declare the actual recipe source master.')
    source = bound(base, recipe['source'])
    if source != files[2]:
        raise ValueError('Selected master is not the actual recipe source.')
    concepts = recipe['stage1'].get('concept_images', [])
    if not isinstance(concepts, list) or not concepts:
        raise ValueError('Declare the selected concept in the style brief.')
    selected = files[1]
    if selected not in [bound(base, x) for x in concepts]:
        raise ValueError('Selected concept is not in the frozen style brief.')
    features = load(files[3]['path'])
    if (not isinstance(features, dict) or features.get('features') != validated_brief['features']):
        raise ValueError('Master feature contract differs from the style brief.')
    for key in ('print_authorized', 'publication_authorized'):
        if k.get(key) is not False:
            raise ValueError('Master intake must not grant dispatch authority.')
    style_role = 'design_expert' if claim == 'original_design' else 'historian'
    reviews = k.get('reviews', {})
    if not isinstance(reviews, dict) or set(reviews) != {style_role, 'sculpture'}:
        raise ValueError('Require claim-appropriate style and sculpture reviews.')
    identities = set()
    for role in (style_role, 'sculpture'):
        item = bound(path.parent, reviews[role])
        files.append(item)
        r = load(item['path'])
        if not isinstance(r, dict):
            raise ValueError('Master review must be a JSON object.')
        reviewer = r.get('reviewer_id')
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError('Master reviewers must be distinct from its author and each other.')
        reviewer = reviewer.strip()
        if reviewer == author or reviewer in identities:
            raise ValueError('Master reviewers must be distinct from its author and each other.')
        identities.add(reviewer)
        if (r.get('design_id') != recipe['design_id'] or r.get('claim') != claim
                or r.get('role') != role or r.get('criterion') != 'concept_and_sculptural_master'
                or r.get('decision') != 'PASS' or r.get('blockers') != []
                or r.get('subjects') != subjects):
            raise ValueError('Master review is incomplete, stale or scoped to different subjects: ' + role)
        # A PASS string without located observations is not the intake contract.
        observations = r.get('observations')
        if (not isinstance(observations, list) or not observations or
                not all(isinstance(x, dict) and all(isinstance(x.get(n), str) and x[n].strip()
                        for n in ('observation', 'comparison', 'reasoning')) for x in observations)
                or not isinstance(r.get('counterexample_search'), str)
                or not r['counterexample_search'].strip()):
            raise ValueError('Master review needs located observation/comparison/reasoning and counterexample search.')
        evidence = r.get('evidence')
        if not isinstance(evidence, list) or not evidence:
            raise ValueError('Master review needs actual hash-bound evidence.')
        files.extend(bound(Path(item['path']).parent, e) for e in evidence)
    files.extend(r['image'] for r in references)
    return {
        'status': 'MASTER_INTAKE_EVIDENCE_COMPLETE_NOT_QUALITY_APPROVAL',
        'design_id': recipe['design_id'], 'claim': claim,
        'subjects': subjects, 'verified_files': files,
        'scope': 'Identity, current review scope and completeness only. Does not inspect image/mesh quality, '
                 'verify reviewer calibration or establish manufactured/physical fidelity.',
        'print_authorized': False, 'publication_authorized': False,
    }
