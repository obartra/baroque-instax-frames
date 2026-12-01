#!/usr/bin/env python3
"""Cheap architecture-aware preflight for a registered frame-author config.

Checks 2D normal mat layout only. Does not approve source anatomy, a 3D mask,
source-rim correspondence, connector placement, native paths or appearance.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
from shapely import wkt
from shapely.affinity import scale, translate
from frame_layout import even_mat, rectangle

def run(config, output):
    k=json.loads(config.read_text())
    room=k['room_xy']
    if len(room)!=2 or sorted(room)!=[54.3,86.3]:
        raise ValueError('Keep the full working room; portrait may rotate it.')
    factor=k['scale']
    if type(factor) not in (float,int) or not math.isfinite(factor) or factor<=0:
        raise ValueError('Use a finite positive uniform source scale.')
    architecture=Path(k['architecture'])
    if not architecture.is_absolute(): architecture=config.parent/architecture
    a=json.loads(architecture.read_text())
    boundary=scale(wkt.loads(a['boundary_wkt']),xfact=factor,yfact=factor,origin=(0,0))
    xy=k.get('architecture_translation_xy',[0,0])
    boundary=translate(boundary,*xy)
    image=rectangle(k.get('photo_image_center_xy',k['image_center_xy']),k['image_xy'])
    aperture,result=even_mat(boundary,k['mat_border_mm'],image,.3)
    report={'scope':__doc__, 'config_sha256':hashlib.sha256(config.read_bytes()).hexdigest(),
            'architecture_sha256':hashlib.sha256(architecture.read_bytes()).hexdigest(),
            'architecture_type':a.get('type'), 'boundary_wkt':boundary.wkt,
            'aperture_wkt':aperture.wkt,
            'nominal_aperture_image_fraction':float(aperture.intersection(image).area/image.area),
            'layout':result,
            'decision':'PASS_2D_LAYOUT_ONLY' if result['frontal_layout_pass'] else 'REVISE',
            'not_tested':['actual 3D carving/rim fit','whole assembly optical masking',
                          'supports-off native paths','original snaps/magnets','aesthetic approval'],
            'print_authorized':False}
    if output.exists(): raise ValueError('Preserve the existing result; use a new output revision.')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2)+'\n')
    return 0 if result['frontal_layout_pass'] else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    raise SystemExit(run(a.config,a.output))
