# SPDX-License-Identifier: CERN-OHL-P-2.0
# Copyright 2026 Christopher Boodoosingh
# TriniCell. Distributed without any express or implied warranty.

"""Adds a to-scale size reference (US quarter + iPhone 16-size slab) to the TriniCell model and renders it.
Run after build_trinicell.py with the same TRINICELL_OUT. The module mass on the label is read from the parts list."""
import bpy, bmesh, math, os, csv
from mathutils import Vector

D = os.environ["TRINICELL_OUT"]
with open(os.path.join(D, "TriniCell_parts_list.csv"), newline="") as f:
    MODULE_MASS = next(float(r["mass_total_g"]) for r in csv.DictReader(f) if r["part_no"] == "TOTAL")
bpy.ops.wm.open_mainfile(filepath=os.path.join(D, "TriniCell.blend"))
scene = bpy.context.scene
old = bpy.data.collections.get("Size_Reference")
if old:
    for o in list(old.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
C = bpy.data.collections.new("Size_Reference"); scene.collection.children.link(C)

def mat(name, rgb, metallic=0.0, rough=0.5, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    return m

def prism(name, pts, z0, z1, material):
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]; hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    bm.faces.new(hi); bm.faces.new(list(reversed(lo)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(material); C.objects.link(ob)
    for p in me.polygons: p.use_smooth = False
    return ob

def rrect(w, h, r, cx, cy, n=12):
    pts = []
    for ox, oy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
    return pts

def circle(r, cx, cy, n=96):
    return [(cx + r * math.cos(2*math.pi*i/n), cy + r * math.sin(2*math.pi*i/n)) for i in range(n)]

# --- iPhone 16-size slab: 147.6 x 71.6 x 7.8 mm (plain block, size reference only)
PW, PH, PT = 71.6, 147.6, 7.8
pcx, pcy = -52.0, 15.0
prism("Ref_Phone_147.6x71.6x7.8", rrect(PW, PH, 11.0, pcx, pcy), 0.0, PT, mat("Ref_Phone_Body", (0.10, 0.11, 0.13), 0.6, 0.35))
prism("Ref_Phone_Front_Glass", rrect(PW - 3.0, PH - 3.0, 9.5, pcx, pcy), PT, PT + 0.02, mat("Ref_Phone_Glass", (0.02, 0.02, 0.03), 0.0, 0.08))

# --- US quarter: 24.26 mm diameter, 1.75 mm thick, 5.67 g
qcx, qcy = 68.0, 15.0
cu_ni = mat("Ref_Cupronickel", (0.72, 0.72, 0.70), 1.0, 0.32)
prism("Ref_US_Quarter_24.26x1.75", circle(12.13, qcx, qcy), 0.0, 1.60, cu_ni)
bm = bmesh.new()   # raised rim
n = 96; ro, ri = 12.13, 11.2
vo0 = [bm.verts.new((qcx + ro*math.cos(2*math.pi*i/n), qcy + ro*math.sin(2*math.pi*i/n), 1.60)) for i in range(n)]
vo1 = [bm.verts.new((v.co.x, v.co.y, 1.75)) for v in vo0]
vi0 = [bm.verts.new((qcx + ri*math.cos(2*math.pi*i/n), qcy + ri*math.sin(2*math.pi*i/n), 1.60)) for i in range(n)]
vi1 = [bm.verts.new((v.co.x, v.co.y, 1.75)) for v in vi0]
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i])); bm.faces.new((vi0[j], vi0[i], vi1[i], vi1[j])); bm.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("Ref_US_Quarter_Rim"); bm.to_mesh(me); bm.free()
rim = bpy.data.objects.new("Ref_US_Quarter_Rim", me); rim.data.materials.append(cu_ni); C.objects.link(rim)

# --- labels (flat on the backdrop)
txt = mat("Ref_Label", (1, 1, 1), 0, 0.8, emit=1.2)
def label(name, body, x, y, size=4.2):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.space_line = 1.15
    ob = bpy.data.objects.new(name, cu); ob.location = (x, y, -1.2); ob.data.materials.append(txt); C.objects.link(ob)
label("Label_Phone", "iPhone 16 size\n147.6 x 71.6 x 7.8 mm\n170 g", pcx, pcy - PH/2 - 7)
label("Label_Module", "TriniCell module\n46 x 30 x 2.8 mm\n%.1f g as modelled" % MODULE_MASS, 23.0, -9)
label("Label_Quarter", "US quarter\n24.26 dia x 1.75 mm\n5.67 g", qcx, -9)

# --- render
cam = bpy.data.objects["Camera"]; tgt = bpy.data.objects["Cam_Target"]; cd = cam.data
ghost = [o for o in bpy.data.collections["Phone_Context_Illustrative"].objects]
for o in ghost: o.hide_render = True
keep = (scene.render.resolution_x, scene.render.resolution_y, cam.location.copy(), tgt.location.copy(), cd.lens, cd.type)
scene.frame_set(1)
scene.render.resolution_x, scene.render.resolution_y = 1600, 1400
cd.type = 'ORTHO'; cd.ortho_scale = 196
cam.location = (-4.0, 4.49, 300); tgt.location = (-4.0, 4.5, 0)
scene.render.filepath = os.path.join(D, "renders", "06_size_reference_top.png"); bpy.ops.render.render(write_still=True)
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
cd.type = 'PERSP'; cd.lens = 45
cam.location = (40, -260, 150); tgt.location = (-4, 5, 0)
scene.render.filepath = os.path.join(D, "renders", "07_size_reference_angle.png"); bpy.ops.render.render(write_still=True)

for o in ghost: o.hide_render = False
scene.render.resolution_x, scene.render.resolution_y = keep[0], keep[1]
cam.location, tgt.location, cd.lens, cd.type = keep[2], keep[3], keep[4], keep[5]
scene.render.filepath = "//renders/"
bpy.ops.wm.save_mainfile()
print("DONE")
