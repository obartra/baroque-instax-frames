"""Configured Instax open carrier with immutable original snap masters.

Constructs mechanical geometry, never copies a finished back. Source-specific
carrier/projection/root/tail configuration must be resolved and independently
reviewed. This diagnostic neither slices nor dispatches nor approves a pair.
"""
from pathlib import Path
import argparse, importlib.metadata, json, itertools, platform
import numpy as np
import trimesh
import shapely
from shapely import wkt
from shapely.geometry import Polygon, Point, box
from shapely.affinity import rotate, translate, scale
from shapely.ops import unary_union
from manifold3d import Manifold, Mesh64, OpType
import frame_factory_configured_assembly as a
import frame_factory_back_invariants as invariants

class Geometry:
    def __init__(self): self.extrusions=[]
    def mesh(self,v,f):
        m=Manifold(Mesh64(np.array(v,dtype=np.float64,order='C'),np.array(f,dtype=np.uint64,order='C')))
        self.check(m);return m
    def check(self,m):
        if str(m.status())!='Error.NoError': raise a.ContractError('Manifold status: '+str(m.status()))
        return m
    def load(self,b):
        v,f=a.arrays(a.binding(b));return self.mesh(v,f)
    def union(self,items):
        items=list(items)
        for m in items:self.check(m)
        return self.check(Manifold.batch_boolean(items,OpType.Add)) if items else Manifold()
    def tri(self,m):
        self.check(m);q=m.to_mesh64();return np.array(q.vert_properties)[:,:3],np.array(q.tri_verts,dtype=np.int64)
    def ex(self,p,z,h,label='unlabelled'):
        if not np.isfinite([z,h]).all() or h<=0: raise a.ContractError('finite positive extrusion required')
        if p.is_empty:
            self.extrusions.append({'label':label,'kind':'empty_set_identity','components':0});return Manifold()
        if p.geom_type=='MultiPolygon':
            self.extrusions.append({'label':label,'kind':'all_polygon_components','components':len(p.geoms),'areas_mm2':[q.area for q in p.geoms]})
            return self.union(self.ex(q,z,h,label+f'/component-{i}') for i,q in enumerate(p.geoms))
        if p.geom_type!='Polygon' or not p.is_valid or p.area<=0: raise a.ContractError('valid positive polygon required; no silent repair or lower-dimensional filtering')
        if not np.isfinite(np.asarray(p.exterior.coords)).all() or any(not np.isfinite(np.asarray(r.coords)).all()for r in p.interiors): raise a.ContractError('finite polygon coordinates required')
        self.extrusions.append({'label':label,'kind':'polygon','area_mm2':p.area,'holes':len(p.interiors),'dropped_components':0})
        m=trimesh.creation.extrude_polygon(p,h,engine='earcut');m.apply_translation([0,0,z]);return self.mesh(m.vertices,m.faces)
    def box(self,w,d,h,z,xy=(0,0)):
        m=trimesh.creation.box([w,d,h]);m.apply_translation([*xy,z+h/2]);return self.mesh(m.vertices,m.faces)
    def cyl(self,x,y,r,z,h):
        m=trimesh.creation.cylinder(r,h,sections=96);m.apply_translation([x,y,z+h/2]);return self.mesh(m.vertices,m.faces)
    def pose(self,m,site,z=0):return m.rotate([0,0,site['rotation_deg']]).translate([*site['xy'],z])

# Full original spring and bearing platform, in millimetres, never art-scaled.
SPRING={'beam_mm':[15,.95,3.4],'beam_center_abs_xy':[18.5,27.9],
        'tip_center_abs_xy':[11.5,27.65],'tip_ellipse_radii_mm':[1.15,.8],
        'moat_center_abs_xy':[18.25,28.1],'moat_half_size_mm':[7.55,1.9],
        'moat_corner_radius_mm':.85,'moat_z_from_rear_mm':-.02,'moat_height_mm':3.65,
        'attachment_center_abs_xy':[26,27.9],'attachment_half_size_mm':[1.2,2.]}

