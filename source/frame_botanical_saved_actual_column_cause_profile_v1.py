"""Registered actual unchanged source/PL/oldroot/newroot and allAIR profile, no geometry regeneration."""
from pathlib import Path
import json,argparse,hashlib,time,resource
import numpy as np,shapely
from shapely.geometry import LineString
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def b(p):p=Path(p).absolute();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def cut(ts,ids,axis,pos):
 rows=[]
 for t,fid in zip(ts,ids):
  s=t[:,axis]-pos;points=[]
  for u,v,su,sv in zip(t,np.roll(t,-1,axis=0),s,np.roll(s,-1)):
   if su==0:points.append(u.tolist())
   if su*sv<0:points.append((u+(v-u)*(-su/(sv-su))).tolist())
  unique=[]
  for p in points:
   if p not in unique:unique.append(p)
  if unique:rows.append(dict(face_id=int(fid),all_points_XYZ=unique,coplanar=bool(np.all(s==0))))
 return rows

def run(config):
 T=time.monotonic();k=json.loads(Path(config).read_text());O=Path(k['output']);assert not O.exists();O.mkdir();save(O/'RAW-ENTRY.json',dict(producer=b(__file__),config=b(config),inputs=k));
 for ref in k['bindings']:assert b(ref['path'])==ref
 report=json.loads(Path(k['actual_report']['path']).read_text());pre=json.loads(Path(k['preflight_raw']['path']).read_text());load=lambda q:shapely.from_wkb(Path(q['raw']['path']).read_bytes());B=shapely.from_wkb(Path(k['footprint']['path']).read_bytes());oldroot=load(pre['footprints']['ACTUAL-OLD-ROOT-PATCH']);greatest=max(report['all12AIR_conflicts'],key=lambda r:r['actual_column_XY_hit']['area_mm2']);hit=load(greatest['actual_column_XY_hit']);newhit=hit.difference(oldroot);pt=newhit.representative_point();xy=list(pt.coords)[0];(O/'ALL-NEWROOT-ONLY-STRONGEST-AIR-CONFLICT.wkb').write_bytes(newhit.wkb);save(O/'RAW-FROZEN-CAUSE-PROFILE-LOCATOR.json',dict(XY=xy,selection='Interior representative point of greatest exactsavedAIR hit minus oldroot; one frozenactualconflict, no arbitrarypost orstockchange',strongest=greatest,newroot_only_conflict=b(O/'ALL-NEWROOT-ONLY-STRONGEST-AIR-CONFLICT.wkb'),all_newhit_coordinates=shapely.get_coordinates(newhit).tolist()))
 z=np.load(k['main_patch']['path']);source=z['source_triangles'];sid=z['global_face_ids'];meshes=[('unchanged current5edb source',source,sid)]
 for label,ref in [('unchanged PL',k['PL']),('old tiny root',k['old_root']),('actual fullbank root',report['actual_mesh']['mesh'])]:
  a=np.load(ref['path']);meshes.append((label,a['vertices'][a['faces']],np.arange(len(a['faces']))))
 rows=[]
 for axis,name in [(1,'X profile at frozen Y'),(0,'Y profile at frozen X')]:
  pos=xy[axis];u=1-axis;line=LineString([(B.bounds[0]-1,pos),(B.bounds[2]+1,pos)])if axis==1 else LineString([(pos,B.bounds[1]-1),(pos,B.bounds[3]+1)]);profiles=[dict(mesh_name=label,axis_fixed='XY'[axis],fixed_value=pos,records=cut(ts,ids,axis,pos))for label,ts,ids in meshes];air=[]
  for a in report['all12AIR_conflicts']:
   g=load(a['actual_column_XY_hit']);inter=g.intersection(line);air.append(dict(name=a['name'],z0=a['z0'],z1=a['z1'],all_line_hit_WKB_hex=inter.wkb_hex,all_coordinates=shapely.get_coordinates(inter).tolist(),geometry_type=inter.geom_type))
  rows.append(dict(name=name,axis_fixed=axis,horizontal_axis=u,profiles=profiles,AIR=air))
 save(O/'RAW-ALL-ACTUAL-TRIANGLE-CUTS-AND-AIR-INTERVALS-BEFORE-PLOT.json',dict(locator=xy,all_profiles=rows,full_source_patch=k['main_patch'],local_patch_only=True,scope='Original cached allZlocal source facets only. Every intersecting face/point/coplanarentity retained. Actual current5edb IDs do not automatically map old0583 anatomical33IDs. Plotted segments are sections ofactualmesh, not topology classification or nativeink. AIR is recipeconflict, not automaticcup.' ))
 fig,axes=plt.subplots(1,3,figsize=(15,5.6));colors=['#555555','#2166ac','#00a6a6','#d65c00'];styles=['-','-','--','-']
 ax=axes[0]
 for g,color,label in [(B,'#d65c00','Full actual1401 bank'),(oldroot,'#00a6a6','Old root footprint'),(newhit,'#cc00aa','New-root-only AIR conflict')]:
  for q in shapely.get_parts(g):
   if q.geom_type=='Polygon':p=np.array(q.exterior.coords);ax.plot(p[:,0],p[:,1],color=color,label=label);label=None
 ax.axvline(xy[0],color='black',linewidth=.8);ax.axhline(xy[1],color='black',linewidth=.8);ax.plot(*xy,'ko');ax.set_aspect('equal');ax.set_title('Frozen profile planes in source XY');ax.set_xlabel('X mm');ax.set_ylabel('Y mm');ax.legend(fontsize=7)
 for ax,row in zip(axes[1:],rows):
  u=row['horizontal_axis']
  for i,pr in enumerate(row['profiles']):
   first=True
   for r in pr['records']:
    points=np.array(r['all_points_XYZ']);
    if len(points)==1:ax.plot(points[:,u],points[:,2],'.',color=colors[i],markersize=2)
    else:ax.plot(points[:,u],points[:,2],styles[i],color=colors[i],linewidth=1.1 if i<3 else 2,label=pr['mesh_name']if first else None);first=False
  for a in row['AIR']:
   inter=shapely.from_wkb(bytes.fromhex(a['all_line_hit_WKB_hex']))
   for p in shapely.get_parts(inter):
    pts=shapely.get_coordinates(p)
    if len(pts):ax.fill_between([pts[:,u].min(),pts[:,u].max()],a['z0'],a['z1'],color='#cc00aa',alpha=.12)
  ax.set_xlim(B.bounds[u]-.2,B.bounds[u+2]+.2);ax.set_ylim(1.9,4.2);ax.set_title(row['name']+'\n'+('Y'if row['axis_fixed']==1 else'X')+'='+format(xy[row['axis_fixed']],'.9f'));ax.set_xlabel('XY'[u]+' mm');ax.set_ylabel('Z mm');ax.legend(fontsize=7);ax.grid(alpha=.2)
 fig.suptitle('Actual fullbank root: registered source / stocks / retained AIR recipe conflicts',fontsize=12);fig.tight_layout();p=O/'ACTUAL-REGISTERED-SOURCE-STOCK-AIR-CAUSE-PROFILE.png';fig.savefig(p,dpi=180);plt.close(fig);out=dict(status='SAVED-ACTUAL-REGISTERED-CAUSE-PROFILE-NO-ANATOMICAL-OR-NATIVE-PASS',image=b(p),raw=b(O/'RAW-ALL-ACTUAL-TRIANGLE-CUTS-AND-AIR-INTERVALS-BEFORE-PLOT.json'),locator=b(O/'RAW-FROZEN-CAUSE-PROFILE-LOCATOR.json'),actual_stock_report=k['actual_report'],all12AIR_preserved=True,only_saved_actual_meshes=True,no_geometry_regeneration=True,no_native=True,scope_review=k['review'],seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);save(O/'REPORT.json',out);print(json.dumps(b(O/'REPORT.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);run(p.parse_args().config)
