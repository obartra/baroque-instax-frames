#!/usr/bin/env python3
"""Read-only, explicitly registered actual-mesh transfer comparisons.

Registration is not preservation. Every source triangle remains in each panel;
an optional declared display ROI changes only screen limits. Every triangle is still submitted; a detail viewport does not establish whole-view coverage. Review differences independently.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import time

import numpy as np
import trimesh

from critic_mesh_renderer_bounded_v2 import render
from render_utils import camera, plt


def bind(p):
    p=Path(p).resolve()
    return {"path":str(p),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}


def run(config):
    config=Path(config).resolve(); c=json.loads(config.read_text())
    out=Path(c["out"]).resolve()
    if out.exists():raise ValueError("Preserve previous comparison")
    started=time.monotonic(); subjects=[]; bounds=[]
    for s in c["subjects"]:
        b=bind(s["mesh"]["path"])
        if b!={k:s["mesh"][k] for k in ("path","sha256")}:
            raise ValueError("Stale actual mesh")
        with np.load(b["path"],allow_pickle=False) as d:
            vertices=d["vertices"]; faces=d["faces"]
        if not np.isfinite(vertices).all():raise ValueError("Nonfinite source")
        v=vertices.copy(); transforms=s["registration_sequence"]
        for t in transforms:
            scale=t["uniform_scale"]; translation=np.asarray(t["translation_after_scale_mm"],float)
            if not np.isfinite(scale) or scale<=0 or translation.shape!=(3,) or not np.isfinite(translation).all():
                raise ValueError("Invalid declared similarity")
            v=v*scale+translation
        m=trimesh.Trimesh(v,faces,process=False)
        if not np.array_equal(m.vertices,v) or not np.array_equal(m.faces,faces):
            raise ValueError("Mesh loading changed arrays")
        bounds.append([v.min(0),v.max(0)])
        subjects.append((s,m,{"label":s["label"],"mesh":b,"all_vertices":len(v),
            "all_faces":len(faces),"registration_sequence":transforms,
            "faces_retained_exactly":True,"bounds_mm":[v.min(0).tolist(),v.max(0).tolist()]}))
    if len(subjects)<2:raise ValueError("Need reference and current subjects")
    if not c.get("registration_evidence"):raise ValueError("Bind actual registration evidence")
    for b in c["registration_evidence"]:
        if bind(b["path"])!={k:b[k] for k in ("path","sha256")}:
            raise ValueError("Stale registration evidence")
    all_bounds=np.asarray(bounds); lo=all_bounds[:,0].min(0); hi=all_bounds[:,1].max(0)
    corners=np.asarray(list(itertools.product(*zip(lo,hi))))
    out.mkdir(parents=True); outputs=[]
    for view in c["views"]:
        name=view["name"]
        if name!=Path(name).name:raise ValueError("Invalid view name")
        eye,u,v,T=camera(view["elev"],view["azim"])
        roi=view.get("display_roi_world_mm")
        display_corners=corners
        if roi is not None:
            roi=np.asarray(roi,float)
            if roi.shape!=(2,3) or not np.isfinite(roi).all() or np.any(roi[1]<=roi[0]):
                raise ValueError("Finite ordered display-only world ROI required")
            display_corners=np.asarray(list(itertools.product(*zip(roi[0],roi[1]))))
        pc=display_corners@T; limits=[pc[:,:2].min(0)-2,pc[:,:2].max(0)+2]
        lights={"DEFAULT":None,"RAKE-LEFT":-.94*u+.12*v+.32*eye,
                "RAKE-RIGHT":.94*u+.12*v+.32*eye}
        saved_depths={}
        for lighting,light in lights.items():
            fig,axes=plt.subplots(1,len(subjects),figsize=(6*len(subjects),6),dpi=135,squeeze=False)
            buffers={}; controls=[]
            for i,(s,m,record) in enumerate(subjects):
                ax=axes.flat[i]
                r=render(ax,[(m,np.full(3,.66))],view["elev"],view["azim"],
                         limits=limits,width=900,light_direction=light,return_buffers=True)
                if not np.isfinite(r["rgb"]).all():raise ValueError("Nonfinite RGB")
                if i in saved_depths and not np.array_equal(r["depth"],saved_depths[i]):
                    raise ValueError("Light changed visible geometry")
                saved_depths[i]=r["depth"].copy()
                buffers[f"depth_{i}"]=r["depth"]
                ax.set_title(s["label"],fontsize=10)
                controls.append({"subject":s["label"],"all_lighting_depth_equal":True})
            fig.suptitle("Actual triangles / recorded registration / same camera, scale and light\n"+name+" / "+lighting,fontsize=10)
            fig.tight_layout(); p=out/(name+"-"+lighting+".png")
            fig.savefig(p);plt.close(fig)
            npz=out/(name+"-"+lighting+"-DEPTH.npz");np.savez_compressed(npz,**buffers)
            outputs.append({"view":name,"camera":T.tolist(),"limits_mm":[x.tolist() for x in limits],
                "lighting":lighting,"display_roi_world_mm":None if roi is None else roi.tolist(),"all_source_triangles_submitted":True,"light_world":None if light is None else light.tolist(),
                "image":bind(p),"depths":bind(npz),"controls":controls})
    report={"schema":"actual-registered-transfer-views/v2","config":bind(config),
        "producer":bind(__file__),"renderer":bind(Path(__file__).with_name("critic_mesh_renderer_bounded_v2.py")),
        "subjects":[x[2] for x in subjects],"registration_evidence":c["registration_evidence"],
        "world_bounds_mm":[lo.tolist(),hi.tolist()],"outputs":outputs,
        "seconds":time.monotonic()-started,
        "scope":"Actual complete source/current neutral triangles. Similarity registration and shared display only, not preservation, unchanged form, historical or manufacturing approval. No back in either front-only panel.",
        "print_authorized":False,"publication_authorized":False}
    (out/"REPORT.json").write_text(json.dumps(report,indent=2)+"\n")
    return bind(out/"REPORT.json")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--config",required=True)
    print(json.dumps(run(p.parse_args().config)))
