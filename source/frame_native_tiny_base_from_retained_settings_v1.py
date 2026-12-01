#!/usr/bin/env python3
"""Rebuild a tiny structural template; never reconstruct design geometry.

Exact retained settings/event/container bytes are preserved. A four-facet fixture
replaces the removed model solely to exercise the strict one-normal template.
Its new identity is explicit; it is not the retired project or a frame candidate.
"""
import argparse
import copy
import hashlib
import json
import plistlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import frame_native_single_body_project_stream_v2 as shared


def build(config):
    entry = shared.binding(config)
    k = json.loads(Path(config).read_text())
    shared.require(k['schema'] == 'frame-native-tiny-retained-template/v1', 'Explicit fixture schema required')
    source = json.loads(shared.checked(k['original_preparation_config']).read_text())
    archive = shared.checked(k['retained_settings_zip'])
    reference = shared.checked(k['application_reference_project'])
    plist = shared.checked(k['installed_application_plist'])
    version = plistlib.loads(plist.read_bytes())['CFBundleShortVersionString']
    with ZipFile(reference) as z, z.open(shared.MODEL) as stream:
        application = None
        for event, elem in ET.iterparse(stream, events=('end',)):
            if elem.tag == shared.CORE + 'metadata' and elem.get('name') == 'Application':
                application = copy.deepcopy(elem)
                break
    shared.require(application is not None and application.text == 'BambuStudio-' + version,
                   'Current installed/export Application metadata mismatch')
    out = Path(k['output_directory']).resolve()
    shared.require(not out.exists(), 'Preserve prior fixture outputs')
    out.mkdir(parents=True)
    root = ET.Element(shared.CORE + 'model', unit='millimeter')
    root.append(application)
    resources = ET.SubElement(root, shared.CORE + 'resources')
    part = ET.SubElement(resources, shared.CORE + 'object', id='1', type='model')
    mesh = ET.SubElement(part, shared.CORE + 'mesh')
    vertices = ET.SubElement(mesh, shared.CORE + 'vertices')
    for xyz in [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]:
        ET.SubElement(vertices, shared.CORE + 'vertex', **dict(zip(('x', 'y', 'z'), map(str, xyz))))
    triangles = ET.SubElement(mesh, shared.CORE + 'triangles')
    for tri in [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]:
        ET.SubElement(triangles, shared.CORE + 'triangle', **dict(zip(('v1', 'v2', 'v3'), map(str, tri))))
    assembly = ET.SubElement(resources, shared.CORE + 'object', id='3', type='model')
    components = ET.SubElement(assembly, shared.CORE + 'components')
    ET.SubElement(components, shared.CORE + 'component', objectid='1')
    build = ET.SubElement(root, shared.CORE + 'build')
    ET.SubElement(build, shared.CORE + 'item', objectid='3', transform=source['build_transform'], printable='1')
    project = out / 'Tiny-One-Normal-Structural-Template-NOT-A-FRAME.3mf'
    with ZipFile(archive) as retained, ZipFile(project, 'w', ZIP_DEFLATED) as z:
        prefix = k['retained_prefix'].rstrip('/') + '/'
        settings = retained.read(prefix + shared.SETTINGS)
        event = retained.read(prefix + shared.EVENT)
        shared.require(shared.binding(config) == entry, 'Config changed')
        shared.require(hashlib.sha256(settings).hexdigest() == source['settings_member_sha256']
                       and json.loads(settings) == source['required_settings'], 'Full retained settings mismatch')
        shared.require(hashlib.sha256(event).hexdigest() == source['height_event_member_sha256'], 'Retained event mismatch')
        metadata = ET.fromstring(retained.read(prefix + shared.META))
        obj = metadata.find('object')
        shared.require(obj is not None, 'Retained metadata object required')
        template = copy.deepcopy(obj.find('part'))
        for node in obj.findall('part'):
            obj.remove(node)
        obj.set('id', '3')
        label = 'STRUCTURAL TEMPLATE ONLY — NOT A FRAME OR PRINT FILE'
        for node in obj.findall('metadata'):
            if node.get('key') == 'name':
                node.set('value', label)
            if 'face_count' in node.attrib:
                node.set('face_count', '4')
        template.set('id', '1')
        for node in template.findall('metadata'):
            if node.get('key') == 'name':
                node.set('value', 'TINY-STRUCTURAL-FIXTURE')
            if node.get('key') == 'source_file':
                node.set('value', 'synthetic-structural-template-only')
        template.find('mesh_stat').set('face_count', '4')
        obj.append(template)
        for node in metadata.findall("plate/metadata[@key='plater_name']"):
            node.set('value', label)
        for node in metadata.findall("plate/model_instance/metadata[@key='object_id']"):
            node.set('value', '3')
        for name in ['[Content_Types].xml', '_rels/.rels']:
            z.writestr(name, retained.read(prefix + name))
        z.writestr(shared.MODEL, ET.tostring(root, encoding='UTF-8', xml_declaration=True))
        z.writestr(shared.META, ET.tostring(metadata, encoding='UTF-8', xml_declaration=True))
        z.writestr(shared.SETTINGS, settings)
        z.writestr(shared.EVENT, event)
    with ZipFile(project) as z:
        shared.require(z.testzip() is None, 'Fixture CRC failure')
        _, _, _, meshids = shared.model_skeleton(z, source['base_structure'])
        shared.validated_metadata(z, '3', meshids)
    result = dict(status='TINY_ONE_NORMAL_STRUCTURAL_TEMPLATE_VALIDATED_NOT_A_FRAME', config=entry,
                  producer=shared.binding(__file__), project=shared.binding(project),
                  exact_retained_settings_count=len(source['required_settings']),
                  settings_member_sha256=source['settings_member_sha256'],
                  height_event_member_sha256=source['height_event_member_sha256'],
                  application_metadata=dict(name='Application', text=application.text),
                  base_structure=source['base_structure'], new_template_identity=True,
                  old_project_identity_claimed=False, native_executed=False,
                  frame_geometry_created=False, print_authorized=False, publication_authorized=False)
    (out / 'TEMPLATE-REPORT.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    print(json.dumps(build(parser.parse_args().config), indent=2))
