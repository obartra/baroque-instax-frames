"""Prospective final-union back assays; never slices or dispatches.

Complete raw differences/intersections and finite interior guards are distinct.
Nonempty residuals are retained; no signed-volume epsilon is a pass criterion.
Whole-component support-slab bounds are sufficient representation diagnostics,
not a whole-back identity proof, force model, native or physical fit approval.
"""
from pathlib import Path
from fractions import Fraction as F
from dataclasses import dataclass
import json,math,argparse,resource
import numpy as np
import trimesh
from shapely.geometry import box,Point
from shapely.ops import unary_union
from manifold3d import Manifold
import frame_factory_configured_back as b
import frame_factory_configured_assembly as a
import frame_factory_back_invariants as inv

@dataclass
class Query:
    id:str
    kind:str
    whole:object
    interior:object
    axes:list
    description:str

def axes_for_site(site=None):
    axes=[[1.,0,0],[0,1.,0],[0,0,1.]]
    if site is not None:
        t=math.radians(site['rotation_deg']);axes += [[math.cos(t),math.sin(t),0],[-math.sin(t),math.cos(t),0]]
    return axes

def face_components(v,f):
    if not len(f):return [[i]for i in range(len(v))]
    mesh=trimesh.Trimesh(v,f,process=False)
    pieces=[np.unique(f[ids]).tolist()for ids in trimesh.graph.connected_components(mesh.face_adjacency,nodes=np.arange(len(f)),engine='scipy')]
    used=set(x for q in pieces for x in q);pieces.extend([i]for i in range(len(v))if i not in used)
    return pieces

def support_slabs(rv,rf,qv,qf,epsilon,axes):
    """Every vertex of each WHOLE residual component in one support slab.

    The slab is convex, so its bound covers complete triangles and enclosed
    component volume, not just sampled surface points. In the Boolean-assay
    model residuals are subsets of the queried solid. For a subset point within
    epsilon of a supporting plane, moving toward that plane exits the queried
    solid within epsilon. Unclassified components remain IE; they are never
    promoted merely because their signed volume is small.
    """
    if not isinstance(epsilon,F)or epsilon<=0:raise a.ContractError('positive exact representation bound required')
    if not len(rv):return {'pass':True,'components':[]}
    if not len(qf)or set(np.unique(qf))!=set(range(len(qv))):return {'pass':False,'reason':'empty query or unreferenced query vertices; no support assumption'}
    def dot(row,axis):return sum(F(float(x))*y for x,y in zip(row,axis))
    rows=[]
    for ids in face_components(rv,rf):
        points=rv[ids];witness=None
        for direction in axes:
            axis=[F(float(x))for x in direction];norm2=sum(x*x for x in axis)
            if not norm2:raise a.ContractError('nonzero evaluation axis required')
            # Floating screening only rejects candidate certificates. Every
            # accepted bound is recomputed below with exact binary rationals.
            qdots=qv@np.asarray(direction);rdots=points@np.asarray(direction)
            for side,support in [('min',float(qdots.min())),('max',float(qdots.max()))]:
                if max(abs(float(rdots.min())-support),abs(float(rdots.max())-support))>float(epsilon)*math.sqrt(float(norm2))*2:continue
                support_exact=(min if side=='min'else max)(dot(p,axis)for p in qv)
                max_distance_numerator=max(abs(dot(p,axis)-support_exact)for p in points)
                if max_distance_numerator**2<=epsilon**2*norm2:
                    witness={'axis_exact':[[str(x.numerator),str(x.denominator)]for x in axis],'side':side,'support_exact':[str(support_exact.numerator),str(support_exact.denominator)],'maximum_unnormalized_distance_exact':[str(max_distance_numerator.numerator),str(max_distance_numerator.denominator)],'normal_squared_exact':[str(norm2.numerator),str(norm2.denominator)],'all_component_vertices':len(ids),'whole_component_convex_slab':True};break
            if witness is not None:break
        rows.append({'all_vertex_ids':ids,'whole_component_support_slab':witness,'bounded':witness is not None})
    return {'pass':all(x['bounded']for x in rows),'components':rows,'scope':'Exact whole-component support-slab inequality. Conditional Boolean residual-subset semantics; not arbitrary topology/solid identity or native approval.'}

