# SPDX-License-Identifier: MIT
"""Author explicit miniature sculpture over the independent drawing foundation.

This operates on CAD height geometry, not on the reference bitmap. Preserve the
original silhouette, film aperture and matching back; save a sibling revision.
"""
from pathlib import Path
import json
import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import LineString
import trimesh as tm
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
from PIL import Image
import shapely

from paths import ROOT
import build_catalog as b

STUDY = ROOT / 'studies/floral-rococo-1740-1750'
REV = STUDY / 'sculpted-shell-v4'
ORIGINAL = '06-Shell-and-Acanthus'
ID = ORIGINAL + '-Sculpted-v4'


def smooth(v):
    u = np.clip(v, 0, 1)
    return u*u*(3-2*u)


def sculpted_moulding(aperture,outer,join):
    """Continuous hollow and curved shoulder; exact sight edge is unchanged."""
    n=1024
    theta=np.linspace(0,2*np.pi,n,endpoint=False)
    rays=[LineString([(0,0),(250*np.cos(a),250*np.sin(a))]) for a in theta]
    profile=[(0,1.8),(.35,1.8),(.7,2.35),(1.1,2.65),(1.5,2.35),
             (1.9,1.95),(2.3,1.95),(2.7,2.4),(3.2,3.15),(3.7,3.55),
             (4.25,3.25),(4.8,2.45),(5.4,1.8),(6.2,1.55),
             (7.0,1.72),(7.8,2.2),(8.5,2.85),(9.2,3.45),
             (9.8,3.65),(10.3,3.4),(10.8,2.65),(11.3,1.31)]
    vertices=[]
    for off,z in profile:
        boundary=aperture.buffer(6.5+off,join_style=join).boundary
        pts=np.array([list(boundary.intersection(ray).coords)[0] for ray in rays])
        # Gently swept outer shoulders; fixed inner moulding remains rectangular.
        amount=smooth((off-5.4)/5.8)
        delta=1.0*amount*np.cos(4*theta)
        pts+=np.c_[np.cos(theta)*delta,np.sin(theta)*delta]
        # The shoulder passes behind the central shells, never as a straight
        # crossbar laid across their flutes. Feather it down to the foundation.
        shell_mask=np.exp(-(pts[:,0]/16)**4)*smooth((np.abs(pts[:,1])-30)/3)
        recess=smooth((off-5.4)/2.1)*shell_mask
        heights=1.301+(z-1.301)*(1-.97*recess)
        vertices.extend(np.c_[pts,heights])
    vertices.extend(np.c_[np.array(vertices[:n])[:,:2],np.full(n,1.3)])
    vertices.extend(np.c_[np.array(vertices[(len(profile)-1)*n:len(profile)*n])[:,:2],np.full(n,1.3)])
    faces=[]
    def strip(i,j):
        for k in range(n):
            l=(k+1)%n
            faces.extend([[i*n+k,i*n+l,j*n+l],[i*n+k,j*n+l,j*n+k]])
    for i in range(len(profile)-1):strip(i,i+1)
    strip(len(profile),0);strip(len(profile)-1,len(profile)+1);strip(len(profile)+1,len(profile))
    mesh=tm.Trimesh(np.asarray(vertices),np.asarray(faces))
    mesh.fix_normals()
    return b.check(b.inter(mesh,b.extrude(outer,1.29,13)), 'sculpted hollow and rail')


def lip_distance(x,y,points,cx,cy,factor):
    """A continuous curved CAD lip following the drawing's existing petal edge."""
    pts=np.array(points,float)
    pts[:,0]=(pts[:,0]-cx)*factor
    pts[:,1]=(cy-pts[:,1])*factor
    curve,_=splprep(pts.T,s=.02,per=True)
    samples=np.array(splev(np.linspace(0,1,1400),curve)).T
    distance=cKDTree(samples).query(np.c_[x.ravel(),y.ravel()],workers=4)[0].reshape(x.shape)
    polygon=shapely.Polygon(samples)
    signed=distance.copy()
    signed[shapely.contains_xy(polygon,x,y)]*=-1
    return distance,signed


