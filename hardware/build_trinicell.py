# SPDX-License-Identifier: CERN-OHL-P-2.0
# Copyright 2026 Christopher Boodoosingh
# TriniCell. Distributed without any express or implied warranty.

"""TriniCell module - parametric Blender build script.
Units: 1 Blender unit = 1 mm.  Run inside Blender (Scripting tab) or with `blender -b -P`.
Set OUT_DIR below (or env TRINICELL_OUT) to choose where the .blend, CSV, check report and renders go.
Set env TRINICELL_RENDER=0 to skip the renders.
All dimensions are concept-level engineering allocations, not released drawings.

The script also checks its own geometry: every solid against every other for interference
(with the shuttle at both ends of travel and at centre), the harvester thickness stack, and
the outline of each sub-assembly. The result is written to TriniCell_geometry_check.txt.
"""
import bpy, bmesh, math, os, csv
from mathutils import Vector

OUT_DIR = os.environ.get("TRINICELL_OUT", os.path.dirname(bpy.data.filepath) or os.getcwd())
RENDER = os.environ.get("TRINICELL_RENDER", "1") == "1"

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "TriniCell"
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = 'MILLIMETERS'

def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

C_MOD = coll("TriniCell_Module")
C_HARV = coll("1_Harvester", C_MOD)
C_PCB = coll("2_Control_Board", C_MOD)
C_CELL = coll("3_Reserve_Cell", C_MOD)
C_FLEX = coll("4_Flex_Interconnect", C_MOD)
C_PHONE = coll("Phone_Context_Illustrative")

# ---------------------------------------------------------------- materials
def mat(name, rgb, metallic=0.0, rough=0.5, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*rgb, alpha)
    if alpha < 1:
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

M = dict(
    ti=mat("Titanium_Gr5", (0.55, 0.56, 0.58), 1, 0.35),
    tif=mat("Titanium_Shuttle_Frame", (0.36, 0.37, 0.40), 1, 0.40),
    lcp=mat("LCP_Frame", (0.08, 0.08, 0.09), 0, 0.6),
    ndn=mat("NdFeB_N_up", (0.75, 0.12, 0.10), 0.6, 0.3),
    nds=mat("NdFeB_S_up", (0.10, 0.25, 0.75), 0.6, 0.3),
    cu=mat("Copper_Coil", (0.85, 0.42, 0.18), 1, 0.35),
    pi=mat("Polyimide", (0.80, 0.50, 0.10), 0, 0.5),
    sil=mat("Silicone_Stop", (0.85, 0.85, 0.80), 0, 0.8),
    ptfe=mat("PTFE_Pad", (0.95, 0.95, 0.95), 0, 0.3),
    pcb=mat("PCB_Green", (0.02, 0.25, 0.10), 0, 0.5),
    ic=mat("IC_Black", (0.03, 0.03, 0.03), 0, 0.4),
    cap=mat("MLCC_Tan", (0.60, 0.45, 0.30), 0, 0.5),
    ind=mat("Inductor_Grey", (0.25, 0.25, 0.27), 0.3, 0.6),
    xtal=mat("Crystal_Metal", (0.80, 0.78, 0.70), 1, 0.3),
    cell=mat("Pouch_Cell", (0.72, 0.74, 0.78), 0.9, 0.4),
    gold=mat("Gold_Contact", (0.90, 0.70, 0.25), 1, 0.3),
    phone=mat("Phone_Ghost", (0.15, 0.25, 0.45), 0, 0.3, 0.30),
    bat=mat("Main_Battery_Ghost", (0.30, 0.30, 0.35), 0, 0.5, 0.25),
)

PARTS = []    # rows for the parts list
SOLIDS = []   # axis-aligned boxes for the geometry check: (object name, (x0, x1, y0, y1, z0, z1))

def solid(name, x0, x1, y0, y1, z0, z1):
    SOLIDS.append((name, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1))))

def register(ob, pn, desc, material, density, qty=1, fill=1.0, note="", explode=0.0, group=""):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    vol = abs(bm.calc_volume()) * fill; bm.free()
    d = ob.dimensions
    mass = vol * density / 1000.0
    ob["part_no"] = pn; ob["description"] = desc; ob["material"] = material
    ob["mass_g"] = round(mass, 4); ob["explode_z"] = explode
    PARTS.append(dict(part_no=pn, assembly=group, object=ob.name, description=desc, qty=qty,
                      material=material, size_mm="%.2f x %.2f x %.2f" % (d.x, d.y, d.z),
                      volume_mm3=round(vol, 2), density_g_cm3=density,
                      mass_each_g=round(mass, 3), mass_total_g=round(mass * qty, 3), note=note))
    return ob

