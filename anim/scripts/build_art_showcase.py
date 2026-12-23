"""Build a clean, purely artistic decorative lid-preview exhibition scene in Blender 5.x.

- Zero real vehicle internals, zero weapon mechanics, zero drivers, zero embedded scripts.
- Fictional gallery monolith + hollow 12-segment matte ivory-teal rim ring + 6 stylized wedge petals.
- Exports: .blend, animated .glb (exhibit objects only), PNG key frames, and optional PNG sequence.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

assert bpy.app.version >= (5, 0, 0), f"Requires Blender 5.0+, got {bpy.app.version_string}"

FPS = 30
DURATION_S = 3.4
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 102 frames
RING_SEGMENTS = 12
PETAL_COUNT = 6


def srgb_to_linear(rgb: tuple[int, int, int]) -> tuple[float, float, float, float]:
    def ch(v: int) -> float:
        x = v / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (ch(rgb[0]), ch(rgb[1]), ch(rgb[2]), 1.0)


def ease_out_cubic(u: float) -> float:
    t = max(0.0, min(1.0, u))
    inv = 1.0 - t
    return 1.0 - inv * inv * inv


def ease_in_out_quad(u: float) -> float:
    t = max(0.0, min(1.0, u))
    return 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def make_matte_material(name: str, rgb: tuple[int, int, int], roughness: float = 0.62, metallic: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(rgb)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35
    return mat


def link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    col.objects.link(obj)
    return obj


def add_bevel_box(name: str, size: tuple[float, float, float], bevel_width: float, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel_width > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_width, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    return link_obj(obj, col)


def add_wedge_petal(name: str, thickness: float, width: float, height: float, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    """Create a clean manifold triangular prism wedge centered near its visual centroid."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hx = thickness * 0.5
    # Right-angled stylized gallery wedge lying in local YZ plane (thickness along local X)
    pts_neg = [Vector((-hx, -width * 0.42, -height * 0.38)), Vector((-hx, width * 0.58, -height * 0.38)), Vector((-hx, -width * 0.42, height * 0.62))]
    pts_pos = [Vector((hx, p.y, p.z)) for p in pts_neg]
    v_neg = [bm.verts.new(p) for p in pts_neg]
    v_pos = [bm.verts.new(p) for p in pts_pos]
    bm.faces.new((v_neg[0], v_neg[2], v_neg[1]))
    bm.faces.new((v_pos[0], v_pos[1], v_pos[2]))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((v_neg[i], v_neg[j], v_pos[j], v_pos[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(thickness, width, height) * 0.08, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    return link_obj(obj, col)


def add_area_light(name: str, location: tuple[float, float, float], target: Vector, energy: float, size: float, color: tuple[float, float, float], col: bpy.types.Collection) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = color
    obj = bpy.data.objects.new(name, ldata)
    obj.location = location
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return link_obj(obj, col)


def set_alpha(mat: bpy.types.Material, alpha: float, frame: int) -> None:
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Alpha"].default_value = max(0.0, min(1.0, alpha))
    bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)


def clean_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.eevee.taa_render_samples = 16
    scene.world = bpy.data.worlds.new("GalleryWorld")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = srgb_to_linear((42, 54, 64))
        bg.inputs["Strength"].default_value = 0.72
    return scene


def build_scene() -> tuple[bpy.types.Scene, list[bpy.types.Object]]:
    scene = clean_scene()
    col_exhibit = bpy.data.collections.new("ArtExhibition")
    col_stage = bpy.data.collections.new("GalleryStage")
    scene.collection.children.link(col_exhibit)
    scene.collection.children.link(col_stage)

    # Materials (purely artistic matte gallery palette matching v39/v40 clip)
    mat_floor = make_matte_material("M_GalleryFloor", (58, 70, 80), roughness=0.84)
    mat_plinth = make_matte_material("M_PlinthSlate", (74, 86, 94), roughness=0.68)
    mat_monolith = make_matte_material("M_FacadeSand", (216, 206, 184), roughness=0.66)
    mat_bezel = make_matte_material("M_FacadeBezel", (92, 106, 108), roughness=0.62)
    mat_cap = make_matte_material("M_ArtCapClosed", (232, 226, 210), roughness=0.55)
    mat_ring = make_matte_material("M_ArtRimTeal", (146, 226, 216), roughness=0.40)

    petal_rgbs = [
        (228, 224, 206),  # ceramic ivory
        (178, 192, 182),  # pale slate-olive
        (198, 216, 214),  # soft ceramic teal
    ]
    petal_mats = [make_matte_material(f"M_ArtPetal_{i + 1}", petal_rgbs[i % len(petal_rgbs)], roughness=0.52) for i in range(PETAL_COUNT)]

    # Soft studio floor plane (excluded from GLB export)
    floor = add_bevel_box("GalleryFloor", (24.0, 24.0, 0.08), 0.0, mat_floor, col_stage)
    floor.location = (0.0, 0.0, -0.04)

    # Architectural plinth + tilted solid exhibition monolith (zero internals, zero real specs)
    plinth = add_bevel_box("ArtPlinth", (1.9, 2.3, 0.16), 0.025, mat_plinth, col_exhibit)
    plinth.location = (0.0, 0.0, 0.08)

    plinth_cap = add_bevel_box("ArtPlinthTrim", (1.58, 1.98, 0.06), 0.015, mat_bezel, col_exhibit)
    plinth_cap.location = (0.0, 0.0, 0.19)

    tilt_root = bpy.data.objects.new("ArtFacadeRoot", None)
    tilt_root.location = Vector((0.0, 0.15, 0.96))
    tilt_root.rotation_euler = Euler((0.0, math.radians(-28.0), 0.0), "XYZ")
    link_obj(tilt_root, col_exhibit)

    # Solid decorative monolith body (no interior cavity, no weapon reconstruction)
    body = add_bevel_box("ArtFacadeBody", (2.05, 1.06, 1.06), 0.04, mat_monolith, col_exhibit)
    body.parent = tilt_root

    # Subtle recessed decorative border framing the front face
    bezel = add_bevel_box("ArtFacadeFrame", (0.12, 1.12, 1.12), 0.02, mat_bezel, col_exhibit)
    bezel.parent = tilt_root
    bezel.location = Vector((1.01, 0.0, 0.0))

    # Flat dark-neutral face plate directly behind the animated cap (solid, closed)
    backplate = add_bevel_box("ArtFacadeBackplate", (0.04, 0.88, 0.88), 0.008, mat_plinth, col_exhibit)
    backplate.parent = tilt_root
    backplate.location = Vector((1.055, 0.0, 0.0))

    # Decorative front cap plate (local +X is front face)
    cap_anchor_local = Vector((1.095, 0.0, 0.0))
    cap_radius = 0.44
    cap_closed = add_bevel_box("ArtCap_Closed", (0.045, cap_radius * 2.0, cap_radius * 2.0), 0.012, mat_cap, col_exhibit)
    cap_closed.parent = tilt_root
    cap_closed.location = cap_anchor_local

    # 12-segment hollow matte ivory-teal geometric rim ring
    ring_objs = []
    for i in range(RING_SEGMENTS):
        angle = i * (2.0 * math.pi / RING_SEGMENTS)
        seg = add_bevel_box(f"ArtRimSeg_{i + 1:02d}", (0.042, 0.042, 0.25), 0.006, mat_ring, col_exhibit)
        seg.parent = tilt_root
        ring_objs.append((seg, angle))

    # 6 stylized wedge petals
    petal_objs = []
    for i in range(PETAL_COUNT):
        angle = i * (2.0 * math.pi / PETAL_COUNT)
        petal = add_wedge_petal(
            f"ArtPetal_{i + 1:02d}",
            thickness=0.055,
            width=cap_radius * 0.88,
            height=cap_radius * 1.02,
            mat=petal_mats[i],
            col=col_exhibit,
        )
        petal.parent = tilt_root
        petal_objs.append(
            (
                petal,
                angle,
                1.82 + (i % 2) * 0.34,
                (1.0 if i % 2 == 0 else -1.0) * (2.0 + i * 0.16),
                (-1.0 if i % 3 == 0 else 1.0) * (1.45 + i * 0.12),
            )
        )

    # Animate all 102 frames cleanly (matching v39/v40 4-phase artistic rhythm)
    inv_tilt = tilt_root.rotation_euler.to_matrix().inverted()
    world_down_local = inv_tilt @ Vector((0.0, 0.0, -1.0))

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        if t < 0.35:
            u = ease_in_out_quad(t / 0.35)
            cap_scale = 1.0
            cap_alpha = 1.0
            ring_r = cap_radius * (1.02 + 0.18 * u)
            ring_fwd = 0.055
            ring_scale = 0.01 + 0.99 * u
            ring_alpha = 0.15 + 0.85 * u
            petal_active = False
        elif t < 2.05:
            u = (t - 0.35) / 1.70
            bloom = ease_out_cubic(u)
            droop = u * u * 0.42
            fade_cap = min(1.0, u / 0.14)
            cap_scale = max(0.001, 1.0 - fade_cap)
            cap_alpha = 1.0 - fade_cap
            ring_r = cap_radius * (1.20 + bloom * 0.92)
            ring_fwd = 0.07 + bloom * 0.48
            ring_scale = max(0.001, 1.0 - 0.72 * ease_out_cubic(min(1.0, u / 0.90)))
            ring_alpha = max(0.0, 1.0 - ease_out_cubic(min(1.0, u / 0.90)))
            petal_active = True
            petal_bloom = bloom
            petal_droop = droop
            petal_alpha = min(1.0, u / 0.08)
            petal_scale = 0.25 + 0.75 * min(1.0, u / 0.12)
        elif t < 2.75:
            u = (t - 2.05) / 0.70
            fade = ease_in_out_quad(u)
            cap_scale = 0.001
            cap_alpha = 0.0
            ring_r = cap_radius
            ring_fwd = 0.05
            ring_scale = 0.001
            ring_alpha = 0.0
            petal_active = True
            petal_bloom = 1.0 + 0.14 * fade
            petal_droop = 0.42 + 0.28 * fade
            petal_alpha = 1.0 - fade
            petal_scale = max(0.001, 1.0 - fade)
        else:
            u = ease_in_out_quad((t - 2.75) / 0.65)
            cap_scale = max(0.001, u)
            cap_alpha = u
            ring_r = cap_radius
            ring_fwd = 0.05
            ring_scale = 0.001
            ring_alpha = 0.0
            petal_active = False

        # Closed decorative cap
        cap_closed.scale = (cap_scale, cap_scale, cap_scale)
        cap_closed.keyframe_insert(data_path="scale", frame=f)
        set_alpha(mat_cap, cap_alpha, f)

        # Rim ring segments
        chord_scale = max(0.001, (2.0 * ring_r * math.sin(math.pi / RING_SEGMENTS) * 1.06) / 0.25)
        for seg, angle in ring_objs:
            radial = Vector((0.0, math.cos(angle), math.sin(angle)))
            seg.location = cap_anchor_local + Vector((ring_fwd, 0.0, 0.0)) + radial * ring_r
            seg.rotation_euler = Euler((angle, 0.0, 0.0), "XYZ")
            seg.scale = (ring_scale, ring_scale, chord_scale if ring_scale > 0.01 else 0.001)
            seg.keyframe_insert(data_path="location", frame=f)
            seg.keyframe_insert(data_path="rotation_euler", frame=f)
            seg.keyframe_insert(data_path="scale", frame=f)
        set_alpha(mat_ring, ring_alpha, f)

        # 6 wedge petals
        for i, (petal, angle, r_speed, spin_x, spin_z) in enumerate(petal_objs):
            if petal_active:
                radial = Vector((0.0, math.cos(angle), math.sin(angle)))
                rad_dist = cap_radius * 0.28 + petal_bloom * r_speed * cap_radius * 0.85
                fwd_dist = (0.14 + petal_bloom * 1.45) * cap_radius
                pos = cap_anchor_local + Vector((fwd_dist, 0.0, 0.0)) + radial * rad_dist + world_down_local * petal_droop
                rot = Euler((angle + petal_bloom * spin_z, petal_bloom * spin_x, petal_bloom * 0.45), "XYZ")
                petal.location = pos
                petal.rotation_euler = rot
                petal.scale = (petal_scale, petal_scale, petal_scale)
                set_alpha(petal_mats[i], petal_alpha, f)
            else:
                petal.location = cap_anchor_local
                petal.rotation_euler = Euler((angle, 0.0, 0.0), "XYZ")
                petal.scale = (0.001, 0.001, 0.001)
                set_alpha(petal_mats[i], 0.0, f)
            petal.keyframe_insert(data_path="location", frame=f)
            petal.keyframe_insert(data_path="rotation_euler", frame=f)
            petal.keyframe_insert(data_path="scale", frame=f)

    # Soft three-point studio lighting
    target = Vector((0.88, 0.12, 1.28))
    add_area_light("KeyLight", (5.6, -4.0, 5.4), target, energy=520.0, size=3.4, color=(1.0, 0.96, 0.90), col=col_stage)
    add_area_light("FillLight", (-4.6, -2.8, 3.0), target, energy=240.0, size=4.2, color=(0.86, 0.94, 1.0), col=col_stage)
    add_area_light("RimLight", (-1.8, 4.8, 4.6), target, energy=340.0, size=3.2, color=(0.94, 1.0, 0.99), col=col_stage)

    # Gallery hero camera framed generously around plinth, monolith, and full petal bloom
    cam_data = bpy.data.cameras.new("GalleryCamera")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("GalleryCamera", cam_data)
    cam_obj.location = Vector((5.85, -5.25, 3.45))
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    link_obj(cam_obj, col_stage)
    scene.camera = cam_obj

    scene.frame_set(25)
    exhibit_objects = list(col_exhibit.objects)
    return scene, exhibit_objects


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend", required=True)
    parser.add_argument("--glb", required=True)
    parser.add_argument("--frames-dir", default="")
    parser.add_argument("--key-frames-dir", default="")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    scene, exhibit_objects = build_scene()

    blend_path = Path(args.blend)
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)
    print(f"SAVED_BLEND: {blend_path.name} bytes={blend_path.stat().st_size}")

    # Export exhibit-only animated GLB (no lights, no cameras, no floor backdrop)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in exhibit_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = exhibit_objects[0]
    glb_path = Path(args.glb)
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_animations=True,
        export_animation_mode="SCENE",
        export_frame_range=True,
        export_normals=True,
        export_tangents=False,
    )
    print(f"EXPORTED_GLB: {glb_path.name} bytes={glb_path.stat().st_size}")

    if args.frames_dir:
        fdir = Path(args.frames_dir)
        fdir.mkdir(parents=True, exist_ok=True)
        for f in range(1, TOTAL_FRAMES + 1):
            scene.frame_set(f)
            scene.render.filepath = str(fdir / f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        print(f"RENDERED_SEQ: {TOTAL_FRAMES} frames")

    if args.key_frames_dir:
        kdir = Path(args.key_frames_dir)
        kdir.mkdir(parents=True, exist_ok=True)
        key_map = [
            (10, "frame_01_rim_ring.png"),
            (25, "frame_02_petals_bloom.png"),
            (70, "frame_03_fade_return.png"),
        ]
        for f, fname in key_map:
            scene.frame_set(f)
            scene.render.filepath = str(kdir / fname)
            bpy.ops.render.render(write_still=True)
        print(f"RENDERED_KEY_FRAMES: {len(key_map)}")


if __name__ == "__main__":
    main()
