#!/usr/bin/env python3
"""Check/promote exact reviewed display files, changing only catalog view hashes.

This does not render, upload, print, change source geometry, or modify animation.
Use --promote only after the root agent confirms the independent review is ready.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VIEWS = {'front', 'angle', 'back', 'fit'}
PROTECTED = ['README.md', 'website/style.css', 'website/catalog.js',
             'website/index.template.html', 'website/frame-notes.json',
             'source/frame_release_presentation.py', 'source/render_insertion_animation.py',
             'assets/demo/photo-insertion.mp4', 'assets/demo/photo-insertion.webm',
             'assets/demo/photo-insertion-poster.png', 'assets/demo/current-render-record.json',
             'publishing/v0.4.0-rc.2/release-manifest.json']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frozen_catalog(catalog):
    result = copy.deepcopy(catalog)
    for frame in result['frames']:
        frame.pop('view_sha256')
        frame['presentation_bindings'].pop('sha256')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=HERE / 'previews')
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--promote', action='store_true')
    args = parser.parse_args()
    preview = args.input.resolve()
    review = json.loads(args.review.read_text())
    assert str(review.get('status', review.get('verdict'))).startswith('PASS'), 'Independent review is not a scoped PASS'
    assert not review.get('unresolved_visual_blockers_found', []), 'Visual blockers remain'
    reviewed_bindings = review.get('bindings', []) + review.get('producers', []) + review.get('reviewed_images', []) + review.get('contact_sheets', [])
    reviewed_bindings += [{'path': row['binding_path'], 'sha256': row['binding_sha256']}
                          for row in review.get('designs', [])]
    for binding in reviewed_bindings:
        path = Path(binding['path'])
        if not path.is_absolute():
            path = ROOT / path
        assert sha(path) == binding['sha256'], 'Reviewed subject changed: ' + str(path)
    catalog_path = ROOT / 'catalog/current.json'
    original = json.loads(catalog_path.read_text())
    catalog = copy.deepcopy(original)
    protected = {path: sha(ROOT / path) for path in PROTECTED}
    copies = []
    producer_sha = sha(ROOT / 'source/frame_release_gallery.py')
    fit_producer_sha = sha(ROOT / 'source/frame_release_fit_diagrams.py')
    for frame in catalog['frames']:
        slug = frame['slug']
        binding_path = preview / (slug + '-bindings.json')
        binding = json.loads(binding_path.read_text())
        assert binding['design'] == slug and binding['display_only'] and binding['geometry_changes'] == 0
        assert not binding['animation_changed'] and binding['producer_sha256'] == producer_sha
        rows = {v['view']: v for v in binding['views']}
        aux = {v['view']: v for v in binding['auxiliary_views']}
        assert set(rows) == VIEWS and set(aux) == {'overview'}, 'Display role set changed'
        assert rows['front']['sha256'] == frame['view_sha256']['front'], 'Front is no longer pixel-identical'
        for view, row in {**rows, **aux}.items():
            source = preview / (slug + '-' + view + '.png')
            assert sha(source) == row['sha256'] and row['whole_object_inside'], 'View identity/crop changed'
            target = ROOT / 'renders/presentation' / source.name
            copies.append((source, target))
            if view in VIEWS:
                assert frame['views'][view] == str(target.relative_to(ROOT))
                frame['view_sha256'][view] = row['sha256']
        assert 'back component' in rows['back']['scene_role']
        assert rows['angle']['perspective_distance_mm'] == 220
        assert rows['angle']['limits_mm'] == [[-95, -95], [95, 95]]
        assert rows['fit']['technical_overlay']['overlay_is_not_printed']
        finish = binding['fit_diagram_finish']
        assert finish['producer'] == 'source/frame_release_fit_diagrams.py'
        assert finish['sha256'] == rows['fit']['finish_producer_sha256'] == fit_producer_sha
        assert finish['no_geometry_changes']
        assert finish['unchanged_other_view_hashes'] == {
            view: rows[view]['sha256'] for view in VIEWS if view != 'fit'}
        assert rows['fit']['front_projection']['whole_object_inside']
        assert rows['fit']['rear_projection']['whole_object_inside']
        target_binding = ROOT / frame['presentation_bindings']['path']
        copies.append((binding_path, target_binding))
        frame['presentation_bindings']['sha256'] = sha(binding_path)
    for name in ['Eight-frames-current.png', 'Eight-frames-rear-film-fit.png']:
        source = preview / name
        assert source.is_file(), 'Missing reviewed collection image: ' + name
        copies.append((source, ROOT / 'renders' / name))
    assert frozen_catalog(original) == frozen_catalog(catalog), 'Catalog prose/geometry/download/preset fields changed'
    changed = [{'source': str(source), 'path': str(target.relative_to(ROOT)), 'sha256': sha(source), 'bytes': source.stat().st_size}
               for source, target in copies if not target.exists() or sha(source) != sha(target)]
    if args.promote:
        sys.path.insert(0, str(ROOT / 'source'))
        from frame_storage_budget import check_budget
        check_budget(reserve_bytes=32 * 1024 * 1024)
        for source, target in copies:
            if not target.exists() or sha(source) != sha(target):
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        catalog_path.write_text(json.dumps(catalog, indent=2) + '\n')
        assert protected == {path: sha(ROOT / path) for path in PROTECTED}, 'A protected presentation/release subject changed'
        changed.append({'path': 'catalog/current.json', 'sha256': sha(catalog_path), 'bytes': catalog_path.stat().st_size})
        report = {'scope': 'Reviewed display files and catalog view/binding hashes only',
                  'review': {'path': str(args.review), 'sha256': sha(args.review)},
                  'producer_sha256': producer_sha, 'protected_unchanged': protected,
                  'fit_producer_sha256': fit_producer_sha,
                  'catalog_non_view_fields_unchanged': True, 'files': changed}
        (HERE / 'GALLERY-PROMOTION.json').write_text(json.dumps(report, indent=2) + '\n')
        check_budget()
    print(json.dumps({'mode': 'promoted' if args.promote else 'check-only', 'designs': len(catalog['frames']), 'changed_files': len(changed), 'bytes': sum(f['bytes'] for f in changed)}))


if __name__ == '__main__':
    main()
