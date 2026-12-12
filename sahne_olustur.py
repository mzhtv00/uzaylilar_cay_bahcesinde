# -*- coding: utf-8 -*-
"""UPBGE 0.50 içinde çalıştırılır: upbge -b --python sahne_olustur.py.
Küçük, kaynak seviyeden geometrisi üretilen bir oyun.blend oluşturur.
"""
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Euler

def _project_root():
    # Direct command-line execution provides __file__; Text Editor execution can
    # obtain the external text path from the active Blender text datablock.
    try:
        return Path(__file__).resolve().parent
    except NameError:
        space = getattr(bpy.context, "space_data", None)
        text = getattr(space, "text", None)
        text_path = getattr(text, "filepath", "") if text else ""
        if text_path:
            return Path(bpy.path.abspath(text_path)).resolve().parent
        raise RuntimeError("sahne_olustur.py dosyasını Text Editor'den açıp çalıştırın.")


ROOT = next(
    (
        path for path in (_project_root(), *_project_root().parents)
        if (path / "kurallar.py").is_file()
        and (path / "oyun_bge.py").is_file()
    ),
    None,
)
if ROOT is None:
    raise FileNotFoundError("kurallar.py ve oyun_bge.py dosyaları bulunamadı")


def material(name, color):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    rgba = (*color, 1.0)
    mat.diffuse_color = rgba
    node_tree = getattr(mat, "node_tree", None)
    if node_tree:
        principled = next((node for node in node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
        if principled:
            principled.inputs["Base Color"].default_value = rgba
    return mat


def cube(name, location, scale, mat, collection=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if collection:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def sphere(name, location, scale, mat, collection=None, ico=False):
    if ico:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=location)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if collection:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def cylinder(name, location, radius, depth, mat, collection=None, vertices=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if collection:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def torus(name, location, radius, thickness, mat, collection=None):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=24,
        minor_segments=8,
        major_radius=radius,
        minor_radius=thickness,
        location=location,
    )
    obj = bpy.context.object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if collection:
        for current in list(obj.users_collection):
            current.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def join_meshes(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = name
    return parts[0]


def text_obj(name, body, location, size, mat, collection=None):
    curve = bpy.data.curves.new(name + "_Font", type="FONT")
    curve.body = body
    curve.size = size
    obj = bpy.data.objects.new(name, curve)
    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if mat:
        obj.data.materials.append(mat)
    return obj


def make_template_collection(scene):
    col = bpy.data.collections.new("Sablonlar")
    scene.collection.children.link(col)
    mats = {
        "road": material("Yol - Krem", (0.92, 0.77, 0.42)),
        "road_line": material("Yol - Isaret", (0.98, 0.90, 0.68)),
        "slot": material("Yuva - Lacivert", (0.25, 0.42, 0.75)),
        "slot_trim": material("Yuva - Kenar", (0.48, 0.72, 0.98)),
        "yesil": material("Uzayli - Yesil", (0.25, 0.95, 0.42)),
        "ufo": material("Uzayli - Turkuaz", (0.22, 0.78, 0.95)),
        "ufo_glass": material("UFO - Cam", (0.50, 0.94, 1.0)),
        "ufo_light": material("UFO - Isik", (1.0, 0.78, 0.25)),
        "robot": material("Robot - Kirmizi", (0.85, 0.28, 0.30)),
        "eye": material("Goz - Fildisi", (1.0, 0.96, 0.82)),
        "pupil": material("Goz - Koyu", (0.06, 0.08, 0.12)),
        "metal": material("Metal - Acik", (0.72, 0.82, 0.86)),
        "sesame": material("Simit - Susam", (1.0, 0.88, 0.52)),
        "simit": material("Kule - Simit", (0.78, 0.48, 0.17)),
        "caydanlik": material("Kule - Caydanlik", (0.88, 0.71, 0.30)),
        "tea": material("Cay - Koyu", (0.34, 0.12, 0.035)),
        "lokum": material("Kule - Lokum", (0.82, 0.45, 0.86)),
        "powder": material("Lokum - Pudra", (1.0, 0.91, 0.96)),
        "semaver": material("Semaver - Bakir", (0.72, 0.30, 0.13)),
        "steam": material("Semaver - Buhar", (0.88, 0.94, 0.98)),
        "label": material("Yazi", (0.08, 0.10, 0.16)),
    }
    y = -100.0
    road = cube("YOL_SABLON", (0, y, 0), (1, 1, 1), mats["road"], col)
    road_mark = cube("YOL_ISARET", (0, y, 0.51), (0.72, 0.045, 0.035), mats["road_line"], col)
    join_meshes("YOL_SABLON", [road, road_mark])

    slot = cylinder("YUVA_SABLON", (0, y, 0), 0.43, 0.28, mats["slot"], col)
    slot_rim = torus("YUVA_KENAR", (0, y, 0.17), 0.39, 0.045, mats["slot_trim"], col)
    slot_mark = cylinder("YUVA_MERKEZ", (0, y, 0.18), 0.12, 0.035, mats["slot_trim"], col)
    join_meshes("YUVA_SABLON", [slot, slot_rim, slot_mark])
    slot["yuva_no"] = -1

    alien = sphere("YESIL_SABLON", (0, y, 0), (0.34, 0.34, 0.40), mats["yesil"], col)
    alien_parts = [alien]
    for eye_x in (-0.12, 0.12):
        alien_parts.append(sphere("ALIEN_GOZ", (eye_x, y - 0.15, 0.28), (0.085, 0.095, 0.07), mats["eye"], col))
        alien_parts.append(sphere("ALIEN_GOZBEBEGI", (eye_x, y - 0.20, 0.325), (0.035, 0.04, 0.035), mats["pupil"], col))
    antenna = cylinder("ALIEN_ANTEN", (0, y + 0.08, 0.44), 0.025, 0.20, mats["metal"], col, vertices=10)
    alien_parts.append(antenna)
    alien_parts.append(sphere("ALIEN_UC", (0, y + 0.08, 0.55), (0.07, 0.07, 0.06), mats["ufo_light"], col))
    join_meshes("YESIL_SABLON", alien_parts)

    ufo = sphere("UFO_SABLON", (0, y, 0), (0.44, 0.34, 0.13), mats["ufo"], col)
    ufo_parts = [ufo]
    ufo_parts.append(sphere("UFO_KUBBE", (0, y, 0.11), (0.22, 0.22, 0.18), mats["ufo_glass"], col))
    ufo_parts.append(torus("UFO_CEMBER", (0, y, 0.01), 0.36, 0.035, mats["metal"], col))
    for index in range(6):
        angle = index * math.tau / 6
        ufo_parts.append(sphere(
            "UFO_ISIK",
            (0.34 * math.cos(angle), y + 0.26 * math.sin(angle), 0.02),
            (0.045, 0.045, 0.035),
            mats["ufo_light"],
            col,
        ))
    join_meshes("UFO_SABLON", ufo_parts)

    robot = cube("ROBOT_SABLON", (0, y, 0), (0.34, 0.32, 0.40), mats["robot"], col)
    robot_parts = [robot]
    robot_parts.append(cube("ROBOT_KAFA", (0, y, 0.23), (0.40, 0.34, 0.27), mats["metal"], col))
    for eye_x in (-0.10, 0.10):
        robot_parts.append(sphere("ROBOT_GOZ", (eye_x, y - 0.18, 0.30), (0.055, 0.045, 0.05), mats["ufo_light"], col))
    for side in (-1, 1):
        arm = cube("ROBOT_KOL", (side * 0.28, y, 0.02), (0.20, 0.16, 0.18), mats["metal"], col)
        robot_parts.append(arm)
        robot_parts.append(cube("ROBOT_AYAK", (side * 0.12, y + 0.02, -0.25), (0.13, 0.20, 0.18), mats["pupil"], col))
    join_meshes("ROBOT_SABLON", robot_parts)

    simit = torus("SIMIT_SABLON", (0, y, 0), 0.30, 0.11, mats["simit"], col)
    simit_parts = [simit]
    for angle in (0.25, 0.95, 1.65, 2.35, 3.05, 3.75, 4.45, 5.15, 5.85):
        simit_parts.append(sphere(
            "SIMIT_SUSAM",
            (0.30 * math.cos(angle), y + 0.30 * math.sin(angle), 0.095),
            (0.025, 0.018, 0.012),
            mats["sesame"],
            col,
        ))
    join_meshes("SIMIT_SABLON", simit_parts)

    kettle = cylinder("CAYDANLIK_SABLON", (0, y, 0), 0.28, 0.34, mats["caydanlik"], col)
    kettle_parts = [kettle]
    kettle_parts.append(sphere("CAYDANLIK_KAPAK", (0, y, 0.19), (0.27, 0.27, 0.10), mats["metal"], col))
    kettle_parts.append(sphere("CAYDANLIK_TOPUZ", (0, y, 0.29), (0.07, 0.07, 0.055), mats["caydanlik"], col))
    spout = cylinder("CAYDANLIK_AGIZ", (0.34, y, 0.06), 0.09, 0.30, mats["caydanlik"], col, vertices=12)
    spout.rotation_euler[1] = math.pi / 2
    kettle_parts.append(spout)
    handle = torus("CAYDANLIK_SAP", (-0.28, y, 0.02), 0.19, 0.035, mats["metal"], col)
    kettle_parts.append(handle)
    join_meshes("CAYDANLIK_SABLON", kettle_parts)

    lokum = cube("LOKUM_SABLON", (0, y, 0), (0.48, 0.48, 0.30), mats["lokum"], col)
    lokum_parts = [lokum]
    for x, offset_y in ((-0.15, -0.14), (0, -0.15), (0.15, -0.12), (-0.10, 0.03), (0.08, 0.10), (0.17, 0.16)):
        lokum_parts.append(sphere("LOKUM_PUDRA", (x, y + offset_y, 0.16), (0.035, 0.03, 0.012), mats["powder"], col))
    join_meshes("LOKUM_SABLON", lokum_parts)

    semaver = cylinder("SEMAVER_SABLON", (0, y, 0), 0.40, 0.48, mats["semaver"], col)
    semaver_parts = [semaver]
    semaver_parts.append(cylinder("SEMAVER_BOYUN", (0, y, 0.32), 0.22, 0.20, mats["semaver"], col))
    semaver_parts.append(sphere("SEMAVER_KAPAK", (0, y, 0.44), (0.24, 0.24, 0.10), mats["metal"], col))
    semaver_parts.append(sphere("SEMAVER_TOPUZ", (0, y, 0.55), (0.065, 0.065, 0.05), mats["semaver"], col))
    faucet = cylinder("SEMAVER_MUSLUK", (0.40, y, -0.10), 0.07, 0.24, mats["metal"], col, vertices=12)
    faucet.rotation_euler[1] = math.pi / 2
    semaver_parts.append(faucet)
    semaver_parts.append(cube("SEMAVER_KOL", (0.53, y, -0.10), (0.16, 0.045, 0.045), mats["semaver"], col))
    join_meshes("SEMAVER_SABLON", semaver_parts)

    label = text_obj("ETIKET_SABLON", "1", (0, y, 0), 0.48, mats["label"], col)
    for obj in list(col.objects):
        # Object is retained on the inactive/background collection and can be instanced.
        obj.location.z = -100.0

    pool_counts = {
        "YOL_SABLON": 120,
        "YUVA_SABLON": 20,
        "YESIL_SABLON": 50,
        "UFO_SABLON": 30,
        "ROBOT_SABLON": 30,
        "SIMIT_SABLON": 30,
        "CAYDANLIK_SABLON": 30,
        "LOKUM_SABLON": 30,
        "SEMAVER_SABLON": 10,
        "ETIKET_SABLON": 20,
    }
    for template_name, count in pool_counts.items():
        template = bpy.data.objects.get(template_name)
        if not template:
            continue
        for index in range(count):
            pool_obj = template.copy()
            if template.data:
                pool_obj.data = template.data.copy()
            scene.collection.objects.link(pool_obj)
            pool_obj.name = "{}_POOL_{:03d}".format(template_name, index)
            pool_obj.location = (0, y, -100)
            pool_obj["pool_template"] = template_name
            pool_obj["pool_free"] = True
            if template_name == "YUVA_SABLON":
                pool_obj["yuva_no"] = -1
    def find_layer(layer, name):
        if layer.collection.name == name:
            return layer
        for child in layer.children:
            found = find_layer(child, name)
            if found:
                return found
        return None
    layer = find_layer(bpy.context.view_layer.layer_collection, col.name)
    if layer:
        layer.exclude = True
    slot.game.physics_type = "STATIC"
    slot.game.use_collision_bounds = True
    slot.game.collision_bounds_type = "BOX"
    return col


def _add_logic_sensor(controller_obj, name):
    """UPBGE 0.50 brick collections do not expose .new(); use logic operators."""
    bpy.ops.object.select_all(action="DESELECT")
    controller_obj.select_set(True)
    bpy.context.view_layer.objects.active = controller_obj
    result = bpy.ops.logic.sensor_add(
        type="ALWAYS", name=name, object=controller_obj.name
    )
    if "FINISHED" not in result:
        raise RuntimeError("Always sensörü eklenemedi: " + name)
    return controller_obj.game.sensors[-1]


def _add_python_controller(controller_obj, name, module):
    bpy.ops.object.select_all(action="DESELECT")
    controller_obj.select_set(True)
    bpy.context.view_layer.objects.active = controller_obj
    result = bpy.ops.logic.controller_add(
        type="PYTHON", name=name, object=controller_obj.name
    )
    if "FINISHED" not in result:
        raise RuntimeError("Python controller eklenemedi: " + name)
    controller = controller_obj.game.controllers[-1]
    controller.mode = "MODULE"
    controller.module = module
    return controller


def attach_logic(scene, controller_obj):
    # Module scripts are embedded as Text datablocks and saved in oyun.blend.
    for name in ("kurallar.py", "oyun_bge.py"):
        path = ROOT / name
        if not path.exists():
            raise FileNotFoundError(path)
        existing = bpy.data.texts.get(name)
        if existing:
            bpy.data.texts.remove(existing)
        txt = bpy.data.texts.load(str(path))
        txt.name = name
        # Text datablocks are stored in the .blend when the file is saved.

    # UPBGE 0.50 requires bpy.ops.logic operators to create logic bricks;
    # game.sensors/controllers are read-only collections (no .new method).
    start_sensor = _add_logic_sensor(controller_obj, "AlwaysStart")
    start_sensor.use_pulse_true_level = True
    start_controller = _add_python_controller(
        controller_obj, "GameStart", "oyun_bge.baslat"
    )
    start_controller.use_priority = True
    start_sensor.link(controller=start_controller)

    update_sensor = _add_logic_sensor(controller_obj, "AlwaysUpdate")
    update_sensor.use_pulse_true_level = True
    update_controller = _add_python_controller(
        controller_obj, "GameUpdate", "oyun_bge.guncelle"
    )
    update_sensor.link(controller=update_controller)


def build():
    scene = bpy.context.scene
    ground_color = (0.22, 0.58, 0.34)
    ground_obj = bpy.data.objects.get("Zemin")
    ground_material = ground_obj.active_material if ground_obj else None
    if ground_material:
        ground_color = tuple(ground_material.diffuse_color[:3])
        nodes = getattr(ground_material, "node_tree", None)
        principled = nodes.nodes.get("Principled BSDF") if nodes else None
        if principled:
            base_color = principled.inputs.get("Base Color")
            if base_color:
                ground_color = tuple(base_color.default_value[:3])
        if all(abs(channel - 0.8) < 0.001 for channel in ground_color):
            ground_color = (0.22, 0.58, 0.34)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        if col.name != scene.collection.name and col.users == 0:
            bpy.data.collections.remove(col)

    ground_mat = material("Bahce - Yesil", ground_color)
    hud_mat = material("HUD - Koyu", (0.06, 0.12, 0.12))
    cube("Zemin", (9, 5, -0.55), (25, 17, 0.5), ground_mat)
    make_template_collection(scene)

    camera_data = bpy.data.cameras.new("MainCamera")
    camera = bpy.data.objects.new("MainCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (9, 5.4, 25)
    camera.rotation_euler = (0, 0, 0)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 25
    scene.camera = camera

    light_data = bpy.data.lights.new("Sun", type="AREA")
    light = bpy.data.objects.new("Sun", light_data)
    scene.collection.objects.link(light)
    light.location = (9, 5, 16)
    light.data.energy = 2200
    light.data.shape = "DISK"
    light.data.size = 16

    # UI objects are flat text in the top-down world camera.
    text_obj("HUD_Para", "Para: 0", (0.0, 11.0, 1.0), 0.48, hud_mat)
    text_obj("HUD_Cay", "Çay bardağı: 0", (4.1, 11.0, 1.0), 0.48, hud_mat)
    text_obj("HUD_Dalga", "Dalga: 0/0", (9.1, 11.0, 1.0), 0.48, hud_mat)
    text_obj("HUD_Tick", "Tick: 0", (14.4, 11.0, 1.0), 0.48, hud_mat)
    text_obj("HUD_Secim", "1 Simit   2 Çaydanlık   3 Lokum", (0.0, -2.0, 1.0), 0.38, hud_mat)
    text_obj("HUD_Son", "", (8.1, -2.0, 1.0), 0.8, hud_mat)

    controller_obj = bpy.data.objects.new("OyunKontrol", None)
    scene.collection.objects.link(controller_obj)
    controller_obj.location = (0, 0, 0)
    attach_logic(scene, controller_obj)

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    if scene.world:
        scene.world.color = (0.25, 0.35, 0.28)
    scene.render.fps = 60
    scene.render.fps_base = 1.0
    # A named game scene and embedded engine scripts simplify classroom inspection.
    output = ROOT / "oyun.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    print("Oluşturuldu:", output)


if __name__ == "__main__":
    build()
