"""Repose full flower relief while retaining source-specific fine carving.

New explicitly shallow miniature-carving interpretation, not a recovered Z.
No flat height cap, source silhouette clipping or separately added border.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
OUT=ROOT/'build/botanical-FUL-relief-pose-v47-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-faired-margins-v38-surface-2026-11-23/FUL-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691;px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
h=np.load(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy');lo=gaussian_filter(h,5);low=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),lo)(px[:,::-1]);fine=v[:,2]-low
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1));lower=smooth((px[:,1]-305)/34)*smooth((256-px[:,0])/28);low=(1-lower)*low+lower*(5+.55*(low-5));v[:,2]=2.8+.62*(low-1.3)+fine
np.savez_compressed(OUT/'FUL-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'FUL-open-middle.ply');(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new miniature relief pose','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Source-field low frequency sigma5px reposed: whole lower-complex macro relative5mm compressed.55 with sourceXYproximal305–339/right256–228smoothtransition. Entire broad low frequency relief delta scaled.62 about1.3mm and raised1.5mm; existing fine residual retained exactly. No flat clipping or added rim, allXYretained. This visibly reduces broad-depth proportion and requires whole source/style review.','all_numeric_depth_authored':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
