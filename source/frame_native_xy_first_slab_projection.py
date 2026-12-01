#!/usr/bin/env python3
"""Project nominal polygon prisms by sweeping valid original XY before affine.

A is the camera's invertible XY-to-image2D matrix, b its Z projection column.
A(P)+b*bottom+[0,b*height] == A(P+[0,A^-1*b*height])+b*bottom.
This changes operation order only. No snapping, buffer, repair, dropped rings,
source/native edits or changed optical parameters. Floating validity is checked
at every computed stage; a failure remains a failure.
"""
import math
import numpy as np
from frame_native_full_slab_film_mask import directed_sweep
from frame_native_oblique_film_mask import project_plane


def xy_sweep_parameters(bottom,top,u,v,stock_top):
    if not all(math.isfinite(z) for z in (bottom,top,stock_top)) or not bottom<top:
        raise ValueError('Invalid actual slab.')
    if not bottom>stock_top:raise ValueError('Whole actual slab must be above every stock point.')
    u,v=np.asarray(u,float),np.asarray(v,float)
    if u.shape!=(3,) or v.shape!=(3,) or not np.isfinite([u,v]).all():raise ValueError('Invalid axes.')
    A=np.array([[u[0],u[1]],[v[0],v[1]]]);b=np.array([u[2],v[2]])
    determinant=float(np.linalg.det(A))
    if not determinant>0:raise ValueError('Positive-eye-Z invertible camera required.')
    delta=np.linalg.solve(A,b*(top-bottom))
    if not np.isfinite(delta).all():raise ValueError('Invalid sweep translation.')
    return delta,{'A':A.tolist(),'b':b.tolist(),'determinant':determinant,'XY_sweep_delta_mm':delta.tolist(),
                  'solve_residual_image_mm':(A@delta-b*(top-bottom)).tolist()}


def project_slab_xy_first(poly,bottom,top,u,v,stock_top,return_intermediate=False):
    if not poly.is_valid:raise ValueError('Original XY footprint must be valid; no repair.')
    delta,numeric=xy_sweep_parameters(bottom,top,u,v,stock_top)
    swept=directed_sweep(poly,delta)
    if not swept.is_valid:raise ValueError('XY sweep is invalid; no repair.')
    projected=project_plane(swept,bottom,u,v)
    if not projected.is_valid:raise ValueError('XY-first final projection invalid; no repair.')
    if return_intermediate:return projected,swept,numeric
    return projected