def box(name, size, center, material, collection, bevel=0.0, check=True):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = center
    ob.data.materials.append(material); collection.objects.link(ob)
    if bevel:
        md = ob.modifiers.new("Bevel", 'BEVEL'); md.width = bevel; md.segments = 3
    if check:
        solid(name, center[0] - size[0]/2, center[0] + size[0]/2, center[1] - size[1]/2, center[1] + size[1]/2,
              center[2] - size[2]/2, center[2] + size[2]/2)
    return ob

def rrect(w, h, r, n=6):
    pts = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def ring(name, outer, inner, r_o, r_i, t, center, material, collection):
    """Racetrack ring (coil / frame): outer & inner (w,h), thickness t. Checked as its four straight walls."""
    po, pi_ = rrect(*outer, r_o), rrect(*inner, r_i)
    n = len(po); bm = bmesh.new()
    vo0 = [bm.verts.new((x, y, -t/2)) for x, y in po]; vo1 = [bm.verts.new((x, y, t/2)) for x, y in po]
    vi0 = [bm.verts.new((x, y, -t/2)) for x, y in pi_]; vi1 = [bm.verts.new((x, y, t/2)) for x, y in pi_]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))      # outer wall
        bm.faces.new((vi0[j], vi0[i], vi1[i], vi1[j]))      # inner wall
        bm.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))      # top
        bm.faces.new((vo0[j], vo0[i], vi0[i], vi0[j]))      # bottom
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = center
    ob.data.materials.append(material); collection.objects.link(ob)
    cx, cy, cz = center; ow, oh = outer; iw, ih = inner
    z0, z1 = cz - t/2, cz + t/2
    solid(name, cx - ow/2, cx - iw/2, cy - oh/2, cy + oh/2, z0, z1)
    solid(name, cx + iw/2, cx + ow/2, cy - oh/2, cy + oh/2, z0, z1)
    solid(name, cx - iw/2, cx + iw/2, cy - oh/2, cy - ih/2, z0, z1)
    solid(name, cx - iw/2, cx + iw/2, cy + ih/2, cy + oh/2, z0, z1)
    return ob

def extrude_x(name, profile_yz, x0, x1, material, collection):
    """Prism: polygon in (y, z) extruded from x0 to x1 (absolute coordinates)."""
    ys = [p[0] for p in profile_yz]; zs = [p[1] for p in profile_yz]
    c = Vector(((x0 + x1) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))   # origin at the bounding-box centre
    bm = bmesh.new()
    a = [bm.verts.new((x0 - c.x, y - c.y, z - c.z)) for y, z in profile_yz]
    b = [bm.verts.new((x1 - c.x, y - c.y, z - c.z)) for y, z in profile_yz]
    n = len(profile_yz)
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = c
    ob.data.materials.append(material); collection.objects.link(ob)
    return ob

# ================================================================ PARAMETERS (mm)
FOOT = (46.0, 30.0)                       # contiguous reference footprint
MODULE_T = 2.80                           # thickest point of the module (the harvester)
H_L, H_W, H_T = 40.0, 11.0, 2.80          # harvester package
H_C = Vector((23.0, 21.5, 0))             # harvester centre (x,y), z=0 is module datum
WALL = 0.30
PLATE = 0.20                              # base and lid
# harvester thickness stack, bottom -> top; checked to sum to H_T
STACK = (("Base plate", 0.20), ("Coil carrier (polyimide flex)", 0.15), ("Coils", 0.35),
         ("Running gap, set by the rail ledges", 0.35), ("Shuttle (magnets and frame)", 1.20),
         ("Top gap, including 0.10 mm vertical play", 0.35), ("Lid", 0.20))
