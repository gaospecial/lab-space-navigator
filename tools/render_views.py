import bpy, sys, os
from mathutils import Vector
out = sys.argv[-1]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
cd = bpy.data.cameras.new('V'); cd.lens = 16
co = bpy.data.objects.new('V', cd); sc.collection.objects.link(co); sc.camera = co
views = [a.split(',') for a in sys.argv[sys.argv.index('--') + 1:-1]]
for v in views:
    name = v[0]; vals = list(map(float, v[1:]))
    loc, tgt = Vector(vals[:3]), Vector(vals[3:6])
    co.location = loc
    co.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
