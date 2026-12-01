# SPDX-License-Identifier: MIT
"""Remove generated bottom rail material instead of widening the carving.

Source inner contours and the authored relief bound the visible material.
No ornamental feature is enlarged to hide mechanical requirements.
"""
import sys,json,hashlib
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
import shapely
import trimesh as tm
import manifold3d as md
from scipy import ndimage as ndi
from scipy.interpolate import RegularGridInterpolator
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from build_floral_rococo import drawing,aperture_for,choose_geometry,largest
from render_utils import plt

# Preserve double coordinates across sequential cuts. Trimesh's default
# float32 Boolean bridge produces sliver differences on this dense relief.
def manifold(m):
 result=md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype=np.float64,order='C',copy=True),tri_verts=np.array(m.faces,dtype=np.uint64,order='C',copy=True)))
 assert result.status()==md.Error.NoError,('Boolean input',result.status())
 return result
def native(m):
 q=m.to_mesh64();return tm.Trimesh(np.asarray(q.vert_properties)[:,:3],np.asarray(q.tri_verts),process=False)
def union64(meshes):
 return native(md.Manifold.batch_boolean([manifold(m) for m in meshes if len(m.faces)],md.OpType.Add))
def diff64(a,c):return native(manifold(a)-manifold(c))
def inter64(a,c):
 return native(manifold(a)^manifold(c)) if len(a.faces) and len(c.faces) else tm.Trimesh()
b.union=union64;b.diff=diff64;b.inter=inter64

OUT=ROOT/'build/no-false-bottom-rails';OUT.mkdir(parents=True,exist_ok=True)
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
DS=json.loads((ROOT/'source/designs-current.json').read_text())
PREV=Path('/Users/os/Downloads/Updated-Frame-Designs/Projects')

def contour(mask,cx,cy,factor):
 fig,ax=plt.subplots();loops=ax.contour(mask.astype(float),levels=[.5]).allsegs[0];plt.close(fig)
 return max([shapely.Polygon(np.c_[(q[:,0]-cx)*factor,(cy-q[:,1])*factor]).buffer(0) for q in loops if len(q)>8],key=lambda p:p.area)

def height_cap(poly,h,cx,cy,factor):
 x0,y0,x1,y1=poly.bounds;xx,yy=np.meshgrid(np.arange(x0-.3,x1+.4,.16),np.arange(y0-.3,y1+.4,.16));xy=np.c_[xx.ravel(),yy.ravel()]
 z=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),h,bounds_error=False,fill_value=1.301)(np.c_[cy-xy[:,1]/factor,cx+xy[:,0]/factor]);z=np.maximum(z,1.301)
 n=len(xy);ids=np.arange(n).reshape(xx.shape);a,c,d,e=[q.ravel() for q in [ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]]];faces=np.vstack([np.c_[a,c,d],np.c_[a,d,e]])
 rim=list(ids[0])+list(ids[1:,-1])+list(ids[-1,-2::-1])+list(ids[-2:0:-1,0]);walls=np.vstack([[[a,c,c+n],[a,c+n,a+n]] for a,c in zip(rim,rim[1:]+rim[:1])])
 m=tm.Trimesh(np.vstack([np.c_[xy,z],np.c_[xy,np.full(n,-.1)]]),np.vstack([faces,faces[:,::-1]+n,walls]));m.fix_normals();assert m.is_volume
 return b.inter(m,b.extrude(poly,-.1,15))