Z_CARRIER = (0.20, 0.35)
Z_COIL = (0.35, 0.70)
Z_LEDGE = 0.90             # running surface of the rail ledges
Z_MOVER = (1.05, 2.25)     # magnets and shuttle frame
Z_PAD = (0.90, 2.50)       # glide pads: run on the ledges, 0.10 mm below the lid
Z_LID = (2.60, 2.80)
MOVER = (24.0, 7.0, 1.2)   # shuttle envelope without glide pads
TRAVEL = 5.0               # +/- from centre
N_MAG = 6
POLE_PITCH = 3.8
MAG = (POLE_PITCH, 6.2, 1.2)              # six alternating-pole NdFeB magnets, edge to edge
FRAME_END = (MOVER[0] - N_MAG * MAG[0]) / 2   # 0.6 mm end walls of the shuttle frame
FRAME_SIDE = (MOVER[1] - MAG[1]) / 2          # 0.4 mm side walls
COIL_OUT = (1.5 * POLE_PITCH, 7.6)        # 5.7 x 7.6 outline
COIL_WIN = (0.5 * POLE_PITCH, 3.8)        # 1.9 x 3.8 window -> 1.9 mm winding width, full-pitch legs
COIL_X = (-3 * POLE_PITCH, -POLE_PITCH, POLE_PITCH, 3 * POLE_PITCH)   # two pole pitches apart: in phase
CAV_L, CAV_W = H_L - 2*WALL, H_W - 2*WALL  # 39.4 x 10.4 cavity
RAIL_WALL, RAIL_LEDGE = 0.60, 0.60
PAD = (3.0, 1.0, Z_PAD[1] - Z_PAD[0])
STOP_T = (CAV_L - MOVER[0] - 2*TRAVEL) / 2.0   # compliant stop thickness -> 2.7

# ================================================================ 1. HARVESTER
hx, hy = H_C.x, H_C.y
G = "1 Harvester"
TI5 = "Titanium Gr5 (Ti-6Al-4V), non-magnetic"
ob = box("H01_Base_Plate", (H_L, H_W, PLATE), (hx, hy, PLATE/2), M["ti"], C_HARV)
register(ob, "TRINICELL-H01", "Harvester base plate, 0.20 mm", TI5, 4.43, explode=0, group=G,
         note="High-resistivity alloy keeps eddy-current drag low; do not substitute aluminium or copper")

ob = ring("H02_Frame_Walls", (H_L, H_W), (CAV_L, CAV_W), 0.8, 0.5, Z_LID[0] - PLATE, (hx, hy, (PLATE + Z_LID[0])/2), M["lcp"], C_HARV)
register(ob, "TRINICELL-H02", "Moulded perimeter frame, 0.30 mm wall, sealed debris containment", "LCP, glass filled", 1.60, explode=8, group=G)

for i, s in enumerate((-1, 1)):
    yo, yw, yl = s * CAV_W/2, s * (CAV_W/2 - RAIL_WALL), s * (CAV_W/2 - RAIL_WALL - RAIL_LEDGE)
    prof = [(yl, Z_CARRIER[1]), (yo, Z_CARRIER[1]), (yo, Z_LID[0]), (yw, Z_LID[0]), (yw, Z_LEDGE), (yl, Z_LEDGE)]
    ob = extrude_x("H03_Glide_Rail_%s" % "AB"[i], [(hy + y, z) for y, z in prof], hx - CAV_L/2, hx + CAV_L/2, M["lcp"], C_HARV)
    register(ob, "TRINICELL-H03", "Glide rail with running ledge (integral with frame in production)", "LCP, glass filled", 1.60, explode=8, group=G,
             note="Ledge sets the 0.35 mm gap between coils and magnets")
    solid(ob.name, hx - CAV_L/2, hx + CAV_L/2, hy + yw, hy + yo, Z_CARRIER[1], Z_LID[0])     # wall
    solid(ob.name, hx - CAV_L/2, hx + CAV_L/2, hy + yl, hy + yw, Z_CARRIER[1], Z_LEDGE)      # ledge

ob = box("H04_Coil_Carrier", (CAV_L - 0.2, CAV_W - 0.2, 0.15), (hx, hy, sum(Z_CARRIER)/2), M["pi"], C_HARV)
register(ob, "TRINICELL-H04", "Coil carrier flex, 0.15 mm, full cavity floor", "Polyimide flex", 1.42, explode=2.5, group=G)

for i, x in enumerate(COIL_X):
    ob = ring("H05_Coil_%s" % "ABCD"[i], COIL_OUT, COIL_WIN, 1.0, 0.3, Z_COIL[1] - Z_COIL[0], (hx + x, hy, sum(Z_COIL)/2), M["cu"], C_HARV)
    register(ob, "TRINICELL-H05", "Wound air-core coil, about 1000 turns of 20 um wire, four in series, same winding sense",
             "Enamelled copper (60% fill)", 8.96, fill=0.60, explode=5, group=G,
             note="Experiment range 600-1400 turns of 17-27 um wire. Turn count sets voltage, copper volume sets power")

