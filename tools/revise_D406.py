import sys, re
sys.path.insert(0, '/Users/gaoch/GitHub/blender-3D/tools')
import importlib, labkit
importlib.reload(labkit)
from labkit import *

DX = 1.4      # widen room from 7.8 m to 9.2 m for 2 central islands + 3 aisles
XCUT = 4.5    # shift right wall and right-side fixtures by +DX

# ---------- 1. remove parts to rebuild ----------
delete_prefix(
    'Ceiling_Tile_', 'CeilGrid_', 'Ceiling_LED', 'Ceiling_Vent',
    'Upper_Left_', 'Upper_Right_', 'Upper_FrontAppliance_',
    'Base_Isl_', 'Base_L', 'Base_R', 'Knee_', 'Counter_Island', 'Counter_Right_Main',
    'Rack_', 'BackWin_', 'BSC_', 'Shaker_', 'GrayCab_', 'ULT_', 'Climate_',
    'ChestFreezer_', 'ElecBox_', 'FumeHood_', 'Column_', 'Sink_'
)
for o in list(bpy.data.objects):
    m = re.match(r'Tile_(-?\d+)_(-?\d+)$', o.name)
    if m and int(m.group(1)) >= 13 and int(m.group(2)) >= 0:
        bpy.data.objects.remove(o, do_unlink=True)

# ---------- 2. stretch shell walls / floor slab / back counter ----------
for o in bpy.data.objects:
    if o.name.startswith(('Tile_', 'Corridor_', 'Door')):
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

# ---------- 3. floor tiles for new width (x = 0..9.2 => 16 cols) ----------
for i in range(13, 16):
    for j in range(0, 14):
        world_box(f'Tile_{i}_{j}', (0.6 * i + 0.002, 0.6 * j + 0.002, -0.008),
                  (min(0.6 * i + 0.598, 9.2), 0.6 * j + 0.598, 0.0), 'Floor_Tile_Cream')

# ---------- 4. ceiling (16 x 14 grid, light-gray vents + linear diffuser + sprinklers) ----------
NX, NY = 15, 14
led_cells = {(2, 3), (2, 7), (2, 11), (7, 4), (7, 8), (7, 11), (12, 4), (12, 8), (12, 11)}
vent_cells = {(4, 5), (4, 12), (11, 5), (11, 12)}
for i in range(NX + 1):
    x0 = 0.6 * i
    x1 = min(x0 + 0.592, 9.2)
    if x0 >= 9.2:
        continue
    for j in range(NY):
        if (i, j) in led_cells or (i, j) in vent_cells:
            continue
        world_box(f'Ceiling_Tile_{i}_{j}', (x0 + 0.008, 0.6 * j + 0.008, 2.801), (x1, 0.6 * j + 0.592, 2.816), 'Ceiling_Tile')
for i in range(NX + 1):
    x = min(0.6 * i, 9.2)
    world_box(f'CeilGrid_X_{i}', (x - 0.011, 0, 2.793), (x + 0.011, 8.4, 2.807), 'Ceiling_Grid')
for j in range(NY + 1):
    world_box(f'CeilGrid_Y_{j}', (0, 0.6 * j - 0.011, 2.793), (9.2, 0.6 * j + 0.011, 2.807), 'Ceiling_Grid')
for (i, j) in sorted(led_cells):
    x, y = 0.6 * i, 0.6 * j
    world_box(f'Ceiling_LEDFrame_{i}_{j}', (x + 0.005, y + 0.005, 2.797), (x + 0.595, y + 0.595, 2.807), 'Cabinet_WhiteFrame')
    world_box(f'Ceiling_LED_{i}_{j}', (x + 0.03, y + 0.03, 2.795), (x + 0.57, y + 0.57, 2.803), 'LED_Panel')
for (i, j) in sorted(vent_cells):
    x, y = 0.6 * i, 0.6 * j
    world_box(f'Ceiling_VentFrame_{i}_{j}', (x + 0.01, y + 0.01, 2.805), (x + 0.59, y + 0.59, 2.818), 'Ceiling_Tile')
    for k, m in enumerate([0.09, 0.145, 0.20]):
        world_box(f'Ceiling_VentLouver_{i}_{j}_{k}', (x + m, y + m, 2.793), (x + 0.6 - m, y + 0.6 - m, 2.803), 'Equip_LightGray')
