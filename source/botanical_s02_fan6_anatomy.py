"""Unapproved full fan6 surface study from source differentials.

The illustration's brightness and AI normal field are uncertain construction
inputs, not historical or measured Z. Explicit primary dish/roll stays authored.
"""
import json
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
from PIL import Image
from paths import ROOT

SOURCE = ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
RAW = ROOT/'build/botanical-source-normal-unclamped-diagnostic-2026-11-23/raw-integrated-before-floor.npy'
F = .0944206008583691

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*t*(10+t*(-15+6*t))

def anatomy(points, whole_outer_curve):
    raw=np.load(RAW)
    lum=np.asarray(Image.open(SOURCE).convert('RGB'),float).mean(2)/255
    # Two deliberately distinct source scales. These are source-informed
    # sculpting choices, not recovery of source physical depths or normals.
    medium=gaussian_filter(raw,1.1)-gaussian_filter(raw,10.0)
    fine=gaussian_filter(lum,.8)-gaussian_filter(lum,4.5)
    yy,xx=np.arange(raw.shape[0]),np.arange(raw.shape[1])
    xy=np.c_[628-points[:,1]/F,points[:,0]/F+627]
    a=RegularGridInterpolator((yy,xx),medium)(xy)
    b=RegularGridInterpolator((yy,xx),fine)(xy)
    # Disappearance before the actual free extremum is a smooth complete
    # section choice, not clipping triangles, source domains or carved rims.
    distance=cKDTree(whole_outer_curve).query(points)[0]
    w=smooth(distance/.28)
    return w*(.85*a+.85*b), {'medium_mm':a,'fine_luminance':b,'weight':w}