zc = sum(Z_MOVER) / 2
mover_parts = []
ob = ring("H06_Shuttle_Frame", (MOVER[0], MOVER[1]), (N_MAG * MAG[0], MAG[1]), 0.5, 0.05, MOVER[2], (hx, hy, zc), M["tif"], C_HARV)
register(ob, "TRINICELL-H06", "Shuttle frame 24 x 7 x 1.2 mm, 0.6 mm end walls, 0.4 mm side walls", "Titanium Gr5 (Ti-6Al-4V)", 4.43, explode=14, group=G,
         note="Carries the magnets and takes the end-stop load")
mover_parts.append(ob)
for k in range(N_MAG):
    px = (k - (N_MAG - 1) / 2) * POLE_PITCH
    ob = box("H07_Magnet_%d_%s" % (k+1, "NS"[k % 2]), MAG, (hx + px, hy, zc), M["ndn" if k % 2 == 0 else "nds"], C_HARV)
    register(ob, "TRINICELL-H07", "Magnet 3.8 x 6.2 x 1.2 mm, through-thickness, alternating poles on 3.8 mm pitch",
             "NdFeB N52, Ni coated", 7.5, explode=14, group=G,
             note="Use a higher-coercivity grade (N48H class) where the module can exceed about 60 C")
    mover_parts.append(ob)
k = 0
for sx in (-1, 1):
    for sy in (-1, 1):
        k += 1
        ob = box("H08_Glide_Pad_%d" % k, PAD, (hx + sx*9.5, hy + sy*(MOVER[1]/2 + PAD[1]/2), sum(Z_PAD)/2), M["ptfe"], C_HARV)
        register(ob, "TRINICELL-H08", "Glide pad, runs on the rail ledge, moulded onto the shuttle frame", "PTFE-filled POM", 1.5, explode=14, group=G)
        mover_parts.append(ob)
MOVER_NAMES = {o.name for o in mover_parts}
for i, s in enumerate((-1, 1)):
    x = hx + s * (CAV_L/2 - STOP_T/2)
    ob = box("H09_Compliant_Stop_%s" % "AB"[i], (STOP_T, 9.0, Z_PAD[1] - 0.10 - Z_LEDGE), (x, hy, (Z_LEDGE + Z_PAD[1] - 0.10)/2), M["sil"], C_HARV, bevel=0.2)
    register(ob, "TRINICELL-H09", "Non-conductive compliant travel stop, seated on the ledges and bonded to the end wall", "Silicone 40A", 1.15, explode=8, group=G)
ob = box("H10_Lid", (H_L, H_W, PLATE), (hx, hy, sum(Z_LID)/2), M["ti"], C_HARV)
register(ob, "TRINICELL-H10", "Harvester lid, 0.20 mm, bonded seal", TI5, 4.43, explode=19, group=G)

# ================================================================ 2. CONTROL BOARD (20 x 14 x 1.4)
G = "2 Control board"
bx, by = 12.0, 8.0
PCB = (20.0, 14.0, 0.40)
BOARD_T = 1.40
ob = box("E01_Rigid_Flex_PCB", PCB, (bx, by, PCB[2]/2), M["pcb"], C_PCB)
register(ob, "TRINICELL-E01", "Rigid-flex PCB, 4 layer, 0.40 mm rigid section", "Polyimide / FR4 rigid-flex", 1.9, explode=0, group=G)
def comp(name, pn, desc, size, xy, m, material="SMD", dens=3.0, note=""):
    ob = box(name, size, (bx + xy[0], by + xy[1], PCB[2] + size[2]/2), M[m], C_PCB)
    register(ob, pn, desc, material, dens, explode=3, group=G, note=note)
comp("E02_Harvest_PMIC", "TRINICELL-E02", "Energy-harvesting PMIC, AEM30940 class, QFN28 5x5", (5.0, 5.0, 0.85), (-6.5, 3.5), "ic", "QFN package", 3.0, "Cold start 380 mV / 3 uW is a component condition")
comp("E03_Buck_Boost", "TRINICELL-E03", "Output buck-boost, TPS63900 class, 2.5x2.5", (2.5, 2.5, 0.8), (1.25, 4.5), "ic", "WSON package", 3.0)
comp("E04_Controller", "TRINICELL-E04", "Low-power energy-scheduler MCU, SAM L21 class", (3.0, 3.0, 0.5), (6.5, 1.0), "ic", "Chip-scale package", 2.6, "Package outline is an allocation, not a catalogue dimension")
for i in range(2):
    comp("E05_Rectifier_Diode_%d" % (i+1), "TRINICELL-E05", "Low-Vf Schottky, voltage-doubler rectifier", (1.0, 0.6, 0.45), (-8.3 + 1.5*i, -0.2), "ic", "SOD-923 class", 3.0)
