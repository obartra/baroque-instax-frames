"""Fast 2D layout guards before expensive frame booleans/renders.

The architectural sight boundary must be measured/frozen separately from petals.
This is not a whole-assembly optical check or a source-anatomy approval.
"""
from __future__ import annotations
import math
from shapely.geometry import Polygon, box

def finite(x):
    return type(x) in (int, float) and math.isfinite(x)

def valid_region(region, name):
    if region.geom_type != 'Polygon' or not region.is_valid or region.is_empty:
        raise ValueError(f'Freeze a valid {name} Polygon, not a dropped contour.')
    if not all(math.isfinite(x) for x in region.bounds):
        raise ValueError(f'Nonfinite {name} coordinates.')

def rectangle(center, size):
    x,y=center;w,h=size
    if not all(finite(v) for v in (x,y,w,h)) or min(w,h)<=0:
        raise ValueError('Rectangle dimensions must be finite and positive; center must be finite.')
    return box(x-w/2,y-h/2,x+w/2,y+h/2)

def elliptical_aperture(center, size, segments=4096):
    """Polygonal CAD approximation of an explicitly specified true ellipse.

    A normal inset of an outer ellipse is not itself an ellipse. Keep this
    shape contract separate from the surrounding carved architecture.
    """
    x,y=center;w,h=size
    if not all(finite(v) for v in (x,y,w,h)) or min(w,h)<=0:
        raise ValueError('Ellipse dimensions must be finite and positive; center must be finite.')
    if type(segments) is not int or not 64<=segments<=16384 or segments%4:
        raise ValueError('Use64..16384 ellipse segments divisible by4.')
    return Polygon([(x+w/2*math.cos(2*math.pi*i/segments),
                     y+h/2*math.sin(2*math.pi*i/segments)) for i in range(segments)])

def mat_from_aperture(aperture, border_mm, image_region, margin_mm=0.3):
    """An explicit sight opening with a constant-normal-width outer mat.

    The returned outer boundary is a proposal; matching it to an existing
    carved rail, preserving sculpture and oblique masking are separate tests.
    """
    valid_region(aperture, 'aperture');valid_region(image_region, 'image region')
    if not finite(border_mm) or not finite(margin_mm) or border_mm<=0 or margin_mm<0:
        raise ValueError('Invalid border/safety margin.')
    outer=aperture.buffer(border_mm,join_style='round',quad_segs=32)
    safe_image=image_region.buffer(-margin_mm,join_style='mitre')
    outside=float(aperture.difference(safe_image).area)
    return outer, outer.difference(aperture), {
        'construction':'explicit_aperture_with_constant_normal_outer_mat',
        'nominal_normal_border_mm':float(border_mm),
        'aperture_bounds_mm':list(aperture.bounds),
        'aperture_area_mm2':float(aperture.area),
        'outer_mat_bounds_mm':list(outer.bounds),
        'frontal_image_margin_mm':float(margin_mm),
        'area_outside_safe_image_mm2':outside,
        'frontal_layout_pass':outside<=1e-6,
        'meaning':'Frontal shape and image containment only; outer-mat/carving correspondence, full sheet/sidewall masking, mechanics and native behavior remain untested.',
    }

def even_mat(architectural_boundary, border_mm, image_region, margin_mm=0.3):
    valid_region(architectural_boundary, 'architectural boundary')
    valid_region(image_region, 'image region')
    if not finite(border_mm) or not finite(margin_mm) or border_mm<=0 or margin_mm<0:
        raise ValueError('Invalid border/safety margin.')
    aperture=architectural_boundary.buffer(-border_mm,join_style='round',quad_segs=32)
    safe_image=image_region.buffer(-margin_mm,join_style='mitre')
    if aperture.is_empty or aperture.geom_type!='Polygon':
        raise ValueError('Inset eliminates or splits the picture aperture.')
    outside=float(aperture.difference(safe_image).area)
    return aperture, {
        'nominal_normal_border_mm':float(border_mm),
        'aperture_bounds_mm':list(aperture.bounds),
        'aperture_area_mm2':float(aperture.area),
        'frontal_image_margin_mm':float(margin_mm),
        'area_outside_safe_image_mm2':outside,
        'frontal_layout_pass':outside<=1e-6,
        'meaning':'Architectural constant-normal inset and frontal image containment only. Petal occlusion, source-rim fit, full sheet/sidewall masking and native behavior need separate checks.',
    }

def bounded_mat_cohort(architectural_boundary, image_region, borders_mm, margin_mm=0.3):
    if not borders_mm or len(borders_mm)>12: raise ValueError('Use an explicit bounded cohort of1..12 widths.')
    rows=[];selected=None
    for width in sorted(set(borders_mm)):
        try:
            aperture,row=even_mat(architectural_boundary,width,image_region,margin_mm)
            row['aperture_wkt']=aperture.wkt
            if row['frontal_layout_pass'] and selected is None: selected=len(rows)
            rows.append(row)
        except ValueError as exc:
            rows.append({'nominal_normal_border_mm':width,'frontal_layout_pass':False,'reason':str(exc)})
    return {'trials':rows,'selected_index':selected,
            'status':'FRONTAL_LAYOUT_CANDIDATE' if selected is not None else 'NO_FEASIBLE_DECLARED_MAT_WIDTH'}

def core_coverage(artwork_footprint, working_room, wall_mm=0.45):
    valid_region(artwork_footprint, 'artwork footprint')
    valid_region(working_room, 'working room')
    if not finite(wall_mm) or wall_mm < 0: raise ValueError('Wall allowance must be finite and nonnegative.')
    core=working_room.buffer(wall_mm,join_style='mitre')
    extra=core.difference(artwork_footprint)
    return core, {'core_area_outside_artwork_mm2':float(extra.area),
                  'extra_stock_bounds_mm':list(extra.bounds) if not extra.is_empty else None,
                  'meaning':'Quantifies stock to be shown and judged. It does not approve an asymmetric strip or arbitrary appendage.'}
