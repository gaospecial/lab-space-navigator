import bpy, sys
out = sys.argv[-1]
bpy.ops.export_scene.gltf(
    filepath=out,
    export_format='GLB',
    export_apply=True,
    export_cameras=False,
    export_lights=False,
)
print('EXPORTED:', out)