def validate(k):
    if k.get('schema')!='frame-configured-original-snap-back/v1':raise a.ContractError('unknown back schema')
    if k.get('claim') not in ['period_inspired','identified_object_reproduction','original_design']:raise a.ContractError('explicit claim required')
    if k['platform']['room_mm']!=[86.3,54.3,1.2] or k['platform']['hardware_scale']!=1 or k['platform']['peg_height_mm']!=8:raise a.ContractError('unqualified photo room or scaled/truncated original hardware')
    if not np.array_equal(a.matrix(k['platform']['to_installed_4x4'],hardware=True),np.eye(4)):raise a.ContractError('rotated platform needs separately qualified adapter')
    if k['spring_platform']!=SPRING:raise a.ContractError('changed spring geometry needs qualification')
    if len(k['sites'])!=3 or len(k['magnet_centers'])!=3:raise a.ContractError('three complete connector and magnet sites required')
    for site in k['sites']:
        if len(site['xy'])!=2 or not np.isfinite([*site['xy'],site['rotation_deg']]).all():raise a.ContractError('finite XY sites only')
    if not np.isfinite(k['magnet_centers']).all() or np.asarray(k['magnet_centers']).shape!=(3,2):raise a.ContractError('invalid magnet sites')
    for rec in k['dependencies']:a.binding(rec)
    master=json.loads(a.binding(k['platform']['canonical_profile_manifest']).read_text())
    if master['profile_id']!='original-instax-split-snap-8mm-v1':raise a.ContractError('unqualified hardware profile')
    for rec in master['source_helpers']+[master['peg'],master['socket']]:a.binding(rec)
    # Geometric dimensions complement, rather than replace, exact master binding.
    v,_=a.arrays(a.binding(master['peg']))
    if np.ptp(v[:,2])!=8:raise a.ContractError('full original peg height lost')
    room=wkt.loads(k['room_wkt'])
    if room.geom_type!='Polygon' or not room.is_valid:raise a.ContractError('invalid room polygon')
    if not np.allclose(np.array(room.bounds)[2:]-np.array(room.bounds)[:2],[86.3,54.3],rtol=0,atol=1e-12):raise a.ContractError('room envelope differs from qualified platform')
    if k['back']['rear_z_mm']!=-3.6 or k['back']['left_wall_mm']!=.45 or k['back']['magnet_outer_radius_mm']!=4.15:raise a.ContractError('changed bearing/magnet platform needs qualification')
    c=k['cove']
    if not np.isfinite([c[x]for x in ['rear_z_mm','skin_mm','reach_mm','pitch_mm','protected_extrusion_height_mm']]).all() or min(c[x]for x in ['skin_mm','reach_mm','pitch_mm','protected_extrusion_height_mm'])<=0:raise a.ContractError('invalid cove parameters')
    for patch in k.get('tail_patches',[]):
        if patch['operation']=='subtract_named_frozen_solid':a.binding(patch['source'])
        elif patch['operation']=='room_cut_restore_full_springs':
            if patch['sidewall_allowance_mm']!=.03 or patch['cut_z']!=[-1.2,.02]:raise a.ContractError('unqualified room allowance patch')
        else:raise a.ContractError('unknown tail operation')
    if k.get('expected_arrays'):a.binding(k['expected_arrays'])
    invariants.resolve(k,master)
    return master

def projection(k):
    return invariants.projection(k)

def make_cove(g,K,bounds,k):
    pitch=k['pitch_mm'];bottom=k['rear_z_mm'];skin=k['skin_mm'];reach=k['reach_mm']
    lo=bounds[0,:2]-1;hi=bounds[1,:2]+1
    xs=np.linspace(lo[0],hi[0],int(np.ceil((hi[0]-lo[0])/pitch))+1);ys=np.linspace(lo[1],hi[1],int(np.ceil((hi[1]-lo[1])/pitch))+1)
    X,Y=np.meshgrid(xs,ys);xy=np.c_[X.ravel(),Y.ravel()];d=shapely.distance(shapely.points(xy),K)
    h=bottom+skin+skin*(1+np.cos(np.pi*np.minimum(d,reach)/reach));N=len(xy)
    v=np.vstack([np.c_[xy,h],np.c_[xy,np.full(N,bottom-.1)]]);nx=len(xs);ny=len(ys);faces=[]
    for j in range(ny-1):
        for i in range(nx-1):
            a0=j*nx+i;b=a0+1;c=a0+nx;dd=c+1
            faces.extend([[a0,b,dd],[a0,dd,c],[a0+N,dd+N,b+N],[a0+N,c+N,dd+N]])
    ring=list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(ny*nx-2,(ny-1)*nx-1,-1))+[j*nx for j in range(ny-2,0,-1)]
    for i,a0 in enumerate(ring):
        b=ring[(i+1)%len(ring)];faces.extend([[a0+N,b+N,b],[a0+N,b,a0]])
    mesh=trimesh.Trimesh(v,np.array(faces),process=False)
    if not mesh.is_watertight or mesh.volume<=0:raise a.ContractError('cove keep is not closed positive volume')
    return g.mesh(v,np.array(faces))+g.ex(K,bottom-.1,k['protected_extrusion_height_mm'],'protected-cove-platform')

