#!/usr/bin/env python3
"""Draw a new rectangular proportion guide, never edit a source photograph.

This is an image-generation aid, not a mesh, historic design or fit approval.
The output concept still needs its actual opening measured before paid 3D work.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def generate(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    data = json.loads(config.read_text())
    canvas = data['canvas_px']
    scale = data['pixels_per_design_unit']
    inner = data['quiet_opening_units']
    outer = data['outer_moulded_rail_guide_units']
    values = [*canvas, scale, *inner, *outer]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or
           not math.isfinite(x) or x <= 0 for x in values):
        raise ValueError('Guide dimensions must be finite and positive')
    if len(canvas) != 2 or len(inner) != 2 or len(outer) != 2:
        raise ValueError('Expected two-dimensional sizes')
    if any(not isinstance(x, int) for x in canvas):
        raise ValueError('Canvas pixel dimensions must be integers')
    radius = data['quiet_opening_corner_radius_units']
    if (isinstance(radius, bool) or not isinstance(radius, (int, float)) or
            not math.isfinite(radius) or not 0 <= radius <= min(inner)/2):
        raise ValueError('Invalid opening corner radius')
    if any(o <= i for o, i in zip(outer, inner)):
        raise ValueError('Rail must surround the opening')
    if any(o * scale >= c for o, c in zip(outer, canvas)):
        raise ValueError('Rail must fit inside the canvas')
    output.mkdir(parents=True, exist_ok=False)
    fig = plt.figure(figsize=(canvas[0]/100, canvas[1]/100), dpi=100,
                     facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(-canvas[0]/scale/2, canvas[0]/scale/2),
           ylim=(-canvas[1]/scale/2, canvas[1]/scale/2), aspect='equal')
    ax.axis('off')
    # Nested analytical contours suggest moulding; they are not CAD profiles.
    colors = ['#b2b2b2', '#e0e0e0', '#b9b9b9', '#f0f0f0',
              '#c8c8c8', '#a9a9a9', '#eeeeee', '#8f8f8f', '#ffffff']
    for t, color in zip([0, .04, .18, .25, .52, .75, .82, .89, 1], colors):
        w, h = [o + (i-o)*t for i, o in zip(inner, outer)]
        radius = min(4, min(outer)/2)*(1-t) + data['quiet_opening_corner_radius_units']*t
        ax.add_patch(FancyBboxPatch((-w/2, -h/2), w, h, linewidth=0,
                     boxstyle=f'round,pad=0,rounding_size={radius}', facecolor=color))
    image = output/'RECTANGULAR-PROPORTION-GUIDE.png'
    fig.savefig(image, dpi=100, facecolor='white')
    plt.close(fig)
    report = {'scope': __doc__.strip(), 'config': str(config),
              'config_sha256': hashlib.sha256(config.read_bytes()).hexdigest(),
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'image': str(image), 'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
              'analytical_opening_aspect': inner[0]/inner[1],
              'print_authorized': False}
    (output/'PROVENANCE.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(generate(a.config, a.output), indent=2))
