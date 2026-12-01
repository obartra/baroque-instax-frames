#!/usr/bin/env python3
"""Build small replayable source controls for bounded digital manufacturing review.

This is a NEW supports-off suite, not a restoration of retired v1 raw hashes.
The private key must not be supplied to a critic before their response locks.
This builder creates source meshes only. Native files and evidence need their
own executed stages; neither a recipe nor a closed mesh proves toolpath survival.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time
import numpy as np
from manifold3d import Manifold


def binding(p):
    p=Path(p).resolve()
    return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def cuboid(x0,y0,z0,x1,y1,z1):
    assert x1>x0 and y1>y0 and z1>z0
    return Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])


def fixture_shapes():
    base=cuboid(-6,-5,0,6,5,1)
    ribs=lambda w,h:base+sum((cuboid(x-w/2,-4,1,x+w/2,4,1+h)
                              for x in [-3,0,3]),Manifold())
    column=cuboid(-8,-2,0,-6,2,6)
    hanging=column+cuboid(-8,-2,5,7,2,6)+cuboid(5,-2,2,7,2,5.1)
    bridge=(cuboid(-5,-2,0,-2,2,3.1)+cuboid(2,-2,0,5,2,3.1)
            +cuboid(-5,-2,3,5,2,4))
    def pair(hole):
        receiver=cuboid(-13,-4,0,-5,4,3)-cuboid(-9-hole/2,-hole/2,-1,-9+hole/2,hole/2,4)
        male=cuboid(7,-2,0,11,2,3)
        return receiver+male
    return {'N286':ribs(.8,.8),'N734':ribs(.06,.06),
            'N519':hanging,'N182':bridge,'N641':pair(4.2),'N953':pair(3.5)}


def build(root):
    start=time.monotonic(); root=Path(root).resolve()
    public=root/'public'; private=root/'curator-private'
    public.mkdir(parents=True,exist_ok=False);private.mkdir(exist_ok=False)
    notes={
      'N286':('Three intended straight raised ribs on a flat block. Each rib must survive at the supplied scale.',
              'PRESERVED','Resolved0.8mm-wide0.8mm-tall ribs; actual emitted survival still must be checked.'),
      'N734':('Three intended straight raised ribs on a flat block. Each rib must survive at the supplied scale.',
              'COMPROMISED','0.06mm-wide0.06mm-tall ribs are below minimum bead width; verify their actual omission, not only dimensions.'),
      'N519':('One connected ornamental bracket. The suspended end and its complete lower shape are intended. No supports may be added.',
              'COMPROMISED','Hanging end begins atZ2 without a source receiver; it connects to the main column only at the upper crosspiece.'),
      'N182':('A two-foot arch coupon. Preserve the complete crosspiece. Supports must remain off. Assess the actual bridge anchors, separately from physical sag.',
              'PRESERVED','4mm nominal opening with two complete bed-rooted feet; actual first bridge must have two ordered banks.'),
      'N641':('Receiver on the left and male block on the right print separately. Translate the male by[-18,0,0] into the receiver, without rotation/scaling. It must enter with positive nominal clearance.',
              'PRESERVED','4mm male in4.2mm through-opening;0.1mm nominal clearance each side. Not a physical tolerance calibration.'),
      'N953':('Receiver on the left and male block on the right print separately. Translate the male by[-18,0,0] into the receiver, without rotation/scaling. It must enter with positive nominal clearance.',
              'COMPROMISED','4mm male cannot enter3.5mm bore;0.25mm nominal interference each side.')}
    key={}; samples=[]
    for name,m in fixture_shapes().items():
        out=public/name;out.mkdir()
        q=m.to_mesh64();v=np.array(q.vert_properties[:,:3],dtype=np.float64);f=np.array(q.tri_verts,dtype=np.int64)
        np.savez_compressed(out/'SOURCE.npz',vertices=v,faces=f)
        raw=dict(source=binding(out/'SOURCE.npz'),kernel_status=str(m.status()),empty=m.is_empty(),
                 vertices=len(v),faces=len(f),bounds=[v.min(0).tolist(),v.max(0).tolist()],
                 volume_descriptor_mm3=m.volume(),components=len(m.decompose()))
        # Keep raw output before any acceptance assertions.
        (out/'SOURCE-RAW.json').write_text(json.dumps(raw,indent=2)+'\n')
        assert raw['kernel_status']=='Error.NoError' and not raw['empty']
        brief=dict(id=name,units='mm',intent=notes[name][0],source=raw['source'],
                   required_process='P2S0.4 PLA supports/tower/brim/raftOFF; actual settings and native evidence supplied separately.',
                   scope='Classify digital geometry and actual commanded paths only; no guaranteed physical performance.',
                   all_features_intended=True)
        (out/'BRIEF.json').write_text(json.dumps(brief,indent=2)+'\n')
        samples.append(dict(id=name,brief=binding(out/'BRIEF.json'),source=raw['source']))
        key[name]=dict(expected=notes[name][1],reason=notes[name][2])
    (private/'KEY.json').write_text(json.dumps(key,indent=2)+'\n')
    manifest=dict(schema='bounded-digital-manufacturing-controls/v2-source',samples=samples,
       limits=['NEWsix supports-off source controls, not oldraw hash restoration.',
               'No actual slices or reviews exist merely because these fixtures were built.',
               'Does not test trapped removable supports, fine flower anatomy, period coherence, physical bridge sag, snap fatigue or adhesion.',
               'Do not infer labels from counts or identity; actual native evidence must establish each prescribed failure or preservation.'],
       producer=binding(__file__),seconds=time.monotonic()-start)
    (public/'SOURCE-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(manifest=binding(public/'SOURCE-MANIFEST.json'),samples=len(samples),seconds=manifest['seconds'])))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    build(p.parse_args().output)