def build(k):
    master=validate(k);g=Geometry();cx,cy=k['image_center_xy'];bk=k['back'];base=bk['rear_z_mm'];room=wkt.loads(k['room_wkt']);proj=projection(k)
    rel=lambda q:box(cx+q[0],cy+q[1],cx+q[2],cy+q[3])
    carrier=wkt.loads(k['carrier']['wkt'])if'wkt'in k['carrier']else rel(k['carrier']['relative_to_image_rectangle'])
    channel=rel(bk['channel_relative_image_bounds']);lip=carrier.difference(rel(bk['lip_inner_cut_relative_image_bounds']));wall=carrier.difference(channel)
    tabs=[translate(rotate(box(-2.1,-2.3,2.1,2.3).buffer(1.5,resolution=24),s['rotation_deg'],origin=(0,0)),*s['xy'])for s in k['sites']]
    body=g.ex(lip,base,2.4,'carrier-lip')+g.ex(wall,base,3.6,'carrier-wall')+g.union(g.ex(t,base,3.6,f'canonical-land-{i}')for i,t in enumerate(tabs))
    moats=[];springs=[];springplans=[];attachment=[]
    for sx,sy in itertools.product([-1,1],[-1,1]):
        area=box(sx*18.25-7.55+.85,sy*28.1-1.9+.85,sx*18.25+7.55-.85,sy*28.1+1.9-.85).buffer(.85,resolution=24)
        moats.append(g.ex(translate(area,cx,cy),base-.02,3.65,'original-spring-moat'))
        beam=g.box(15,.95,3.4,base,(cx+sx*18.5,cy+sy*27.9));tip=scale(Point(cx+sx*11.5,cy+sy*27.65).buffer(1,resolution=32),1.15,.8,origin=(cx+sx*11.5,cy+sy*27.65))
        springs.append(beam+g.ex(tip,base,3.4,'original-spring-tip'))
        springplans.append(box(cx+sx*18.5-7.5,cy+sy*27.9-.475,cx+sx*18.5+7.5,cy+sy*27.9+.475).union(tip))
        attachment.append(box(cx+sx*26-1.2,cy+sy*27.9-2,cx+sx*26+1.2,cy+sy*27.9+2))
    roots=g.union(g.ex(wkt.loads(r['capsule_wkt']),base,1.2,'declared-root-'+r['id'])for r in k['root_attachment_routes']);body=body+roots
    body=body-g.union(moats)
    for x,y in k['magnet_centers']:body=body+g.ex(Point(x,y).buffer(bk['magnet_outer_radius_mm'],resolution=48),base,3.6,'magnet-land')
    bores=g.union(g.cyl(x,y,3.15,base-.02,3.12)for x,y in k['magnet_centers'])
    reliefs=g.union(g.pose(g.box(5.6,3.25,2.700002,-2.600001),s)for s in k['sites'])
    body=body-bores-reliefs-g.ex(channel,-1.2,1.21,'photo-channel')
    # Save complete original spring solids before clip. Validation proves their
    # whole plans and attachments are inside the clip; tails restore these raw
    # originals rather than calling clipped springs 'full'.
    original_springs=list(springs)
    clip=g.ex(proj,base-.1,12,'source-owned-complete-projection');body=body^clip;springs=[s^clip for s in springs]
    peg=g.load(master['peg']);pegs=g.union(g.pose(peg,s,-3.6)for s in k['sites'])
    K=unary_union([room.buffer(.45,join_style=2),*tabs,*springplans,*attachment,*[Point(x,y).buffer(bk['magnet_outer_radius_mm'],resolution=48)for x,y in k['magnet_centers']]])
    vv,_=g.tri(body+g.union(springs)+pegs);bounds=np.array([vv.min(0),vv.max(0)]);keep=make_cove(g,K,bounds,k['cove']);body=body^keep
    x0,y0,x1,y1=room.bounds;w=bk['left_wall_mm'];guardshape=box(x0-w,y0-w,x0+w,y1+w).difference(room)
    if not guardshape.difference(proj).is_empty:raise a.ContractError('complete left enclosure leaves declared source-owned projection')
    body=body+g.ex(guardshape,base,3.6,'left-film-enclosure');full_springs=g.union(springs)
    for patch in k.get('tail_patches',[]):
        # Subtractive tails never run after immutable original hardware. A
        # mandatory regional guard also protects functional rigid stock/routes.
        if patch['operation']=='subtract_named_frozen_solid':body=body-g.load(patch['source'])
        else:
            cutter=g.ex(box(*patch['room_bounds']).buffer(patch['sidewall_allowance_mm'],join_style='mitre'),patch['cut_z'][0],patch['cut_z'][1]-patch['cut_z'][0],'declared-continuous-room-allowance')
            body=body-cutter;full_springs=g.union(original_springs)
    back=body+full_springs+pegs
    _,invariant_report=invariants.resolve(k,master)
    return g,{'back':back,'body':body,'pegs':pegs,'springs':full_springs,'moats':g.union(moats),'reliefs':reliefs,'roots':roots,'bores':bores,'clip':clip,'invariant_report':invariant_report}

