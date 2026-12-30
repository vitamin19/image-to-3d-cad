import bpy
import math
from pathlib import Path

ARTIFACT_DIR = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/81f79fcf-1c67-4fa0-8b24-2f7c1c389036")
HERE = Path("/home/antigravity/boshanlu_cad/v9_clean")


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(samples=32):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.94, 0.94, 0.95, 1.0)
    bg.inputs[1].default_value = 0.8


def add_bronze_mat(obj, name="GiltBronze"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.48, 0.34, 0.16, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.82
    bsdf.inputs["Roughness"].default_value = 0.34
    obj.data.materials.append(mat)


def add_lights_and_cam(target_z=148.0, cam_dist=460.0):
    bpy.ops.object.light_add(type="AREA", location=(260, -280, 340))
    k = bpy.context.active_object
    k.data.energy = 180000
    k.data.size = 240
    k.rotation_euler = (math.radians(52), 0, math.radians(42))

    bpy.ops.object.light_add(type="AREA", location=(-260, -180, 220))
    f = bpy.context.active_object
    f.data.energy = 80000
    f.data.size = 260
    f.rotation_euler = (math.radians(65), 0, math.radians(-55))

    bpy.ops.object.light_add(type="AREA", location=(0, 300, 300))
    r = bpy.context.active_object
    r.data.energy = 90000
    r.data.size = 220
    r.rotation_euler = (math.radians(-60), 0, 0)

    bpy.ops.object.camera_add(location=(0, -cam_dist, target_z + 25))
    cam = bpy.context.active_object
    cam.data.lens = 50
    direction = cam.location - bpy.mathutils.Vector((0, 0, target_z))
    cam.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.camera = cam


def import_stl(path):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    return obj


def render_mode(exploded=False, out_name="boshanlu_v9_studio_render.png"):
    reset_scene()
    setup_render(samples=32)
    p1 = import_stl(HERE / "part1_base_bowl_v9.stl")
    p2 = import_stl(HERE / "part2_mountain_lid_v9.stl")
    add_bronze_mat(p1, "BronzeP1")
    add_bronze_mat(p2, "BronzeP2")
    if exploded:
        p2.location.z = 55.0
        add_lights_and_cam(target_z=172.0, cam_dist=510.0)
    else:
        add_lights_and_cam(target_z=148.0, cam_dist=460.0)
    bpy.context.scene.render.filepath = str(ARTIFACT_DIR / out_name)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    import mathutils
    bpy.mathutils = mathutils
    render_mode(exploded=False, out_name="boshanlu_v9_studio_render.png")
    render_mode(exploded=True, out_name="boshanlu_v9_exploded_render.png")