def save_raw(g,m,path):
    v,f=g.tri(m);np.savez_compressed(path,vertices=v,faces=f)
    return v,f,{'path':str(path.resolve()),'sha256':a.sha(path),'vertices':len(v),'faces':len(f),'bounds_mm':[v.min(0).tolist(),v.max(0).tolist()]if len(v)else None,'raw_signed_volume_mm3':float(m.volume()),'kernel_tolerance_mm':float(m.get_tolerance())}

def assay(g,back,query,epsilon,out,label):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    raw=query.whole-back if query.kind=='positive'else back^query.whole
    core=query.interior-back if query.kind=='positive'else back^query.interior
    rv,rf,r=save_raw(g,raw,out/(label+'-'+query.id+'-RAW.npz'));cv,cf,c=save_raw(g,core,out/(label+'-'+query.id+'-INTERIOR.npz'))
    qv,qf=g.tri(query.whole);bound=support_slabs(rv,rf,qv,qf,epsilon,query.axes)
    interior_clear=not len(cv)
    state='EMPTY_COMPLETE_RAW'if not len(rv)else'BOUNDED_COMPLETE_RAW_RESIDUAL'if bound['pass']else'UNCLASSIFIED_COMPLETE_RAW_RESIDUAL'
    return {'id':query.id,'kind':query.kind,'description':query.description,'raw':r,'interior':c,'complete_raw_state':state,'whole_raw_support_slabs':bound,'finite_interior_guard_pass':interior_clear,'necessary_assay_pass':interior_clear and (not len(rv)or bound['pass']),'physical_or_native_approval':False}

def whole_ex(g,plan,z,h,label):
    if plan.geom_type=='GeometryCollection':
        # Lower-dimensional contacts are evidence, not positive stock. The
        # caller records their complete WKT; every areal component is retained.
        parts=[q for q in plan.geoms if q.geom_type in ['Polygon','MultiPolygon']]
        return g.union(g.ex(q,z,h,label)for q in parts)
    return g.ex(plan,z,h,label)

