#!/usr/bin/env python3
"""Project complete selected native commands as strictly positive material only.

No selection box becomes opacity. Lower depth omitted below the full stock TOP
is explicit, so a residual remains incomplete evidence, never a proved leak.
"""
from pathlib import Path
import argparse, hashlib, json, time
import numpy as np
import shapely
from shapely.affinity import translate
from frame_native_oblique_film_mask import binding, checked, camera, project_plane
import frame_native_full_slab_film_mask as slab
import frame_native_full_slab_film_mask_cached_v2 as cache
from frame_native_selected_positive_bank_view_v1 import components

SCHEMA='FRAME_NATIVE_PAIR_SELECTED_POSITIVE_PROJECTION_V1'

def atom(p,x): p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def sha(g): return hashlib.sha256(shapely.to_wkb(g)).hexdigest()

def run(config,out):
    start=time.monotonic(); k=json.loads(config.read_text())
    assert k['schema']==SCHEMA and not out.exists()
    release=json.loads(Path(k['root_release_path']).read_text())
    assert release['status']=='RELEASED' and release['config']==binding(config) and release['lease']==k['lease']
    for r in k['bindings']: checked(r)
    inv=json.loads(checked(k['inventory']).read_text())
    select_cfg=json.loads(checked(inv['config']).read_text())
    base=json.loads(checked(inv['view_report']).read_text())
    optical=json.loads(checked(select_cfg['optical_config']).read_text())
    vi=select_cfg['view_index']; eye,u,v=camera(*optical['views'][vi][1:])
    assert base['view']['u']==u.tolist() and base['view']['v']==v.tolist()
    out.mkdir(parents=True)
    rows=[]; projected={}; phase='actual_selected_commands_Q12_positive_slabs'
    def prefix(): atom(out/'RAW-COMPLETED-GROUP-PREFIX.json',dict(config=binding(config),groups=rows,phase=phase))
    try:
        with np.load(checked(inv['selection']),allow_pickle=False) as z:
            selection={key:z[key] for key in z.files}
        stock_top=optical['floor_z_mm']+1.16
        for owner in ['front','back']:
            own=select_cfg[owner]
            with np.load(checked(own['paths']),allow_pickle=False) as z:
                a={key:z[key] for key in ['points','offset','z','height','width','line']}
            ids=selection[owner+'_selected_command_ids']
            assert len(ids)==inv['owners'][owner]['selected_commands']
            assert np.array_equal(a['line'][ids],selection[owner+'_selected_gcode_lines'])
            tr=np.asarray(own['native_to_installed_translation_mm'],float)
            projections=[]
            for gi,(top,height) in enumerate(np.unique(np.column_stack([a['z'][ids],a['height'][ids]]),axis=0)):
                q=ids[(a['z'][ids]==top)&(a['height'][ids]==height)]
                bottom=float(top-height+tr[2]); upper=float(top+tr[2])
                row=dict(owner=owner,selected_group=gi,TOP_native_mm=float(top),HEIGHT_actual_mm=float(height),
                    installed_bottom_mm=bottom,installed_top_mm=upper,complete_commands=len(q),
                    selected_IDs_sha256=hashlib.sha256(q.tobytes()).hexdigest(),
                    complete_polyline_vertices=int(np.sum(a['offset'][q+1]-a['offset'][q])),
                    maximum_full_stock_TOP_mm=stock_top)
                rows.append(row)
                if upper<=stock_top:
                    row.update(status='ALL_DEPTH_NOT_STRICTLY_ABOVE_FULL_STOCK_TOP_OMITTED_NOT_OPACITY',positive_material=False)
                    prefix(); continue
                positive_bottom=max(bottom,float(np.nextafter(stock_top,np.inf)))
                lines=[shapely.LineString(a['points'][a['offset'][i]:a['offset'][i+1]]+tr[:2]) for i in q]
                ink=shapely.union_all(shapely.buffer(lines,a['width'][q]/2,quad_segs=12))
                row.update(full_Q12_footprint_WKB_sha256=sha(ink),full_Q12_footprint_area_mm2=float(ink.area),
                    positive_bottom_mm=positive_bottom,positive_top_mm=upper,
                    omitted_lower_depth_mm=max(0.,positive_bottom-bottom))
                if not ink.is_valid:
                    row['raw_invalid_ink']=cache.savegeom(out,'RAW-INVALID-INK',ink);prefix();raise ValueError('Invalid actual Q12 union; no repair')
                affine=project_plane(ink,positive_bottom,u,v)
                row['raw_affine_WKB_sha256']=sha(affine)
                if not affine.is_valid:
                    row['raw_invalid_affine']=cache.savegeom(out,'RAW-INVALID-AFFINE',affine);prefix();raise ValueError('Invalid affine; no repair')
                g=slab.project_slab(ink,positive_bottom,upper,u,v,stock_top)
                row.update(projection_WKB_sha256=sha(g),projection_area_mm2=float(g.area),projection_components=len(components(g)),positive_material=True)
                if not g.is_valid:
                    row['raw_invalid_projection']=cache.savegeom(out,'RAW-INVALID-PROJECTION',g);prefix();raise ValueError('Invalid sweep; no repair')
                row['status']='ACTUAL_FULL_SELECTED_COMMAND_Q12_POSITIVE_SLAB_PROJECTED'
                projections.append(g);prefix()
            combined=shapely.union_all(projections)
            projected[owner]=combined
            cache.savegeom(out,owner.upper()+'-ACTUAL-SELECTED-POSITIVE-OCCLUDER',combined)
            assert combined.is_valid
            del a
        phase='full_original_WHITE_physical_differences';prefix()
        gray=cache.loadgeom(base['saved_positive_occluder'])
        front=shapely.union_all([gray,projected['front']]); front_ref=cache.savegeom(out,'CURRENT-FRONT-POSITIVE-OCCLUDER',front)
        cases=[]; paired={}
        for i,old in enumerate(base['evaluated']['physical']):
            declared=old['declared_case']; dz=declared['pose'][2]
            if dz not in paired:
                back=translate(projected['back'],xoff=dz*u[2],yoff=dz*v[2])
                occ=shapely.union_all([front,back]); ref=cache.savegeom(out,'PAIRED-POSITIVE-DZ-'+str(dz),occ)
                assert occ.is_valid;paired[dz]=(occ,ref)
            occ,ref=paired[dz]
            white=cache.loadgeom(old['white']); residual=white.difference(occ)
            raw=cache.savegeom(out,'PHYSICAL-'+str(i)+'-RAW-RESIDUAL',residual)
            assert residual.is_valid
            cases.append(dict(declared_case=declared,white=old['white'],paired_positive_occluder=ref,
                residual=raw,all_literal_residual_components=components(residual),no_component_area_cutoff=True,
                positive_subset_covers_full_WHITE=bool(residual.is_empty),
                full_current_pair_exposure_proved=False))
            atom(out/'RAW-COMPLETED-CASE-PREFIX.json',dict(config=binding(config),physical=cases))
        result=dict(schema=SCHEMA,status='CURRENT_PAIR_SELECTED_ACTUAL_POSITIVE_MATERIAL_LEFT20_FINITE_PHYSICAL_CASES_COMPLETE',
            config=binding(config),producer=binding(__file__),inventory=k['inventory'],base_view=inv['view_report'],
            view_index=vi,view=base['view'],physical_cases=cases,physical_covered=sum(r['positive_subset_covers_full_WHITE'] for r in cases),
            front_occluder=front_ref,groups=rows,
            all_selection_boxes_only_inventory_never_opacity=True,full_complete_command_polylines_WIDTH_HEIGHT=True,
            actual_Q12_geometry_and_unchanged_sweep=True,back_dz_equals_stock_dz=True,
            actual_back_lower_depth_below_full_stock_TOP_conservatively_omitted=True,
            residual_is_proven_full_pair_exposure=False,no_area_cutoff_or_geometry_change=True,
            scope='Only Left20 ten physical1.16mm poses. Stress/control results remain bound base evidence; remaining views unrun. Empty positive-subset difference proves finite full-WHITE masking only.',
            seconds=time.monotonic()-start,adopted=False,print_authorized=False,publication_authorized=False)
        atom(out/'RAW-RESULT-BEFORE-FINAL-ASSERTIONS.json',result)
        assert len(cases)==10 and len(cases)==len(optical['poses'])
        atom(out/'REPORT.json',result)
        print(json.dumps(dict(physical_covered=result['physical_covered'],physical_cases=len(cases),seconds=result['seconds'])))
    except BaseException as e:
        atom(out/'RAW-FAILURE.json',dict(config=binding(config),phase=phase,error=repr(e),groups=rows,no_repair=True,no_automatic_retry=True))
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.config.resolve(),a.output.resolve())