comp("E06_Input_Clamp", "TRINICELL-E06", "Low-leakage overvoltage clamp", (1.0, 0.6, 0.45), (-5.3, -0.2), "ic", "SOD-923 class", 3.0)
comp("E07_Boost_Inductor", "TRINICELL-E07", "10 uH boost inductor, 2.0x1.6x1.0", (2.0, 1.6, 1.0), (-2.4, 5.0), "ind", "Ferrite", 5.0)
comp("E08_Conv_Inductor", "TRINICELL-E08", "2.2 uH converter inductor, 2.0x1.6x1.0", (2.0, 1.6, 1.0), (4.3, 4.9), "ind", "Ferrite", 5.0)
for i in range(2):
    comp("E09_Doubler_Cap_%d" % (i+1), "TRINICELL-E09", "Voltage-doubler reservoir MLCC", (2.0, 1.25, 0.95), (-8.0 + 2.5*i, -1.9), "cap", "MLCC 0805", 5.5)
comp("E10_Burst_Cap", "TRINICELL-E10", "Output burst-support MLCC", (2.0, 1.25, 0.95), (7.6, 5.0), "cap", "MLCC 0805", 5.5)
comp("E11_RTC_Crystal", "TRINICELL-E11", "32.768 kHz crystal 1.6x1.0", (1.6, 1.0, 0.5), (3.4, 0.2), "xtal", "Ceramic / metal", 4.0)
comp("E12_Cell_Protection", "TRINICELL-E12", "Cell protection IC + FETs", (1.5, 1.5, 0.5), (8.0, -2.2), "ic", "DFN", 3.0)
comp("E13_Thermistor", "TRINICELL-E13", "NTC thermistor 0402", (1.0, 0.5, 0.5), (8.2, -3.8), "cap", "NTC 0402", 5.0)
for i in range(2):
    comp("E14_Rail_Switch_%d" % (i+1), "TRINICELL-E14", "Ultra-low-leakage load switch (NFC / location rail)", (1.5, 1.5, 0.5), (0.2 + 2.2*i, -4.4), "ic", "WLCSP", 2.6)
comp("E15_Signal_Isolator", "TRINICELL-E15", "Power-off signal isolation (no backfeed via I2C/SPI/UART/IRQ)", (2.0, 1.4, 0.5), (5.2, -4.4), "ic", "X2QFN", 3.0)
k = 0
for ix in range(5):
    for iy in range(2):
        k += 1
        comp("E16_Passive_%02d" % k, "TRINICELL-E16", "0201 / 0402 resistors and capacitors", (1.0, 0.5, 0.5), (-2.6 + 1.4*ix, -1.6 - 0.9*iy), "cap", "Chip passives", 4.5)
comp("E17_Host_Connector", "TRINICELL-E17", "Board-to-board connector to phone main logic (host charge in, NFC / location rails, mailbox)", (6.0, 1.6, 0.8), (-6.0, -5.6), "gold", "LCP + Cu alloy", 3.0, "OEM-defined pinout")
comp("E18_Host_Charger", "TRINICELL-E18", "Host charge path: linear charger, BQ25100 class, current-limited, reverse-blocking", (1.6, 0.9, 0.5), (-2.6, 2.6), "ic", "WLCSP", 2.6, "Tops the reserve up from the phone's charging rail at about 10 mA")

# ================================================================ 3. RESERVE CELL (20 x 12 x 1.5)
G = "3 Reserve cell"
cx, cy = 34.0, 8.0
CELL = (20.0, 12.0, 1.5)
ob = box("C01_Reserve_Cell", CELL, (cx, cy, CELL[2]/2), M["cell"], C_CELL, bevel=0.3)
register(ob, "TRINICELL-C01", "Custom Li-ion pouch cell, 10 mAh, 3.7 V nom (37 mWh), swelling clearance above", "Li-ion pouch", 1.95, explode=3, group=G,
         note="Custom supplier target, not a catalogue part")
