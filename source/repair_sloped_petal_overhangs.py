# SPDX-License-Identifier: MIT
"""Local review candidates: natural flower silhouettes, rail-grown undersides.

Does not overwrite the catalog, publish, or submit prints. Existing mat/back
bytes and functional socket geometry are retained. Angles are from vertical.
"""
import json, sys, hashlib, os
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
import shapely
import trimesh as tm
from scipy.interpolate import RegularGridInterpolator, splprep, splev
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from build_floral_rococo import drawing, aperture_for, choose_geometry, petal_overlap
from sculpt_botanical_petals import FLOWERS, flower_surface

OUT = ROOT/'build'/os.environ.get('BAROQUE_PETAL_REVIEW_DIR','sloped-petal-review')
OUT.mkdir(parents=True, exist_ok=True)
CAT = json.loads((ROOT/'catalog/current.json').read_text())['frames']
DESIGNS = json.loads((ROOT/'source/designs-current.json').read_text())
ANGLE = float(os.environ.get('BAROQUE_PETAL_ANGLE_FROM_VERTICAL','30'))
TAN = np.tan(np.radians(ANGLE))

def polygons(p):
    return [p] if p.geom_type == 'Polygon' else list(p.geoms)

def botanical_contours(cx, cy, factor):
    contours=[]
    for f in FLOWERS:
        spline,_=splprep(np.array(f['outline']).T,s=.15,per=True)
        xy=np.array(splev(np.linspace(0,1,900,endpoint=False),spline)).T
        contours.append(shapely.Polygon(np.c_[(xy[:,0]-cx)*factor,(cy-xy[:,1])*factor]))
    return contours

def natural_petals(d, inner, aperture, gold, cx, cy, factor):
    if d['id'].startswith('16'):
        # Full independently authored flower contours. The previous circular
        # masks also selected the nearby straight moulding and ground.
        p=shapely.union_all(botanical_contours(cx,cy,factor)).intersection(inner)
    else:
        # Traced organic gates, without the old circular crops or raster
        # pixel steps. Gates were authored against the original source art.
        p=shapely.union_all([shapely.Polygon(x).buffer(0) for x in d['petal_overlap_outline_regions_mm']])
        p=p.buffer(.14).buffer(-.14).intersection(inner)
    assert p.intersection(aperture.buffer(.65)).area < .001, 'Contour crosses photo opening'
    return shapely.union_all([x for x in polygons(p) if x.area>.15])

def field_solid(poly, h, cx, cy, factor, inner, organic_full_contour=False):
    """Closed two-surface solid clipped to a full organic contour.

    Underside starts at the existing rail foundation and rises 1/tan(30)
    for every mm inward. It never descends onto the mat. Top lip is eased
    toward a printable .72 mm edge, rather than a tall extruded wall.
    """
    x0,y0,x1,y1=poly.bounds
    xs=np.arange(x0-.25,x1+.5,.16);ys=np.arange(y0-.25,y1+.5,.16)
    xx,yy=np.meshgrid(xs,ys);xy=np.c_[xx.ravel(),yy.ravel()]
    pts=shapely.points(xy)
    dist=shapely.distance(pts,inner.boundary)
    inside=shapely.contains_xy(inner,xy[:,0],xy[:,1])
    signed=np.where(inside,dist,-dist)
    bottom=1.30+np.maximum(signed+.80,0)/TAN
    raw=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),h,bounds_error=False,fill_value=1.301)(np.c_[cy-xy[:,1]/factor,cx+xy[:,0]/factor])
    edge=shapely.distance(pts,poly.boundary)
    # Root strip does not taper at the artificial union seam. The organic
    # petal edge receives a rounded shoulder, hiding the support wedge.
    w=np.clip(edge/.9,0,1);w=w*w*(3-2*w)
    top=np.maximum(bottom+.72,bottom+.72+(raw-bottom-.72)*w)
    # Feather into the original rail over a .7 mm exterior anchor.
    if organic_full_contour:
        top=np.where(signed<-.8,np.maximum(raw,bottom+.04),top)
    else:
        # The exterior patch edge is an artificial replacement seam, not a
        # petal rim; retain the surrounding surface all the way to that seam.
        top=np.where(signed<0,np.maximum(raw,bottom+.72),top)
    ids=np.arange(len(xy)).reshape(xx.shape)
    a,bb,c,dd=[v.ravel() for v in (ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1])]
    ff=np.vstack([np.c_[a,bb,c],np.c_[a,c,dd]])
    n=len(xy);rim=list(ids[0])+list(ids[1:,-1])+list(ids[-1,-2::-1])+list(ids[-2:0:-1,0])
    walls=np.vstack([[[a,bb,bb+n],[a,bb+n,a+n]] for a,bb in zip(rim,rim[1:]+rim[:1])])
    m=tm.Trimesh(np.vstack([np.c_[xy,top],np.c_[xy,np.full(n,1.30)]]),np.vstack([ff,ff[:,::-1]+n,walls]))
    m.fix_normals();assert m.is_volume
    clipped=b.inter(m,b.extrude(poly,1.29,14))
    # Form the underside with exact planar booleans. Interpolating a sampled
    # min-distance field across a corner rounds the crease and can silently
    # produce a shallower (39 degree) underside despite a 30 degree formula.
    # A convex inner rail is the intersection of edge half-planes; the area
    # above its minimum-distance ramp is the union of these exact wedges.
    coords=np.asarray(inner.simplify(.015,preserve_topology=True).exterior.coords)
    center=np.asarray(inner.centroid.coords[0]);corners=np.array([[x0,y0],[x0,y1],[x1,y0],[x1,y1]])
    wedges=[]
    for a,bb in zip(coords[:-1],coords[1:]):
        edge=bb-a;normal=np.array([-edge[1],edge[0]])/np.linalg.norm(edge)
        if np.dot(center-a,normal)<0:normal=-normal
        if ((corners-a)@normal).min()>(14-1.3)*TAN-.8:continue
        block=b.box(x1-x0+.5,y1-y0+.5,12.7,1.3,((x0+x1)/2,(y0+y1)/2))
        wedge=tm.intersections.slice_mesh_plane(block,plane_normal=[-normal[0]/TAN,-normal[1]/TAN,1],plane_origin=[*a,1.3+.8/TAN],cap=True)
        if len(wedge.faces) and wedge.is_volume:wedges.append(wedge)
    assert wedges
    return b.inter(clipped,b.union(wedges))

