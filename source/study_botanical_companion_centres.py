"""Independent source-located companion centre proposals, no acceptance."""
import json,numpy as np
from paths import ROOT
from model_clustered_seedhead import clustered_seedhead
OUT=ROOT/'build/botanical-companion-centres-v1-2026-11-22';OUT.mkdir(exist_ok=True)
# Source envelope proposals, not measured historical object/Z or calibration.
T=[('FUT',[283,170],[21,17],[4.95,1.45],.72),('FTR',[1069,270],[17,13],[4.5,1.05],.62),('FBS',[911,981],[15,12],[4.4,.95],.58)]
records=[]
for i,(name,center,radii,cap,spacing) in enumerate(T):
 theta=np.linspace(0,2*np.pi,80,endpoint=False);xy=np.array(center)+np.c_[np.cos(theta)*radii[0],np.sin(theta)*radii[1]];world=np.c_[(xy[:,0]-627)*.0944206008583691,(628-xy[:,1])*.0944206008583691];trace={'id':name,'world_polygon_xy_mm':world.tolist(),'proposed_source_ellipse_px':{'center':center,'radii':radii},'proposed_3d_cap_mm':cap,'scale_spacing_multiplier':spacing,'source_z_unknown':True,'not_historical_measurement':True};mesh=clustered_seedhead(i+2,OUT,'graded-carved',trace_override=trace);mesh.export(OUT/f'{name}-centre.stl');records.append(trace);print('COMPANION CENTRE',name,flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new inferred companion caps, not repeated master mesh','proposals':records,'physical_calibration':False},indent=2)+'\n')
