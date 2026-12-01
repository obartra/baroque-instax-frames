#!/usr/bin/env python3
"""Finite normal-view nominal bead coverage of complete uncut-film borders.

Read-only projection diagnostic, not all-angle optics, ordered support,
physical opacity, adhesion, retention, or a print approval.
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np,shapely
from shapely.geometry import LineString,Point,Polygon,box

def binding(p):return {'path':str(p.resolve()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def pieces(p):return list(p.geoms)if hasattr(p,'geoms')else[p]

def run(paths,config,translation,tops,output):
    if output.exists():raise ValueError('Preserve existing evidence; choose fresh output.')
    shift=np.asarray(translation,float)
    if shift.shape!=(2,)or not np.isfinite(shift).all():raise ValueError('Use explicit finite native XY translation.')
    if not tops or any(not np.isfinite(z)or z<=0 for z in tops)or tops!=sorted(set(tops)):
        raise ValueError('Use finite ascending unique positive TOPs.')
    k=json.loads(config.read_text());a=dict(np.load(paths/'ACTUAL-PATHS.npz',allow_pickle=False))
    from frame_native_parent_contacts import validate
    validate(a)
    if sorted(k['sheet_xy_mm'])!=[54,86]or sorted(k['image_xy_mm'])!=[46,62]:
        raise ValueError('Declare complete stock/image, with portrait rotation if needed.')
    if not k['poses']:raise ValueError('Use explicit stock/play poses.')
    borders=[];images=[]
    def rect(center,extent):
        c=np.asarray(center);e=np.asarray(extent)/2
        if not np.isfinite(c).all()or not np.isfinite(e).all()or np.min(e)<=0:raise ValueError('Invalid rectangle.')
        return box(*(c-e),*(c+e))
    for dx,dy,dz in k['poses']:
        center=np.asarray(k['sheet_center_xy'])+[dx,dy];ic=np.asarray(k['image_center_xy'])+[dx,dy]
        sheet=rect(center,k['sheet_xy_mm']);image=rect(ic,k['image_xy_mm'])
        if not sheet.covers(image):raise ValueError('Image must stay within full film.')
        borders.append(sheet.difference(image));images.append(image)
    white=shapely.union_all(borders);roi=box(*white.bounds).buffer(.6);bb=np.asarray(roi.bounds)+np.r_[shift,shift]
    pts,off=a['points'],a['offset'];lo=np.minimum.reduceat(pts,off[:-1])-a['width'][:,None]/2;hi=np.maximum.reduceat(pts,off[:-1])+a['width'][:,None]/2
    rows=[];allink=[]
    for z in tops:
        ids=np.flatnonzero((abs(a['z']-z)<1e-8)&(lo[:,0]<=bb[2])&(hi[:,0]>=bb[0])&(lo[:,1]<=bb[3])&(hi[:,1]>=bb[1]))
        if not len(ids):raise ValueError('A declared TOP has no positive paths in film ROI: '+str(z))
        lines=[LineString(pts[off[i]:off[i+1]]-shift)for i in ids]
        ink=shapely.union_all(shapely.buffer(lines,a['width'][ids]/2,quad_segs=12));allink.append(ink);combined=shapely.union_all(allink);missing=white.difference(combined)
        holes=[Polygon(r)for p in pieces(ink)if p.geom_type=='Polygon'for r in p.interiors if Polygon(r).covers(Point(k['image_center_xy']))]
        rows.append({'TOP':z,'positive_commands_in_roi':len(ids),'white_border_union_mm2':white.area,'uncovered_by_this_layer_mm2':white.difference(ink).area,'uncovered_by_all_declared_layers_through_here_mm2':missing.area,'all_missing_components':[{'geom_type':p.geom_type,'area_mm2':p.area,'bounds':list(p.bounds),'wkt':p.wkt}for p in pieces(missing)if not p.is_empty],'aperture_holes':[{'area_mm2':h.area,'bounds':list(h.bounds),'maximum_outside_any_shifted_image_mm2':max(h.difference(im).area for im in images),'minimum_edge_distance_to_any_shifted_image_mm':min(h.distance(im.exterior)for im in images)}for h in holes]})
        print(z,rows[-1]['uncovered_by_this_layer_mm2'],missing.area,flush=True)
    report={'status':'BOUNDED_NORMAL_NATIVE_FILM_PROJECTION_NOT_APPROVAL','producer':binding(Path(__file__).resolve()),'inputs':[binding(paths/'ACTUAL-PATHS.npz'),binding(paths/'PARSE-AUDIT.json'),binding(config)],'native_xy_translation_mm':shift.tolist(),'declared_TOPs':tops,'stock_mm':k['sheet_xy_mm'],'image_mm':k['image_xy_mm'],'poses':k['poses'],'nominal_bead_quadrant_segments':12,'rows':rows,'limits':['Every positive selected command retained, no area cutoff; missing components reported even when numerical.','All prior listed TOPs form an opaque projection union; this is not same-layer anchorage or actual physical bead-spread proof.','Z/thickness/low-angle rays are deliberately outside this normal2D scope. Use actual3D finite optical and ordered ancestry separately.'],'print_authorized':False}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--paths-directory',type=Path,required=True);p.add_argument('--optical-config',type=Path,required=True);p.add_argument('--native-xy-translation',nargs=2,type=float,required=True);p.add_argument('--top',nargs='+',type=float,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.paths_directory.resolve(),a.optical_config.resolve(),a.native_xy_translation,a.top,a.output.resolve())