# linear diffuser near entry + sprinklers
world_box('Ceiling_LinearVent', (2.3, 1.35, 2.795), (3.5, 1.55, 2.808), 'Equip_LightGray')
for k, (sx, sy) in enumerate([(1.5, 3.0), (1.5, 6.0), (4.5, 3.0), (4.5, 6.0), (7.5, 3.0), (7.5, 6.0)]):
    world_box(f'Sprinkler_{k}', (sx - 0.012, sy - 0.012, 2.75), (sx + 0.012, sy + 0.012, 2.80), 'Stainless_Steel')

# ---------- 5. columns ----------
world_box('Column_BackCenter', (2.72, 7.92, 0.0), (3.20, 8.40, 2.8), 'Wall_OffWhite')
world_box('Column_FrontAppliance', (5.05, 1.20, 0.0), (5.43, 1.52, 2.8), 'Wall_OffWhite')

# ---------- 6. left wall: 6 uppers, 3 base + sink (no top drawer) + white cab + pegboard + rack w/ rails ----------
L = Wall('left', 0.0)
run_row(L, upper, 'Upper_Left', 1.60, 7.10, [(1, 2)] * 6)
for k, (a, b) in enumerate([(1.60, 2.52), (3.20, 4.12), (4.80, 5.72)], start=1):
    base(L, 'Base_L', k, a, b, doors=2)
L.box('Knee_L1', 2.52, 3.20, 0.13, 0.15, 0.0, 0.815, 'Cabinet_WhiteFrame')
L.box('Knee_L2', 4.12, 4.80, 0.13, 0.15, 0.0, 0.815, 'Cabinet_WhiteFrame')

# white acid/reagent cabinet beside sink + full-height sink base cabinet (no false top drawers)
L.box('Base_LWhite_Carcass', 5.74, 6.18, 0.0, 0.68, 0.08, 0.815, 'Cabinet_WhiteFrame')
L.box('Base_LWhite_Door_0', 5.76, 6.16, 0.679, 0.697, 0.105, 0.79, 'Equip_LightGray')
L.box('Base_LSink_Carcass', 6.20, 7.30, 0.0, 0.68, 0.08, 0.815, 'Cabinet_WhiteFrame')
L.box('Base_LSink_Plinth', 6.205, 7.295, 0.0, 0.64, 0.0, 0.08, 'Cabinet_WhiteFrame')
for i, (a, b) in enumerate([(6.225, 6.746), (6.754, 7.275)]):
    L.box(f'Base_LSink_Door_{i}', a, b, 0.679, 0.697, 0.105, 0.79, 'Cabinet_LabBlue')
    L.box(f'Base_LSink_Grip_{i}', a + 0.02, b - 0.02, 0.696, 0.708, 0.768, 0.782, 'Cabinet_HandleDark')
L.box('Sink_Left_Rim', 6.46, 7.04, 0.14, 0.62, 0.848, 0.863, 'Stainless_Steel')
L.box('Sink_Left_Basin', 6.50, 7.00, 0.18, 0.58, 0.832, 0.852, 'Equip_DarkGray')
L.box('Sink_Faucet_Stem', 6.736, 6.764, 0.146, 0.174, 0.85, 1.19, 'Stainless_Steel')
L.box('Sink_Faucet_Neck', 6.738, 6.762, 0.16, 0.32, 1.168, 1.192, 'Stainless_Steel')
L.box('Sink_Left_Pegboard', 7.35, 7.95, 0.0, 0.02, 1.05, 1.65, 'Equip_DarkGray')

for k, py in enumerate([1.74, 2.833, 3.927, 5.02]):
    L.box(f'Rack_Left_Post_{k}', py, py + 0.04, 0.12, 0.16, 0.85, 1.47, 'Cabinet_WhiteFrame')
for lv, z in enumerate([1.127, 1.428]):
    L.box(f'Rack_Left_Shelf_{lv}', 1.70, 5.10, 0.02, 0.26, z, z + 0.025, 'Cabinet_WhiteFrame')
    L.box(f'Rack_Left_Rail_{lv}', 1.70, 5.10, 0.252, 0.260, z + 0.054, z + 0.062, 'Stainless_Steel')