for i, s in enumerate((-1, 1)):
    ob = box("C02_Cell_Tab_%s" % "+-"[i], (2.0, 1.5, 0.1), (cx - CELL[0]/2 - 0.6, cy + s*2.5, 0.57), M["gold"], C_CELL)
    register(ob, "TRINICELL-C02", "Cell tab (Al + / Ni -), welded to the flex bridge", "Al / Ni foil", 5.0, explode=3, group=G)
ob = box("C03_Cell_Adhesive", (18.0, 10.0, 0.05), (cx, cy, -0.025), M["pi"], C_CELL)
register(ob, "TRINICELL-C03", "Pull-tab adhesive and insulation (cell carries no shuttle load path)", "PSA / PI film", 1.2, explode=0, group=G)

# ================================================================ 4. FLEX
G = "4 Flex / interconnect"
tail_y0, tail_y1 = by + PCB[1]/2 - 0.8, hy - (CAV_W - 0.2)/2      # from 0.8 mm inside the board edge to the coil-carrier edge
ob = box("F01_Flex_Coil_to_Board", (6.0, tail_y1 - tail_y0, 0.12), (8.0, (tail_y0 + tail_y1)/2, 0.26), M["pi"], C_FLEX)
register(ob, "TRINICELL-F01", "Flex tail, generator output to rectifier, through a sealed slot in the frame wall", "Polyimide flex + Cu", 2.2, explode=2.5, group=G,
         note="Continuation of the coil carrier; laminated into the rigid-flex board")
ob = box("F02_Flex_Board_to_Cell", (2.6, 7.0, 0.12), (cx - CELL[0]/2 - 1.3, 8.0, PCB[2] + 0.06), M["pi"], C_FLEX)
register(ob, "TRINICELL-F02", "Flex bridge, board to cell tabs (strain-relieved)", "Polyimide flex + Cu", 2.2, explode=2, group=G)

# ================================================================ phone context (illustrative only)
PH = (72.0, 152.8, 8.6)                   # generic large-phone external envelope
px0, py0 = 23.0, 60.0                     # phone centre relative to module datum
ph = box("Phone_Envelope_152.8x72x8.6", PH, (px0, py0, 2.3), M["phone"], C_PHONE, bevel=6.0, check=False)
ph.modifiers["Bevel"].segments = 8
ph.display_type = 'WIRE'
mb = box("Main_Battery_Illustrative", (58.0, 78.0, 4.5), (px0, 72.0, 2.25), M["bat"], C_PHONE, bevel=1.0, check=False)
fp = box("Module_Reference_Footprint_46x30", (FOOT[0], FOOT[1], 0.02), (FOOT[0]/2, FOOT[1]/2, -0.08), M["lcp"], C_PHONE, check=False)
C_PHONE["note"] = "Illustrative placement only. No OEM internal CAD was used; internal fit is unverified."

# ================================================================ geometry self-check
# Pairs that overlap on purpose. Everything else must clear.
INTENDED = {
    ("F01_Flex_Coil_to_Board", "H02_Frame_Walls"): "flex tail passes through a sealed slot in the frame wall",
    ("E01_Rigid_Flex_PCB", "F01_Flex_Coil_to_Board"): "flex tail is a layer of the rigid-flex board",
    ("C01_Reserve_Cell", "C02_Cell_Tab_+"): "tab is sealed into the cell edge",
    ("C01_Reserve_Cell", "C02_Cell_Tab_-"): "tab is sealed into the cell edge",
}
EPS = 1e-6
def overlap(a, b):
    return all(min(a[2*i+1], b[2*i+1]) - max(a[2*i], b[2*i]) > EPS for i in range(3))

