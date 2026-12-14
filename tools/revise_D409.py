import sys, re
sys.path.insert(0, '/Users/gaoch/GitHub/blender-3D/tools')
import importlib, labkit
importlib.reload(labkit)
from labkit import *

DX = 1.8      # room lengthened from 6.6 m to 8.4 m (video: 9 back-wall upper frames)
XCUT = 5.7

# ---------- 1. remove parts that will be rebuilt ----------
delete_prefix('Ceiling_Tile_', 'CeilGrid_', 'Ceiling_LED', 'Upper_Back_', 'Base_Back_', 'Base_Front_',
              'Base_Right_', 'KneeBack_', 'Counter_Right', 'Counter_Back', 'Bookshelf_Left_1_Shelf', 'Bookshelf_Left_2_Shelf')
old_tiles = []
for o in list(bpy.data.objects):
    m = re.match(r'Tile_(-?\d+)_(-?\d+)$', o.name)
    if m:
        i, j = int(m.group(1)), int(m.group(2))
        if i >= 9 and j >= 0:
            bpy.data.objects.remove(o, do_unlink=True)

# ---------- 2. stretch the shell (everything with x > XCUT moves/extends by DX) ----------
for o in bpy.data.objects:
    if o.name.startswith('Tile_') or o.name.startswith('Corridor_'):
        continue
    if o.type == 'MESH':
        M = o.matrix_world.copy(); Mi = M.inverted()
        for v in o.data.vertices:
            w = M @ v.co
            if w.x > XCUT:
                w.x += DX
                v.co = Mi @ w
        o.data.update()
    elif o.type == 'LIGHT':
        if o.location.x > XCUT:
            o.location.x += DX

# ---------- 3. floor tiles for the new bay ----------
for i in range(9, 14):
    for j in range(0, 6):
        world_box(f'Tile_{i}_{j}', (0.6 * i + 0.002, 0.6 * j + 0.002, -0.008), (0.6 * i + 0.598, 0.6 * j + 0.598, 0.0), 'Floor_Tile_Cream')

# ---------- 4. ceiling ----------
NX, NY = 14, 6
led_cells = {(2, 1), (2, 3), (5, 3), (8, 3), (11, 3), (11, 1)}
vent_cells = {(1, 4)}
for i in range(NX):
    for j in range(NY):
        if (i, j) in led_cells or (i, j) in vent_cells:
            continue
        world_box(f'Ceiling_Tile_{i}_{j}', (0.6 * i + 0.008, 0.6 * j + 0.008, 2.801), (0.6 * i + 0.592, 0.6 * j + 0.592, 2.816), 'Ceiling_Tile')
for i in range(NX + 1):
    world_box(f'CeilGrid_X_{i}', (0.6 * i - 0.011, 0, 2.793), (0.6 * i + 0.011, 3.6, 2.807), 'Ceiling_Grid')
for j in range(NY + 1):
    world_box(f'CeilGrid_Y_{j}', (0, 0.6 * j - 0.011, 2.793), (8.4, 0.6 * j + 0.011, 2.807), 'Ceiling_Grid')
for (i, j) in sorted(led_cells):
    x, y = 0.6 * i, 0.6 * j
    world_box(f'Ceiling_LEDFrame_{i}_{j}', (x + 0.005, y + 0.005, 2.797), (x + 0.595, y + 0.595, 2.807), 'Cabinet_WhiteFrame')
    world_box(f'Ceiling_LED_{i}_{j}', (x + 0.03, y + 0.03, 2.795), (x + 0.57, y + 0.57, 2.803), 'LED_Panel')
# extra area lights for the new bay
src = bpy.data.objects.get('Ceiling_Area_3')
for k, (lx, ly) in enumerate([(6.9, 2.1), (6.9, 0.9)]):
    nl = src.copy(); nl.data = src.data.copy(); nl.name = f'Ceiling_Area_New{k}'
    nl.location = (lx, ly, src.location.z)
    src.users_collection[0].objects.link(nl)
world_box('Sprinkler_4', (7.188, 2.388, 2.75), (7.212, 2.412, 2.8), 'Stainless_Steel')

# ---------- 5. cabinets ----------
B = Wall('back', 3.6)
R = Wall('right', 7.6 + 0.8)       # right wall inner face x = 8.4
F = Wall('front', 0.0)
L = Wall('left', 0.0)

run_row(B, upper, 'Upper_Back', 0.385, 7.60, [(0.55, 1)] + [(0.9, 2)] * 8)

for k, (a, b) in enumerate([(0.41, 1.35), (2.05, 2.99), (3.71, 4.65), (6.55, 7.49)], start=1):
    base(B, 'Base_Back', k, a, b, doors=2)
for k, (a, b) in enumerate([(1.35, 2.05), (3.0, 3.7), (4.65, 6.55)], start=1):
    B.box(f'KneeBack_Back_{k}', a, b, 0.14, 0.16, 0.0, 0.815, 'Cabinet_WhiteFrame')

for k, (a, b) in enumerate([(1.65, 2.59), (3.25, 4.19), (4.91, 5.85), (6.50, 7.44)], start=1):
    base(F, 'Base_Front', k, a, b, doors=2, off=0.02)
for k, (a, b) in enumerate([(2.59, 3.25), (4.19, 4.91), (5.85, 6.50)], start=1):
    F.box(f'KneeBack_Front_{k}', a, b, 0.15, 0.17, 0.0, 0.815, 'Cabinet_WhiteFrame')

run_row(R, base, 'Base_Right', 0.80, 2.98, [(1, 1), (1, 1), (1, 1)])

# counters (trimmed around column / red pipe)
world_box('Counter_Back', (0.34, 2.88, 0.815), (7.60, 3.6, 0.85), 'Countertop_BlackPhenolic')
world_box('Counter_Right', (7.68, 0.72, 0.815), (8.4, 2.98, 0.85), 'Countertop_BlackPhenolic')

# ---------- 6. left-wall shelving ----------
for n, (u0, u1) in {1: (0.93, 1.71), 2: (1.73, 2.51)}.items():
    for k in range(6):
        z = 0.046 + 0.34 * k
        L.box(f'Bookshelf_Left_{n}_Shelf_{k}', u0 + 0.028, u1 - 0.028, 0.014, 0.346, z, z + 0.028, 'Bookshelf_White')
# 4-tier low shelf beside the entry
L.box('Bookshelf_Entry_Back', 0.40, 0.90, 0.0, 0.02, 0.0, 1.10, 'Bookshelf_White')
for nm, (a, b) in {'SideL': (0.40, 0.428), 'SideR': (0.872, 0.90)}.items():
    L.box(f'Bookshelf_Entry_{nm}', a, b, 0.0, 0.30, 0.0, 1.10, 'Bookshelf_White')
for k in range(4):
    z = 0.04 + 0.26 * k
    L.box(f'Bookshelf_Entry_Shelf_{k}', 0.428, 0.872, 0.02, 0.30, z, z + 0.024, 'Bookshelf_White')

# ---------- 7. outlets above the back counter ----------
for k, ux in enumerate([1.0, 2.6, 4.2, 5.8]):
    B.box(f'Outlet_Back_{k}', ux - 0.08, ux + 0.08, 0.0, 0.015, 1.007, 1.093, 'Outlet_White')
    for s in (-0.036, 0.036):
        B.box(f'Outlet_Back_{k}_Sock_{s}', ux + s - 0.011, ux + s + 0.011, 0.015, 0.017, 1.037, 1.063, 'Cabinet_HandleDark')

brighten_cabinet_blue()
bpy.ops.wm.save_mainfile()
print('D409 DONE objects:', len(bpy.data.objects))