# ---------- 7. two central islands (West Island + East Peninsula to back wall) ----------
def build_island(tag, cx, y0, y1, n_bays, to_wall=False):
    wL = Wall('right', cx)   # faces -X
    wR = Wall('left', cx)    # faces +X
    world_box(f'Counter_{tag}', (cx - 0.72, y0, 0.815), (cx + 0.72, y1, 0.85), 'Countertop_BlackPhenolic')
    span = (y1 - y0) - 0.10
    step = span / n_bays
    for b in range(n_bays):
        u0 = y0 + 0.05 + b * step
        u1 = u0 + min(0.94, step - 0.45)
        base(wL, f'Base_{tag}L', b + 1, u0, u1, doors=2, off=0.04)
        base(wR, f'Base_{tag}R', b + 1, u0, u1, doors=2, off=0.04)
    # 2-tier center reagent rack + rails
    ry0, ry1 = y0 + 0.10, y1 - 0.10
    for k in range(n_bays + 1):
        py = ry0 + k * (ry1 - ry0) / n_bays
        world_box(f'Rack_{tag}_Post_{k}', (cx - 0.02, py - 0.02, 0.85), (cx + 0.02, py + 0.02, 1.47), 'Cabinet_WhiteFrame')
    for lv, z in enumerate([1.127, 1.428]):
        world_box(f'Rack_{tag}_Shelf_{lv}', (cx - 0.18, ry0, z), (cx + 0.18, ry1, z + 0.025), 'Cabinet_WhiteFrame')
        for sx in (-0.174, 0.174):
            world_box(f'Rack_{tag}_Rail_{lv}_{sx}', (cx + sx - 0.004, ry0, z + 0.054), (cx + sx + 0.004, ry1, z + 0.062), 'Stainless_Steel')

build_island('Isl1', 2.85, 2.75, 6.80, 3)
build_island('Isl2', 5.65, 2.75, 8.40, 4, to_wall=True)

# ---------- 8. back wall: Shaker + Whiteboard + 2nd Clean Bench (BSC_BackL) + 2 Windows w/ Rollers + BSC_BackR ----------
B = Wall('back', 8.4)
# double-deck shaker (split top/bot doors with window & handle)
world_box('Shaker_Body', (0.82, 7.56, 0.0), (1.98, 8.34, 1.84), 'Equip_LightGray')
for tag_s, z0 in [('Bot', 0.06), ('Top', 0.96)]:
    world_box(f'Shaker_Door_{tag_s}', (0.84, 7.54, z0), (1.96, 7.56, z0 + 0.82), 'Equip_LightGray')
    world_box(f'Shaker_Win_{tag_s}', (0.98, 7.528, z0 + 0.20), (1.62, 7.542, z0 + 0.62), 'ClearGlass')
    world_box(f'Shaker_Ctrl_{tag_s}', (1.68, 7.528, z0 + 0.48), (1.88, 7.542, z0 + 0.62), 'Cabinet_HandleDark')
    world_box(f'Shaker_Handle_{tag_s}', (1.63, 7.515, z0 + 0.32), (1.66, 7.542, z0 + 0.48), 'Stainless_Steel')
# whiteboard
B.box('Whiteboard_Frame', 1.98, 2.70, 0.01, 0.03, 1.15, 2.15, 'Stainless_Steel')
B.box('Whiteboard_Surface', 2.02, 2.66, 0.02, 0.035, 1.19, 2.11, 'Cabinet_WhiteFrame')