def one(f,d):
 slug=f['slug'];q=OUT/slug;q.mkdir(exist_ok=True);source=PREV/(slug+'-Updated-Petals.3mf')
 mat,old,back=[b.read_project_mesh(source,i) for i in [1,2,4]]
 rgb,gold,solid,pix,cx,cy,f0=drawing(d);a=aperture_for(d);outer,pos,_,_,_,factor,_,join=choose_geometry(d,pix,f0,a)
 source_hole=contour(largest(solid & ~gold),cx,cy,factor)
 h=np.load(ROOT/d['final_surface_file']).astype(float)
 # Include low inferred background that had been filled with a plain CAD rail.
 raised=ndi.binary_closing(h>1.45,iterations=2)
 fill=ndi.binary_fill_holes(raised)
 height_hole=contour(largest(fill & ~raised),cx,cy,factor)
 bottom=shapely.box(-64,-64,64,a.bounds[1]+2.0)
 protected=shapely.GeometryCollection()
 if slug=='botanical-garland':
  protected=shapely.from_wkt((ROOT/'build/organic-petals-v2'/slug/'modified-regions.wkt').read_text()).buffer(.25)
 # Socket geometry is functional, not a license to extend a visible rail.
 guards=shapely.union_all([shapely.box(x-3.6,y-3.6,x+3.6,y+3.6) for x,y in pos])
 region=bottom.difference(protected).difference(guards)
 clear=source_hole.union(height_hole).intersection(region).buffer(-.025).buffer(.025)
 # Cap the remainder by the actual authored source relief: removes the raised
 # generated moulding rather than leaving its lower rectangular shelf.
 cap=height_cap(region,h,cx,cy,factor)
 # Keep the original Manifold identity throughout the CSG operation. Serial
 # mesh round-trips lose source-face relations at near-coplanar intersections.
 original=manifold(old)
 cutters=manifold(b.extrude(clear,.679,14))+(manifold(b.extrude(region,-.1,15))-manifold(cap))
 corrected=original-cutters
 assert corrected.status()==md.Error.NoError
 added=float(abs((corrected-original).volume()))
 print('SUBTRACTION_CHECK',slug,added,flush=True)
 assert added<.003,('Added frame material',added)
 new=b.check(native(corrected),'bottom rail corrected')
 assert abs(b.inter(new,mat).volume)<.001
 assert abs(b.inter(new,b.extrude(a.buffer(.62),-.1,15)).volume)<.001
 portrait=f['orientation']=='portrait'
 for p in pos:
  roof=b.box(2,3.9,.15,4.85,p) if portrait else b.box(3.9,2,.15,4.85,p)
  assert abs(b.inter(new,roof).volume-roof.volume)<.002,('socket roof',p)
 mounted=new.copy();mounted.apply_translation([0,0,b.MATE]);assert abs(b.inter(mounted,back).volume)<.015
 b.check(b.union([new,mat]),'complete front')
 target=q/(slug+'-Bottom-Rail-Corrected.3mf')
 with ZipFile(source) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
 files['3D/Objects/object_2.model']=b.write_mesh(new,2)
 main=E.fromstring(files['3D/3dmodel.model']);ns={'m':b.NS}
 for tag,text in [('Title',f['name']+' · corrected bottom rim'),('Description','Local review correction removing artificial bottom rail material. Matching mat, photo aperture and back retained. No print submitted.')]:
  element=main.find(f"m:metadata[@name='{tag}']",ns)
  if element is not None:element.text=text
 files['3D/3dmodel.model']=E.tostring(main,xml_declaration=True,encoding='UTF-8')
 cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));cfg.find("plate/metadata[@key='plater_name']").set('value',f['name']+' · corrected bottom rim')
 files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
 with ZipFile(target,'w',ZIP_DEFLATED) as z:
  for n,v in files.items():z.writestr(n,v)
 with ZipFile(source) as z,ZipFile(target) as nz:
  assert all(z.read(f'3D/Objects/object_{i}.model')==nz.read(f'3D/Objects/object_{i}.model') for i in [1,4])
 for m,n in [(mat,'mat'),(new,'front-ornament'),(back,'back')]:m.export(q/(n+'.stl'))
 rec=dict(design=f['name'],slug=slug,project=str(target),source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),project_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),removed_mm3=float(old.volume-new.volume),added_mm3=added,source_hole_bounds=list(source_hole.bounds),height_hole_bounds=list(height_hole.bounds),photo_aperture_unchanged=True,mat_back_bytes_unchanged=True,closed_socket_roofs_checked=True,watertight=True,source_relief_caps_bottom=True,decorative_flower_regions_protected=True,print_submitted=False,published=False,physical_test=False)
 (q/'checks.json').write_text(json.dumps(rec,indent=2)+'\n');print('CORRECTED',rec,flush=True)

if __name__=='__main__':
 for f,d in zip(CAT,DS):
  if f['slug'] in ['segmental-arch','botanical-garland']:one(f,d)
