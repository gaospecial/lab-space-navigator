"""Shared helpers to (re)build lab cabinets in the D406/D409/C401 scenes.
Local wall frame: u = distance along wall, d = distance from wall into room, z = height.
A Wall frame maps (u, d, z) -> world (x, y, z).
"""
import bpy
from mathutils import Vector

SCENE_COLL = None


def mat(name):
    return bpy.data.materials[name]


def delete_prefix(*prefixes):
    n = 0
    for o in list(bpy.data.objects):
        if o.name.startswith(prefixes):
            bpy.data.objects.remove(o, do_unlink=True)
            n += 1
    return n


def delete_names(*names):
    for nm in names:
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)


def world_box(name, p0, p1, material):
    """AABB box in world coords."""
    x0, x1 = sorted((p0[0], p1[0]))
    y0, y1 = sorted((p0[1], p1[1]))
    z0, z1 = sorted((p0[2], p1[2]))
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll = bpy.data.collections.get('Collection') or bpy.context.scene.collection
    # link to same collection as an existing wall if possible
    ref = bpy.data.objects.get('Wall_Left') or bpy.data.objects.get('Wall_Back')
    if ref and ref.users_collection:
        ref.users_collection[0].objects.link(ob)
    else:
        bpy.context.scene.collection.objects.link(ob)
    if material is not None:
        ob.data.materials.append(material if not isinstance(material, str) else mat(material))
    return ob


class Wall:
    """kind: 'back' (wall at y=Y, faces -y), 'front' (wall at y=Y, faces +y),
    'left' (wall at x=X, faces +x), 'right' (wall at x=X, faces -x)."""

    def __init__(self, kind, at):
        self.kind, self.at = kind, at

    def pt(self, u, d, z):
        k, a = self.kind, self.at
        if k == 'back':
            return (u, a - d, z)
        if k == 'front':
            return (u, a + d, z)
        if k == 'left':
            return (a + d, u, z)
        if k == 'right':
            return (a - d, u, z)
        raise ValueError(k)

    def box(self, name, u0, u1, d0, d1, z0, z1, material):
        return world_box(name, self.pt(u0, d0, z0), self.pt(u1, d1, z1), material)


def upper(w, prefix, idx, u0, u1, doors=2, off=0.0):
    """Wall cabinet. Names follow the existing convention."""
    n = f'{prefix}_{idx}'
    w.box(f'{n}_Body', u0, u1, off, off + 0.35, 1.55, 2.30, 'Cabinet_WhiteFrame')
    m = 0.026
    if doors == 2:
        c = (u0 + u1) / 2
        spans = [(u0 + m, c - 0.002), (c + 0.002, u1 - m)]
    else:
        spans = [(u0 + m, u1 - m)]
    for i, (a, b) in enumerate(spans):
        w.box(f'{n}_Door_{i}', a, b, off + 0.349, off + 0.367, 1.605, 2.275, 'Cabinet_LabBlue')
        w.box(f'{n}_Grip_{i}', a, b, off + 0.35, off + 0.362, 1.576, 1.598, 'Cabinet_HandleDark')
        if doors == 2:
            pc = c - 0.032 if i == 0 else c + 0.032
        else:
            pc = b - 0.05
        w.box(f'{n}_Plate_{i}', pc - 0.012, pc + 0.012, off + 0.366, off + 0.370, 1.618, 1.642, 'Cabinet_LockPlate')


def base(w, prefix, idx, u0, u1, doors=2, off=0.0, shortcode=False):
    """Base cabinet: carcass + plinth + drawer/door per bay + dark top handle bar."""
    n = f'{prefix}_{idx}'
    w.box(f'{n}_Carcass', u0, u1, off, off + 0.68, 0.08, 0.815, 'Cabinet_WhiteFrame')
    w.box(f'{n}_Plinth', u0 + 0.005, u1 - 0.005, off, off + 0.64, 0.0, 0.08, 'Cabinet_WhiteFrame')
    m = 0.025
    if doors == 2:
        c = (u0 + u1) / 2
        spans = [(u0 + m, c - 0.004), (c + 0.004, u1 - m)]
    else:
        spans = [(u0 + m, u1 - m)]
    for i, (a, b) in enumerate(spans):
        w.box(f'{n}_Door_{i}', a, b, off + 0.679, off + 0.697, 0.105, 0.625, 'Cabinet_LabBlue')
        w.box(f'{n}_Drawer_{i}', a, b, off + 0.679, off + 0.697, 0.65, 0.79, 'Cabinet_LabBlue')
        w.box(f'{n}_Grip_{i}', a + 0.02, b - 0.02, off + 0.696, off + 0.708, 0.768, 0.782, 'Cabinet_HandleDark')
        pc = (c - 0.034 if i == 0 else c + 0.034) if doors == 2 else b - 0.05
        w.box(f'{n}_DoPlate_{i}', pc - 0.012, pc + 0.012, off + 0.696, off + 0.700, 0.573, 0.597, 'Cabinet_LockPlate')
        w.box(f'{n}_DrPlate_{i}', pc - 0.012, pc + 0.012, off + 0.696, off + 0.700, 0.728, 0.752, 'Cabinet_LockPlate')


def split_widths(total, ws):
    """Normalise relative widths to fill `total`."""
    s = sum(ws)
    return [total * w / s for w in ws]


def run_row(w, fn, prefix, u_start, u_end, spec, off=0.0, gap=0.005):
    """spec: list of (relative_width, doors). Fill [u_start,u_end]."""
    total = u_end - u_start - gap * (len(spec) - 1)
    widths = split_widths(total, [s[0] for s in spec])
    u = u_start
    for i, (wd, dr) in enumerate(zip(widths, [s[1] for s in spec]), start=1):
        fn(w, prefix, i, u, u + wd, doors=dr, off=off)
        u += wd + gap


def brighten_cabinet_blue():
    m = bpy.data.materials.get('Cabinet_LabBlue')
    if m and m.use_nodes:
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = (0.005, 0.085, 0.42, 1.0)
        b.inputs['Roughness'].default_value = 0.26
