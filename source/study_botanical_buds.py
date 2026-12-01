"""Eleven source-specific wrapped buds with distinct pedicels, unapproved."""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay,cKDTree
from paths import ROOT
from volumetric_carving_primitives import swept_branch
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-wrapped-buds-v1-2026-11-22';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/body-unit-contract-v2/rail-corner-extension/proposed-extension-units.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
# Basal centre height, front depth, back depth, longitudinal lean, side lean.
POSES={'TR-BUD1':(4.7,1.30,.75,.22,-.15),'BL-BUD1':(4.6,1.0,.6,.2,.1),'BL-BUD2':(4.65,1.2,.7,.3,-.1),'BL-BUD3':(4.7,1.10,.65,-.2,.12),'LU-BUD1':(4.65,1.2,.65,.25,.10),'LU-BUD2':(4.55,.95,.55,.1,-.1),'LU-BUD3':(4.7,1.15,.7,.2,.15),'RU-BUD1':(4.7,1.25,.7,.25,-.12),'LL-BUD1':(4.65,1.10,.65,.2,.10),'LL-BUD2':(4.55,1.0,.6,.15,-.10),'LL-BUD3':(4.7,1.2,.7,.2,.1)}
records=[];groups={}
for unit in data['units']:
 if unit['id'] not in POSES:continue
 ident=unit['id'];root,front,back,lean,sidelean=POSES[ident];boundary_px=unit['visible_margin_runs_px'][0];xy=world(boundary_px);xy=np.vstack([xy,xy[0]]) if not np.array_equal(xy[0],xy[-1]) else xy;d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];edge=CubicSpline(d,xy,bc_type='periodic')(np.linspace(0,d[-1],350,endpoint=False));poly=shapely.Polygon(edge)
 xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.045),np.arange(poly.bounds[1],poly.bounds[3],.045));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,*grid.T)];points=np.vstack([edge,grid]);faces=Delaunay(points).simplices;c=points[faces].mean(axis=1);faces=faces[shapely.contains_xy(poly.buffer(1e-8),*c.T)]
 center=np.array(poly.centroid.coords[0]);spine=world(unit['spine_root_to_tip_px']);axis=spine[-1]-spine[1];axis/=np.linalg.norm(axis);normal=np.array([-axis[1],axis[0]]);long=(points-center)@axis;cross=(points-center)@normal;L=max(abs(long).max(),.1);W=max(abs(cross).max(),.1);rho=np.clip(shapely.distance(shapely.points(points),poly.boundary)/max(shapely.distance(shapely.points(points),poly.boundary).max(),1e-8),0,1);bulge=np.sin(rho*np.pi/2)**.55;base=root+lean*long/L+sidelean*cross/W
 top=base+front*bulge*(1+.10*np.tanh(long/L*2));bottom=base-back*bulge
 for j,path in enumerate(unit['internal_fold_paths_px']):
  line=world(path);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];curve=CubicSpline(k,line,bc_type='natural');t=np.linspace(0,k[-1],700);sample=curve(t);distance,ids=cKDTree(sample).query(points);f=ids/699.;taper=np.sin(np.pi*f)**.8*bulge
  top-= (.12+.025*j)*np.exp(-(distance/(.10+.02*j))**2)*taper
  # Actual unequal convex wrapped sepal shoulders, not only engraved seams.
  top+=(.17+.035*j)*np.exp(-((distance-(.25+.04*j))/(.22+.02*j))**2)*taper
 N=len(points);inside=np.arange(len(edge),N);lower=np.arange(N);lower[inside]=N+np.arange(len(inside));vertices=np.vstack([np.c_[points,top],np.c_[points[inside],bottom[inside]]]);top[:len(edge)]=base[:len(edge)];vertices[:len(edge),2]=base[:len(edge)]
 mesh=tm.Trimesh(vertices,np.vstack([faces,lower[faces[:,::-1]]]),process=False);mesh.fix_normals();assert mesh.is_volume;mesh.export(OUT/f'{ident}-wrapped-body.stl')
 # Pedicel connects the source-visible stem/root to the body underside.
 route=spine[:3];xyz=np.c_[route,[3.7,root-.25,root]];stem=swept_branch(xyz,[.30,.24,.32],[.25,.22,.28],profile='carved');stem.export(OUT/f'{ident}-pedicel.stl');groups.setdefault(ident.split('-')[0],[]).extend([mesh,stem]);records.append({'id':ident,'source_unit':unit,'authored_pose':POSES[ident],'bud_sha256':hashlib.sha256((OUT/f'{ident}-wrapped-body.stl').read_bytes()).hexdigest(),'hidden_root_proposed':True,'source_species_unknown':True});print('BUILT',ident,flush=True)
for group,parts in groups.items():
 fig,axs=plt.subplots(1,3,figsize=(13,5),dpi=160)
 for ax,e,a in zip(axs,[90,25,-25],[-90,-120,-60]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1000,relief_shadows=False)
 fig.suptitle(group+' wrapped buds + pedicels · unapproved actual mesh');fig.tight_layout();fig.savefig(OUT/f'{group}-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED anatomical proposal, not installed frame','source_sha256':hashlib.sha256(raw).hexdigest(),'buds':records,'physical_calibration':False,'printed':False},indent=2)+'\n')
