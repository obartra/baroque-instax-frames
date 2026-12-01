# SPDX-License-Identifier: MIT
"""Refresh the current README table from the renewed consumer manifest.

Preserves the reviewed explanatory/assembly prose. The former full-document
v0.3 generator is superseded; it must not overwrite the renewed release scope.
"""
import json
from paths import ROOT

START = '<!-- current-frame-table:start -->'
END = '<!-- current-frame-table:end -->'


def main():
    catalog = json.loads((ROOT / 'catalog/current.json').read_text())
    if catalog.get('schema_version') != 2 or catalog.get('status') != 'EXPERIMENTAL DIGITAL REVIEW':
        raise ValueError('Expected the renewed experimental catalog; review release scope before regeneration')
    path = ROOT / 'README.md'
    text = path.read_text()
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError('Missing unique current table markers; preserve reviewed README prose')
    rows = ['| Preview | Design & files | More views |', '| --- | --- | --- |']
    for frame in catalog['frames']:
        v = frame['views']
        w, h = frame['dimensions_mm'][:2]
        visible = frame['image_visible_percent']
        crop = (f'{visible:.1f}% projected image' if visible is not None else
                f'Actual visible image not measured; {frame["nominal_aperture_image_overlap_percent"]:.1f}% aperture overlap only')
        rows.append(f'| [<img src="{v["angle"]}" width="200" alt="{frame["name"]} current actual-mesh oblique view">]({v["angle"]}) | **{frame["name"]}**<br>{frame["orientation"].capitalize()} · {w:.1f} × {h:.1f} mm · {frame["depth_mm"]:.1f} mm installed depth<br>{crop}<br>**[Download editable pair ZIP]({frame["download_url"]})** | [Front]({v["front"]}) · [Left oblique]({v["angle"]})<br>[Right oblique]({v["right"]}) · [Bottom]({v["bottom"]}) |')
    before, remainder = text.split(START)
    _, after = remainder.split(END)
    path.write_text(before + START + '\n\n' + '\n'.join(rows) + '\n\n' + END + after)
    print('Updated eight renewed frame rows; preserved reviewed release and assembly text')


if __name__ == '__main__':
    main()
