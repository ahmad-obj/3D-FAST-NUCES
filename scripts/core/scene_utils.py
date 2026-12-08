"""Scene utilities for FAST-NUCES Islamabad 3D reconstruction (Blender 5.2+)."""
import bpy
import bmesh
from mathutils import Vector, Matrix


def reset_scene():
    """Clear all objects, meshes, materials, and collections for deterministic rebuild."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def get_or_create_collection(name, parent=None):
    """Return an existing collection or create and link a new one."""
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    """Link an object exclusively to the target collection."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_confidence(obj, level, sources, notes=""):
    """Store provenance and confidence metadata on Blender objects."""
    obj["confidence"] = level
    obj["evidence_sources"] = ", ".join(sources) if isinstance(sources, (list, tuple)) else str(sources)
    if notes:
        obj["notes"] = notes


def make_simple_material(name, base_color, roughness=0.75, metallic=0.0, alpha=1.0):
    """Create or update a clean Principled BSDF material (node lookup by type, never localized name)."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        nodes.clear()
        out = nodes.new('ShaderNodeOutputMaterial')
        bsdf = nodes.new('ShaderNodeBsdfPrincipled')
        mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha
    mat.diffuse_color = (base_color[0], base_color[1], base_color[2], alpha)
    return mat


def create_extruded_polygon(name, pts_2d, z_base, height, col, mat=None, bevel_top=0.0):
    """Create an accurate metric extruded prism mesh from 2D footprint coordinates."""
    # Ensure non-duplicate closing vertex
    pts = list(pts_2d)
    if len(pts) >= 2 and (abs(pts[0][0] - pts[-1][0]) < 1e-4 and abs(pts[0][1] - pts[-1][1]) < 1e-4):
        pts = pts[:-1]
    if len(pts) < 3:
        return None

    # Ensure CCW winding in XY for outward normals
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area2 < 0:
        pts.reverse()

    bm = bmesh.new()
    bot_verts = [bm.verts.new((p[0], p[1], z_base)) for p in pts]
    top_verts = [bm.verts.new((p[0], p[1], z_base + height)) for p in pts]
    bm.faces.new(list(reversed(bot_verts)))
    bm.faces.new(top_verts)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def create_draped_polygon(name, pts_2d, height, terrain_z_fn, terrain_plane, col, mat=None):
    """Create a terrain-draped polygon mesh following exact macro ground slope (no sinking or Z-fighting)."""
    pts = list(pts_2d)
    if len(pts) >= 2 and (abs(pts[0][0] - pts[-1][0]) < 1e-4 and abs(pts[0][1] - pts[-1][1]) < 1e-4):
        pts = pts[:-1]
    if len(pts) < 3:
        return None
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area2 < 0:
        pts.reverse()

    # Subdivide long boundary edges every ~6m so the polygon bends smoothly with terrain
    sub_pts = []
    for i in range(len(pts)):
        p0, p1 = pts[i], pts[(i + 1) % len(pts)]
        import math
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        segs = max(1, int(dist / 6.0))
        for k in range(segs):
            t = k / float(segs)
            sub_pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))

    cx = sum(p[0] for p in sub_pts) / len(sub_pts)
    cy = sum(p[1] for p in sub_pts) / len(sub_pts)
    cz = terrain_z_fn(cx, cy, terrain_plane) + height

    bm = bmesh.new()
    bot_v = [bm.verts.new((p[0], p[1], terrain_z_fn(p[0], p[1], terrain_plane) - 0.15)) for p in sub_pts]
    top_v = [bm.verts.new((p[0], p[1], terrain_z_fn(p[0], p[1], terrain_plane) + height)) for p in sub_pts]
    c_top = bm.verts.new((cx, cy, cz))
    n = len(sub_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([top_v[i], top_v[j], c_top])
        bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def create_box_uv(name, center_u, center_v, size_u, size_v, z_base, height, rot_rad, col, mat=None):
    """Create a box aligned to the campus (u, v) grid at angle rot_rad."""
    import math
    cu, su = math.cos(rot_rad), math.sin(rot_rad)
    # Local 2D corners
    hu, hv = size_u * 0.5, size_v * 0.5
    corners_uv = [(-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv)]
    pts = []
    for du, dv in corners_uv:
        u = center_u + du
        v = center_v + dv
        x = u * cu - v * su
        y = u * su + v * cu
        pts.append((x, y))
    return create_extruded_polygon(name, pts, z_base, height, col, mat)


def setup_neutral_lighting(scene, col_lights):
    """Configure neutral daylight Sun + Nishita/Sky world for accurate geometry inspection."""
    world = bpy.data.worlds.new("Campus_Daylight_World")
    scene.world = world
    world.use_nodes = True
    wnodes = world.node_tree.nodes
    wlinks = world.node_tree.links
    wnodes.clear()
    out = wnodes.new('ShaderNodeOutputWorld')
    bg = wnodes.new('ShaderNodeBackground')
    sky = wnodes.new('ShaderNodeTexSky')
    # Check available sky types safely
    try:
        sky.sky_type = 'NISHITA'
        sky.sun_elevation = 0.78  # ~45 deg
        sky.sun_rotation = 2.4
    except Exception:
        pass
    bg.inputs['Strength'].default_value = 0.28
    wlinks.new(sky.outputs['Color'], bg.inputs['Color'])
    wlinks.new(bg.outputs['Background'], out.inputs['Surface'])

    sun_data = bpy.data.lights.new(name="Sun_Key", type='SUN')
    sun_data.energy = 2.2
    sun_data.angle = 0.02
    sun_obj = bpy.data.objects.new("Sun_Key", sun_data)
    sun_obj.rotation_euler = (0.72, 0.15, 2.35)
    link_obj(sun_obj, col_lights)

    # Configure render defaults (Cycles + Denoising)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -1.2
    return sun_obj


def add_camera(name, location, target, col, lens=35.0, ortho=False, ortho_scale=380.0):
    """Add a camera aimed at a 3D target point."""
    cam_data = bpy.data.cameras.new(name + "_Cam")
    if ortho:
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(location)
    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cam_obj, col)
    return cam_obj
