"""Reusable bmesh architectural primitive builders (1 BU = 1 m, campus UV-aligned)."""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector
from core.gis_loader import ROT_RAD, uv_to_xy


def uv_point_3d(u, v, z):
    x, y = uv_to_xy(u, v)
    return Vector((x, y, z))


def add_uv_box(bm, cu, cv, su, sv, z0, z1, mat_idx=0):
    """Append an axis-aligned box in campus (u, v) coordinates to bmesh."""
    if z1 <= z0 or su <= 0 or sv <= 0:
        return
    hu, hv = su * 0.5, sv * 0.5
    p_bot = [
        uv_point_3d(cu - hu, cv - hv, z0),
        uv_point_3d(cu + hu, cv - hv, z0),
        uv_point_3d(cu + hu, cv + hv, z0),
        uv_point_3d(cu - hu, cv + hv, z0),
    ]
    p_top = [
        uv_point_3d(cu - hu, cv - hv, z1),
        uv_point_3d(cu + hu, cv - hv, z1),
        uv_point_3d(cu + hu, cv + hv, z1),
        uv_point_3d(cu - hu, cv + hv, z1),
    ]
    vb = [bm.verts.new(p) for p in p_bot]
    vt = [bm.verts.new(p) for p in p_top]
    faces = [
        bm.faces.new([vb[3], vb[2], vb[1], vb[0]]),
        bm.faces.new([vt[0], vt[1], vt[2], vt[3]]),
        bm.faces.new([vb[0], vb[1], vt[1], vt[0]]),
        bm.faces.new([vb[1], vb[2], vt[2], vt[1]]),
        bm.faces.new([vb[2], vb[3], vt[3], vt[2]]),
        bm.faces.new([vb[3], vb[0], vt[0], vt[3]]),
    ]
    for f in faces:
        f.material_index = mat_idx


