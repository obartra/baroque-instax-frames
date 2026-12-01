"""Source-specific medium face-curvature reworking, not added generic grooves.

Whole primary bodies and declared sourceXY remain; real section amplitudes
change. This is a new unapproved sculptural study, not image-depth proof.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
OUT=ROOT/'build/botanical-LU-medium-faces-v19-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-fork-lofts-v18-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691;px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
h=np.load(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy');medium=gaussian_filter(h,5)-gaussian_filter(h,12);field=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),medium)(px[:,::-1])
upper=np.exp(-((px[:,0]-142)/29)**8-((px[:,1]-450)/24)**8);lower=np.exp(-((px[:,0]-81)/43)**8-((px[:,1]-580)/30)**8);weight=np.maximum(upper,lower);delta=.75*weight*field;v[:,2]+=delta
np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'LU-open-middle.ply');(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new medium face curvature; actual new whole body to review','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Explicit medium-source shape band Gaussian5px minus12px (.47–1.13mm scale) amplified by.75 within source upper short-hanging fan and lower outward fan. Not added texture, root tube or detached lobe. Existing higher-frequency cuts remain unchanged, whole faceZcurvature changes. Primary source/body/whole review needed, cannot infer anatomical truth from image-field.' ,'max_delta_z_mm':float(abs(delta).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
