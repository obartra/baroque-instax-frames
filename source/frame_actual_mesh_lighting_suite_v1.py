#!/usr/bin/env python3
"""Matched, bounded-raster lighting views of exact saved frame triangles.

Each invocation handles one saved camera. No geometry repair, crop, smoothing,
normal alteration or depth exaggeration. Broad diffuse illumination is an
explicit weighted sum of directional Lambert/specular renders, without cast
shadows; it is not painted into an existing image. Never grants approval.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import trimesh

from critic_mesh_renderer_bounded_v2 import render
from render_utils import camera, plt


def binding(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def checked(item):
    actual = binding(item["path"])
    if actual != {k: item[k] for k in ("path", "sha256")}:
        raise ValueError("Stale input: " + actual["path"])
    return actual


def run(config_path):
    started = time.monotonic()
    config_path = Path(config_path).resolve()
    c = json.loads(config_path.read_text())
    out = Path(c["out"]).resolve()
    if out.exists():
        raise ValueError("Preserve prior lighting output")
    prior = checked(c["saved_view_report"])
    report = json.loads(Path(prior["path"]).read_text())
    saved_buffer = checked(report["buffers"])
    meshes, records = [], []
    for part in report["parts"]:
        checked(part["binding"])
        if not np.array_equal(np.asarray(part["installed_pose_4x4"]), np.eye(4)):
            raise ValueError("This version requires saved identity-installed parts")
        with np.load(part["binding"]["path"], allow_pickle=False) as d:
            v, f = d["vertices"], d["faces"]
        if not np.isfinite(v).all() or f.ndim != 2 or f.shape[1] != 3:
            raise ValueError("Invalid mesh arrays")
        m = trimesh.Trimesh(v, f, process=False)
        if not np.array_equal(m.vertices, v) or not np.array_equal(m.faces, f):
            raise ValueError("Mesh load changed saved arrays")
        meshes.append(m)
        records.append(part)
    if {r["id"] for r in records} != {"front", "back"}:
        raise ValueError("Exactly front/back identity-labelled parts required")
    elev, azim = report["elev"], report["azim"]
    eye, u, v, transform = camera(elev, azim)
    if not np.array_equal(transform, np.asarray(report["camera"])):
        raise ValueError("Saved camera mismatch")
    limits = np.asarray(report["limits_mm"], float)
    with np.load(saved_buffer["path"], allow_pickle=False) as saved:
        expected_depth = saved["depth"]
        expected_neutral = saved["neutral_rgb"]
        expected_intended = saved["intended_rgb"]
    width = expected_depth.shape[1]
    out.mkdir(parents=True)
    fig, ax = plt.subplots(figsize=(8, 7.6), dpi=150)
    variants = {
        "DEFAULT-CONTROL": [(None, 1.0)],
        "RAKING-LEFT": [(-.94*u + .12*v + .32*eye, 1.0)],
        "RAKING-RIGHT": [(.94*u + .12*v + .32*eye, 1.0)],
        "BROAD-DIFFUSE": [(eye, .5), (-.65*u+.35*v+eye, .25),
                           (.65*u-.35*v+eye, .25)],
    }
    outputs = []
    for name, lights in variants.items():
        neutral_sum = intended_sum = None
        descriptors = []
        for light, weight in lights:
            passes = []
            for material in ("neutral", "gray-front", "black"):
                items = []
                for m, part in zip(meshes, records):
                    color = .66 if material == "neutral" or (
                        material == "gray-front" and part["id"] == "front") else .1
                    items.append((m, np.full(3, color)))
                ax.clear()
                b = render(ax, items, elev, azim, limits=limits, width=width,
                           light_direction=light, return_buffers=True)
                if not np.array_equal(b["depth"], expected_depth):
                    raise ValueError("Lighting changed depth/visible geometry")
                if not np.isfinite(b["rgb"]).all():
                    raise ValueError("Nonfinite RGB")
                passes.append(b)
            n, base, black = passes
            h, w = base["depth"].shape
            px = base["lo"][0] + (np.arange(w)+.5)*(base["hi"][0]-base["lo"][0])/w
            py = base["lo"][1] + (np.arange(h)+.5)*(base["hi"][1]-base["lo"][1])/h
            with np.errstate(invalid="ignore"):
                z = px[None,:]*transform[2,0] + py[:,None]*transform[2,1] + base["depth"]*transform[2,2]
            magnitude = max(1., max(float(np.abs(m.vertices).max()) for m in meshes))
            mask = np.isfinite(base["depth"]) & (z > .36 + 64*np.finfo(float).eps*magnitude)
            intended = base["rgb"].copy()
            intended[mask] = black["rgb"][mask]
            if name == "DEFAULT-CONTROL" and (
                    not np.array_equal(n["rgb"], expected_neutral) or
                    not np.array_equal(intended, expected_intended)):
                raise ValueError("Default output differs from actual saved RGB control")
            neutral_sum = weight*n["rgb"] if neutral_sum is None else neutral_sum+weight*n["rgb"]
            intended_sum = weight*intended if intended_sum is None else intended_sum+weight*intended
            descriptors.append({"world_direction": None if light is None else light.tolist(), "weight": weight})
        for label, rgb in (("NEUTRAL", neutral_sum), ("INTENDED", intended_sum)):
            ax.clear()
            ax.imshow(rgb, extent=(*limits[:,0], *limits[:,1]), origin="lower", interpolation="none")
            ax.set_aspect("equal"); ax.axis("off")
            x, y = limits[0]+[4,3]
            ax.plot([x,x+20],[y,y],color="#302c27",linewidth=2)
            ax.text(x+10,y+1,"20 mm",ha="center",va="bottom",fontsize=8)
            fig.tight_layout(pad=.1)
            p = out/(name+"-"+label+".png")
            fig.savefig(p)
            outputs.append({"lighting":name,"material":label,"image":binding(p),
                            "lights":descriptors,"depth_exact_saved_control":True})
    plt.close(fig)
    result = {"schema":"actual-saved-frame-lighting-suite/v1", "config":binding(config_path),
              "saved_view":prior,"saved_buffers":saved_buffer,"parts":records,
              "camera":transform.tolist(),"limits_mm":limits.tolist(),"views":outputs,
              "default_RGB_and_all_depth_controls":"EXACT_ARRAY_EQUAL",
              "lighting_model":"Directional diffuse+specular with .23 ambient; broad diffuse is three weighted directions. No cast shadows or ambient occlusion.",
              "producer":binding(__file__),"renderer":binding(Path(__file__).with_name("critic_mesh_renderer_bounded_v2.py")),
              "seconds":time.monotonic()-started,
              "scope":"Actual triangles under matched lighting; not transfer, appearance or quality approval.",
              "print_authorized":False,"publication_authorized":False}
    (out/"REPORT.json").write_text(json.dumps(result,indent=2)+"\n")
    return binding(out/"REPORT.json")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",required=True)
    print(json.dumps(run(p.parse_args().config)))
