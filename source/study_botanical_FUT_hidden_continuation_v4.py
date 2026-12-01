"""AUTHOR: new companion hidden continuation behind the foreground FUL.

The source establishes overlap order, not concealed anatomy. Whole-volume
translation along Z changes the inferred rear continuation, never crops FUL.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

O=ROOT/'build/botanical-FUT-hidden-continuation-v4-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-FUT-forward-fold-v3-2026-11-23/body-exact-solid.npz'
T=ROOT/'build/botanical-FUT-forward-fold-v3-2026-11-23/FUT-authored-middle.npz'
U=ROOT/'build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz'
C=ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json'
F=.0944206008583691
d=np.load(P);top=np.load(T);fd=np.load(U);fv=fd['vertices'].copy();fv[:,2]-=1.5
ft=fd['faces'];q=top['vertices'];xy=q[:,:2]
edge=np.array(json.loads(C.read_text())['study_visible_body_projection_px'])
poly=shapely.Polygon(np.c_[(edge[:,0]-627)*F,(628-edge[:,1])*F])
points=shapely.points(xy);inside=shapely.covers(poly,points)
signed=shapely.distance(points,poly.boundary)*np.where(inside,1,-1)
smooth=lambda x:(lambda a:a*a*(3-2*a))(np.clip(x,0,1))
# Complete overlap weight inside the occluder; a .45mm authored transition
# begins outside, so no old companion crest remains pinned at the contact.
w=smooth((signed+.45)/.45)
near=np.flatnonzero(w>0)

def exact_vertical_envelope(verts,faces,queries):
    tri=verts[faces]
    lo=queries.min(0)-.001;hi=queries.max(0)+.001
    keep=((tri[:,:,:2].max(1)>=lo)&(tri[:,:,:2].min(1)<=hi)).all(1)
    tri=tri[keep];a=tri[:,1,:2]-tri[:,0,:2];b=tri[:,2,:2]-tri[:,0,:2]
    det=a[:,0]*b[:,1]-a[:,1]*b[:,0];valid=abs(det)>1e-15
    tri=tri[valid];a=a[valid];b=b[valid];det=det[valid]
    tree=shapely.STRtree(shapely.polygons(tri[:,:,:2]))
    iq,it=tree.query(shapely.points(queries),predicate='intersects')
    rel=queries[iq]-tri[it,0,:2]
    u=(rel[:,0]*b[it,1]-rel[:,1]*b[it,0])/det[it]
    v=(a[it,0]*rel[:,1]-a[it,1]*rel[:,0])/det[it]
    z=tri[it,0,2]+u*(tri[it,1,2]-tri[it,0,2])+v*(tri[it,2,2]-tri[it,0,2])
    lower=np.full(len(queries),np.inf);upper=np.full(len(queries),-np.inf)
    np.minimum.at(lower,iq,z);np.maximum.at(upper,iq,z)
    return lower,upper

lower,upper=exact_vertical_envelope(fv,ft,xy[near])
oldlo,oldhi=exact_vertical_envelope(d['vertices'],d['faces'],xy[near])
good=np.isfinite(lower)&np.isfinite(oldhi)
assert good.any()
# Outside the observed foreground boundary, continue the nearest actual
# reverse height as an authored transition guide, not an exact contact claim.
bad=~good
if bad.any():
    nn=cKDTree(xy[near][good]).query(xy[near][bad])[1]
    lower[bad]=lower[good][nn]
    # Actual FUT boundary queries occasionally miss the PL boundary by ulps.
    miss=~np.isfinite(oldhi)
    oldhi[miss]=q[near[miss],2]+.30
delta=np.zeros(len(q));delta[near]=w[near]*np.minimum(0,lower+.10-oldhi)
new_z=q[:,2]+delta
v=d['vertices'].copy();nd=LinearNDInterpolator(xy,delta,fill_value=np.nan)(v[:,:2])
missing=~np.isfinite(nd)
if missing.any():nd[missing]=delta[cKDTree(xy).query(v[missing,:2])[1]]
v[:,2]+=nd
m=tm.Trimesh(v,d['faces'],process=False);ful=tm.Trimesh(fv,ft,process=False)
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=d['faces'])
np.savez_compressed(O/'FUT-authored-middle.npz',vertices=np.c_[xy,new_z],faces=top['faces'])
np.savez_compressed(O/'hidden-continuation-operation.npz',coarse_weight=w,coarse_delta=delta,native_delta=nd,near_ids=near,FUL_actual_lower=lower,FUT_actual_upper=oldhi,inside_FUL=inside)
m.export(O/'FUT-hidden-continuation-v4.stl')
for mode in ['neutral','ownership']:
    fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
    colors=([.6]*3,[.6]*3)if mode=='neutral'else([.66,.38,.5],[.35,.57,.73])
    for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):
        render(ax,[(m,np.array(colors[0])),(ful,np.array(colors[1]))],e,a,width=1100,light_direction=l);ax.set_title(title)
    fig.suptitle('FUT4 + FUL52 · hidden rear continuation proposal · UNAPPROVED');fig.tight_layout();fig.savefig(O/(mode+'-actual-views.png'));plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED new installed contact','construction':'FUL52 installed unchanged at -1.5mm. FUT3 whole-volume Z displacement through inferred lower-left continuation; new front target FUL actual lower envelope + .10mm embedding, smoothly introduced over .45mm outside FUL source visibility proposal. Full new pose inside occluder, no cut/XY growth/pad/flat floor. Source establishes order not concealed depths. Exact PL envelope queries on supplied meshes at coarse nodes; nearest guide outside actual occluder, not global intersection certificate. All native branches get same continuous interpolated delta. Actual installed root/whole organ/embedding/physical unapproved.','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,T,U,C]],'native_delta_z_range_mm':[float(nd.min()),float(nd.max())],'printed':False},indent=2)+'\n')
(O/'generator.py').write_bytes(Path(__file__).read_bytes())
print('hidden continuation delta',nd.min(),nd.max(),flush=True)