# clean bench helper (open white steel frame legs + blue/gray light + glass sash)
def build_bsc(tag, x0, x1, y0, y1):
    w = x1 - x0
    for lx in (x0 + 0.02, x1 - 0.07):
        for ly in (y0 + 0.02, y1 - 0.07):
            world_box(f'{tag}_Leg_{lx:.2f}_{ly:.2f}', (lx, ly, 0.0), (lx + 0.05, ly + 0.05, 0.74), 'Cabinet_WhiteFrame')
    world_box(f'{tag}_CrossBar', (x0 + 0.02, y0 + 0.04, 0.25), (x1 - 0.02, y0 + 0.08, 0.29), 'Cabinet_WhiteFrame')
    world_box(f'{tag}_Worktop', (x0, y0, 0.74), (x1, y1, 0.78), 'Stainless_Steel')
    world_box(f'{tag}_Back', (x0, y1 - 0.12, 0.74), (x1, y1, 2.05), 'Cabinet_WhiteFrame')
    world_box(f'{tag}_CheekL', (x0, y0, 0.74), (x0 + 0.08, y1, 1.78), 'Cabinet_WhiteFrame')
    world_box(f'{tag}_CheekR', (x1 - 0.08, y0, 0.74), (x1, y1, 1.78), 'Cabinet_WhiteFrame')
    world_box(f'{tag}_Top', (x0, y0, 1.72), (x1, y1, 2.08), 'Cabinet_WhiteFrame')
    world_box(f'{tag}_Sash', (x0 + 0.04, y0, 0.96), (x1 - 0.04, y0 + 0.015, 1.66), 'ClearGlass')

build_bsc('BSC_BackL', 3.24, 4.36, 7.62, 8.36)
build_bsc('BSC_BackR', 6.96, 8.28, 7.56, 8.36)

# 2 back windows with dark-gray frames & half-lowered roller blinds
for wi, (wx0, wx1) in enumerate([(4.48, 5.62), (5.74, 6.88)], start=1):
    world_box(f'BackWin{wi}_FrameL', (wx0, 8.36, 0.95), (wx0 + 0.04, 8.48, 2.45), 'Equip_DarkGray')
    world_box(f'BackWin{wi}_FrameR', (wx1 - 0.04, 8.36, 0.95), (wx1, 8.48, 2.45), 'Equip_DarkGray')
    world_box(f'BackWin{wi}_Top', (wx0, 8.36, 2.41), (wx1, 8.48, 2.45), 'Equip_DarkGray')
    world_box(f'BackWin{wi}_Sill', (wx0 - 0.02, 8.30, 0.945), (wx1 + 0.02, 8.46, 0.975), 'Equip_DarkGray')
    world_box(f'BackWin{wi}_Glass', (wx0 + 0.04, 8.45, 0.98), (wx1 - 0.04, 8.46, 2.41), 'ClearGlass')
    world_box(f'BackWin{wi}_Roller', (wx0 + 0.04, 8.37, 1.68), (wx1 - 0.04, 8.39, 2.41), 'Equip_LightGray')

# ---------- 9. right wall: 4 uppers, 3 base + second sink + pegboard + rack w/ rails + FumeHood ----------
R = Wall('right', 9.2)
world_box('Counter_Right_Main', (8.48, 3.55, 0.815), (9.2, 8.35, 0.85), 'Countertop_BlackPhenolic')
run_row(R, upper, 'Upper_Right', 3.60, 7.16, [(1, 2)] * 4)
base(R, 'Base_R', 1, 3.58, 4.20, doors=1)
R.box('Knee_R1', 4.20, 4.90, 0.13, 0.15, 0.0, 0.815, 'Cabinet_WhiteFrame')
base(R, 'Base_R', 2, 4.90, 5.84, doors=2)
R.box('Knee_R2', 5.84, 6.52, 0.13, 0.15, 0.0, 0.815, 'Cabinet_WhiteFrame')
base(R, 'Base_R', 3, 6.52, 7.46, doors=2)
# right-side sink at north end
R.box('Base_RSink_Carcass', 7.50, 8.32, 0.0, 0.68, 0.08, 0.815, 'Cabinet_WhiteFrame')
for i, (a, b) in enumerate([(7.525, 7.905), (7.915, 8.295)]):
    R.box(f'Base_RSink_Door_{i}', a, b, 0.679, 0.697, 0.105, 0.79, 'Cabinet_LabBlue')
    R.box(f'Base_RSink_Grip_{i}', a + 0.02, b - 0.02, 0.696, 0.708, 0.768, 0.782, 'Cabinet_HandleDark')
