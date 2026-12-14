import bpy
from mathutils import Vector

# 1. Fix Floor_Slab Z-fighting with Tile_*
fs = bpy.data.objects.get('Floor_Slab')
if fs and max((fs.matrix_world @ Vector(c)).z for c in fs.bound_box) > -0.002:
    fs.location.z -= 0.005

# 2. Lighten Ceiling_VentLouver_* so vents aren't black holes
for o in bpy.data.objects:
    if o.name.startswith('Ceiling_VentLouver_'):
        if 'Cabinet_WhiteFrame' in bpy.data.materials:
            o.data.materials[0] = bpy.data.materials['Cabinet_WhiteFrame']

# 3. D409 Exhaust louver insert
ex = bpy.data.objects.get('Exhaust_RightWall')
if ex and not bpy.data.objects.get('Exhaust_RightWall_Core'):
    import sys; sys.path.insert(0, '/Users/gaoch/GitHub/blender-3D/tools')
    from labkit import world_box
    pts = [ex.matrix_world @ Vector(c) for c in ex.bound_box]
    x0 = min(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    world_box('Exhaust_RightWall_Core', (x0 - 0.003, y0 + 0.04, z0 + 0.04), (x0 + 0.002, y1 - 0.04, z1 - 0.04), 'Cabinet_HandleDark')

# 4. Add top handle bar (Grip) to any Base_*_Drawer* lacking one
import sys; sys.path.insert(0, '/Users/gaoch/GitHub/blender-3D/tools')
from labkit import world_box
for o in list(bpy.data.objects):
    if o.name.startswith('Base_') and '_Drawer' in o.name:
        gname = o.name.replace('_Drawer', '_Grip')
        if bpy.data.objects.get(gname):
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        z1 = max(p.z for p in pts)
        dx, dy = x1 - x0, y1 - y0
        if dx > dy:  # faces +-Y
            # push slightly toward room center
            cy = (y0 + y1) / 2
            ny0, ny1 = (cy + 0.008, cy + 0.020) if cy < 1.8 else (cy - 0.020, cy - 0.008)
            world_box(gname, (x0 + 0.02, ny0, z1 - 0.022), (x1 - 0.02, ny1, z1 - 0.008), 'Cabinet_HandleDark')
        else:        # faces +-X
            cx = (x0 + x1) / 2
            nx0, nx1 = (cx + 0.008, cx + 0.020) if cx < 2.0 else (cx - 0.020, cx - 0.008)
            world_box(gname, (nx0, y0 + 0.02, z1 - 0.022), (nx1, y1 - 0.02, z1 - 0.008), 'Cabinet_HandleDark')

bpy.ops.wm.save_mainfile()
print('POLISHED:', bpy.data.filepath, 'objs:', len(bpy.data.objects))
