#!/usr/bin/env python3
"""Locate every literal sliced collapse; no physical feature-size waiver."""
from pathlib import Path
from zipfile import ZipFile
import argparse,json
import numpy as np
from frame_native_source_readback import bind,bound,mesh_arrays,transform,structure


def run(config, output):
    config,output=Path(config).resolve(),Path(output).resolve()
    if output.exists():raise ValueError('Preserve previous evidence.')
    k=json.loads(config.read_text());sliced=bound(config.parent,k['sliced']);rows=[]
    with ZipFile(sliced) as z:
        root=structure(z.read('3D/3dmodel.model'))
        item=root.findall('{*}build/{*}item')
        if len(item)!=1:raise ValueError('One build required.')
        assembly=[o for o in root.findall('{*}resources/{*}object')if o.get('id')==item[0].get('objectid')]
        if len(assembly)!=1:raise ValueError('One assembly required.')
        components=assembly[0].findall('{*}components/{*}component')
        if len(components)!=2:raise ValueError('Two components required.')
        for spec in k['parts']:
            src=bound(config.parent,spec['source_mesh']);sv=np.load(src,allow_pickle=False)
            c=components[spec['sliced']['component_index']]
            member=[v.lstrip('/')for key,v in c.attrib.items()if key.endswith('}path')or key=='path']
            if len(member)!=1:raise ValueError('Explicit external resource required.')
            v,f=mesh_arrays(z.read(member[0]),spec['sliced']['object_id'])
            if not np.array_equal(f,sv['faces']):raise ValueError('Face indices differ.')
            s=sv['vertices'][f];t=v[f]
            sa=np.linalg.norm(np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0]),axis=1)/2
            aa=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
            ids=np.flatnonzero((sa>0)&(aa==0));tris=s[ids]
            edge=np.linalg.norm(np.roll(tris,-1,axis=1)-tris,axis=2)
            longest=edge.max(axis=1);altitude=2*sa[ids]/longest
            selected=set(map(int,ids));edge_to_faces={}
            # All source faces participate in adjacency; no component removal.
            target_edges={tuple(sorted((int(a),int(b))))for face in f[ids]for a,b in zip(face,np.roll(face,-1))}
            for fi,face in enumerate(f):
                for a,b in zip(face,np.roll(face,-1)):
                    e=tuple(sorted((int(a),int(b))))
                    if e in target_edges:edge_to_faces.setdefault(e,[]).append(fi)
            details=[]
            for j,fi in enumerate(ids):
                neighbors=set()
                for a,b in zip(f[fi],np.roll(f[fi],-1)):
                    neighbors.update(edge_to_faces[tuple(sorted((int(a),int(b))))])
                neighbors.discard(int(fi))
                details.append({'face_index':int(fi),'source_area_mm2':float(sa[fi]),
                    'source_longest_edge_mm':float(longest[j]),'source_shortest_altitude_mm':float(altitude[j]),
                    'source_triangle':tris[j].tolist(),'sliced_resource_triangle':t[fi].tolist(),
                    'distinct_sliced_vertices':len(np.unique(t[fi],axis=0)),
                    'edge_adjacent_source_faces':sorted(neighbors),
                    'edge_adjacent_noncollapsed_faces':sorted(n for n in neighbors if n not in selected)})
            rows.append({'name':spec['name'],'source':bind(src),'collapsed_faces':details,
                'count':len(ids),'total_source_triangle_area_mm2':float(sa[ids].sum()),
                'maximum_source_shortest_altitude_mm':float(altitude.max())if len(ids)else None,
                'collapses_without_direct_noncollapsed_edge_neighbor':[d['face_index']for d in details if not d['edge_adjacent_noncollapsed_faces']],
                'all_source_face_indices_retained':True})
    report={'status':'LITERAL_SERIALIZATION_COLLAPSE_CHARACTERIZATION_NOT_FEATURE_WAIVER',
        'producer':bind(__file__),'config':bind(config),'sliced':bind(sliced),'rows':rows,
        'limits':['Collapsed source positive triangles remain explicitly indexed; no cleanup/deletion.',
                  'Shortest altitude quantifies a triangle, not whole physical feature size or printability.',
                  'Adjacency is exact index connectivity; native actual feature survival/ancestry remains separate.',
                  'No area or numerical threshold turns this report into physical approval.']}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n');print(bind(output))
    for r in rows:print(r['name'],r['count'],'max shortest altitude',r['maximum_source_shortest_altitude_mm'],'no direct neighbor',len(r['collapses_without_direct_noncollapsed_edge_neighbor']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.config,a.output)
