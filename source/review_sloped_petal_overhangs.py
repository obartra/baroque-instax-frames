# SPDX-License-Identifier: MIT
"""Audit exported candidate meshes and render a review without printing."""
import json,sys
from pathlib import Path
import numpy as np
import shapely
from paths import ROOT
import build_catalog as b
from build_floral_rococo import aperture_for
from repair_sloped_petal_overhangs import OUT,CAT,DESIGNS,ANGLE
from render_utils import plt,picture,shifted
from render_floral_utils import render

GRAY=np.array([.72,.72,.70]);BLACK=np.array([.22,.23,.24]);GOLD=np.array([.82,.57,.22])

def candidate(f):
    p=OUT/f['slug']/(f['slug']+'-Sloped-Petals-Review.3mf')
    return p if p.exists() else ROOT/f['model']

def items(p,portrait,color=BLACK):
    mat,art=[b.read_project_mesh(p,i) for i in (1,2)]
    return shifted([(mat,GRAY),(art,color)],3.6)+picture(portrait)

def audit():
    records=[]
    for d,f in zip(DESIGNS,CAT):
        assert d['id']==f['id']
        q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text())
        if r['changed']:
            m=b.read_project_mesh(candidate(f),2)
            a=aperture_for(d);inner=a.buffer(6.5,join_style=2 if d['shape'] in ('rectangle','octagon') else 1)
            c=m.triangles_center;n=m.face_normals
            sel=shapely.contains_xy(inner.buffer(-.04),c[:,0],c[:,1])&(n[:,2]<-.001)
            angles=np.degrees(np.arcsin(np.clip(-n[sel,2],0,1)))
            areas=m.area_faces[sel]
            maximum=float(angles[areas>.0001].max()) if np.any(areas>.0001) else 0
            bad=m.area_faces[sel][angles>ANGLE+.15].sum()
            # Manifold's float32 output creates tiny sliver facets at planar
            # intersections. Bound their TOTAL area (0.005 mm² is below one
            # 0.08 mm-layer/nozzle-scale feature), and retain the raw readings.
            assert bad<.005,(f['name'],'Excess overhang underside',maximum,bad)
            r.update(measured_maximum_underside_angle_from_vertical_deg=maximum,raw_maximum_including_boolean_sliver_faces_deg=float(angles.max()),excess_underside_area_mm2=float(bad),angular_sliver_area_tolerance_mm2=.005,angle_measurement=f'Actual exported downward-facing triangles over open mat; excludes 0.04 mm root seam; maximum reported for faces above 0.0001 square mm. Total area exceeding {ANGLE+.15:g} degrees must be below 0.005 square mm; angle from vertical. Nominal plane angle is exact before float32 boolean triangulation.')
            assert m.is_watertight and m.is_volume and len(m.split())==1
            result=q/'slice/result.json'
            if result.exists() and 'geometry' not in sys.argv:
                s=json.loads(result.read_text());assert s['return_code']==0,s
                plate=s['sliced_plates'][0]
                r['slice']=dict(seconds=plate['total_predication'],grams=sum(x['total_used_g'] for x in plate['filaments']),warning=plate.get('warning_message',''),filament_changes=plate['filament_change_times'])
                assert not r['slice']['warning']
            (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n')
        records.append(r)
    (OUT/'checks.json').write_text(json.dumps(records,indent=2)+'\n')
    print('AUDIT PASS',len(records),'designs',flush=True)

def botanical():
    f=next(x for x in CAT if x['slug']=='botanical-garland')
    new=candidate(f);old=ROOT/f['model']
    fig,axes=plt.subplots(2,2,figsize=(13,10.5),dpi=150)
    for col,p in enumerate([old,new]):
        render(axes[0,col],items(p,False),90,-90,limits=([-61,-50],[61,52]),width=900,relief_shadows=True)
        axes[0,col].set_title(['Previous: pillars + stray rail footprint','Revised: complete petals + sloped underside'][col],fontsize=13)
        render(axes[1,col],items(p,False,GOLD),35,-90,limits=([-49,14],[-28,36]),width=1000,relief_shadows=True)
        axes[1,col].set_title('Same upper-left flower · low angle',fontsize=12)
    fig.suptitle('Botanical Garland · actual CAD comparison',fontsize=19,weight='bold')
    fig.text(.5,.018,'Review candidate · gray mat / black ornament · gold detail reveals the shape · no print submitted',ha='center',fontsize=10)
    fig.subplots_adjust(top=.92,bottom=.05,left=.02,right=.98,wspace=.05,hspace=.13)
    fig.savefig(OUT/'Botanical-Before-After.png');plt.close(fig)
    print('RENDERED botanical detail',flush=True)

def overview():
    fig,axes=plt.subplots(2,4,figsize=(18,11.3),dpi=160)
    for ax,f in zip(axes.flat,CAT):
        r=json.loads((OUT/f['slug']/'checks.json').read_text())
        render(ax,items(candidate(f),f['orientation']=='portrait'),90,-90,limits=([-65,-65],[65,65]),width=750,relief_shadows=True)
        ax.set_title(f['name']+'\n'+('Sloped petals · revised front' if r['changed'] else 'No change needed for this issue'),fontsize=12)
    fig.suptitle('Frame collection · revised overhang review',fontsize=22,weight='bold',y=.976)
    fig.text(.5,.022,f'Actual printable meshes · undersides {90-ANGLE:g}° above the bed ({ANGLE:g}° from vertical) · matching mats and backs retained\nCAD previews, not photographs · revised candidates await visual and physical review',ha='center',fontsize=11)
    fig.subplots_adjust(left=.015,right=.985,top=.91,bottom=.08,wspace=.02,hspace=.10)
    fig.savefig(OUT/'Eight-Frame-Review.png');plt.close(fig)
    print('RENDERED eight frames',flush=True)

def details():
    fig,axes=plt.subplots(2,3,figsize=(15,10),dpi=150)
    frames=[f for f in CAT if json.loads((OUT/f['slug']/'checks.json').read_text())['changed']]
    for ax,f in zip(axes.flat,frames):
        p=shapely.from_wkt((OUT/f['slug']/'petals.wkt').read_text())
        parts=list(p.geoms) if hasattr(p,'geoms') else [p]
        largest=max(parts,key=lambda x:x.area);x0,y0,x1,y1=largest.bounds
        w=max(x1-x0+10,16);hh=max(y1-y0+10,16);xc=(x0+x1)/2;yc=(y0+y1)/2
        render(ax,items(candidate(f),f['orientation']=='portrait',GOLD),90,-90,limits=([xc-w/2,yc-hh/2],[xc+w/2,yc+hh/2]),width=800,relief_shadows=True)
        ax.set_title(f['name']+' · full petal outline',fontsize=12)
    fig.suptitle('Six revised fronts · actual mesh details',fontsize=20,weight='bold')
    fig.text(.5,.018,'Gold is used only to reveal shape and relief · actual print colors remain gray and black',ha='center',fontsize=11)
    fig.subplots_adjust(top=.91,bottom=.06,left=.02,right=.98,hspace=.12,wspace=.08)
    fig.savefig(OUT/'Six-Petal-Details.png');plt.close(fig)
    print('RENDERED six details',flush=True)

def section():
    from matplotlib.patches import Polygon as Patch
    from shapely.ops import nearest_points
    f=next(x for x in CAT if x['slug']=='botanical-garland')
    d=next(x for x in DESIGNS if x['id']==f['id'])
    p=shapely.from_wkt((OUT/f['slug']/'petals.wkt').read_text())
    p=max(list(p.geoms) if hasattr(p,'geoms') else [p],key=lambda x:x.area)
    inner=aperture_for(d).buffer(6.5,join_style=2)
    point=p.representative_point();root=nearest_points(inner.boundary,point)[0]
    origin=np.array(root.coords[0]);direction=np.array(point.coords[0])-origin;direction/=np.linalg.norm(direction)
    fig,axes=plt.subplots(1,2,figsize=(12,5.5),dpi=160)
    for ax,project,label in zip(axes,[ROOT/f['model'],candidate(f)],['Previous · filled to the mat','Revised · sloped underside above the mat']):
        for index,color in [(1,'#a7aaa6'),(2,'#3c464b')]:
            m=b.read_project_mesh(project,index)
            s=m.section(plane_origin=[*origin,0],plane_normal=[-direction[1],direction[0],0])
            if s is not None:
                for loop in s.discrete:
                    xy=np.c_[(loop[:,:2]-origin)@direction,loop[:,2]]
                    ax.add_patch(Patch(xy,closed=True,facecolor=color,edgecolor=color,lw=.25))
        ax.set_xlim(-3,3.5);ax.set_ylim(-.2,9);ax.set_aspect('equal');ax.set_title(label,fontsize=12)
        ax.set_xlabel('Distance inward from rail (mm)');ax.set_ylabel('Height above print bed (mm)');ax.grid(alpha=.16)
        ax.text(2.7,.34,'MAT',fontsize=9,ha='center',color='#394349')
    fig.suptitle('Actual mesh section through a Botanical petal',fontsize=17,weight='bold')
    fig.text(.5,.02,f'The underside grows from the rail as layers rise; it does not form a wall on the mat. Target: {90-ANGLE:g}° above the bed.',ha='center',fontsize=10)
    fig.subplots_adjust(top=.84,bottom=.14,wspace=.2)
    fig.savefig(OUT/'Petal-Underside-Section.png');plt.close(fig)
    print('RENDERED underside section',flush=True)

if __name__=='__main__':
    if len(sys.argv)==1 or 'audit' in sys.argv or 'geometry' in sys.argv:audit()
    if len(sys.argv)==1 or 'botanical' in sys.argv:botanical()
    if len(sys.argv)==1 or 'overview' in sys.argv:overview()
    if len(sys.argv)==1 or 'details' in sys.argv:details()
    if len(sys.argv)==1 or 'section' in sys.argv:section()