def run_checks():
    lines, problems = [], []
    total = sum(t for _, t in STACK)
    lines.append("Harvester thickness stack (mm): " + " + ".join("%.2f" % t for _, t in STACK) + " = %.2f" % total)
    if abs(total - H_T) > EPS: problems.append("stack sums to %.3f, not %.2f" % (total, H_T))
    seen = set(); notes = set()
    for shift in (-TRAVEL, 0.0, TRAVEL):
        S = [(n, (b[0] + shift, b[1] + shift) + b[2:]) if n in MOVER_NAMES else (n, b) for n, b in SOLIDS]
        for i in range(len(S)):
            for j in range(i + 1, len(S)):
                (na, a), (nb, b) = S[i], S[j]
                if na == nb or not overlap(a, b): continue
                key = tuple(sorted((na, nb)))
                if key in INTENDED: notes.add("intended: %s / %s - %s" % (key[0], key[1], INTENDED[key])); continue
                moving = na in MOVER_NAMES or nb in MOVER_NAMES
                tag = (key, shift if moving else None)
                if tag not in seen:
                    seen.add(tag)
                    problems.append("INTERFERENCE %s / %s" % key + (" with shuttle at %+.1f mm" % shift if moving else ""))
    lines.append("Interference: %d solids checked pairwise with the shuttle at -%.1f, 0 and +%.1f mm" % (len(SOLIDS), TRAVEL, TRAVEL))
    lines += sorted(notes)
    def bounds(prefixes):
        bs = [b for n, b in SOLIDS if n.startswith(prefixes)]
        return [min(b[k] for b in bs) if k % 2 == 0 else max(b[k] for b in bs) for k in range(6)]
    def inside(label, prefixes, lim, grow_x=0.0):
        b = bounds(prefixes)
        b[0] -= grow_x; b[1] += grow_x
        ok = (b[0] >= lim[0] - EPS and b[1] <= lim[1] + EPS and b[2] >= lim[2] - EPS and b[3] <= lim[3] + EPS
              and b[4] >= lim[4] - EPS and b[5] <= lim[5] + EPS)
        lines.append("%s: x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f %s" % (label, b[0], b[1], b[2], b[3], b[4], b[5], "ok" if ok else "OUT OF ENVELOPE"))
        if not ok: problems.append(label + " leaves its envelope")
    inside("Harvester 40 x 11 x 2.8", ("H",), (hx - H_L/2, hx + H_L/2, hy - H_W/2, hy + H_W/2, 0.0, H_T))
    inside("Shuttle with pads, swept over its travel, inside the cavity", tuple(MOVER_NAMES),
           (hx - CAV_L/2 + STOP_T, hx + CAV_L/2 - STOP_T, hy - CAV_W/2 + RAIL_WALL, hy + CAV_W/2 - RAIL_WALL, Z_LEDGE, Z_LID[0]), grow_x=TRAVEL)
    inside("Control board 20 x 14 x 1.4", ("E",), (bx - PCB[0]/2, bx + PCB[0]/2, by - PCB[1]/2, by + PCB[1]/2, 0.0, BOARD_T))
    inside("Reserve cell 20 x 12 x 1.5 (tabs and adhesive excluded)", ("C01",), (cx - CELL[0]/2, cx + CELL[0]/2, cy - CELL[1]/2, cy + CELL[1]/2, 0.0, CELL[2]))
    inside("Whole module in the 46 x 30 x 2.8 footprint (0.05 mm cell adhesive below datum)", ("H", "E", "C", "F"), (0.0, FOOT[0], 0.0, FOOT[1], -0.05, MODULE_T))
    gap = Z_MOVER[0] - Z_COIL[1]
    lines.append("Coil-to-magnet gap %.2f mm, shuttle vertical play %.2f mm, side play %.2f mm per side, travel +/- %.1f mm, stop thickness %.2f mm"
                 % (gap, Z_LID[0] - Z_PAD[1], (CAV_W/2 - RAIL_WALL) - (MOVER[1]/2 + PAD[1]), TRAVEL, STOP_T))
    lines.append("RESULT: " + ("PASS" if not problems else "FAIL"))
    lines += problems
    return lines, problems

CHECK_LINES, CHECK_PROBLEMS = run_checks()

# ================================================================ animation: frame 1 assembled, 40 exploded, 41-80 shuttle stroke
scene.frame_start, scene.frame_end = 1, 80
for ob in list(C_MOD.all_objects):
    ez = ob.get("explode_z", 0.0)
    base = ob.location.copy()
    ob.keyframe_insert("location", frame=1)
    ob.location = base + Vector((0, 0, ez)); ob.keyframe_insert("location", frame=40)
    ob.location = base; ob.keyframe_insert("location", frame=41)
    if ob in mover_parts:
        for f, dx in ((51, TRAVEL), (61, 0), (71, -TRAVEL), (80, 0)):
            ob.location = base + Vector((dx, 0, 0)); ob.keyframe_insert("location", frame=f)
        ob.location = base
    else:
        ob.keyframe_insert("location", frame=80)
scene.frame_set(1)

# ================================================================ parts list
os.makedirs(OUT_DIR, exist_ok=True)
# collapse identical part numbers
agg = {}
for p in PARTS:
    a = agg.setdefault(p["part_no"], dict(p, qty=0, mass_total_g=0.0))
    a["qty"] += 1; a["mass_total_g"] = round(a["mass_total_g"] + p["mass_each_g"], 3)