R.box('Sink_Right_Rim', 7.64, 8.16, 0.14, 0.62, 0.848, 0.863, 'Stainless_Steel')
R.box('Sink_Right_Basin', 7.68, 8.12, 0.18, 0.58, 0.832, 0.852, 'Equip_DarkGray')
R.box('Sink_Right_Stem', 7.886, 7.914, 0.146, 0.174, 0.85, 1.19, 'Stainless_Steel')
R.box('Sink_Right_Neck', 7.888, 7.912, 0.16, 0.32, 1.168, 1.192, 'Stainless_Steel')
R.box('Sink_Right_Pegboard', 7.20, 7.62, 0.0, 0.02, 1.05, 1.65, 'Equip_DarkGray')
for k, py in enumerate([3.715, 4.825, 5.935, 7.045]):
    R.box(f'Rack_Right_Post_{k}', py, py + 0.04, 0.12, 0.16, 0.85, 1.47, 'Cabinet_WhiteFrame')
for lv, z in enumerate([1.127, 1.428]):
    R.box(f'Rack_Right_Shelf_{lv}', 3.675, 7.125, 0.02, 0.26, z, z + 0.025, 'Cabinet_WhiteFrame')
    R.box(f'Rack_Right_Rail_{lv}', 3.675, 7.125, 0.252, 0.260, z + 0.054, z + 0.062, 'Stainless_Steel')

# FumeHood at south end of right wall (with split lower doors)
world_box('FumeHood_Base', (8.20, 2.14, 0.0), (9.16, 3.50, 0.84), 'Cabinet_WhiteFrame')
for i, (y0, y1) in enumerate([(2.18, 2.81), (2.83, 3.46)]):
    world_box(f'FumeHood_Door_{i}', (8.185, y0, 0.06), (8.205, y1, 0.78), 'Cabinet_WhiteFrame')
    world_box(f'FumeHood_Handle_{i}', (8.17, y0 + 0.20, 0.56), (8.19, y0 + 0.34, 0.59), 'Stainless_Steel')
world_box('FumeHood_Worktop', (8.20, 2.22, 0.84), (9.16, 3.42, 0.88), 'Countertop_BlackPhenolic')
world_box('FumeHood_Back', (9.03, 2.13, 0.84), (9.17, 3.51, 2.40), 'Cabinet_WhiteFrame')
world_box('FumeHood_CheekL', (8.20, 2.12, 0.84), (9.16, 2.26, 2.20), 'Cabinet_WhiteFrame')
world_box('FumeHood_CheekR', (8.20, 3.38, 0.84), (9.16, 3.52, 2.20), 'Cabinet_WhiteFrame')
world_box('FumeHood_SideL', (8.10, 2.12, 0.84), (8.22, 2.26, 2.32), 'Equip_DarkGray')
world_box('FumeHood_SideR', (8.10, 3.38, 0.84), (8.22, 3.52, 2.32), 'Equip_DarkGray')
world_box('FumeHood_Canopy', (8.19, 2.13, 2.11), (9.17, 3.51, 2.41), 'Cabinet_WhiteFrame')
world_box('FumeHood_Sash', (8.193, 2.24, 1.01), (8.208, 3.40, 1.83), 'ClearGlass')
world_box('FumeHood_SashBar', (8.18, 2.24, 1.00), (8.21, 3.40, 1.04), 'Stainless_Steel')
for k, cy in enumerate([2.38, 2.62, 2.86, 3.10]):
    world_box(f'FumeHood_Ctrl_{k}', (8.182, cy, 0.65), (8.198, cy + 0.08, 0.75), 'Equip_DarkGray')

# ---------- 10. south appliance wall (y=1.20): ChestFreezers + ElecBox + 2 Upright Fridges + Col + ULT + Climate + 2 Uppers (4 doors) ----------
FA = Wall('front', 1.20)
for i, x0 in enumerate([2.20, 2.90]):
    world_box(f'ChestFreezer_{i}', (x0, 1.22, 0.0), (x0 + 0.66, 1.90, 0.88), 'Equip_DarkGray')
    world_box(f'ChestFreezer_Lid_{i}', (x0 - 0.005, 1.215, 0.88), (x0 + 0.665, 1.905, 0.91), 'Equip_LightGray')
FA.box('ElecBox_ChestWall', 2.45, 2.95, 0.0, 0.04, 1.45, 1.97, 'Equip_LightGray')