def add_oriented_strut(bm, p0, p1, w_perp, w_thick, mat_idx=0):
    """Append a rectangular diagonal/vertical structural beam from 3D p0 to p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    L = axis.length
    if L < 1e-4:
        return
    axis.normalize()
    up = Vector((0, 0, 1))
    side = axis.cross(up)
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    else:
        side.normalize()
    norm = side.cross(axis).normalized()
    hw, ht = w_perp * 0.5, w_thick * 0.5
    offsets = [(-hw, -ht), (hw, -ht), (hw, ht), (-hw, ht)]
    vb = [bm.verts.new(v0 + side * ow + norm * ot) for ow, ot in offsets]
    vt = [bm.verts.new(v1 + side * ow + norm * ot) for ow, ot in offsets]
    faces = [
        bm.faces.new([vb[3], vb[2], vb[1], vb[0]]),
        bm.faces.new([vt[0], vt[1], vt[2], vt[3]]),
        bm.faces.new([vb[0], vb[1], vt[1], vt[0]]),
        bm.faces.new([vb[1], vb[2], vt[2], vt[1]]),
        bm.faces.new([vb[2], vb[3], vt[3], vt[2]]),
        bm.faces.new([vb[3], vb[0], vt[0], vt[3]]),
    ]
    for f in faces:
        f.material_index = mat_idx


def add_cylinder_uv(bm, cu, cv, radius, z0, z1, segs=16, mat_idx=0):
    """Append a vertical cylinder at (u, v) to bmesh."""
    cx, cy = uv_to_xy(cu, cv)
    vb = []
    vt = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        px = cx + radius * math.cos(a)
        py = cy + radius * math.sin(a)
        vb.append(bm.verts.new((px, py, z0)))
        vt.append(bm.verts.new((px, py, z1)))
    f_bot = bm.faces.new(list(reversed(vb)))
    f_top = bm.faces.new(vt)
    f_bot.material_index = mat_idx
    f_top.material_index = mat_idx
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new([vb[k], vb[kn], vt[kn], vt[k]])
        f.material_index = mat_idx


def add_turquoise_dome(bm, cu, cv, z_roof, radius, drum_h, mat_drum, mat_dome, mat_glass, mat_trim):
    """Build characteristic FAST Islamabad ribbed turquoise dome on windowed polygonal drum."""
    segs = 12
    cx, cy = uv_to_xy(cu, cv)
    # Base plinth ring
    add_cylinder_uv(bm, cu, cv, radius + 0.35, z_roof, z_roof + 0.45, segs=segs, mat_idx=mat_drum)
    # Drum pilasters + recessed glass panels
    z_d0 = z_roof + 0.45
    z_d1 = z_d0 + drum_h
    add_cylinder_uv(bm, cu, cv, radius - 0.15, z_d0, z_d1, segs=segs, mat_idx=mat_glass)
    for k in range(segs):
        a = ROT_RAD + 2.0 * math.pi * k / segs
        px = cx + radius * math.cos(a)
        py = cy + radius * math.sin(a)
        # vertical pilaster post
        pu = cu + (radius * math.cos(2.0 * math.pi * k / segs))
        pv = cv + (radius * math.sin(2.0 * math.pi * k / segs))
        add_uv_box(bm, pu, pv, 0.42, 0.42, z_d0, z_d1, mat_idx=mat_drum)
    # Drum cornice ring + teal collar
    add_cylinder_uv(bm, cu, cv, radius + 0.30, z_d1, z_d1 + 0.35, segs=segs, mat_idx=mat_trim)

    # Ribbed Hemisphere Dome
    z_dome0 = z_d1 + 0.35
    rings = 8
    dome_verts = []
    for r in range(rings):
        phi = (math.pi * 0.5) * r / rings
        rr = radius * 0.96 * math.cos(phi)
        zz = z_dome0 + radius * 1.02 * math.sin(phi)
        ring_v = []
        for k in range(segs):
            a = ROT_RAD + 2.0 * math.pi * k / segs
            ring_v.append(bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), zz)))
        dome_verts.append(ring_v)
    top_v = bm.verts.new((cx, cy, z_dome0 + radius * 1.04))

    for r in range(rings - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new([dome_verts[r][k], dome_verts[r][kn], dome_verts[r+1][kn], dome_verts[r+1][k]])
            f.material_index = mat_dome
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new([dome_verts[-1][k], dome_verts[-1][kn], top_v])
        f.material_index = mat_dome

    # White geometric rib strips + spire finial
    for k in range(segs):
        a = ROT_RAD + 2.0 * math.pi * k / segs
        for r in range(rings - 1):
            phi0 = (math.pi * 0.5) * r / rings
            phi1 = (math.pi * 0.5) * (r + 1) / rings
            p0 = (cx + radius * 0.98 * math.cos(phi0) * math.cos(a),
                  cy + radius * 0.98 * math.cos(phi0) * math.sin(a),
                  z_dome0 + radius * 1.03 * math.sin(phi0))
            p1 = (cx + radius * 0.98 * math.cos(phi1) * math.cos(a),
                  cy + radius * 0.98 * math.cos(phi1) * math.sin(a),
                  z_dome0 + radius * 1.03 * math.sin(phi1))
            add_oriented_strut(bm, p0, p1, 0.14, 0.10, mat_idx=mat_trim)
    add_cylinder_uv(bm, cu, cv, 0.10, z_dome0 + radius * 1.0, z_dome0 + radius * 1.0 + 1.6, segs=8, mat_idx=mat_trim)


def add_recessed_window_wall(bm, face_dir, u_center, v_center, bay_len, wall_thick, z0, z1,
                             num_bays, win_w, win_h, win_sill, mat_wall, mat_frame, mat_glass,
                             add_teal_band=False, mat_teal=0):
    """Build a segmented facade wall strip along 'u' (facing +-v) or along 'v' (facing +-u) with real window recesses."""
    total_len = num_bays * bay_len
    recess = 0.18
    for b in range(num_bays):
        offset = -total_len * 0.5 + (b + 0.5) * bay_len
        pier_w = (bay_len - win_w) * 0.5
        if face_dir in ('+v', '-v'):
            bu = u_center + offset
            bv = v_center
            sign = 1.0 if face_dir == '+v' else -1.0
            # Spandrel below & above window
            add_uv_box(bm, bu, bv, bay_len, wall_thick, z0, z0 + win_sill, mat_idx=mat_wall)
            add_uv_box(bm, bu, bv, bay_len, wall_thick, z0 + win_sill + win_h, z1, mat_idx=mat_wall)
            # Left & right piers
            if pier_w > 0.02:
                add_uv_box(bm, bu - (win_w + pier_w) * 0.5, bv, pier_w, wall_thick, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_wall)
                add_uv_box(bm, bu + (win_w + pier_w) * 0.5, bv, pier_w, wall_thick, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_wall)
            # Recessed glass & frame
            glass_v = bv + sign * (wall_thick * 0.5 - recess)
            add_uv_box(bm, bu, glass_v, win_w, 0.06, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_glass)
            # Mullion frame border + center mullion
            frame_v = bv + sign * (wall_thick * 0.5 - recess * 0.65)
            add_uv_box(bm, bu, frame_v, win_w, 0.08, z0 + win_sill, z0 + win_sill + 0.07, mat_idx=mat_frame)
            add_uv_box(bm, bu, frame_v, win_w, 0.08, z0 + win_sill + win_h - 0.07, z0 + win_sill + win_h, mat_idx=mat_frame)
            add_uv_box(bm, bu, frame_v, 0.06, 0.08, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_frame)
            if add_teal_band and pier_w > 0.02:
                zt = z0 + win_sill + win_h * 0.45
                add_uv_box(bm, bu - (win_w + pier_w) * 0.5, bv + sign * (wall_thick * 0.5 + 0.015), pier_w, 0.03, zt, zt + 0.22, mat_idx=mat_teal)
                add_uv_box(bm, bu + (win_w + pier_w) * 0.5, bv + sign * (wall_thick * 0.5 + 0.015), pier_w, 0.03, zt, zt + 0.22, mat_idx=mat_teal)
        else:
            bu = u_center
            bv = v_center + offset
            sign = 1.0 if face_dir == '+u' else -1.0
            add_uv_box(bm, bu, bv, wall_thick, bay_len, z0, z0 + win_sill, mat_idx=mat_wall)
            add_uv_box(bm, bu, bv, wall_thick, bay_len, z0 + win_sill + win_h, z1, mat_idx=mat_wall)
            if pier_w > 0.02:
                add_uv_box(bm, bu, bv - (win_w + pier_w) * 0.5, wall_thick, pier_w, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_wall)
                add_uv_box(bm, bu, bv + (win_w + pier_w) * 0.5, wall_thick, pier_w, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_wall)
            glass_u = bu + sign * (wall_thick * 0.5 - recess)
            add_uv_box(bm, glass_u, bv, 0.06, win_w, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_glass)
            frame_u = bu + sign * (wall_thick * 0.5 - recess * 0.65)
            add_uv_box(bm, frame_u, bv, 0.08, win_w, z0 + win_sill, z0 + win_sill + 0.07, mat_idx=mat_frame)
            add_uv_box(bm, frame_u, bv, 0.08, win_w, z0 + win_sill + win_h - 0.07, z0 + win_sill + win_h, mat_idx=mat_frame)
            add_uv_box(bm, frame_u, bv, 0.08, 0.06, z0 + win_sill, z0 + win_sill + win_h, mat_idx=mat_frame)
            if add_teal_band and pier_w > 0.02:
                zt = z0 + win_sill + win_h * 0.45
                add_uv_box(bm, bu + sign * (wall_thick * 0.5 + 0.015), bv - (win_w + pier_w) * 0.5, 0.03, pier_w, zt, zt + 0.22, mat_idx=mat_teal)
                add_uv_box(bm, bu + sign * (wall_thick * 0.5 + 0.015), bv + (win_w + pier_w) * 0.5, 0.03, pier_w, zt, zt + 0.22, mat_idx=mat_teal)


def add_solar_array(bm, u0, u1, v0, v1, z_roof, row_spacing, panel_depth, tilt_deg, mat_pv, mat_steel, along_u=True):
    """Populate a roof zone with tilted photovoltaic panel rows on steel mounting legs."""
    tilt = math.radians(tilt_deg)
    dz = panel_depth * math.sin(tilt)
    dh = panel_depth * math.cos(tilt)
    if along_u:
        # Rows run along u, spaced along v
        n_rows = max(1, int((v1 - v0) / row_spacing))
        for r in range(n_rows):
            vc = v0 + (r + 0.5) * (v1 - v0) / n_rows
            p_low_l = uv_point_3d(u0, vc - dh * 0.5, z_roof + 0.35)
            p_low_r = uv_point_3d(u1, vc - dh * 0.5, z_roof + 0.35)
            p_hi_r = uv_point_3d(u1, vc + dh * 0.5, z_roof + 0.35 + dz)
            p_hi_l = uv_point_3d(u0, vc + dh * 0.5, z_roof + 0.35 + dz)
            verts = [bm.verts.new(p) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            f = bm.faces.new(verts)
            f.material_index = mat_pv
            # Back support posts
            for k in range(max(2, int((u1 - u0) / 5.0))):
                uk = u0 + (u1 - u0) * k / max(1, int((u1 - u0) / 5.0) - 1)
                add_uv_box(bm, uk, vc + dh * 0.4, 0.08, 0.08, z_roof, z_roof + 0.35 + dz, mat_idx=mat_steel)
    else:
        n_rows = max(1, int((u1 - u0) / row_spacing))
        for r in range(n_rows):
            uc = u0 + (r + 0.5) * (u1 - u0) / n_rows
            p_low_l = uv_point_3d(uc - dh * 0.5, v0, z_roof + 0.35)
            p_low_r = uv_point_3d(uc - dh * 0.5, v1, z_roof + 0.35)
            p_hi_r = uv_point_3d(uc + dh * 0.5, v1, z_roof + 0.35 + dz)
            p_hi_l = uv_point_3d(uc + dh * 0.5, v0, z_roof + 0.35 + dz)
            verts = [bm.verts.new(p) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            f = bm.faces.new(verts)
            f.material_index = mat_pv
            for k in range(max(2, int((v1 - v0) / 5.0))):
                vk = v0 + (v1 - v0) * k / max(1, int((v1 - v0) / 5.0) - 1)
                add_uv_box(bm, uc + dh * 0.4, vk, 0.08, 0.08, z_roof, z_roof + 0.35 + dz, mat_idx=mat_steel)


def finalize_bmesh_object(bm, name, col, mat_list, confidence="Estimated", sources=None, notes=""):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    for m in mat_list:
        obj.data.materials.append(m)
    obj["confidence"] = confidence
    if sources:
        obj["evidence_sources"] = ", ".join(sources)
    if notes:
        obj["notes"] = notes
    return obj