def query_set(k,master,g,epsilon):
    p,_=inv.resolve(k,master);e=float(epsilon);base=-3.6;top=-2.600001;queries=[];metadata=[]
    add=lambda id,kind,whole,core,description,site=None:queries.append(Query(id,kind,whole,core,axes_for_site(site),description))
    peg=g.load(master['peg']);full_pegs=g.union(g.pose(peg,s,base)for s in k['sites'])
    springs=[g.ex(plan,base,3.4,'complete-original-spring')for plan in p['springs']];full_springs=g.union(springs)
    reliefs=[g.pose(g.box(5.6,3.25,2.700002,-2.600001),s)for s in k['sites']];full_reliefs=g.union(reliefs)
    full_bores=g.union(g.cyl(x,y,3.15,base-.02,3.12)for x,y in k['magnet_centers'])
    moat=unary_union(p['moats']);core_plan=unary_union([p['lip'],p['wall']]).intersection(p['projection'])
    basal=unary_union([core_plan,*p['tabs'],*p['roots']]).difference(moat)
    basal=unary_union([basal,*p['magnets']]).difference(unary_union(p['bores'])).intersection(p['projection']).union(p['guard'])
    def basal_positive(id,plan,description):
        inset=plan.buffer(-e,join_style=2)
        if inv.has_areal(plan)and not inv.has_areal(inset):raise a.ContractError('positive contact has no representation-inset interior: '+id)
        add(id,'positive',whole_ex(g,plan,base,top-base,id),whole_ex(g,inset,base+e,top-base-2*e,id+'-interior'),description)
    basal_positive('bearing-and-all-basal-routes',basal,'Complete represented guaranteed basal stock through lower relief plane; includes every source-owned connected path, not a substitute full plaque.')
    for i,(site,relief)in enumerate(zip(k['sites'],reliefs)):
        positive=g.pose(peg,site,base)
        armcore=g.union(g.pose(g.box(.4,1.6,4.8,1.8,(sign*1.2,0)),site,base)for sign in [-1,1])
        add('canonical-peg-'+str(i),'positive',positive,armcore,'Full unscaled8mm canonical peg; separate long-arm interior coupons.',site)
        # Exact original64-sided round-ended active slot, clipped only by the
        # canonical full peg bounding box. Its whole length remains a query.
        end=trimesh.creation.cylinder(.7,3.2,sections=64);end.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]));end.apply_translation([0,0,1.7]);slot=g.mesh(end.vertices,end.faces)+g.box(1.4,3.2,6.5,1.7)
        pv,_=g.tri(peg);extent=pv.max(0)-pv.min(0);center=(pv.max(0)+pv.min(0))/2
        slot=slot^g.box(extent[0],extent[1],extent[2],pv[:,2].min(),center[:2]);slot=g.pose(slot,site,base)
        slotcore=g.pose(g.box(1.4-2*e,2.-2*e,6.3-2*e,1.7+e),site,base)
        add('active-complete-fork-slot-'+str(i),'negative',slot,slotcore,'Whole original round-ended fork void; interior covers its full straight active length.',site)
        # Complete relief excludes only the original peg which legitimately
        # occupies it. Fork refills remain independently covered above.
        reliefcore=g.pose(g.box(5.6-2*e,3.25-2*e,2.700002-2*e,-2.600001+e),site)
        peg_hull=p['peg_conservative_plans'][i].buffer(e,join_style=2)
        reliefcore=reliefcore-g.ex(peg_hull,-3.6-e,8+2*e,'allowed-peg-envelope')
        add('complete-root-relief-'+str(i),'negative',relief-positive,reliefcore,'Whole root relief minus full original peg; interior outside conservative peg envelope. Full fork slot checked separately.',site)
    for i,(plan,spring)in enumerate(zip(p['springs'],springs)):
        add('canonical-spring-'+str(i),'positive',spring,g.ex(plan.buffer(-e,join_style=2),base+e,3.4-2*e,'spring-interior'),'Full original beam and rounded tip, no rescaling, cropping or one-free-end assumption.')
        moatwhole=g.ex(p['moats'][i],base-.02,3.65,'complete-active-moat')-full_springs-full_pegs
        # Current qualified fixture has no canonical peg plan in a moat. A
        # future fixture that does needs its own exact allowed-profile guard.
        if any(not q.intersection(p['moats'][i]).is_empty for q in p['peg_conservative_plans']):raise a.ContractError('moat interior allowance adapter required for overlapping peg plan')
        moatcore=g.ex(p['moats'][i].buffer(-e,join_style=2),base+e,3.6-2*e,'moat-interior')-g.ex(plan.buffer(e,join_style=2),base-e,3.4+2*e,'allowed-original-spring')
        add('complete-active-moat-'+str(i),'negative',moatwhole,moatcore,'Final union moat, subtract only allowed complete original springs and pegs; no extra rigid refill.')
        contact=plan.intersection(basal);metadata.append({'id':'spring-contact-'+str(i),'whole_contact_wkt':contact.wkt,'scope':'All original basal contact components preserved; no one-free-end requirement or force claim.'});basal_positive('all-spring-contact-throats-'+str(i),contact,'All complete represented basal spring/carrier contact regions, compared to working reference.')
        basal_positive('attachment-'+str(i),p['attachments'][i].intersection(basal),'Complete effective original attachment stock after intentional moat/bore cuts.')
    for i,plan in enumerate(p['roots']):
        whole=g.ex(plan,base,1.2,'complete-root')-full_reliefs-full_bores
        interior=g.ex(plan.buffer(-e,join_style=2),base+e,top-base-2*e,'root-basal-interior')
        add('complete-declared-root-'+str(i),'positive',whole,interior,'Complete declared capsule minus authorized original relief/bore cuts; full basal throat interior.')
    # The entire effective lip inside the room is a positive bearing obligation;
    # cove protection includes the room, so it does not authorize thinning it.
    bearing_plan=p['lip'].intersection(p['room']).intersection(p['projection'])
    bearing_whole=g.ex(bearing_plan,base,2.4,'complete-photo-bearing')-g.union(g.ex(q,base-.02,3.65,'bearing-moat-allowance')for q in p['moats'])-full_bores-full_reliefs
    bearing_core=g.ex(bearing_plan.buffer(-e,join_style=2),base+e,2.4-2*e,'bearing-interior')-g.union(g.ex(q.buffer(e,join_style=2),base-.03,3.7,'expanded-moat-allowance')for q in p['moats'])-g.union(g.ex(q.buffer(e,join_style=2),base-.03,3.14,'expanded-bore-allowance')for q in p['bores'])-g.union(g.pose(g.box(5.6+2*e,3.25+2*e,2.700002+2*e,-2.600001-e),site)for site in k['sites'])
    add('complete-effective-photo-bearing-lip','positive',bearing_whole,bearing_core,'Complete source-owned lip inside the qualified room, excluding only original moat/bore/relief clearances.')
    for i,(x,y)in enumerate(k['magnet_centers']):
        whole=g.cyl(x,y,3.15,base-.02,3.12);core=whole_ex(g,p['bores'][i].buffer(-e,join_style=2),base+e,3.1-2*e,'bore-interior')
        add('complete-open-magnet-bore-'+str(i),'negative',whole,core,'Complete nominal6.3x3.1mm bore and interior; no signed-volume tolerance.')
        stock=g.ex(p['magnets'][i],base,3.6,'complete-magnet-stock')-whole-full_reliefs-g.ex(p['channel'],-1.2,1.21,'channel-allowance')
        wall_plan=p['magnets'][i].buffer(-e,join_style=2).difference(p['bores'][i].buffer(e,join_style=2))
        roof_plan=p['bores'][i].buffer(-e,join_style=2)
        stock_core=g.ex(wall_plan,base+e,3.6-2*e,'magnet-wall-interior')+g.ex(roof_plan,-.5+e,.5-2*e,'magnet-roof-interior')
        add('complete-magnet-wall-and-roof-'+str(i),'positive',stock,stock_core,'Complete R4.15/R3.15 stock and0.5mm roof; separate full-height radial-wall and roof interior guards.')
    roomwhole=g.ex(p['room'],-1.2,1.2,'complete-room')-full_springs
    expanded_allowed=g.union(g.ex(plan.buffer(e,join_style=2),base-e,3.4+2*e,'spring-room-contact-allowance')for plan in p['springs'])
    roomcore=g.ex(p['room'].buffer(-e,join_style=2),-1.2+e,1.2-2*e,'room-interior')-expanded_allowed
    add('complete-room-minus-original-spring-contacts','negative',roomwhole,roomcore,'Complete86.3x54.3x1.2 room, except the original retaining spring contacts already present in the working reference.')
    return queries,metadata