def one(d):
    frame=next(f for f in CAT if f['id']==d['id'])
    q=OUT/frame['slug'];q.mkdir(exist_ok=True)
    source=ROOT/frame['model']
    if not d.get('petal_overlap_regions_mm'):
        record=dict(design=frame['name'],slug=frame['slug'],changed=False,reason='No inward flower contour is cut by the mat boundary; no mat-grounded overflow additions.',project=str(source),physical_test=False)
        (q/'checks.json').write_text(json.dumps(record,indent=2)+'\n');return record
    rgb,gold,solid,pix,cx,cy,f0=drawing(d);aperture=aperture_for(d)
    outer,positions,_,centers,film,factor,growth,join=choose_geometry(d,pix,f0,aperture)
    inner=aperture.buffer(6.5,join_style=join)
    oldpetals=petal_overlap(d,gold,cx,cy,factor,inner,aperture)
    petals=natural_petals(d,inner,aperture,gold,cx,cy,factor)
    mat,old,back=[b.read_project_mesh(source,i) for i in (1,2,4)]
    # Remove the former vertical mat-grounded prisms, including old incorrect
    # ground/rail projections. Only the open mat region is cleared.
    clipped=b.diff(old,b.extrude(inner,.679,14))
    h=np.load(ROOT/d['final_surface_file']).astype(float)
    solids=[]
    if d['id'].startswith('16'):
        full_contours=botanical_contours(cx,cy,factor)
        # Replace each complete bowl, not only its cut-off inner tip. The
        # legacy rim cleanup blended those tips back into the flattened field.
        yy,xx=np.indices(h.shape)
        for f in FLOWERS:
            surface,w,_=flower_surface(dict(f,disable_legacy_rim_cleanup=True),xx,yy,h,factor)
            h=h*(1-w)+surface*w
        cut=shapely.union_all(full_contours).buffer(.08)
        clipped=b.diff(clipped,b.extrude(cut,1.32,14))
    else:
        # Reconstruct the whole local flower/rail crossing, rather than leave
        # the old CAD moulding line running through the petal at its root.
        raw=np.load(ROOT/d['surface_file']).astype(float)
        h=np.maximum(h,raw)
        yy,xx=np.indices(h.shape);x,y=(xx-cx)*factor,(cy-yy)*factor
        sample=shapely.points(x[::4,::4].ravel(),y[::4,::4].ravel())
        distance=shapely.distance(sample,inner).reshape(x[::4,::4].shape)
        from scipy import ndimage as ndi
        distance=ndi.zoom(distance,(h.shape[0]/distance.shape[0],h.shape[1]/distance.shape[1]),order=1)[:h.shape[0],:h.shape[1]]
        profile=np.array(d['moulding_profile']);mould=np.interp(distance,profile[:,0],profile[:,1],left=1.301,right=1.301)
        mould[shapely.contains_xy(inner,x,y)]=1.301
        h=np.maximum(h,mould)
        full_contours=[p.union(p.buffer(4.0).difference(inner).intersection(outer)) for p in polygons(petals)]
        cut=shapely.set_precision(shapely.union_all(full_contours).difference(inner).buffer(.002),.00001)
        clipped=b.diff(clipped,b.extrude(cut,1.32,14))
    for full in full_contours:
        solids.append(field_solid(full,h,cx,cy,factor,inner,organic_full_contour=d['id'].startswith('16')))
    new=b.union([clipped]+solids)
    portrait=d['orientation']=='portrait'
    cuts=b.union([b.rotate_mesh(b.socket((y,-x)),True) if portrait else b.socket((x,y)) for x,y in positions])
    new=b.check(b.diff(new,cuts),'sloped ornament')
    for p in positions:
        roof=b.box(2,3.9,.15,4.85,p) if portrait else b.box(3.9,2,.15,4.85,p)
        assert abs(b.inter(new,roof).volume-roof.volume)<.002, ('Socket roof',p)
    mounted=new.copy();mounted.apply_translation([0,0,b.MATE])
    interference=abs(b.inter(mounted,back).volume)
    assert interference<.015, ('Matching back interference',interference)
    assert new.bounds[1,2]<14
    assert abs(b.inter(mat,new).volume)<.001
    # All new flower material is lifted from the mat, attached through rail.
    over=b.inter(new,b.extrude(inner.buffer(-.02),.68,14))
    lower=b.inter(over,b.extrude(inner.buffer(-.10),.68,.60))
    assert abs(lower.volume)<.001, 'Mat-grounded wall remains'
    assert abs(b.inter(new,b.extrude(aperture.buffer(.64),-.1,15)).volume)<.001
    b.check(b.union([mat,new]),'fused front')
    native=q/(frame['slug']+'-Sloped-Petals-Review.3mf')
    with ZipFile(source) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
    files['3D/Objects/object_2.model']=b.write_mesh(new,2)
    profile=Path('/Users/os/Downloads/Floral-Instax-v0.3.0-Profiles')/frame['slug']/(frame['slug']+'-P2S-2-Color.3mf')
    with ZipFile(profile) as z:settings=json.loads(z.read('Metadata/project_settings.config'))
    settings.update(filament_colour=['#B5B5B5','#181818'],enable_support='0',brim_type='no_brim')
    files['Metadata/project_settings.config']=json.dumps(settings,indent=2).encode()
    config=E.fromstring(files['Metadata/model_settings.config'])
    for meta in config.find("object[@id='5']").iter('metadata'):
        if meta.get('key')=='extruder':meta.set('value','2')
    config.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)))
    for plate,label in zip(config.findall('plate'),[frame['name']+' · sloped petals REVIEW',frame['name']+' · unchanged matching back']):
        plate.find("metadata[@key='plater_name']").set('value',label)
        plate.find("metadata[@key='filament_maps']").set('value','1 2')
    files['Metadata/model_settings.config']=E.tostring(config,xml_declaration=True,encoding='UTF-8')
    with ZipFile(native,'w',ZIP_DEFLATED) as z:
        for n,data in files.items():z.writestr(n,data)
    # Verify unchanged functional/color parts are exact bytes, not rounded
    # re-exports, and unchanged ornament outside the inner boundary.
    with ZipFile(source) as z,ZipFile(native) as nz:
        assert all(z.read(f'3D/Objects/object_{i}.model')==nz.read(f'3D/Objects/object_{i}.model') for i in (1,4))
    for mesh,name in [(mat,'mat'),(new,'front-ornament'),(back,'back')]:mesh.export(q/(name+'.stl'))
    record=dict(design=frame['name'],slug=frame['slug'],changed=True,project=str(native),source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),project_sha256=hashlib.sha256(native.read_bytes()).hexdigest(),old_overlap_area_mm2=oldpetals.area,new_overlap_area_mm2=petals.area,overhang_angle_from_vertical_deg=ANGLE,underside_angle_above_bed_deg=90-ANGLE,minimum_petal_edge_thickness_mm=.72,mat_back_bytes_unchanged=True,mat_interference_mm3=float(abs(b.inter(mat,new).volume)),back_interference_mm3=interference,closed_socket_roofs_checked=True,watertight=True,single_connected_ornament=True,supports=False,print_submitted=False,physical_test=False,max_z_mm=float(new.bounds[1,2]))
    (q/'checks.json').write_text(json.dumps(record,indent=2)+'\n')
    (q/'petals.wkt').write_text(petals.wkt)
    print('READY',frame['name'],record['old_overlap_area_mm2'],record['new_overlap_area_mm2'],flush=True)
    return record

if __name__=='__main__':
    rows=[]
    for d in DESIGNS:
        if len(sys.argv)==1 or any(x in d['id'] for x in sys.argv[1:]):rows.append(one(d))
    (OUT/'checks.json').write_text(json.dumps(rows,indent=2)+'\n')