def main():
    from build_floral_rococo import drawing,aperture_for,choose_geometry,sculpt
    REV.mkdir(exist_ok=True)
    original=next(d for d in json.loads((ROOT/'source/designs-floral-rococo.json').read_text()) if d['id']==ORIGINAL)
    rgb,gold,solid,pix,cx,cy,scale0=drawing(original)
    aperture=aperture_for(original)
    outer,positions,_,_,_,factor,_,join=choose_geometry(original,pix,scale0,aperture)
    inner=aperture.buffer(6.5,join_style=join)
    old=sculpt(original,rgb,gold,solid,cx,cy,factor,inner,outer,positions,height_only=True)
    yy,xx=np.indices(old.shape)
    x,y=(xx-cx)*factor,(cy-yy)*factor
    out=old.copy()
    details=ndi.gaussian_filter(old,1.5)-ndi.gaussian_filter(old,12)
    features=[]
    # Original blooms remain individually shaped and directed. Increase their
    # existing curved relief, not a generic repeated mathematical petal motif.
    for center,radius,amount in [((-44.6,39.3),14.2,.60),((-45.4,-36.2),12.6,.50),
                                 ((47.8,4.4),11.2,.48),((46.4,-38.2),11.7,.50)]:
        r=np.hypot(x-center[0],y-center[1])
        weight=smooth((radius-r)/2.1)
        out+=np.clip(details*amount,-.55,.9)*weight
        features.append(dict(kind='deeper existing curved petal relief',center_mm=center,maximum_delta_mm=[-.55,.9]))
    # Upper-left cupped bloom: reinforce its irregular existing rolled rim,
    # with a recessed groove immediately outside it. No new rosette is added.
    points=[(178,260),(176,237),(191,218),(211,219),(222,203),(240,212),
            (261,215),(268,237),(283,249),(277,271),(267,286),(248,290),
            (237,304),(213,294),(194,295),(188,278),(178,260)]
    distance,signed=lip_distance(x,y,points,cx,cy,factor)
    out+=.38*np.exp(-(distance/.48)**2)-.25*np.exp(-((signed-.76)/.48)**2)
    # Preserve one full-size shell crest; articulate its existing flutes and
    # turn up just the left lip where it joins the C-scroll.
    shell=smooth((19-np.abs(x))/2)*smooth((y-33)/2)*smooth((60-y)/2)
    out+=np.clip(details*.58,-.45,.8)*shell
    # Broad lifted fold uses the existing left shoulder; no added wire/arc.
    out+=.55*np.exp(-((x+11.8)/4.6)**2-((y-45)/8.5)**2)*shell
    features.append(dict(kind='single existing shell with deeper flutes and softly raised left shoulder'))
    # A true recessed ground between moulding and tendrils, with the existing
    # taller foliage passing across it. The separate swept section supports it.
    din=np.maximum(np.maximum(np.abs(x)-36.5,0),np.maximum(np.abs(y)-28.5,0))
    hollow=np.exp(-((din-6.5)/1.3)**2)
    out-=.60*hollow*smooth((4.2-out)/1.5)
    # Round the edited channels at printable scale, retaining untouched carving.
    out=old+ndi.gaussian_filter(out-old,1.3)
    out=np.maximum(out,1.301)
    out[~solid]=1.301
    target=REV/(ID+'-final-height.npy')
    np.save(target,out.astype(np.float32))
    report=dict(id=ID,parent=ORIGINAL,
                method='Geometric relief articulation and curved lip/groove following original petal contours; no bitmap editing',
                features=features,swept_rail=True,
                unchanged=['outer silhouette','photo opening','white mat','four snap positions','three magnet back','individual flower outlines'],
                max_final_height_mm=float(out.max()),
                rejected_iterations=['v2 pinwheel petals and doubled shell','v3 thin shell arc, serrated flower rim and rail crossbar'],
                cleanup=['round edited channels','remove thin shell arc','recess outer shoulder behind central shells'])
    (REV/'refinement.json').write_text(json.dumps(report,indent=2)+'\n')
    d=dict(original,id=ID,name='Shell & Acanthus · Sculpted v4',
           final_surface_file=str(target.relative_to(ROOT)),max_relief_mm=15,sculpted_moulding=True,
           refinement_record=str((REV/'refinement.json').relative_to(ROOT)))
    (ROOT/'source/designs-shell-sculpted-v4.json').write_text(json.dumps([d],indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()


