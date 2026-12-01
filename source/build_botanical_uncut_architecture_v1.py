"""The existing narrow source architecture, never cut by floral masks."""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from paths import ROOT
from restore_continuous_inner_rims import continuous_rim
out=ROOT/'build/botanical-uncut-architecture-v1-2026-11-23';out.mkdir(exist_ok=True)
hole=shapely.box(-39.137339055794,-27.145922746781,39.137339055794,27.523605150215)
profile=[[0,1.65],[.25,1.65],[.5,2],[.8,2.35],[1.1,2],[1.4,1.6],[1.8,1.301]]
m=continuous_rim(hole,profile)
np.savez_compressed(out/'rim-exact-solid.npz',vertices=m.vertices,faces=m.faces);m.export(out/'uncut-narrow-rim.stl')
(out/'hole.wkt').write_text(hole.wkt)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED independent architecture; installed visual/fit/manufacturing review required','construction':'Direct same narrow1.8mm bead/cove sweep around existing source-aligned sight hole. NO flower masks/protectedregions/sourceimageintersection/boolean subtraction applied. Existing generator earlier cut R by protected-minus-before; its reference-rim is not authority for hidden continuity. No extendedrail, widenedband or addedapron. Matching source architecture rather than flower outline.','hole_mm':list(hole.bounds),'profile_mm':profile,'topology_closed':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'is_volume':bool(m.is_volume),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
