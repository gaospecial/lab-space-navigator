import bpy, json, sys
from mathutils import Vector

room = sys.argv[-2]
out_json = sys.argv[-1]

units = []
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH':
        continue
    nm = o.name
    pick = False
    if nm.startswith(('Base_', 'Upper_')) and ('_Door' in nm or '_Drawer' in nm):
        pick = True
    elif nm.startswith('Fridge_Door_'):
        pick = True
    elif nm.startswith(('GrayCab_', 'Climate_Door_', 'ChestFreezer_Lid_', 'FumeHood_Door_', 'Shaker_Door_')) and ('Door' in nm or 'Lid' in nm):
        pick = True
    elif nm == 'ULT_Door':
        pick = True
    elif nm.startswith('Bookshelf_') and '_Shelf_' in nm:
        pick = True
    if not pick:
        continue

    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    cx = sum(p.x for p in pts) / 8
    cy = sum(p.y for p in pts) / 8
    cz = sum(p.z for p in pts) / 8
    # glTF Y-up: x=X, y=Z, z=-Y
    dx = max(p.x for p in pts) - min(p.x for p in pts)
    dy = max(p.y for p in pts) - min(p.y for p in pts)
    # infer facing direction for viewOffset
    vx, vy, vz = 0.0, 0.25, 1.0
    if dx < dy:  # thin in X -> faces +X or -X
        # check room center X
        vx = 1.1 if cx < 2.2 or (3.2 < cx < 4.5) or (6.0 < cx < 7.2) else -1.1
        vz = 0.0
    else:        # thin in Y -> faces +Y or -Y
        vz = 1.1 if cy > 2.0 else -1.1
        vx = 0.0
    units.append({
        'meshName': nm,
        'center': [round(cx, 3), round(cz, 3), round(-cy, 3)],
        'viewOffset': [vx, vy, vz],
    })

with open(out_json, 'w') as f:
    json.dump(units, f, indent=2)
print(room, 'pickable units:', len(units))
