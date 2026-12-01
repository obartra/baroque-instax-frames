# SPDX-License-Identifier: MIT
"""Deliver only the verified new prototypes; retain exact sliced project hashes."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import shutil

from paths import ROOT, P

DS = json.loads((ROOT / 'source/designs-floral-rococo.json').read_text())
STUDY = ROOT / 'studies/floral-rococo-1740-1750'
OUT = Path.home() / 'Downloads/Floral-Rococo-Instax-Eight-Frames'
PRODUCT = [8.0, 8.0, 8.1, 8.2, 8.4, 8.2, 7.8, 7.9]
HISTORY = [6.7, 7.1, 7.1, 7.2, 6.8, 7.4, 7.1, 7.3]
scores = [round(.6*p+.4*h, 2) for p,h in zip(PRODUCT,HISTORY)]
winner = DS[max(range(len(DS)), key=lambda i: scores[i])]['id']
reports = json.loads((P / 'validation/floral-slicer-summary.json').read_text())
assert len(reports) == 8 and len({r['id'] for r in reports}) == 8
assert not OUT.exists(), f'Refusing to replace an existing delivery: {OUT}'
OUT.mkdir()


def copy(src, target):
    dest = OUT / target
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


for d in DS:
    did = d['id']
    report = next(r for r in reports if r['id'] == did)
    model = P / report['file']
    assert hashlib.sha256(model.read_bytes()).hexdigest() == report['sha256']
    assert report['return_code'] == 0 and report['filament_changes'] == [1, 0]
    assert not any(report['warning_messages'])
    copy(model, 'models/' + model.name)
    for suffix in ('actual-detail.png', 'actual-multiview.png'):
        copy(P / 'renders' / (did+'-'+suffix), 'renders/'+did+'-'+suffix)
    for suffix in ('geometry.json', 'slicer.json'):
        copy(P / 'validation' / (did+'-'+suffix), 'validation/'+did+'-'+suffix)
    copy(STUDY / (did+'-selected.png'), 'concepts/'+did+'-selected.png')
copy(P / 'renders/Eight-Floral-Rococo-Actual-Fronts.png', 'renders/Eight-Floral-Rococo-Actual-Fronts.png')
selected = next(r for r in reports if r['id'] == winner)
sliced = P / selected['sliced_project']
assert hashlib.sha256(sliced.read_bytes()).hexdigest() == selected['sliced_sha256']
copy(sliced, 'sliced/' + sliced.name)
copy(ROOT / 'models/PLA-Clip-Fit-Test.3mf', 'models/PLA-Clip-Fit-Test.3mf')
for name in ('LICENSE', 'LICENSING.md'):
    copy(ROOT / name, name)
for name in ('CC0-1.0.txt', 'MIT.txt'):
    copy(ROOT / 'LICENSES' / name, 'LICENSES/' + name)
copy(STUDY / 'REVIEWS-ACTUAL.md', 'REVIEWS.md')
copy(STUDY / 'IMPLEMENTATION.md', 'IMPLEMENTATION.md')
for name in STUDY.glob('*generation.json'):
    copy(name, 'provenance/' + name.name)

rows=[]
for d in DS:
    report = next(r for r in reports if r['id'] == d['id'])
    rows.append(f"| {d['id']} | {report['estimated_minutes'][0]:.1f} | {report['estimated_minutes'][1]:.1f} | {sum(report['material_g']):.2f} |")
readme = f'''# Eight floral Rococo Instax Mini frames

New prototype collection, 2026-11-17. Full uncut Instax Mini film, even thin white mats, black floral relief and matching white backs with three nominal 6 × 3 mm magnets. Artwork/models/docs CC0-1.0; code MIT.

Start with `sliced/{sliced.name}`: the combined review winner **Shell & Acanthus**, scored 7.88/10 (60% product design, 40% historical character). It is already sliced for Bambu P2S 0.4 mm, PLA, textured PEI. Both plates are inside. Front estimate {selected['estimated_minutes'][0]:.1f} minutes, back {selected['estimated_minutes'][1]:.1f} minutes, total {sum(selected['material_g']):.2f} g. No print has been submitted or started.

`models/` contains all eight editable native 3MF projects. Each includes matching front and back on separate plates. Plate 1 starts with white filament 1 for the 0.36 mm mat, then changes once to black filament 2. Plate 2 is the white back. Confirm actual spool mapping in your slicer before printing. Projects are configured for the P2S; reslice if you change printer, nozzle, material or settings.

`renders/` shows actual geometry, including full-film fit drawings, three-magnet backs and low-angle relief. `concepts/` contains AI concept boards, which are more finely sculpted than the simplified printable bas-reliefs. Synthetic placeholder pictures in renders are not printed parts. The entire film is concealed in all eight; oval windows intentionally crop the visible image more heavily.

Assemble with four rounded-root fork snaps. Slide the uncut film in from the left for landscape designs or bottom for portrait designs. Glue nominal 6 × 3 mm magnets into the three rear-facing 6.3 × 3.1 mm pockets. Let the adhesive cure before inserting a photograph. The photo requires no cutting. The longer rounded-root clips aim to reduce brittleness, but this new collection still needs physical fit and durability testing. The included PLA clip coupon uses the matching snap profile and is a sensible first fit test.

All eight passed watertightness, interference, full-film concealment, ±0.6 mm image-shift coverage, magnet-floor and 28-position insertion checks. All sixteen plates sliced successfully with no reported warnings, one front color change and zero back color changes. These checks do not establish physical PLA durability or magnetic holding force. See `validation/` for exact model hashes and slice reports, and `REVIEWS.md` for both independent AI reviews and historical sources.

| Frame | Front min | Back min | Total g |
| --- | ---: | ---: | ---: |
{chr(10).join(rows)}

The portrait oval was rebalanced around a centered broad shell and corresponding flower masses while retaining varied blooms and substantial height. The appropriate historical label is modern Louis XV–inspired bas-relief after French examples c.1740–1750. This is an experimental collection alongside the original six-design release.

Creation used built-in image_gen and drawing-guided CAD. No original MakerWorld mesh or user photo was used in this collection. Full generated prompts and source input paths are preserved in `provenance/`; source images and rebuild code are supplied in the companion source archive. See `IMPLEMENTATION.md` for the method and limits.
'''
(OUT / 'README.md').write_text(readme)
manifest = {str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(OUT.rglob('*')) if p.is_file()}
(OUT / 'sha256.json').write_text(json.dumps(manifest, indent=2)+'\n')
archive = OUT.with_suffix('.zip')
with ZipFile(archive, 'w', ZIP_DEFLATED, compresslevel=6) as z:
    for file in sorted(OUT.rglob('*')):
        if file.is_file(): z.write(file, OUT.name+'/'+str(file.relative_to(OUT)))
with ZipFile(archive) as z: assert z.testzip() is None
for rel, digest in manifest.items():
    assert hashlib.sha256((OUT / rel).read_bytes()).hexdigest() == digest

# Self-contained rebuild inputs, with relative study paths preserved.
source_archive = OUT.parent / (OUT.name+'-Source.zip')
with ZipFile(source_archive, 'w', ZIP_DEFLATED, compresslevel=6) as z:
    for file in sorted((ROOT / 'source').glob('*')):
        if file.is_file(): z.write(file, 'source/'+file.name)
    for file in sorted(STUDY.rglob('*')):
        if file.is_file(): z.write(file, str(file.relative_to(ROOT)))
    for name in ('LICENSE', 'LICENSING.md'):
        z.write(ROOT / name, name)
    for file in sorted((ROOT / 'LICENSES').glob('*')):
        z.write(file, 'LICENSES/'+file.name)
    z.writestr('README.md', '# Rebuild the eight floral Rococo prototypes\n\nSee studies/floral-rococo-1740-1750/IMPLEMENTATION.md. Saved depth/surface arrays are included; optional model weights are not. Only build_floral_rococo.py is the entry point for this collection.\n')
with ZipFile(source_archive) as z: assert z.testzip() is None
print(json.dumps(dict(folder=str(OUT), archive=str(archive), source_archive=str(source_archive),
    files=len(manifest)+1, winner=winner, sliced=str(OUT/'sliced'/sliced.name),
    archive_bytes=archive.stat().st_size, source_bytes=source_archive.stat().st_size), indent=2))
