# SPDX-License-Identifier: MIT
"""Refresh documentation in our generated Downloads bundles, preserving models."""
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    for folder,sub in [('Botanical-Garland-Sculpted-Petals','assembly'),('Rococo-Instax-Eight-Frames','instructions')]:
        dest=Path.home()/'Downloads'/folder
        assert dest.is_dir()
        model_hashes={p.relative_to(dest):sha(p) for p in (dest/'models').glob('*.3mf')}
        guides=ROOT/('docs/assembly' if sub=='assembly' else 'build/period-catalog-six/instructions')
        for f in guides.iterdir():
            if f.suffix in ('.svg','.png','.json'):shutil.copy2(f,dest/sub/f.name)
        for name in ['make_assembly_instructions.py','make_period_assembly_instructions.py','assembly_steps.py']:
            shutil.copy2(ROOT/'source'/name,dest/'rebuild/source'/name)
        readme=(dest/'README.md').read_text()
        if sub=='instructions':
            template=(ROOT/'source/package_period_catalog.py').read_text()
            chapter=template[template.index('## Printing and assembly'):template.index('## Reviews and verification')]
            readme=readme[:readme.index('## Printing and assembly')]+chapter+readme[readme.index('## Reviews and verification'):]
            shutil.copy2(ROOT/'source/package_period_catalog.py',dest/'rebuild/source/package_period_catalog.py')
        else:
            template=(ROOT/'source/package_botanical_petals.py').read_text()
            chapter=template[template.index('## Assembly'):template.index('## Checks and limits')]
            readme=readme[:readme.index('## Assembly')]+chapter+readme[readme.index('## Checks and limits'):]
            readme=readme.replace('Plate 1: **black frame / gray mat**. Plate 2: **white back**. The mat is only',
                'Plate 1: **ornament + mat**. Plate 2: **matching back**. Choose your own print\nmaterials. The mat is only')
            shutil.copy2(ROOT/'source/package_botanical_petals.py',dest/'rebuild/source/package_botanical_petals.py')
        (dest/'README.md').write_text(readme)
        assert model_hashes=={p.relative_to(dest):sha(p) for p in (dest/'models').glob('*.3mf')}
        if sub=='instructions':
            manifest={str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='sha256.json'}
            (dest/'sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
        else:
            manifest={str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt'}
            (dest/'SHA256SUMS.txt').write_text(''.join(f'{digest}  {name}\n' for name,digest in manifest.items()))
        archive=dest.with_suffix('.zip');temporary=archive.with_suffix('.updated.zip')
        with ZipFile(temporary,'w',ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(dest.rglob('*')):
                if p.is_file():z.write(p,Path(dest.name)/p.relative_to(dest))
        with ZipFile(temporary) as z:assert z.testzip() is None
        temporary.replace(archive)
        print(json.dumps(dict(folder=str(dest),archive=str(archive),files=len(manifest),model_hashes_preserved=True,archive_sha256=sha(archive))),flush=True)


if __name__=='__main__':main()