rows = list(agg.values())
cols = ["part_no", "assembly", "description", "qty", "material", "size_mm", "volume_mm3", "density_g_cm3", "mass_each_g", "mass_total_g", "note"]
with open(os.path.join(OUT_DIR, "TriniCell_parts_list.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    tot = {}
    for r in rows: tot[r["assembly"]] = tot.get(r["assembly"], 0) + r["mass_total_g"]
    for k, v in tot.items(): w.writerow(dict(part_no="SUBTOTAL", assembly=k, mass_total_g=round(v, 3)))
    w.writerow(dict(part_no="TOTAL", description="Modelled mass (excl. adhesives, solder, design allowance)", mass_total_g=round(sum(tot.values()), 3)))
mover_mass = sum(o["mass_g"] for o in mover_parts)
CHECK_LINES.insert(0, "TriniCell geometry check, written by build_trinicell.py. Dimensions in mm.")
CHECK_LINES.append("Modelled mass (g): " + ", ".join("%s %.3f" % (k, v) for k, v in tot.items())
                   + ", total %.3f, moving shuttle %.3f" % (sum(tot.values()), mover_mass))
with open(os.path.join(OUT_DIR, "TriniCell_geometry_check.txt"), "w") as f:
    f.write("\n".join(CHECK_LINES) + "\n")
print("\n".join(CHECK_LINES))
print("MASS", {k: round(v, 3) for k, v in tot.items()}, "total", round(sum(tot.values()), 3), "mover", round(mover_mass, 3), "stop_t", STOP_T)
if CHECK_PROBLEMS:
    raise SystemExit("Geometry check failed; see TriniCell_geometry_check.txt")

# ================================================================ camera, light, render
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Camera", cam_d); scene.collection.objects.link(cam)
scene.camera = cam; cam_d.clip_start = 1; cam_d.clip_end = 5000; cam_d.lens = 70
tgt = bpy.data.objects.new("Cam_Target", None); scene.collection.objects.link(tgt)
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
for nm, loc, e, sz in (("Key", (60, -40, 90), 22000, 60), ("Fill", (-50, 40, 60), 7000, 80)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = e; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; scene.collection.objects.link(lo)
    c = lo.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
world = bpy.data.worlds.new("World"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.93, 0.94, 0.96, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
floor = box("Backdrop", (2000, 2000, 0.1), (23, 60, -1.3), mat("Backdrop", (0.42, 0.45, 0.50), 0, 0.9), scene.collection, check=False)
floor.hide_select = True

scene.render.engine = 'CYCLES'
scene.cycles.samples = 48
try: scene.cycles.use_denoising = True
except Exception: pass
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.render.image_settings.file_format = 'PNG'

def shot(name, frame, cam_loc, target, lens=70, hide=(), show_phone=False, ortho=0):
    scene.frame_set(frame)
    cam_d.type = "ORTHO" if ortho else "PERSP"
    if ortho: cam_d.ortho_scale = ortho
    cam.location = cam_loc; tgt.location = target; cam_d.lens = lens
    for o in C_PHONE.objects: o.hide_render = not show_phone
    ph.display_type = 'SOLID' if show_phone else 'WIRE'
    hidden = [o for o in C_MOD.all_objects if any(o.name.startswith(h) for h in hide)]
    for o in hidden: o.hide_render = True
    scene.render.filepath = os.path.join(OUT_DIR, "renders", name)
    bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False

if RENDER:
    shot("01_assembled.png", 1, (95, -75, 80), (23, 15, 1))
    shot("02_exploded.png", 40, (112, -100, 100), (23, 15, 9), lens=62)
    shot("03_harvester_open_top.png", 1, (23, 21.49, 70), (23, 21.5, 1), hide=("H10",), ortho=46)
    shot("05_top_layout.png", 1, (23, 14.99, 70), (23, 15, 1), ortho=54)
    shot("04_in_phone_context.png", 1, (170, -150, 230), (23, 60, 2), lens=60, show_phone=True)

# leave file in a clean assembled state
scene.frame_set(1)
for o in C_PHONE.objects: o.hide_render = False
ph.display_type = 'WIRE'
cam_d.type = 'PERSP'; cam.location = (95, -75, 80); tgt.location = (23, 15, 1); cam_d.lens = 70
scene.render.filepath = "//renders/"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "TriniCell.blend"))
print("DONE", OUT_DIR)
