"""Classify every selected face/AABB neighbour; not a global collision certificate.

Reuses a separately frozen exact predicate producer without executing its report
body. Saves every pair and positive/shared-edge controls; never repairs geometry.
"""
from pathlib import Path
from fractions import Fraction
import argparse, ast, hashlib, itertools, json
import numpy as np
import trimesh

def bind(p):
    p=Path(p).resolve()
    return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

def run(mesh, selection_report, predicate, output):
    selection=json.loads(Path(selection_report).read_text())
    assert bind(mesh)==selection['mesh'], 'Selection does not bind current mesh.'
    index=Path(selection['all_indices']['path'])
    assert bind(index)==selection['all_indices']
    data=np.load(mesh,allow_pickle=False);v,f=data['vertices'],data['faces']
    selected=np.load(index,allow_pickle=False)['selected_face_ids']
    syntax=ast.parse(Path(predicate).read_text())
    namespace={'np':np,'F':Fraction,'itertools':itertools}
    exec(compile(ast.Module(body=[n for n in syntax.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(predicate),'exec'),namespace)
    exact=namespace['row']
    controls=[]
    cases=[('noncoplanar_crossing',[[0,0,0],[2,0,0],[0,2,0],[.5,.5,-1],[.5,.5,1],[1,.5,0]],[[0,1,2],[3,4,5]],True),
           ('coplanar_overlap',[[0,0,0],[2,0,0],[0,2,0],[.2,.2,0],[.8,.2,0],[.2,.8,0]],[[0,1,2],[3,4,5]],True),
           ('shared_edge_only',[[0,0,0],[2,0,0],[0,2,0],[0,-2,0]],[[0,1,2],[1,0,3]],False)]
    for name,verts,faces,expected in cases:
        row=exact(np.array(verts,float),np.array(faces,int),0,1)
        assert row['nonshared_contact']==expected, name
        controls.append({'id':name,'expected_nonshared_contact':expected,'result':row})
    triangles=v[f];lo,hi=triangles.min(1),triangles.max(1)
    tree=trimesh.triangles.bounds_tree(triangles)
    pairs=set()
    for i in selected:
        for j in tree.intersection(np.r_[lo[i],hi[i]]):
            if i!=j:
                pairs.add(tuple(sorted((int(i),int(j)))))
    rows=[exact(v,f,i,j) for i,j in sorted(pairs)]
    report={'status':'EXACT_SELECTED_NEIGHBOUR_CONTACT_WITNESSES_NOT_APPROVAL',
            'mesh':bind(mesh),'selection_report':bind(selection_report),'predicate_producer':bind(predicate),
            'producer':bind(__file__),'selected_face_ids':selected.tolist(),
            'all_current_AABB_pairs':rows,'tested_pairs':len(rows),
            'nonshared_contact_pair_count':sum(x['nonshared_contact'] for x in rows),
            'controls':controls,
            'limits':['Every selected-face/current-AABB-neighbour pair is classified. This is not a global all-face-pair certificate.',
                      'Exact arithmetic interprets current binary float coordinates. Semantic ownership, visual significance and manufacturing risk remain separate.',
                      'The producer is reused explicitly; independent current-output verification is still required. No area/component filter or geometry edit.'],
            'print_authorized':False,'publication_authorized':False}
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():
        raise ValueError('Preserve existing classification; use a new output.')
    output.write_text(json.dumps(report,indent=2)+'\n')
    return {'report':bind(output),'pairs':len(rows),'nonshared_contacts':report['nonshared_contact_pair_count']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mesh',required=True);p.add_argument('--selection-report',required=True)
    p.add_argument('--predicate-producer',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();print(json.dumps(run(a.mesh,a.selection_report,a.predicate_producer,a.output)))
