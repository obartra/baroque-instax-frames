# SPDX-License-Identifier: MIT
"""Exact CAD layout diagrams used as image-generation geometry controls."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from paths import ROOT
from build_floral_rococo import drawing, aperture_for, choose_geometry

OUT = ROOT / 'studies/floral-rococo-1740-1750/cad-guides'
OUT.mkdir(exist_ok=True)
PIXELS_PER_MM = 6.5

for d in json.loads((ROOT/'source/designs-floral-rococo.json').read_text()):
    if len(sys.argv)>1 and d['id'] not in sys.argv[1:]:
        continue
    _, _, _, pix, _, _, _ = drawing(d)
    width = 108 if d['orientation']=='portrait' else (130 if d['shape']=='oval' else 128)
    aperture = aperture_for(d)
    result = choose_geometry(d,pix,width/(pix.bounds[2]-pix.bounds[0]),aperture)
    outer, positions, _, centers, _, factor, growth, join = result
    def points(poly):
        p=np.asarray(poly.exterior.coords)
        return [tuple(q) for q in np.c_[512+p[:,0]*PIXELS_PER_MM,512-p[:,1]*PIXELS_PER_MM]]
    image=Image.new('RGB',(1024,1024),(0,0,0));draw=ImageDraw.Draw(image)
    draw.polygon(points(outer),fill=(90,90,90))
    draw.polygon(points(aperture.buffer(6.5,join_style=join)),fill=(20,20,20))
    draw.polygon(points(aperture),fill=(73,133,175))
    image.save(OUT/(d['id']+'-layout.png'))
    report=dict(id=d['id'],pixels_per_mm=PIXELS_PER_MM,center_px=[512,512],outer_wkt=outer.wkt,
        aperture_wkt=aperture.wkt,positions=positions,centers=centers,front_width_mm=outer.bounds[2]-outer.bounds[0],
        front_height_mm=outer.bounds[3]-outer.bounds[1],drawing_mm_per_pixel=factor,drawing_uniform_growth=growth)
    (OUT/(d['id']+'-layout.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(d['id'],report['front_width_mm'],report['front_height_mm'])