# two upright dual-door lab fridges (no column overlap; split Top/Bot doors)
for i, x0 in enumerate([3.70, 4.30]):
    world_box(f'GrayCab_{i}_Body', (x0, 1.22, 0.0), (x0 + 0.56, 1.76, 1.86), 'Equip_DarkGray')
    world_box(f'GrayCab_{i}_Door_Bot', (x0 + 0.01, 1.76, 0.04), (x0 + 0.55, 1.795, 0.92), 'Equip_DarkGray')
    world_box(f'GrayCab_{i}_Door_Top', (x0 + 0.01, 1.76, 0.94), (x0 + 0.55, 1.795, 1.85), 'Equip_DarkGray')
    world_box(f'GrayCab_{i}_Handle', (x0 + 0.03, 1.795, 0.70), (x0 + 0.06, 1.815, 1.20), 'Cabinet_HandleDark')
world_box('GrayCab_1_Display', (4.54, 1.795, 1.56), (4.62, 1.805, 1.74), 'Cabinet_HandleDark')

# -86C ULT freezer (independent door)
world_box('ULT_Base', (5.55, 1.22, 0.0), (6.41, 2.06, 0.28), 'Cabinet_HandleDark')
world_box('ULT_Freezer', (5.55, 1.22, 0.28), (6.41, 2.06, 1.98), 'Equip_LightGray')
world_box('ULT_Door', (5.56, 2.06, 0.30), (6.40, 2.10, 1.96), 'Equip_LightGray')
world_box('ULT_Handle', (5.59, 2.10, 0.91), (5.65, 2.14, 1.39), 'Cabinet_HandleDark')
world_box('ULT_Ctrl', (5.90, 2.06, 0.07), (6.06, 2.08, 0.21), 'Climate_LightBlue')

# Climate chamber (split double doors)
world_box('Climate_Body', (6.52, 1.22, 0.0), (7.70, 1.94, 1.92), 'Cabinet_WhiteFrame')
world_box('Climate_BaseVentBlue', (6.515, 1.22, 0.01), (7.705, 2.00, 0.27), 'Climate_LightBlue')
world_box('Climate_BaseGrille', (6.79, 1.997, 0.06), (7.43, 2.007, 0.20), 'Equip_DarkGray')
world_box('Climate_HeaderBlue', (6.515, 1.22, 1.76), (7.705, 2.00, 1.92), 'Climate_LightBlue')
world_box('Climate_Controller', (7.02, 2.00, 1.79), (7.20, 2.01, 1.89), 'Cabinet_HandleDark')
world_box('Climate_Door_0', (6.53, 1.94, 0.28), (7.105, 1.99, 1.75), 'Cabinet_WhiteFrame')
world_box('Climate_Door_1', (7.115, 1.94, 0.28), (7.69, 1.99, 1.75), 'Cabinet_WhiteFrame')
world_box('Climate_HandleL', (7.021, 1.99, 1.035), (7.059, 2.005, 1.125), 'Cabinet_HandleDark')
world_box('Climate_HandleR', (7.161, 1.99, 1.035), (7.199, 2.005, 1.125), 'Cabinet_HandleDark')

# ONLY 2 upper double-door cabinets (4 doors) above ULT + Climate, at z=2.09..2.67, ending clear of FumeHood
run_row(FA, upper, 'Upper_FrontAppliance', 5.55, 7.70, [(1, 2), (1, 2)])
for o in bpy.data.objects:
    if o.name.startswith('Upper_FrontAppliance_'):
        o.location.z += 0.54
bpy.context.view_layer.update()

# outlets
for k, uy in enumerate([2.2, 4.5, 6.0]):
    L.box(f'Outlet_Left_{k}', uy - 0.08, uy + 0.08, 0.0, 0.015, 1.007, 1.093, 'Cabinet_WhiteFrame')
for k, uy in enumerate([4.5, 6.2]):
    R.box(f'Outlet_Right_{k}', uy - 0.08, uy + 0.08, 0.0, 0.015, 1.007, 1.093, 'Cabinet_WhiteFrame')

brighten_cabinet_blue()
bpy.ops.wm.save_mainfile()
print('D406 DONE objects:', len(bpy.data.objects))
