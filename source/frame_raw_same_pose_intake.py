#!/usr/bin/env python3
"""Inventory a static triangle GLB and apply one explicit rigid/uniform pose.

Config: raw_glb={path,sha256}, raw_to_posed_4x4=[[...]], optional
matrix_reference={path,sha256}, raw_units_declared, posed_units_declared.
Paths are relative to the config. The matrix is applied AFTER original GLB
scene-node transforms; no independent centering, scaling or rear-Z adjustment.
This is source intake only, never a geometry/appearance/manufacturing approval.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np
import trimesh


def binding(path, data=None):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(
        path.read_bytes() if data is None else data).hexdigest()}


def bound_input(value, root):
    if not isinstance(value, dict) or not re.fullmatch('[0-9a-fA-F]{64}', value.get('sha256', '')):
        raise ValueError('Expected an explicit file path and SHA256')
    path = (root / value['path']).resolve()
    data = path.read_bytes()
    actual = binding(path, data)
    if actual['sha256'] != value['sha256'].lower():
        raise ValueError('Stale input: ' + str(path))
    return actual, data


def pose_matrix(value):
    matrix = np.asarray(value, dtype=float)
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise ValueError('Pose must be a finite 4x4 matrix')
    if not np.array_equal(matrix[3], [0, 0, 0, 1]):
        raise ValueError('Pose must be affine, with last row [0,0,0,1]')
    linear = matrix[:3, :3]
    squared_scale = np.sum(linear * linear) / 3
    if (squared_scale <= 0 or not np.isfinite(squared_scale)
            or np.linalg.det(linear) <= 0
            or not np.allclose(linear.T @ linear, np.eye(3) * squared_scale,
                               rtol=1e-10, atol=1e-12 * squared_scale)):
        raise ValueError('Pose must be a proper rigid transform with positive uniform scale')
    return matrix


def transform_points_exact(vertices, matrix):
    # Trimesh's convenience transform treats matrices within1e-8 of identity as
    # identity. An explicitly frozen small transform must not silently vanish.
    points = np.asarray(vertices, dtype=np.float64)
    return np.dot(matrix, np.column_stack((points, np.ones(len(points)))).T).T[:, :3]


def glb_json(data):
    if len(data) < 20:
        raise ValueError('Truncated GLB')
    magic, version, length = struct.unpack_from('<4sII', data)
    if magic != b'glTF' or version != 2 or length != len(data):
        raise ValueError('Expected a complete GLB version 2 file')
    offset, chunks = 12, []
    while offset < length:
        if offset + 8 > length:
            raise ValueError('Truncated GLB chunk header')
        size, kind = struct.unpack_from('<II', data, offset)
        offset += 8
        if size % 4 or offset + size > length:
            raise ValueError('Invalid GLB chunk length')
        chunks.append((kind, data[offset:offset + size]))
        offset += size
    if not chunks or chunks[0][0] != 0x4e4f534a:
        raise ValueError('GLB first chunk must be JSON')
    document = json.loads(chunks[0][1])
    # This adapter inventories the stored static triangle scene, not animation,
    # skinning, external dependencies or non-triangle primitive conversion.
    if document.get('animations') or document.get('skins'):
        raise ValueError('Animated/skinned GLB is outside static source intake')
    if any('uri' in item and not item['uri'].startswith('data:')
           for key in ('buffers', 'images') for item in document.get(key, [])):
        raise ValueError('GLB external resources are not bound by the raw file hash')
    if any(primitive.get('mode', 4) != 4
           for mesh in document.get('meshes', []) for primitive in mesh.get('primitives', [])):
        raise ValueError('Only stored triangle primitives are supported; none will be omitted')
    if (any('EXT_mesh_gpu_instancing' in node.get('extensions', {})
            for node in document.get('nodes', []))
            or any(primitive.get('targets') for mesh in document.get('meshes', [])
                   for primitive in mesh.get('primitives', []))):
        raise ValueError('GPU instancing/morph deformation is outside this static scene loader')
    return document, chunks[0][1]


def expected_instances(document):
    """Count stored triangle instances in the declared/default scene, not names."""
    nodes = document.get('nodes', [])
    scenes = document.get('scenes', [])
    if not scenes:
        raise ValueError('GLB must declare a scene')
    active = document.get('scene', 0)
    if not isinstance(active, int) or not 0 <= active < len(scenes):
        raise ValueError('Invalid active GLB scene')
    instances = []

    def visit(index, ancestors):
        if index in ancestors or not isinstance(index, int) or not 0 <= index < len(nodes):
            raise ValueError('Invalid or cyclic GLB node graph')
        node = nodes[index]
        if 'mesh' in node:
            mesh = document['meshes'][node['mesh']]
            triangles = 0
            for primitive in mesh['primitives']:
                accessor = (primitive['indices'] if 'indices' in primitive
                            else primitive['attributes']['POSITION'])
                count = document['accessors'][accessor]['count']
                if count % 3:
                    raise ValueError('Triangle primitive index/position count is not divisible by 3')
                triangles += count // 3
            instances.append({'original_node_index': index, 'original_mesh_index': node['mesh'],
                              'stored_triangles': triangles})
        for child in node.get('children', []):
            visit(child, ancestors | {index})

    for index in scenes[active].get('nodes', []):
        visit(index, set())
    if not instances:
        raise ValueError('No active-scene triangle instances')
    return active, instances


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve existing output directory: ' + str(output))
    config_bytes = config.read_bytes()
    settings = json.loads(config_bytes)
    matrix = pose_matrix(settings['raw_to_posed_4x4'])
    raw_binding, raw_bytes = bound_input(settings['raw_glb'], config.parent)
    reference = None
    if settings.get('matrix_reference') is not None:
        reference, _ = bound_input(settings['matrix_reference'], config.parent)
    document, json_chunk = glb_json(raw_bytes)
    active, expected = expected_instances(document)
    # Load the exact bytes already hashed, avoiding a second mutable path read.
    scene = trimesh.load(io.BytesIO(raw_bytes), file_type='glb', force='scene', process=False)
    prepared, vertices, faces, offset = [], [], [], 0
    all_nodes = []
    for node in scene.graph.nodes:
        transform, geometry = scene.graph[node]
        all_nodes.append({'node': node, 'geometry': geometry,
                          'world_transform_4x4': transform.tolist()})
    for node in scene.graph.nodes_geometry:
        transform, geometry = scene.graph[node]
        mesh = scene.geometry[geometry]
        local_v, local_f = np.asarray(mesh.vertices), np.asarray(mesh.faces)
        if (local_v.ndim != 2 or local_v.shape[1] != 3 or not np.isfinite(local_v).all()
                or local_f.ndim != 2 or local_f.shape[1] != 3
                or not np.issubdtype(local_f.dtype, np.integer)
                or np.any(local_f < 0) or np.any(local_f >= len(local_v))):
            raise ValueError('Invalid stored triangle arrays: ' + str(node))
        if (transform.shape != (4, 4) or not np.isfinite(transform).all()
                or not np.array_equal(transform[3], [0, 0, 0, 1])):
            raise ValueError('Invalid original scene-node transform: ' + str(node))
        world = transform_points_exact(local_v, transform)
        vertices.append(world)
        faces.append(local_f + offset)
        offset += len(world)
        prepared.append((node, geometry, transform, local_v, local_f))
    if sum(len(item[4]) for item in prepared) != sum(item['stored_triangles'] for item in expected):
        raise ValueError('Loaded scene triangle-instance count differs from stored GLB')
    world_v, full_f = np.concatenate(vertices), np.concatenate(faces)
    posed_v = transform_points_exact(world_v, matrix)
    if not np.isfinite(world_v).all() or not np.isfinite(posed_v).all():
        raise ValueError('Nonfinite transformed source vertices')
    # No output is created until config, stale inputs, scene and arrays validate.
    output.mkdir(parents=True, exist_ok=False)
    json_path = output / 'RAW-GLTF-JSON-CHUNK.json'
    json_path.write_bytes(json_chunk)
    nodes = []
    for index, (node, geometry, transform, local_v, local_f) in enumerate(prepared):
        path = output / f'RAW-NODE-{index:02d}-LOCAL.npz'
        np.savez_compressed(path, vertices=local_v, faces=local_f)
        nodes.append({'node': node, 'geometry': geometry, 'local_arrays': binding(path),
                      'world_transform_4x4': transform.tolist(),
                      'vertices': len(local_v), 'faces': len(local_f)})
    world_path, posed_path = output / 'RAW-SCENE-WORLD.npz', output / 'POSED-SOURCE.npz'
    np.savez_compressed(world_path, vertices=world_v, faces=full_f)
    np.savez_compressed(posed_path, vertices=posed_v, faces=full_f)
    report = {
        'status': 'STATIC_RAW_SAME_POSE_INTAKE_ONLY_NO_APPROVAL',
        'config': binding(config, config_bytes), 'raw_glb': raw_binding,
        'matrix_reference': reference, 'raw_to_posed_4x4': matrix.tolist(),
        'original_gltf_json_chunk_exact_bytes': binding(json_path),
        'original_nodes': document.get('nodes'), 'original_scenes': document.get('scenes'),
        'original_active_scene': document.get('scene'), 'resolved_active_scene': active,
        'expected_original_scene_instances': expected,
        'all_trimesh_graph_nodes': all_nodes, 'geometry_nodes': nodes,
        'raw_scene_world': binding(world_path), 'posed_source': binding(posed_path),
        'raw_units_declared': settings.get('raw_units_declared'),
        'posed_units_declared': settings.get('posed_units_declared'),
        'scene_units_metadata': scene.units,
        'units_policy': 'Declarations and importer metadata recorded separately; neither inferred nor converted.',
        'raw_world_bounds': [world_v.min(0).tolist(), world_v.max(0).tolist()],
        'posed_bounds': [posed_v.min(0).tolist(), posed_v.max(0).tolist()],
        'geometry_instance_count': len(prepared), 'vertices': len(posed_v), 'faces': len(full_f),
        'all_active_scene_triangles_and_instances_retained': True,
        'pose_policy': 'Original GLB node transforms first, then exact explicit matrix; no independent normalization.',
        'producer': binding(__file__), 'python': sys.executable,
        'libraries': {'numpy': np.__version__, 'trimesh': trimesh.__version__},
        'scope': 'Stored static active scene only. Exact raw GLB/JSON retained, including inactive definitions. '
                 'All loaded instance vertices/faces retained without welding, remeshing, smoothing or area filtering. '
                 'No geometry, anatomy, appearance, engineering, native or print approval.'}
    report_path = output / 'RAW-POSE-INVENTORY.json'
    report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return binding(report_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.output), indent=2))
