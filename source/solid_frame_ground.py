"""Build supplemental bed-reaching ground without editing the upper sculpture.

Input is an already posed, uniformly scaled carving with an OPEN engineered
picture aperture. This does not fit a photo, create a back, approve sculpture,
or guarantee an unsupported-free native toolpath. Inspect the result and slice.
"""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
import trimesh as tm
from scipy import ndimage as ndi
from manifold3d import Manifold, Mesh64, CrossSection, FillRule
from critic_mesh_renderer import render
from render_utils import plt


def load_mesh(path):
    path=Path(path)
    if path.suffix.lower()=='.npz':
        data=np.load(path)
        return tm.Trimesh(data['vertices'],data['faces'],process=False)
    return tm.load(path,force='mesh',process=True)


def manifold(mesh):
    return Manifold(Mesh64(
        vert_properties=np.array(mesh.vertices,dtype=np.float64,order='C'),
        tri_verts=np.array(mesh.faces,dtype=np.uint64,order='C')))


def triangle_mesh(solid):
    data=solid.to_mesh64()
    return tm.Trimesh(np.asarray(data.vert_properties)[:,:3],
                      np.asarray(data.tri_verts),process=False)


def build_ground(carving, bed_z, *, pitch=.125, field_mm=None,
                 center_xy=(0.,0.), aperture_xy=(0.,0.),
                 cutters=None, max_backed_gap_area=120., protected_profile_xy=None):
    if pitch<=0: raise ValueError('pitch must be positive')
    center=np.asarray(center_xy,float)
    local=carving.copy(); local.apply_translation([-center[0],-center[1],0.])
    required=2*np.abs(local.bounds[:,:2]).max()+4
    field_mm=float(field_mm or np.ceil(required/pitch)*pitch)
    if field_mm<required-4: raise ValueError('field clips the carving')
    pixels=int(round(2*field_mm/pitch))
    if abs(pixels*pitch/2-field_mm)>1e-8:
        raise ValueError('field must be a multiple of half the grid pitch')
    limits=([-field_mm/2]*2,[field_mm/2]*2)
    fig,ax=plt.subplots()
    try:
        def depth(mesh,elev):
            ax.clear()
            return render(ax,[(mesh,np.array([.6]*3))],elev,-90,
                          limits=limits,width=pixels,return_buffers=True)['depth']
        front=depth(local,90)-bed_z
        rear=-np.flipud(depth(local,-90))-bed_z
        down=local.submesh([np.flatnonzero(local.face_normals[:,2]<-1e-4)],
                           append=True,repair=False)
        down.faces=down.faces[:,::-1]
        high=depth(down,90)-bed_z
    finally:
        plt.close(fig)
    front=front[1::2,1::2];rear=rear[1::2,1::2];high=high[1::2,1::2]
    n=front.shape[0]
    coords=-field_mm/2+.75*pitch+np.arange(n)*pitch
    occupied=np.isfinite(front)&np.isfinite(rear)
    void,count=ndi.label(~occupied)
    ap=np.asarray(aperture_xy,float)-center
    central=int(void[np.argmin(abs(coords-ap[1])),np.argmin(abs(coords-ap[0]))])
    outside=set(np.unique(np.r_[void[0],void[-1],void[:,0],void[:,-1]]))
    if central==0 or central in outside:
        raise ValueError('Expected a real enclosed central aperture; resolve the raw centre panel/opening first')
    allowed=occupied.copy();gaps=[]
    for label in range(1,count+1):
        if label in outside or label==central: continue
        mask=void==label; area=float(mask.sum()*pitch*pitch)
        if area<=max_backed_gap_area:
            allowed|=mask;gaps.append({'label':label,'area_mm2':area})
    labels,_=ndi.label(allowed);sizes=np.bincount(labels.ravel())
    allowed &= sizes[labels]>=16
    front_min=ndi.minimum_filter(np.where(occupied,front,np.inf),size=3)
    highest=np.where(np.isfinite(high),np.maximum(high,rear),rear)
    gap_columns=np.zeros_like(occupied)
    gap_columns[occupied]=(highest[occupied]-rear[occupied])>.5
    cap=np.where(gap_columns,front-.02,front_min-.02)
    top=np.minimum(highest+.15,cap);top[~occupied]=1.04
    # Optional source-specific appearance hypothesis. This leaves the original
    # carving untouched and grounds only its lowest underside in a declared
    # moulding region. It may leave upper-lip overhangs; native path review is
    # required rather than inferring supports-off from the presence of ground.
    profile_samples=0
    if protected_profile_xy is not None:
        from shapely import contains_xy
        px,py=np.meshgrid(coords+center[0],coords+center[1])
        profile=contains_xy(protected_profile_xy,px,py)&occupied
        top[profile]=np.minimum(rear[profile]+.15,front_min[profile]-.02)
        profile_samples=int(profile.sum())
    allowed &= np.isfinite(top)&(top>.05)
    cells=allowed[:-1,:-1]&allowed[1:,:-1]&allowed[:-1,1:]&allowed[1:,1:]
    yy,xx=np.where(cells);nv=n*n;ids=np.arange(nv).reshape(n,n)
    a=ids[yy,xx];b=ids[yy,xx+1];c=ids[yy+1,xx+1];d=ids[yy+1,xx]
    faces=[np.c_[a,b,c],np.c_[a,c,d],np.c_[a+nv,c+nv,b+nv],np.c_[a+nv,d+nv,c+nv]]
    pad=np.pad(cells,1)
    for boundary,i,j in [(~pad[:-2,1:-1],a,b),(~pad[1:-1,2:],b,c),
                         (~pad[2:,1:-1],c,d),(~pad[1:-1,:-2],d,a)]:
        keep=boundary[yy,xx];i=i[keep];j=j[keep]
        faces.extend([np.c_[i,i+nv,j+nv],np.c_[i,j+nv,j]])
    X,Y=np.meshgrid(coords+center[0],coords+center[1])
    vertices=np.r_[np.c_[X.ravel(),Y.ravel(),top.ravel()+bed_z],
                   np.c_[X.ravel(),Y.ravel(),np.full(nv,bed_z)]]
    mesh=tm.Trimesh(vertices,np.concatenate(faces),process=False)
    mesh.remove_unreferenced_vertices()
    if not mesh.is_watertight: raise ValueError('Raster terrain is not watertight')
    solid=manifold(mesh)
    if cutters is not None: solid=solid-manifold(cutters)
    # Exact projection removes raster-boundary overshoot/open outer mouths.
    polygons=CrossSection(manifold(carving).project().to_polygons(),FillRule.Positive).to_polygons()
    def area(p):
        return .5*np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
    exterior=CrossSection([p for p in polygons if area(p)>0],FillRule.Positive)
    height=float(carving.bounds[1,2]-bed_z+2.)
    solid=solid^exterior.extrude(height).translate((0.,0.,bed_z-1.))
    result=triangle_mesh(solid)
    if not result.is_watertight: raise ValueError('Final ground is not watertight')
    # Connected triangle shells are not material bodies: a sealed internal
    # cavity has a separate inward-oriented (negative-volume) shell. Keep the
    # geometry intact and disclose signed shell evidence instead of treating
    # every shell as a loose printable island.
    shell_volumes=[float(component.volume()) for component in solid.decompose()]
    report={'status':'SUPPLEMENTAL_GROUND_REQUIRES_CURRENT_REVIEWS_AND_NATIVE_PATH_AUDIT',
            'pitch_mm':pitch,'field_mm':field_mm,'bed_source_z':bed_z,
            'source_upper_mesh_modified':False,'faces':len(result.faces),
            'volume_mm3':float(result.volume),'body_count':int(result.body_count),
            'body_count_note':'Legacy triangle-connected shell count; not a count of disconnected positive material bodies.',
            'surface_shell_count':int(result.body_count),
            'oriented_component_volumes_mm3':shell_volumes,
            'positive_shells':sum(v>1e-9 for v in shell_volumes),
            'negative_cavity_shells':sum(v< -1e-9 for v in shell_volumes),
            'watertight':bool(result.is_watertight),'backed_gaps':gaps,
            'central_aperture_preserved':True,'exact_outer_projection_trim':True,
            'protected_profile_lowest_rear_cap_samples':profile_samples,
            'protected_profile_rule':'Optional declared region: lowest rear + .15 mm, cap at neighbouring front minimum - .02 mm; support-free status unproven.' if protected_profile_xy is not None else None,
            'limits':['Added ground can obscure low source boundaries; inspect actual matched views.',
                      'Native supports-off does not prove zero unanchored paths.',
                      'Photo room and full matching-back motion require separate checks.']}
    return result,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('carving',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--bed-z',required=True,type=float)
    p.add_argument('--pitch',type=float,default=.125);p.add_argument('--field',type=float)
    p.add_argument('--cutters',type=Path)
    p.add_argument('--aperture-xy',type=float,nargs=2,default=(0.,0.))
    args=p.parse_args()
    mesh,report=build_ground(load_mesh(args.carving),args.bed_z,pitch=args.pitch,
        field_mm=args.field,aperture_xy=args.aperture_xy,
        cutters=load_mesh(args.cutters)if args.cutters else None)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(args.output,vertices=mesh.vertices,faces=mesh.faces)
    report.update({'input':str(args.carving.resolve()),
        'input_sha256':hashlib.sha256(args.carving.read_bytes()).hexdigest(),
        'output':str(args.output.resolve()),
        'output_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest()})
    args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)


if __name__=='__main__': main()
