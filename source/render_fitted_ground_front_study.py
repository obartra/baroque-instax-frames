"""Actual-triangle review previews for unapproved collection fit-study fronts."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np,trimesh as tm
from manifold3d import Manifold
from critic_mesh_renderer import render
from render_utils import plt,camera
from solid_frame_ground import manifold,triangle_mesh
R=Path(__file__).resolve().parents[1]
def load(p):
    a=np.load(p);return tm.Trimesh(a['vertices'],a['faces'],process=False)
def rect(center,size,z):
    x,y=center;w,h=np.array(size)/2
    return tm.Trimesh([[x-w,y-h,z],[x+w,y-h,z],[x+w,y+h,z],[x-w,y+h,z]],[[0,1,2],[0,2,3]],process=False)
def border(ic,fc,film,image,z):
    fx0,fy0=fc-film/2;fx1,fy1=fc+film/2;ix0,iy0=ic-image/2;ix1,iy1=ic+image/2
    return tm.util.concatenate([rect([(x0+x1)/2,(y0+y1)/2],[x1-x0,y1-y0],z)for x0,y0,x1,y1 in [(fx0,fy0,ix0,fy1),(ix1,fy0,fx1,fy1),(ix0,fy0,ix1,iy0),(ix0,iy1,ix1,fy1)]])
def run(slug,study='fitted-front-study-r01'):
    P=R/'studies/frame-renewal'/slug/'r01'/study;C=json.loads((P/'PRE-CONVERSION-CONTRACT.json').read_text())
    source=load(P/'Carving-Uniform-Fit.npz');ground=load(P/'Solid-Rear-Ground.npz');mat=load(P/'Mat-Only.npz');g=manifold(ground)
    slab=Manifold.cube((400,400,.36)).translate((-200,-200,0));gg=triangle_mesh(g^slab);gb=triangle_mesh(g-slab)
    ic=np.array(C['image_center_xy_mm']);fc=np.array(C['film_room_center_xy_mm']);portrait=C['working_room_mm'][0]<C['working_room_mm'][1]
    film=np.array([54,86]if portrait else[86,54]);image=np.array([46,62]if portrait else[62,46])
    pieces=[(source,np.array([.13]*3)),(gb,np.array([.13]*3)),(gg,np.array([.60]*3)),(mat,np.array([.60]*3))]
    photo=[(border(ic,fc,film,image,-.001),np.array([.98]*3)),(rect(ic,image,-.001),np.array([.27,.36,.43]))]
    views=[('front',90,-90),('left oblique',38,-120),('right oblique',38,-60),('bottom low',15,-90)]
    dims=C['outline_mm'];fig,axs=plt.subplots(2,2,figsize=(14,13),dpi=135)
    for ax,(name,e,a)in zip(axs.flat,views):
        q=source.vertices@camera(e,a)[3];lim=(q[:,:2].min(0)-2,q[:,:2].max(0)+2)
        render(ax,pieces+photo,e,a,limits=lim,width=950,relief_shadows=False);ax.set_title(name)
    fig.suptitle(f'{slug.replace("-"," ").title()} · {dims[0]:.2f} × {dims[1]:.2f} mm fit-study candidate\nActual source + mat + bed-reaching ground · SIZE NOT SELECTED / UNAPPROVED',fontsize=13)
    fig.text(.5,.015,'Nominal film illustrated at mask ceiling only; seating, low-view film concealment, back and supports-off paths remain unverified.',ha='center',fontsize=8)
    fig.tight_layout(rect=[0,.035,1,.95]);fig.savefig(P/'FITTED-FRONT-ACTUAL-PREVIEWS.png');plt.close(fig);print(slug,'intended views',flush=True)
    fig,axs=plt.subplots(3,2,figsize=(14,16),dpi=135)
    allclay=[(source,np.array([.62]*3)),(ground,np.array([.62]*3)),(mat,np.array([.62]*3))]
    for i,(name,e,a)in enumerate([('front',90,-90),('left low',15,180),('bottom low',15,-90)]):
        q=source.vertices@camera(e,a)[3];lim=(q[:,:2].min(0)-2,q[:,:2].max(0)+2)
        for j,items in enumerate([[(source,np.array([.62]*3))],allclay]):
            render(axs[i,j],items,e,a,limits=lim,width=950,relief_shadows=False);axs[i,j].set_title(('Source only'if j==0 else'Source + additive mat/ground')+' · '+name)
    fig.suptitle('Matched actual-triangle construction comparison · sculpture/visible-ground review pending',fontsize=13);fig.tight_layout(rect=[0,0,1,.96]);fig.savefig(P/'SOURCE-VS-GROUND-ACTUAL-COMPARISON.png');plt.close(fig)
    report={'status':'MAKER_ACTUAL_MESH_PREVIEWS_NOT_APPROVAL','design':slug,'contract_sha256':hashlib.sha256((P/'PRE-CONVERSION-CONTRACT.json').read_bytes()).hexdigest(),'mesh_sha256':{n:hashlib.sha256((P/n).read_bytes()).hexdigest()for n in ['Carving-Uniform-Fit.npz','Solid-Rear-Ground.npz','Mat-Only.npz']},'preview_sha256':{n:hashlib.sha256((P/n).read_bytes()).hexdigest()for n in ['FITTED-FRONT-ACTUAL-PREVIEWS.png','SOURCE-VS-GROUND-ACTUAL-COMPARISON.png']},'method':'Actual triangles, fixed shared cameras/limits per comparison; no decorative AI retouching or depth exaggeration. Native gray/black parts are intended geometry-layer colors only, not a sliced color approval.','holds':['Nominal film ceiling only; floor+epsilon and reachable film poses need separate masking review.','Original carving geometry is uniformly transformed, but additive material may bury visible undersides; independent sculpture review required.','Size not selected by user, no full back, no native slice, no print.']}
    (P/'PREVIEW-MANIFEST.json').write_text(json.dumps(report,indent=2)+'\n');print(slug,'previews complete',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('designs',nargs='+');p.add_argument('--study',default='fitted-front-study-r01');args=p.parse_args()
    for slug in args.designs:run(slug,args.study)