def inventory(g,m):
    v,f=g.tri(m);mesh=trimesh.Trimesh(v,f,process=False);components=face_components(v,f)
    return {'vertices':len(v),'faces':len(f),'all_indexed_components':len(components),'is_watertight':bool(mesh.is_watertight),'is_winding_consistent':bool(mesh.is_winding_consistent),'component_all_vertex_counts':[len(x)for x in components],'kernel_tolerance_mm':float(m.get_tolerance()),'signed_volume_mm3_descriptor_only':float(m.volume())}

def analytic_csg_controls(g,epsilon,out):
    """Predeclared small adverse fixtures, run only in released cohort."""
    e=float(epsilon);whole=g.box(1,1,1,0);inside=g.box(1-2*e,1-2*e,1-2*e,e)
    positive=Query('unit-positive','positive',whole,inside,axes_for_site(),'Analytic unit solid, not production geometry.')
    negative=Query('unit-negative','negative',whole,inside,axes_for_site(),'Analytic unit void, not production geometry.')
    cases=[('positive-intact',positive,whole,True),('positive-empty',positive,Manifold(),False),
           ('positive-tiny-interior-hole',positive,whole-g.box(4*e,4*e,4*e,.5-2*e),False),
           ('positive-half-bound-boundary-layer',positive,g.box(1,1,1-e/2,e/2),True),
           ('positive-two-bound-boundary-layer',positive,g.box(1,1,1-2*e,2*e),False),
           ('negative-tiny-interior-filler',negative,g.box(4*e,4*e,4*e,.5-2*e),False),
           ('negative-half-bound-boundary-layer',negative,g.box(1,1,e/2,0),True),
           ('negative-two-bound-boundary-layer',negative,g.box(1,1,2*e,0),False)]
    rows=[]
    for label,query,subject,expected in cases:
        result=assay(g,subject,query,epsilon,Path(out)/label,label);rows.append({'id':label,'expected':expected,'actual':result['necessary_assay_pass'],'report':result})
    report={'controls':rows,'pass':all(x['actual']==x['expected']for x in rows),'tiny_defect_volume_mm3':(4*e)**3,'no_volume_epsilon':True}
    (Path(out)/'ANALYTIC-CSG-CONTROLS.json').write_text(json.dumps(report,indent=2)+chr(10))
    if not report['pass']:raise a.ContractError('predeclared analytic CSG control failed; no actual build permitted')
    return report

