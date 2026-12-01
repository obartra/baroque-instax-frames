"""Author complete broad fork lobe faces in an existing connected LU sheet.

Not source recovered depth: broad unequal convex/canted sections replace the
legacy fork's falling image-depth ramp. No components/ornament omitted. Whole free edge receives the bounded face, rather than falling back to the low legacy ramp; only shared root edge blends.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from scipy.special import logsumexp
from paths import ROOT
OUT=ROOT/'build/botanical-LU-fork-lofts-v18-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-faired-margins-v16-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691;px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
flows=[('upper',[[106,541],[105,526],[109,512],[117,499],[123,491]],[.48,.58,.64,.53,.28],[4.40,4.55,4.85,5.05,4.55],.45,.08),('middle',[[106,540],[110,525],[119,512],[125,505]],[.48,.62,.56,.26],[4.4,4.6,4.9,4.4],.42,-.08),('lower',[[109,543],[114,533],[121,525]],[.42,.46,.25],[4.35,4.65,4.2],.32,.04)]
fields=[];weights=[];records=[]
for name,path,width,height,depth,twist in flows:
 a=np.asarray(path,float);a=np.c_[(a[:,0]-627)*f,(628-a[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,a,bc_type='natural');u=np.linspace(0,1,1800);sample=curve(u);dist,ix=cKDTree(sample).query(v[:,:2]);s=u[ix];tan=curve(s,1);tan/=np.linalg.norm(tan,axis=1,keepdims=True);normal=np.c_[-tan[:,1],tan[:,0]];cross=np.sum((v[:,:2]-sample[ix])*normal,axis=1);w=np.interp(s,k,width);q=cross/w
 z=PchipInterpolator(k,height)(s)-depth*(q*q/(1+q*q))+twist*np.tanh(q)
 fields.append(z);weights.append(np.exp(-(dist/(w*1.15))**4));records.append({'id':name,'source_flow_px':path,'whole_face_halfwidth_mm':width,'crest_z_authored_mm':height,'convex_section_depth_mm':depth,'unequal_cant_mm':twist})
fields=np.array(fields);weights=np.array(weights);z=(weights*fields).sum(0)/np.maximum(weights.sum(0),1e-15)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
import shapely
fork=np.array([[104,490],[111,491],[120,486],[126,486],[128,490],[126,494],[120,499],[123,499],[129,503],[129,509],[124,515],[117,519],[120,519],[125,522],[124,527],[116,532],[110,540],[109,553],[107,550],[99,538],[93,524],[97,512],[103,501],[104,490]],float)
region=shapely.Polygon(fork);inside=shapely.covers(region.buffer(1e-6),shapely.points(px))
channel_y=np.array([490,501,512,524,538,550,553]);channel_x=np.array([104,103,97,93,99,107,109]);channel=PchipInterpolator(channel_y,channel_x,extrapolate=True)(px[:,1]);across=(px[:,0]-channel)*f
# Opposed carved faces meet through a curved recessed flank; they do not
# share the previous straight high web. Only the lower gathering converges.
blend=smooth(across/1.15)*inside
closing=shapely.LineString([[104,490],[111,491]]);near_top=shapely.distance(shapely.points(px),closing)*f;blend*=smooth(near_top/.5)

old=v[:,2].copy();v[:,2]=(1-blend)*old+blend*z
np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'LU-open-middle.ply');(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED full secondary lobe face proposal; all numerical Z explicit artist inference','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lobes':records,'construction':'Bounded broad convex/canted fork faces blend across1.15mm from source-curved recessed channel x104,490→103,501→97,512→93,524→99,538→107,550. Upper inferred closing edge fades over.5mm. This authors opposed curvature within one deeply cleft connected body, not a high straight web or source-proven hole. Whole sourceXY retained; allZ inferred. Upper/lowerfans elsewhere still pending.','max_delta_z_mm':float(abs(v[:,2]-old).max()),'printed':False},indent=2));(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
