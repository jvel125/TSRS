"""Pack the Seat Hat Rack parts into one multi-colour 3MF.

One object whose parts are the black body and the raised flag/logo
(filament 2). Uses the PrusaSlicer volume format, which Bambu Studio and
OrcaSlicer both read, so each part keeps its filament slot.
Usage: python3 make_3mf.py out.3mf body.stl:1 flag.stl:2 [logo.stl:2 ...]
"""
import sys, zipfile
import numpy as np, trimesh

out, specs = sys.argv[1], sys.argv[2:]
parts = []
for spec in specs:
    path, ext = spec.rsplit(":", 1)
    m = trimesh.load(path)
    if len(m.faces):
        parts.append((path.rsplit("/", 1)[-1].replace(".stl", "").replace("p_", ""), int(ext), m))

# centre the whole thing on a 256 mm bed, sitting on z = 0
allv = np.vstack([m.vertices for _, _, m in parts])
shift = np.array([128, 128, 0]) - np.array([*(allv[:, :2].min(0) + allv[:, :2].max(0)) / 2, allv[:, 2].min()])

verts, tris, vols, off = [], [], [], 0
for name, ext, m in parts:
    first = len(tris)
    verts += [v + shift for v in m.vertices]
    tris += [f + off for f in m.faces]
    off += len(m.vertices)
    vols.append((name, ext, first, len(tris) - 1))

v_xml = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in verts)
t_xml = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Title">Seat Hat Rack</metadata>
<resources><object id="1" type="model"><mesh><vertices>{v_xml}</vertices><triangles>{t_xml}</triangles></mesh></object></resources>
<build><item objectid="1"/></build></model>'''
cfg = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n<object id="1" instances_count="1">\n<metadata type="object" key="name" value="Seat Hat Rack"/>\n'
for name, ext, a, b in vols:
    cfg += (f'<volume firstid="{a}" lastid="{b}">\n<metadata type="volume" key="name" value="{name}"/>\n'
            f'<metadata type="volume" key="extruder" value="{ext}"/>\n</volume>\n')
cfg += "</object>\n</config>\n"
types = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
<Default Extension="config" ContentType="text/xml"/></Types>'''
rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", types)
    z.writestr("_rels/.rels", rels)
    z.writestr("3D/3dmodel.model", model)
    z.writestr("Metadata/Slic3r_PE_model.config", cfg)
print(out, [(n, e, b - a + 1) for n, e, a, b in vols])
