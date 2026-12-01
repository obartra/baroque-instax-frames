"""AUTHOR STUDY ONLY: one whole Cartesian lower flower complex.

No previous petal mesh, source height/depth/normal field, radial centre, tube,
added ribbon, image displacement or automatic rim is used. Source XY supplies
only a proposed whole visible perimeter. Actual section Z is hand-authored.
The author is not the independent approving critic of this geometry.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely,triangle
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-whole-lower-cartesian-a1-2026-11-23';OUT.mkdir(exist_ok=True)
f=.0944206008583691
source=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
contract=ROOT/'quality/source-FUL-lower-return-anatomy-2026-11-23/frozen-source-anatomy-and-XY-sections.json'
boundaries=ROOT/'quality/historical-flower-boundary-audit-2026-11-22/proposed-flower-boundaries.json'
flower=json.loads(boundaries.read_text())['flowers'][0]['outline_px']
# Complete lower source perimeter, not an individual petal's claimed free edge.
outer=np.array(flower[37:65],float)
# Proximal join is inferred UNDER neighbours/seedhead; no source organ count.
proximal=np.array([[152,301],[177,294],[201,285],[221,295],[238,314],[249,337],[255.6,355.5]],float)
edge=np.vstack([outer,proximal]);poly=shapely.Polygon(edge);assert poly.is_valid
# Explicit transverse section anchors, in source XY/native Z mm. The columns
# are NOT brightness samples; every row is an authored new carving hypothesis.
rows=[
 (285,[[105,4.6],[145,4.6],[175,4.55],[201,4.45],[225,4.6],[260,4.8]]),
 (300,[[105,5.8],[130,5.5],[160,4.7],[185,4.5],[201,4.5],[220,4.7],[245,5.0],[260,5.1]]),
 (320,[[105,6.4],[125,5.9],[150,5.1],[175,4.9],[190,5.0],[205,5.0],[225,5.2],[245,5.5],[260,5.4]]),
 (335,[[105,6.5],[125,6.0],[150,5.5],[175,5.6],[185,5.8],[197,5.8],[210,5.3],[230,5.25],[250,5.2],[260,5.0]]),
 (343,[[105,6.5],[125,6.0],[150,5.8],[175,6.1],[185,6.5],[195,6.8],[203,6.6],[212,5.8],[230,5.35],[250,5.0],[260,4.8]]),
 (350,[[105,6.5],[125,6.1],[150,6.0],[172,6.4],[184,7.0],[195,7.45],[201,7.25],[208,6.5],[218,5.65],[235,5.3],[255,4.9],[260,4.8]]),
 (357,[[105,6.4],[125,6.1],[150,6.2],[170,6.6],[181,6.95],[189,7.0],[195,6.15],[201,5.6],[208,5.95],[218,5.8],[235,5.3],[255,4.8],[260,4.8]]),
 (364,[[105,6.2],[130,6.0],[155,6.15],[171,6.45],[181,6.6],[187,6.4],[192,5.6],[197,5.15],[204,5.55],[215,5.75],[235,5.2],[254,4.8],[260,4.8]]),
 (372,[[105,6.0],[140,6.0],[168,6.2],[179,6.3],[187,5.9],[193,5.2],[198,5.15],[205,5.45],[216,5.65],[235,5.2],[252,4.85],[260,4.8]]),
 (380,[[105,5.8],[170,5.8],[183,5.9],[190,5.55],[195,5.05],[201,5.05],[208,5.35],[218,5.5],[238,5.05],[250,4.8],[260,4.8]]),
 (387,[[105,5.5],[180,5.5],[190,5.45],[196,5.05],[203,5.05],[210,5.3],[219,5.45],[235,5.1],[260,4.8]]),
 (394,[[105,5.2],[185,5.2],[194,5.15],[201,5.0],[208,5.15],[216,5.35],[235,5.1],[260,4.8]])]
# Source XY topology contains the entire visible lower complex, no fold notch.
bound=[]
for a,b in zip(edge,np.roll(edge,-1,axis=0)):
 for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)/.7))),endpoint=False):bound.append(a+t*(b-a))
bound=np.array(bound);xx,yy=np.meshgrid(np.arange(105,261,.7),np.arange(285,395,.7));inside=shapely.contains_xy(poly,xx,yy);points=np.vstack([bound,np.c_[xx[inside],yy[inside]]]);segs=np.c_[np.arange(len(bound)),np.roll(np.arange(len(bound)),-1)];tr=triangle.triangulate(dict(vertices=points,segments=segs),'pQ');px=tr['vertices'];ff=tr['triangles'][:,::-1]
rowvalues=np.stack([PchipInterpolator(np.array(a)[:,0],np.array(a)[:,1],extrapolate=True)(px[:,0]) for y,a in rows]);interp=PchipInterpolator([y for y,a in rows],rowvalues,axis=0);# pairwise evaluation without NxN expansion
# Piecewise Hermite coefficients evaluated at each vertex's own Y.
k=np.clip(np.searchsorted([y for y,a in rows],px[:,1],side='right')-1,0,len(rows)-2);dy=px[:,1]-np.array([y for y,a in rows])[k];ids=np.arange(len(px));coef=interp.c;z=((coef[0,k,ids]*dy+coef[1,k,ids])*dy+coef[2,k,ids])*dy+coef[3,k,ids]
world=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f];top=tm.Trimesh(np.c_[world,z],ff,process=False);np.savez_compressed(OUT/'whole-lower-authored-surface.npz',vertices=top.vertices,faces=top.faces);top.export(OUT/'whole-lower-open.ply')
# Explicit companion volume only for unapproved mass/edge inspection: paired
# vertical underside .5 mm in body/.32 at margin. No flat foundation/pad.
dist=shapely.distance(shapely.points(px),poly.boundary)*f;q=np.clip(dist/.5,0,1);q=q*q*(3-2*q);skin=.32+.18*q
solid=tm.creation.extrude_triangulation(world,ff,1.0);err,ii=cKDTree(world).query(solid.vertices[:,:2]);assert err.max()<1e-8;v=solid.vertices.copy();v[:,2]=np.where(v[:,2]>.5,z[ii],z[ii]-skin[ii]);solid.vertices=v;solid.fix_normals(multibody=False);solid.export(OUT/'whole-lower-closed-author-control.stl');np.savez_compressed(OUT/'whole-lower-closed-author-control.npz',vertices=solid.vertices,faces=solid.faces)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside AUTHOR',-30,-65,None),('low',5,-90,None)]):
 render(ax,[(solid,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('AUTHOR A1: one whole lower Cartesian complex · UNAPPROVED new anatomy/depth/underside');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
# Source/native front side-by-side at EXACT native XY to source coordinates.
from PIL import Image
fig,axs=plt.subplots(1,2,figsize=(13,7),dpi=170);src=np.asarray(Image.open(source));box=[100,280,265,400];axs[0].imshow(src);axs[0].set_xlim(box[0],box[2]);axs[0].set_ylim(box[3],box[1]);axs[0].set_aspect('equal');axs[0].plot(edge[:,0],edge[:,1],c='#00bfff',lw=.7);axs[0].set_title('Original source / proposed whole study boundary');# Front pixel coordinates achieved by render world limits then axis labels.
lo=np.array([(box[0]-627)*f,(628-box[3])*f]);hi=np.array([(box[2]-627)*f,(628-box[1])*f]);render(axs[1],[(solid,np.array([.6]*3))],90,-90,limits=(lo,hi),width=1300,relief_shadows=False);axs[1].set_title('Actual A1 full lower body, same XY/scale');fig.suptitle('Source pixels do not prescribe depth; complete outer body retained, no internal free fin seam');fig.tight_layout();fig.savefig(OUT/'source-versus-whole-lower.png');plt.close(fig)
planes=[340,350,360,370,382,391];fig,axs=plt.subplots(2,3,figsize=(13,7),dpi=160);sectiondata=[]
for ax,y in zip(axs.flat,planes):
 for m,c in [(solid,'#008dba'),(top,'#d34cb3')]:
  sec=m.section(plane_origin=[0,(628-y)*f,0],plane_normal=[0,1,0])
  if sec:
   for ent in sec.entities:
    s=ent.discrete(sec.vertices);ax.plot(s[:,0]/f+627,s[:,2],c=c,lw=1)
 ax.set_aspect(1/f);ax.grid(alpha=.25);ax.set_title('source Y='+str(y));ax.set_xlabel('source X px');ax.set_ylabel('AUTHORED native Z mm');sectiondata.append(dict(source_y_px=y,native_plane_y_mm=(628-y)*f))
fig.suptitle('A1 actual transverse sections: blue author volume / magenta authored face; no source Z');fig.tight_layout();fig.savefig(OUT/'actual-transverse-sections.png');plt.close(fig)
records=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in [source,contract,boundaries]]
study=dict(status='AUTHOR STUDY ONLY; no independent approval',author_role='historical_audit now acting as maker; must not approve own geometry',construction='One whole lower Cartesian transverse-section body, no old petal mesh or radial/annular chart. Explicit hand-authored XYZ sections; crown internal to body. Source boundary is proposed study perimeter only.',source_inputs=records,whole_proposed_outline_px=edge.tolist(),inferred_proximal_closure_px=proximal.tolist(),authored_section_rows=[dict(source_y_px=y,source_x_and_authored_z_mm=a) for y,a in rows],underside='New vertical paired .32mm margin/.50mm body author proposal, not measured source back, normal minimum or print calibration',source_Z_measured=False,ownership='One continuous lower fan/return/lower-lobe complex; new declared interpretation, not source petal count',current_limitations=['Single-valued front chart cannot establish hidden re-entrant back anatomy; genuine hidden lip topology remains unproved.','No installed overlap with other petals, centre, stem/leaf/ground; proximal/side border inferred and exposed in isolated view.','No source-specific fine carving added; broad primary-form comparison only.','Author control closure is unapproved and may require a different sculptural back after independent critique.'],top_vertices=len(top.vertices),top_faces=len(top.faces),closed_faces=len(solid.faces),closed_watertight=bool(solid.is_watertight),printed=False,approved=False)
(OUT/'study.json').write_text(json.dumps(study,indent=2)+'\n');(OUT/'sections.json').write_text(json.dumps(sectiondata,indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes());(OUT/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='sha256.json'},indent=2)+'\n');print('AUTHOR A1 built',len(top.faces),'top faces')