def execute(k,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);g,m=build(k);v,f=g.tri(m['back'])
    r={'scope':'CONFIGURED_BACK_CONSTRUCTION_ONLY_NOT_FIT_OR_NATIVE_OR_STYLE_APPROVAL','source':{'path':str(Path(__file__).resolve()),'sha256':a.sha(__file__)},'code_dependencies':[{'path':str(Path(invariants.__file__).resolve()),'sha256':a.sha(invariants.__file__)},{'path':str(Path(a.__file__).resolve()),'sha256':a.sha(a.__file__)}],'design_id':k['design_id'],'claim':k['claim'],'runtime':{n:importlib.metadata.version(n)for n in ['numpy','trimesh','manifold3d','shapely','mapbox-earcut']},'vertices':len(v),'faces':len(f),'bounds_mm':[v.min(0).tolist(),v.max(0).tolist()],'array_digest':a.digest(v,f),'all_extrusion_components':g.extrusions,'positive_planar_components_dropped':0,'mandatory_recipe_planar_invariants':m['invariant_report'],'final_3d_functional_guard_status':'UNQUALIFIED_NOT_ESTABLISHED_BY_PLANAR_INVARIANTS','final_hardware_operation':'Uncut original pegs and wholly contained original springs added after every rigid-stock tail; no later subtractor. This is a construction invariant, not a CSG/native membership certificate.','finished_back_used_as_input':False,'print_authorized':False,'publication_authorized':False}
    if k.get('expected_arrays'):
        ev,ef=a.arrays(a.binding(k['expected_arrays']));r['expected_arrays']=k['expected_arrays'];r['exact_expected_arrays']=bool(np.array_equal(v,ev)and np.array_equal(f,ef));del ev,ef
    r['status']='EXACT_ARRAY_REPLAY'if r.get('exact_expected_arrays')else'BACK_BUILT_WITHOUT_EXACT_ARRAY_REPLAY'
    if k.get('emit_meshes')or k.get('expected_arrays')and not r['exact_expected_arrays']:
        p=out/'ACTUAL-CONSTRUCTED-BACK.npz';np.savez_compressed(p,vertices=v,faces=f);r['actual_result']={'path':str(p.resolve()),'sha256':a.sha(p)}
    (out/'BACK-CONSTRUCTION-REPORT.json').write_text(json.dumps(r,indent=2)+chr(10))
    if k.get('expected_arrays')and not r['exact_expected_arrays']:raise a.ContractError('exact back array replay failed; preserve actual result, no implicit fallback')
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('--out',required=True);c=p.parse_args();r=execute(json.loads(Path(c.config).read_text()),c.out);print(r['status'])
if __name__=='__main__':main()
