"""Headless Blender example: build a small model, export glTF (.glb) and render a preview.

Run: blender -b --factory-startup --python-exit-code 1 -P scripts/blender_demo.py -- out
CPU only, so it uses Cycles with few samples.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

out = Path(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "out").resolve()
out.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, rgb, rough=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return mat


bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=2, location=(0, 0, 1), vertices=48)
bpy.context.object.data.materials.append(material("cup", (0.9, 0.35, 0.05), 0.3))
bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.14, location=(1.2, 0, 1), rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(bpy.data.materials["cup"])
bpy.ops.export_scene.gltf(filepath=str(out / "model.glb"), export_format="GLB")

bpy.ops.mesh.primitive_plane_add(size=40)
bpy.context.object.data.materials.append(material("floor", (0.08, 0.1, 0.16), 0.9))
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.location = (4.5, -6, 4)
camera.rotation_euler = (Vector((0.3, 0, 0.9)) - camera.location).to_track_quat("-Z", "Y").to_euler()
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3
sun.rotation_euler = (math.radians(40), math.radians(20), 0)
for obj in (camera, sun):
    scene.collection.objects.link(obj)
scene.camera = camera
scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.28, 0.35, 1)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 32
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y = 640, 480
scene.render.image_settings.file_format = "JPEG"
scene.render.filepath = str(out / "preview.jpg")
bpy.ops.render.render(write_still=True)
print("done", *(f"{p.name}={p.stat().st_size}" for p in sorted(out.iterdir())))
