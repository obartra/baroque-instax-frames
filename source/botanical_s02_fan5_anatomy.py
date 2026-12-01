"""Author's whole-face fan5 proposal. Source paths do not establish numeric Z.

All section widths, depths and cross-sectional polarities below are deliberate
new sculpture, not recovered measurement or printer calibration. No approval.
"""
import json
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from paths import ROOT

CONTRACT = ROOT/'quality/source-S02-fan5-fanning-contract-2026-11-23/proposed-fan5-complete-fanning-contract.json'
DATA = json.loads(CONTRACT.read_text())
SCALE = .0944206008583691

def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*t*(10+t*(-15+6*t))

def coordinates(points, path):
    p = np.asarray(path, float)
    p = np.c_[(p[:,0]-627)*SCALE, (628-p[:,1])*SCALE]
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    c = CubicSpline(arc, p, bc_type='natural')
    samples = np.linspace(0,arc[-1],900)
    _, idx = cKDTree(c(samples)).query(points)
    t = samples[idx]
    for _ in range(8):
        delta = c(t)-points
        d = c(t,1)
        den = np.sum(d*d+delta*c(t,2),axis=1)
        t = np.clip(t-np.clip(np.sum(delta*d,axis=1)/np.where(abs(den)>1e-9,den,1e-9),-.04,.04),0,arc[-1])
    d = c(t,1)
    d /= np.linalg.norm(d,axis=1,keepdims=True)
    cross = np.sum((points-c(t))*np.c_[-d[:,1],d[:,0]],axis=1)
    return cross, t/arc[-1]

# Per full face: maximum section rise, root width, crown width, asymmetry.
# Working regions share material; these are not seven separate bodies.
BANK = [(.19,.56,1.10,-.18),(.14,.48,.72,.22),(.23,.52,.99,-.12),
        (.18,.48,.88,.15),(.12,.40,.65,-.20),(.22,.49,.85,.28),(.16,.54,1.03,-.15)]
MAJOR = [(.18,.23,.36,-.08),(.21,.22,.32,.12),(.12,.24,.36,-.10),
         (.10,.16,.26,.12),(.17,.20,.29,-.12),(.20,.23,.39,.10)]
# Distinct complete subordinate sections: amplitude, root/crown widths,
# crown fade length, and shoulder handedness. Unequal source routes, no noise.
SUB = [(.050,.12,.19,.26,1),(.065,.11,.18,.34,-1),(.045,.13,.20,.19,1),
       (.055,.11,.17,.31,1),(.068,.12,.18,.23,-1),(.048,.11,.16,.29,1),
       (.060,.12,.18,.20,-1),(.044,.10,.15,.32,1),(.052,.10,.14,.22,1),
       (.035,.11,.17,.38,-1),(.064,.12,.20,.25,-1),(.049,.11,.18,.30,1),
       (.045,.12,.20,.32,1),(.057,.11,.16,.20,-1)]
FINE = [(.022,.042,.28),(.026,.046,.31),(.020,.040,.35),(.025,.044,.27),
        (.031,.048,.24),(.022,.042,.33),(.029,.046,.28),(.020,.038,.32),
        (.024,.040,.25),(.027,.044,.30),(.018,.038,.37),(.030,.048,.24),
        (.023,.042,.34),(.024,.044,.29),(.020,.040,.35)]

def anatomy(points):
    result = np.zeros(len(points))
    for b,(amp,w0,w1,skew) in zip(DATA['broad_banks'],BANK):
        x,t = coordinates(points,b['primary_full_face_axis_rootward_to_crownward_px'])
        w = w0+(w1-w0)*smooth(t)
        envelope = smooth(t/.20)*smooth((1-t)/.22)
        # Whole asymmetric transverse convex face and its broad turning flank.
        u = x/w
        result += amp*np.exp(-(u-skew)**2)*envelope
        result -= amp*.28*np.exp(-((u+1.15)/.85)**2)*envelope
    for b,(amp,w0,w1,skew) in zip(DATA['major_valley_or_fold_paths'],MAJOR):
        x,t = coordinates(points,b['curve_xy'])
        w = w0+(w1-w0)*smooth(t)
        envelope = smooth(t/.15)*smooth((1-t)/.14)
        u = x/w
        result -= amp*np.exp(-u*u)*envelope
        result += amp*.26*np.exp(-((u-1.2-skew)/.9)**2)*envelope
    for b,(amp,w0,w1,fade,hand) in zip(DATA['unequal_subordinate_flows'],SUB):
        x,t = coordinates(points,b['curve_rootward_to_crownward_xy'])
        w = w0+(w1-w0)*smooth(t)
        envelope = smooth(t/.23)*smooth((1-t)/fade)
        u = x/w
        # Soft subordinate rounded bank with an unequal lower adjacent fold.
        result += amp*np.exp(-((u-hand*.28)/.9)**2)*envelope
        result -= amp*.72*np.exp(-((u+hand*.95)/.75)**2)*envelope
    for b,(amp,width,fade) in zip(DATA['selective_fine_paths'],FINE):
        x,t = coordinates(points,b['curve_rootward_to_crownward_xy'])
        envelope = smooth(t/.25)*smooth((1-t)/fade)
        result -= amp*np.exp(-(x/width)**2)*envelope
    return result