def execute(cfg,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    for dep in cfg['dependencies']:a.binding(dep)
    k=json.loads(a.binding(cfg['construction_config']).read_text());master=b.validate(k);epsilon=F(*cfg['representation_bound_num_den'])
    preflight_g=b.Geometry();analytic=analytic_csg_controls(preflight_g,epsilon,out/'analytic-controls')
    g,m=b.build(k) # EXACTLY ONE actual back build; no retries/fallback.
    new=m['back'];reference=g.load(cfg['working_reference']);queries,contacts=query_set(k,master,g,epsilon)
    query_bindings=[];query_dir=out/'query-solids';query_dir.mkdir()
    for query in queries:
        _,_,whole=save_raw(g,query.whole,query_dir/(query.id+'-WHOLE.npz'));_,_,interior=save_raw(g,query.interior,query_dir/(query.id+'-INTERIOR.npz'));query_bindings.append({'id':query.id,'whole':whole,'interior':interior,'axes':query.axes})
    _,_,saved=save_raw(g,new,out/'ACTUAL-FINAL-CONFIGURED-BACK.npz')
    rows=[]
    for query in queries:
        rows.append({'query':query.id,'actual':assay(g,new,query,epsilon,out/'raw','actual'),'reference':assay(g,reference,query,epsilon,out/'raw','reference')})
    inv_actual=inventory(g,new);inv_reference=inventory(g,reference)
    kernel_tolerances=[float(x.get_tolerance())for x in [new,reference]+[q.whole for q in queries]+[q.interior for q in queries]]+[r[subject][kind]['kernel_tolerance_mm']for r in rows for subject in ['actual','reference']for kind in ['raw','interior']]
    kernel_precision_within_guard=max(kernel_tolerances)<float(epsilon)
    report={'kernel_reported_tolerances_mm':kernel_tolerances,'reported_kernel_tolerance_below_numerical_guard':kernel_precision_within_guard,'status':'NECESSARY_FINAL_FUNCTIONAL_ASSAYS_PASS'if kernel_precision_within_guard and all(x['actual']['necessary_assay_pass']and x['reference']['necessary_assay_pass']for x in rows)and inv_actual['all_indexed_components']==inv_reference['all_indexed_components']==1 and inv_actual['is_watertight']and inv_actual['is_winding_consistent']and inv_reference['is_watertight']and inv_reference['is_winding_consistent']else'FINAL_FUNCTIONAL_ASSAY_FAIL_OR_INSUFFICIENT_EVIDENCE','scope':'Complete raw query residuals plus finite interior guards and single rooted-component comparison. Not exact-array replay, native, elastic force or physical mating approval.','producer':{'path':str(Path(__file__).resolve()),'sha256':a.sha(__file__)},'config':cfg,'actual_final':saved,'actual_inventory':inv_actual,'reference_inventory':inv_reference,'representation_bound_mm':float(epsilon),'contacts':contacts,'query_solids':query_bindings,'analytic_controls':analytic,'queries':rows,'prior_exact_identity_failures_unchanged':True,'prior_position_certificate_outputcap_failure_unchanged':True,'print_authorized':False,'publication_authorized':False,'native_executed':False}
    (out/'FINAL-FUNCTIONAL-REPORT.json').write_text(json.dumps(report,indent=2)+chr(10));return report

def main():
    p=argparse.ArgumentParser();p.add_argument('config');p.add_argument('--out',required=True);q=p.parse_args();r=execute(json.loads(Path(q.config).read_text()),q.out);print(r['status'])
if __name__=='__main__':main()
