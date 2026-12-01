"""Replay source-owned cap-aware rear contact stock; no anatomy or print approval.

Inputs are authored full patches (including holes), original face ownership and
fixed midpoint roof/G samples. This adapter does not choose or repair those
inputs, trim a source, tune angles, remove components, or infer printability.
The closure operations are extracted from the frozen Floral R38 build.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import platform
import sys
from decimal import Decimal

import numpy as np
import shapely
import trimesh

ROOT = Path(__file__).resolve().parents[1]
TOOLKIT = ROOT / "studies/frame-renewal/author-toolkit-r06"
sys.path.insert(0, str(TOOLKIT))
import pair_geometry as geometry
from color_partition import partition

FORMULA = "g=max(0,h-(1+L)*distance_to_full_owned_patch_boundary)"
SCHEMA_VERSION = 2


def binding(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def bound_file(record, relative_to):
    path = Path(record["path"])
    if not path.is_absolute():
        path = relative_to / path
    actual = binding(path)
    if actual["sha256"] != record["sha256"]:
        raise ValueError("Stale input binding: " + str(path))
    return actual


def clip_g(poly, positive):
    """Literal linear G=0 split; retain the roof coordinate at intersections."""
    result = []
    for x, y in zip(poly, np.roll(poly, -1, axis=0)):
        inside_x = x[3] >= 0 if positive else x[3] <= 0
        inside_y = y[3] >= 0 if positive else y[3] <= 0
        if inside_x:
            result.append(x)
        if inside_x != inside_y:
            q = x + (y - x) * (-x[3] / (y[3] - x[3]))
            q[3] = 0
            result.append(q)
    return np.asarray(result).reshape(-1, 4)


def cap_floor_samples(roof, full_patch, cap_gradient):
    """Sample the fixed cap-aware formula; hole rings are patch boundaries."""
    distance = shapely.distance(
        shapely.points(roof[:, :, :2].reshape(-1, 2)), full_patch.boundary
    ).reshape(-1, 3)
    return roof[:, :, 2] - (1 + cap_gradient) * distance


def prism(poly, datum):
    """Closed NEW wedge, with only the exercised eight-ULP tie treatment.

    No source vertex is modified here. Exact zero-depth/zero-area construction
    pieces have zero volume and are omitted; no positive component area cutoff.
    """
    poly = poly.copy()
    epsilon = 8 * np.spacing(datum)
    poly[:, 2][np.abs(poly[:, 2]) <= epsilon] = 0
    poly[:, 3][np.abs(poly[:, 3]) <= epsilon] = 0
    height = poly[:, 2]
    lower = np.maximum(0, poly[:, 3])
    depth = height - lower
    ties = np.abs(depth) <= epsilon
    poly[ties, 3] = height[ties]
    lower = np.maximum(0, poly[:, 3])
    depth = height - lower
    if np.all(depth == 0):
        return None
    if np.any(depth < 0) or np.any(height < 0):
        raise ValueError("New stock exceeds roof or crosses bed")
    xy = poly[:, :2]
    signed = np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - xy[:, 1] * np.roll(xy[:, 0], -1))
    if signed == 0:
        return None
    if signed < 0:
        poly = poly[::-1]
        height = poly[:, 2]
        lower = np.maximum(0, poly[:, 3])
        xy = poly[:, :2]
    count = len(poly)
    vertices = np.vstack([np.column_stack([xy, lower]), np.column_stack([xy, height])])
    faces = []
    for j in range(1, count - 1):
        faces.extend([[0, j + 1, j], [count, count + j, count + j + 1]])
    for j in range(count):
        nxt = (j + 1) % count
        faces.extend([[j, nxt, count + nxt], [j, count + nxt, count + j]])
    vertices, inverse = np.unique(vertices, axis=0, return_inverse=True)
    faces = inverse[np.asarray(faces)]
    triangles = vertices[faces]
    nonzero = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1) > 0
    faces = faces[nonzero]
    if not len(faces):
        return None
    solid = geometry.mf(trimesh.Trimesh(vertices, faces, process=False))
    if str(solid.status()) != "Error.NoError":
        raise ValueError("New construction is not closed: " + str(solid.status()))
    return solid


def boundary_pins(vertices, faces, owned):
    edges = np.sort(np.vstack([faces[owned][:, [0, 1]], faces[owned][:, [1, 2]], faces[owned][:, [2, 0]]]), axis=1)
    unique, counts = np.unique(edges, axis=0, return_counts=True)
    boundary = unique[counts == 1]
    pins = {tuple(q) for q in vertices[np.unique(boundary)]}
    pins.update(tuple(q) for q in vertices[boundary].mean(axis=1))
    return pins


def real_array(value, shape_tail, label):
    array = np.asarray(value)
    if array.dtype.kind not in "fiu" or array.ndim != len(shape_tail) + 1 or array.shape[1:] != shape_tail or not len(array) or not np.isfinite(array).all():
        raise ValueError("Invalid finite real array: " + label)
    return array


def face_indices(value, count, label, *, unique=False):
    value = np.asarray(value)
    if value.dtype.kind not in "iu" or value.ndim != (1 if unique else 2) or not value.size:
        raise ValueError("Invalid integer face IDs: " + label)
    if not unique and value.shape[1:] != (3,):
        raise ValueError("Invalid triangular face array: " + label)
    if np.any(value < 0) or np.any(value >= count):
        raise ValueError("Out-of-range face IDs: " + label)
    if unique and len(np.unique(value)) != len(value):
        raise ValueError("Duplicate owned face IDs: " + label)
    return value


def patch_table(rows, label):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty patch table: " + label)
    result = {}
    for row in rows:
        name = row.get("id")
        if not isinstance(name, str) or not name or name in result:
            raise ValueError("Invalid/duplicate patch table ID: " + label)
        result[name] = row
    return result


def positive_similarity(value):
    matrix = np.asarray(value)
    if matrix.dtype.kind not in "fiu" or matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise ValueError("Transform must be finite real 4x4")
    if not np.array_equal(matrix[3], [0, 0, 0, 1]):
        raise ValueError("Transform must be affine")
    linear = matrix[:3, :3].astype(float)
    scale = float(np.linalg.norm(linear[:, 0]))
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Transform scale must be positive finite")
    rotation = linear / scale
    # Only arithmetic roundoff of a declared similarity; no geometric buffer.
    tolerance = 32 * np.finfo(float).eps
    if not np.allclose(rotation.T @ rotation, np.eye(3), rtol=0, atol=tolerance) or not np.isclose(np.linalg.det(rotation), 1, rtol=0, atol=tolerance):
        raise ValueError("Transform must be a proper positive uniform similarity")
    return matrix.tolist()


def material_targets(config):
    names = ["gray_last_native_target_mm", "first_black_native_target_mm", "native_first_layer_mm", "native_detail_layer_mm"]
    for name in names:
        value = config[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not np.isfinite(value) or value <= 0:
            raise ValueError("Invalid finite material/layer target: " + name)
    gray, black, first, detail = [Decimal(str(config[name])) for name in names]
    if gray < first or (gray - first) % detail or black != gray + detail:
        raise ValueError("Contradictory material/layer targets")
    if config["gray_last_native_target_mm"] + 9e-6 >= config["first_black_native_target_mm"]:
        raise ValueError("Material partition tie plane reaches first black layer")


def reconstruct_roof(source_triangles, owned_ids, datum):
    """Exact exercised arithmetic tree, with an original face ID for every piece.

    Fixed midpoint subdivision then literal h=0 clipping. A sample cannot claim
    an arbitrary affine plane/domain: its complete coordinates must equal this
    reconstruction. This is computational provenance, not a proximity test.
    """
    raw = source_triangles[owned_ids].copy()
    raw[:, :, 2] -= datum
    positive = raw[:, :, 2].max(axis=1) > 0
    raw, original = raw[positive], owned_ids[positive]
    if not len(raw):
        raise ValueError("Owned patch has no positive roof")
    a, b, c = raw[:, 0], raw[:, 1], raw[:, 2]
    ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    refined = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
    original = np.tile(original, 4)
    result, provenance = [], []
    for triangle, face_id in zip(refined, original):
        polygon = []
        for x, y in zip(triangle, np.roll(triangle, -1, axis=0)):
            ix, iy = x[2] >= 0, y[2] >= 0
            if ix:
                polygon.append(x)
            if ix != iy:
                polygon.append(x + (y - x) * (-x[2] / (y[2] - x[2])))
        polygon = np.asarray(polygon).reshape(-1, 3)
        for j in range(1, len(polygon) - 1):
            result.append(polygon[[0, j, j + 1]])
            provenance.append(face_id)
    return np.asarray(result), np.asarray(provenance, dtype=np.int64)


def validate_patch(source_triangles, owned_ids, datum, field, supplied_roof):
    """Certify whole-domain/roof provenance, including all full-P holes.

    Full P is exactly the original owned-triangle projection union encoded by
    GEOS WKT's exercised 16-decimal codec. Roof is exactly the midpoint/clip tree
    above. Those two exact constructions establish triangle-domain containment;
    no point-only test, buffer, discarded sliver, or area tolerance is used.
    A few GEOS covers predicates at arithmetic-created boundary points can be
    false; they are not a general permission for supplied triangles to escape.
    """
    full_patch = shapely.from_wkt(field["P_wkt"])
    if full_patch.geom_type not in ("Polygon", "MultiPolygon") or full_patch.is_empty or not full_patch.is_valid:
        raise ValueError("Invalid full owned patch polygon")
    original_projection = shapely.union_all(shapely.polygons(source_triangles[owned_ids, :, :2]))
    # Require the literal deterministic codec output, not a rounded comparison
    # of an arbitrary supplied polygon. Ring/order variants must be re-exported
    # from the owned source; no altered coordinate can borrow a tolerance.
    expected_wkt = shapely.to_wkt(original_projection, rounding_precision=16, trim=True)
    if field["P_wkt"] != expected_wkt:
        raise ValueError("Full P differs from complete owned source projection (including holes)")
    parts = list(full_patch.geoms) if full_patch.geom_type == "MultiPolygon" else [full_patch]
    if field["fullP_holes"] != sum(len(part.interiors) for part in parts):
        raise ValueError("Full P hole count mismatch")
    expected_roof, provenance = reconstruct_roof(source_triangles, owned_ids, datum)
    if supplied_roof.shape != expected_roof.shape or not np.array_equal(supplied_roof, expected_roof):
        raise ValueError("Sampled roof differs from exact owned-source refinement/domain")
    return full_patch, provenance


def effective_config(config_path):
    config_path = Path(config_path).resolve()
    config = json.loads(config_path.read_text())
    if config.get("schema_version") != SCHEMA_VERSION or config.get("formula") != FORMULA:
        raise ValueError("Unsupported schema or formula")
    if config.get("closure_zero_depth_ulps") != 8 or config.get("preserve_all_components") is not True:
        raise ValueError("Closure/component contract must be explicit and unchanged")
    config["inputs"] = {role: bound_file(record, config_path.parent) for role, record in config["inputs"].items()}
    required = {"source_control", "original_roof_source", "owned_face_ids", "full_patch_data", "roof_samples", "preflight", "positive_roof_overlap", "cross_patch_overlap", "frame_contract"}
    if set(config["inputs"]) != required:
        raise ValueError("Exact input roles required: " + ", ".join(sorted(required)))
    if isinstance(config["rearclip_original_z_mm"], bool) or not np.isfinite(config["rearclip_original_z_mm"]) or config["rearclip_original_z_mm"] <= 0:
        raise ValueError("A positive declared source datum is required")
    positive_similarity(config["raw_to_installed_4x4"])
    names = config["patch_ids"]
    if not isinstance(names, list) or not names or any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names):
        raise ValueError("Nonempty unique patch IDs required")
    material_targets(config)
    frame = json.loads(Path(config["inputs"]["frame_contract"]["path"]).read_text())
    if not isinstance(frame.get("coordinate_frame_id"), str) or not frame["coordinate_frame_id"] or frame["coordinate_frame_id"] != config["coordinate_frame_id"]:
        raise ValueError("Coordinate frame identity mismatch")
    for role in ["source_control", "original_roof_source"]:
        if bound_file(frame[role], Path(config["inputs"]["frame_contract"]["path"]).parent) != config["inputs"][role]:
            raise ValueError("Coordinate frame source binding mismatch: " + role)
    for key in ["raw_to_installed_4x4", "rearclip_original_z_mm", "gray_last_native_target_mm", "first_black_native_target_mm", "native_first_layer_mm", "native_detail_layer_mm"]:
        if frame[key] != config[key]:
            raise ValueError("Frame/material contract mismatch: " + key)
    return config


def build(config_path, output):
    config = effective_config(config_path)
    output = Path(output).resolve()
    inp = {key: Path(value["path"]) for key, value in config["inputs"].items()}
    source = np.load(inp["original_roof_source"])
    real_array(source["vertices"], (3,), "source vertices")
    face_indices(source["faces"], len(source["vertices"]), "source faces")
    source_control = np.load(inp["source_control"])
    real_array(source_control["vertices"], (3,), "control vertices")
    face_indices(source_control["faces"], len(source_control["vertices"]), "control faces")
    vertices = source["vertices"].copy()
    vertices[:, 2] -= config["rearclip_original_z_mm"]
    faces = source["faces"]
    ownership = np.load(inp["owned_face_ids"])
    samples = np.load(inp["roof_samples"])
    fields = patch_table(json.loads(inp["full_patch_data"].read_text())["patches"], "full P")
    preflight = patch_table(json.loads(inp["preflight"].read_text())["patches"], "preflight")
    names = set(config["patch_ids"])
    if names != set(ownership.files) or names != set(fields) or names != set(preflight) or set(samples.files) != {n + suffix for n in names for suffix in ["-refined-roof-triangles", "-unclamped-G-at-vertices"]}:
        raise ValueError("Patch role/key coverage mismatch")
    # Match the exercised gradient calculation on the original (unshifted) arrays.
    source_mesh = trimesh.Trimesh(source["vertices"], faces, process=False)
    # Validate EVERY patch before the first prism, including later patches.
    prepared = []
    for name in config["patch_ids"]:
        ids = face_indices(ownership[name], len(faces), name, unique=True)
        roof = samples[name + "-refined-roof-triangles"].copy()
        unclamped = samples[name + "-unclamped-G-at-vertices"].copy()
        real_array(roof, (3, 3), name + " roof")
        real_array(unclamped, (3,), name + " G")
        if unclamped.shape != roof.shape[:2]:
            raise ValueError("Roof/G shape mismatch")
        full_patch, provenance = validate_patch(source["vertices"][faces], ids, config["rearclip_original_z_mm"], fields[name], roof)
        normals = source_mesh.face_normals[ids]
        gradient = float((np.hypot(normals[:, 0], normals[:, 1]) / np.abs(normals[:, 2])).max())
        if not np.isfinite(gradient) or gradient != preflight[name]["L_actual_cap_gradient"]:
            raise ValueError("Cap gradient changed: " + name)
        expected = cap_floor_samples(roof, full_patch, gradient)
        if not np.array_equal(expected, unclamped):
            raise ValueError("Roof samples do not match fixed formula: " + name)
        if not np.isfinite(roof).all() or not np.isfinite(unclamped).all():
            raise ValueError("Nonfinite roof/floor: " + name)
        prepared.append((name, ids, roof, unclamped, full_patch, gradient, provenance))
    output.mkdir(parents=True, exist_ok=False)
    (output / "EFFECTIVE-CONFIG.json").write_text(json.dumps(config, indent=2) + "\n")
    np.savez_compressed(output / "EXACT-ROOF-SOURCE-FACE-PROVENANCE.npz", **{p[0]: p[6] for p in prepared})
    rows, stocks = [], []
    for name, ids, roof, unclamped, full_patch, gradient, provenance in prepared:
        epsilon = 8 * np.spacing(config["rearclip_original_z_mm"])
        height_ties = np.abs(roof[:, :, 2]) <= epsilon
        roof[:, :, 2][height_ties] = 0
        unclamped[height_ties & (unclamped > 0)] = 0
        pins = boundary_pins(vertices, faces, ids)
        pin_count, max_delta = 0, 0.0
        for j, triangle in enumerate(roof):
            for n, point in enumerate(triangle):
                if tuple(point) in pins:
                    max_delta = max(max_delta, abs(unclamped[j, n] - point[2]))
                    unclamped[j, n] = point[2]
                    pin_count += 1
        chunks, batch = [], []
        zero, wedges = 0, 0
        for triangle, values in zip(roof, unclamped):
            poly = np.column_stack([triangle, values])
            for positive in [True, False]:
                piece = clip_g(poly, positive)
                if len(piece) < 3:
                    continue
                solid = prism(piece, config["rearclip_original_z_mm"])
                if solid is None:
                    zero += 1
                    continue
                batch.append(solid)
                wedges += 1
                if len(batch) == 1000:
                    chunks.append(geometry.union(batch))
                    batch = []
        if batch:
            chunks.append(geometry.union(batch))
        if not chunks:
            raise ValueError("Owned patch has no positive stock: " + name)
        stock = geometry.union(chunks)
        record = geometry.save(output, name + "-Contact-Stock", stock)
        rows.append(dict(id=name, actual_cap_gradient=gradient, lambda_fixed_1plusL=1 + gradient, full_patch_holes=fields[name]["fullP_holes"], closed_positive_depth_wedges=wedges, exact_zero_newconstruction_pieces=zero, analytic_boundary_vertex_occurrences_pinned=pin_count, max_boundary_pin_machine_delta_mm=max_delta, stock=record))
        stocks.append(stock)
        print(name, record["volume_mm3"], flush=True)
    stock = geometry.union(stocks)
    base = geometry.mf(geometry.load(inp["source_control"]))
    final = base + stock
    black, gray, split = partition(final, config["gray_last_native_target_mm"], tie_clearance_mm=9e-6)
    helpers = [Path(__file__), TOOLKIT / "pair_geometry.py", TOOLKIT / "color_partition.py", ROOT / "source/build_catalog.py"]
    report = dict(status="CONTACT_DIAGNOSTIC_NOT_APPROVAL", effective_config=binding(output / "EFFECTIVE-CONFIG.json"), input_config=binding(config_path), argv=sys.argv, python=sys.executable, python_version=platform.python_version(), packages={p: importlib.metadata.version(p) for p in ["numpy", "trimesh", "shapely", "manifold3d"]}, helpers=[binding(p) for p in helpers], patches=rows, all_stock=geometry.save(output, "ALL-Owned-Cap-Aware-Contact-Stock", stock), actual_added=geometry.save(output, "ACTUAL-ADDED-CONTACT-ONLY", final-base), diagnostic=geometry.save(output, "Front-Cap-Aware-Union-DIAGNOSTIC-UNAPPROVED", final), materials={"gray": geometry.save(output, "Front-Gray", gray), "black": geometry.save(output, "Front-Black", black)}, color_split=split, raw_to_installed_4x4=config["raw_to_installed_4x4"], component_policy="All signed/output components retained; no area cutoff or repair", limits=["Authored full semantic patches and sampled roofs required; this adapter does not discover anatomy", "Bound overlap screens are evidence inputs, not recomputed universal ownership proof", "Raw sampled slopes do not establish exposed final slopes or native anchors", "Source trim/mat, appearance, mechanics, native and print approval remain separate"], print_authorized=False)
    (output / "OUTPUT-REPORT.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build(args.config, args.output)
    print(json.dumps({"report": binding(args.output / "OUTPUT-REPORT.json"), "diagnostic": report["diagnostic"]["sha256"]}, indent=2))


if __name__ == "__main__":
    main()
