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


def add_turquoise_dome(bm, cu, cv, z_roof, radius, drum_h, mat_drum, mat_dome, mat_glass, mat_trim, cap_h=None):
    """Build characteristic FAST Islamabad ribbed turquoise dome on windowed polygonal drum."""
    segs = 12
    cx, cy = uv_to_xy(cu, cv)
    plinth_h = 0.25
    collar_h = 0.28
    eff_cap = cap_h if cap_h is not None else radius * 0.72
    # Base plinth ring
    add_cylinder_uv(bm, cu, cv, radius + 0.35, z_roof, z_roof + plinth_h, segs=segs, mat_idx=mat_drum)
    # Drum pilasters + recessed glass panels
    z_d0 = z_roof + plinth_h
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
    add_cylinder_uv(bm, cu, cv, radius + 0.30, z_d1, z_d1 + collar_h, segs=segs, mat_idx=mat_trim)

    # Ribbed Hemisphere/Cupola Dome
    z_dome0 = z_d1 + collar_h
    rings = 8
    dome_verts = []
    for r in range(rings):
        phi = (math.pi * 0.5) * r / rings
        rr = radius * 0.96 * math.cos(phi)
        zz = z_dome0 + eff_cap * math.sin(phi)
        ring_v = []
        for k in range(segs):
            a = ROT_RAD + 2.0 * math.pi * k / segs
            ring_v.append(bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), zz)))
        dome_verts.append(ring_v)
    top_v = bm.verts.new((cx, cy, z_dome0 + eff_cap * 1.02))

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
                  z_dome0 + eff_cap * 1.01 * math.sin(phi0))
            p1 = (cx + radius * 0.98 * math.cos(phi1) * math.cos(a),
                  cy + radius * 0.98 * math.cos(phi1) * math.sin(a),
                  z_dome0 + eff_cap * 1.01 * math.sin(phi1))
            add_oriented_strut(bm, p0, p1, 0.14, 0.10, mat_idx=mat_trim)
    add_cylinder_uv(bm, cu, cv, 0.09, z_dome0 + eff_cap * 0.98, z_dome0 + eff_cap * 0.98 + 1.1, segs=8, mat_idx=mat_trim)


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
            # Mullion frame border + center mullion (shortened between sill/head frames -> 0 z-fighting)
            frame_v = bv + sign * (wall_thick * 0.5 - recess * 0.65)
            add_uv_box(bm, bu, frame_v, win_w, 0.08, z0 + win_sill, z0 + win_sill + 0.07, mat_idx=mat_frame)
            add_uv_box(bm, bu, frame_v, win_w, 0.08, z0 + win_sill + win_h - 0.07, z0 + win_sill + win_h, mat_idx=mat_frame)
            add_uv_box(bm, bu, frame_v, 0.06, 0.08, z0 + win_sill + 0.07, z0 + win_sill + win_h - 0.07, mat_idx=mat_frame)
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
            add_uv_box(bm, frame_u, bv, 0.08, 0.06, z0 + win_sill + 0.07, z0 + win_sill + win_h - 0.07, mat_idx=mat_frame)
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
        # Rows run along u, spaced along v (thin solid box per row for manifold mesh QA)
        n_rows = max(1, int((v1 - v0) / row_spacing))
        for r in range(n_rows):
            vc = v0 + (r + 0.5) * (v1 - v0) / n_rows
            p_low_l = uv_point_3d(u0, vc - dh * 0.5, z_roof + 0.35)
            p_low_r = uv_point_3d(u1, vc - dh * 0.5, z_roof + 0.35)
            p_hi_r = uv_point_3d(u1, vc + dh * 0.5, z_roof + 0.35 + dz)
            p_hi_l = uv_point_3d(u0, vc + dh * 0.5, z_roof + 0.35 + dz)
            pts_t = [bm.verts.new(p) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            pts_b = [bm.verts.new((p.x, p.y, p.z - 0.05)) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            f_top = bm.faces.new(pts_t); f_top.material_index = mat_pv
            f_bot = bm.faces.new(list(reversed(pts_b))); f_bot.material_index = mat_steel
            for k in range(4):
                kn = (k + 1) % 4
                fs = bm.faces.new([pts_b[k], pts_b[kn], pts_t[kn], pts_t[k]]); fs.material_index = mat_steel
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
            pts_t = [bm.verts.new(p) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            pts_b = [bm.verts.new((p.x, p.y, p.z - 0.05)) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            f_top = bm.faces.new(pts_t); f_top.material_index = mat_pv
            f_bot = bm.faces.new(list(reversed(pts_b))); f_bot.material_index = mat_steel
            for k in range(4):
                kn = (k + 1) % 4
                fs = bm.faces.new([pts_b[k], pts_b[kn], pts_t[kn], pts_t[k]]); fs.material_index = mat_steel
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


def add_local_box(bm, ou, ov, theta_uv_rad, lu, lv, z0, z1, sx, sy, mat_idx=0):
    """Append an oriented box inside a rotated UV sub-frame anchored at (ou, ov) rotated by theta_uv_rad."""
    if z1 <= z0 or sx <= 0 or sy <= 0:
        return
    c, s = math.cos(theta_uv_rad), math.sin(theta_uv_rad)
    hx, hy = sx * 0.5, sy * 0.5
    corners_l = [
        (lu - hx, lv - hy),
        (lu + hx, lv - hy),
        (lu + hx, lv + hy),
        (lu - hx, lv + hy),
    ]
    p_bot = [uv_point_3d(ou + cx * c - cy * s, ov + cx * s + cy * c, z0) for cx, cy in corners_l]
    p_top = [uv_point_3d(ou + cx * c - cy * s, ov + cx * s + cy * c, z1) for cx, cy in corners_l]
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


def add_oriel_window_wall(bm, face_dir, u_center, v_center, bay_len, wall_thick, z0, z1,
                          num_bays, win_w, win_h, win_sill, mat_wall, mat_frame, mat_glass,
                          add_teal_band=False, mat_teal=0, oriel_proj=0.28):
    """Block A style facade with recessed piers/spandrels + bowed 3-facet projecting oriel windows."""
    add_recessed_window_wall(
        bm, face_dir, u_center, v_center, bay_len, wall_thick, z0, z1,
        num_bays, win_w, win_h, win_sill, mat_wall, mat_frame, mat_glass,
        add_teal_band=add_teal_band, mat_teal=mat_teal,
    )
    if oriel_proj <= 0.01:
        return
    total_len = num_bays * bay_len
    for b in range(num_bays):
        offset = -total_len * 0.5 + (b + 0.5) * bay_len
        wz0, wz1 = z0 + win_sill, z0 + win_sill + win_h
        if face_dir in ('+v', '-v'):
            bu, bv = u_center + offset, v_center
            sign = 1.0 if face_dir == '+v' else -1.0
            face_v = bv + sign * (wall_thick * 0.5)
            # Projecting sill & head hood
            add_uv_box(bm, bu, face_v + sign * oriel_proj * 0.5, win_w + 0.20, oriel_proj + 0.10, wz0 - 0.10, wz0 + 0.04, mat_idx=mat_wall)
            add_uv_box(bm, bu, face_v + sign * oriel_proj * 0.5, win_w + 0.20, oriel_proj + 0.10, wz1 - 0.04, wz1 + 0.10, mat_idx=mat_wall)
            # Projecting glazing bay + dark mullions
            add_uv_box(bm, bu, face_v + sign * oriel_proj * 0.45, win_w * 0.88, oriel_proj * 0.9, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_glass)
            add_uv_box(bm, bu, face_v + sign * oriel_proj * 0.92, 0.06, 0.06, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_frame)
            add_uv_box(bm, bu - win_w * 0.44, face_v + sign * oriel_proj * 0.45, 0.07, oriel_proj * 0.95, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_frame)
            add_uv_box(bm, bu + win_w * 0.44, face_v + sign * oriel_proj * 0.45, 0.07, oriel_proj * 0.95, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_frame)
        else:
            bu, bv = u_center, v_center + offset
            sign = 1.0 if face_dir == '+u' else -1.0
            face_u = bu + sign * (wall_thick * 0.5)
            add_uv_box(bm, face_u + sign * oriel_proj * 0.5, bv, oriel_proj + 0.10, win_w + 0.20, wz0 - 0.10, wz0 + 0.04, mat_idx=mat_wall)
            add_uv_box(bm, face_u + sign * oriel_proj * 0.5, bv, oriel_proj + 0.10, win_w + 0.20, wz1 - 0.04, wz1 + 0.10, mat_idx=mat_wall)
            add_uv_box(bm, face_u + sign * oriel_proj * 0.45, bv, oriel_proj * 0.9, win_w * 0.88, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_glass)
            add_uv_box(bm, face_u + sign * oriel_proj * 0.92, bv, 0.06, 0.06, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_frame)
            add_uv_box(bm, face_u + sign * oriel_proj * 0.45, bv - win_w * 0.44, oriel_proj * 0.95, 0.07, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_frame)
            add_uv_box(bm, face_u + sign * oriel_proj * 0.45, bv + win_w * 0.44, oriel_proj * 0.95, 0.07, wz0 + 0.04, wz1 - 0.04, mat_idx=mat_frame)


def add_veranda_wing_local(bm, ou, ov, theta_rad, length_x, depth_veranda, z_g0, g_h, l1_h, l2_h,
                           num_bays, mat_wall, mat_brick, mat_teal, mat_glass, mat_frame):
    """Build Block B signature courtyard wing along local +X (facing local +Y courtyard):
    - Deep (2.35m) shaded G + L1 open segmental-arch corridor verandas
    - L1 stone jali balustrade railings
    - L2 projecting dark geometric mashrabiya bays
    - Projecting roof eave fascia (no parapet burying the dome)."""
    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    bay_w = length_x / num_bays
    # Back inner corridor wall with punched classroom windows/doors
    add_local_box(bm, ou, ov, theta_rad, 0.0, -depth_veranda - 0.35, z_g0, z_l2, length_x, 0.70, mat_idx=mat_wall)
    for b in range(num_bays):
        bx = -length_x * 0.5 + (b + 0.5) * bay_w
        # Corridor dark interior glass windows on G & L1 back wall
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda + 0.04, z_g0 + 0.25, z_g1 - 0.6, bay_w * 0.48, 0.12, mat_idx=mat_glass)
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda + 0.04, z_g1 + 0.9, z_l1 - 0.6, bay_w * 0.48, 0.12, mat_idx=mat_glass)
        # Floor slabs spanning veranda
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda * 0.5, z_g1 - 0.25, z_g1 + 0.05, bay_w + 0.05, depth_veranda + 0.4, mat_idx=mat_wall)
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda * 0.5, z_l1 - 0.25, z_l1 + 0.05, bay_w + 0.05, depth_veranda + 0.4, mat_idx=mat_wall)
        # Front pier column + L0/L1 shallow segmental arch lintel + teal band
        pier_w = max(0.75, bay_w * 0.20)
        arch_w = bay_w - pier_w
        if b == 0:
            add_local_box(bm, ou, ov, theta_rad, bx - bay_w * 0.5 + pier_w * 0.25, 0.0, z_g0, z_l2, pier_w * 0.5, 0.70, mat_idx=mat_wall)
        add_local_box(bm, ou, ov, theta_rad, bx + bay_w * 0.5 - pier_w * 0.25, 0.0, z_g0, z_l2, pier_w * 0.5, 0.70, mat_idx=mat_wall)
        # Segmental arch spandrels on G and L1
        add_local_box(bm, ou, ov, theta_rad, bx, 0.0, z_g1 - 0.85, z_g1 + 0.05, arch_w + 0.2, 0.65, mat_idx=mat_wall)
        add_local_box(bm, ou, ov, theta_rad, bx, 0.0, z_l1 - 0.85, z_l1 + 0.05, arch_w + 0.2, 0.65, mat_idx=mat_wall)
        # Angled arch haunches (left & right corners of segmental arch)
        for sx in (-1.0, 1.0):
            add_local_box(bm, ou, ov, theta_rad, bx + sx * (arch_w * 0.36), 0.0, z_g1 - 1.25, z_g1 - 0.80, arch_w * 0.28, 0.62, mat_idx=mat_wall)
            add_local_box(bm, ou, ov, theta_rad, bx + sx * (arch_w * 0.36), 0.0, z_l1 - 1.25, z_l1 - 0.80, arch_w * 0.28, 0.62, mat_idx=mat_wall)
        # Teal stripe on piers at G & L1 mid-height
        add_local_box(bm, ou, ov, theta_rad, bx + bay_w * 0.5 - pier_w * 0.25, 0.36, z_g0 + g_h * 0.55, z_g0 + g_h * 0.55 + 0.16, pier_w * 0.55, 0.04, mat_idx=mat_teal)
        add_local_box(bm, ou, ov, theta_rad, bx + bay_w * 0.5 - pier_w * 0.25, 0.36, z_g1 + l1_h * 0.55, z_g1 + l1_h * 0.55 + 0.16, pier_w * 0.55, 0.04, mat_idx=mat_teal)
        # L1 jali balustrade railing panel
        add_local_box(bm, ou, ov, theta_rad, bx, 0.10, z_g1 + 0.05, z_g1 + 1.05, arch_w + 0.1, 0.18, mat_idx=mat_brick)
        add_local_box(bm, ou, ov, theta_rad, bx, 0.10, z_g1 + 1.05, z_g1 + 1.15, arch_w + 0.15, 0.24, mat_idx=mat_wall)
        # L2 solid spandrel + dark recessed window + open-frame projecting mashrabiya grille (zero giant opaque slab!)
        add_local_box(bm, ou, ov, theta_rad, bx, 0.0, z_l1, z_l1 + 0.85, bay_w + 0.05, 0.68, mat_idx=mat_wall)
        add_local_box(bm, ou, ov, theta_rad, bx, 0.0, z_l2 - 0.70, z_l2, bay_w + 0.05, 0.68, mat_idx=mat_wall)
        mw = arch_w * (0.95 if (b in (1, 2) and num_bays >= 4) else 0.76)
        add_local_box(bm, ou, ov, theta_rad, bx, -0.02, z_l1 + 0.85, z_l2 - 0.70, mw, 0.14, mat_idx=mat_glass)
        # Perimeter dark frame & 3 fine lattice mullions proud of glass so window glass reads crystal-dark!
        m_z0, m_z1 = z_l1 + 0.82, z_l2 - 0.67
        add_local_box(bm, ou, ov, theta_rad, bx, 0.22, m_z0, m_z0 + 0.08, mw + 0.14, 0.30, mat_idx=mat_frame)
        add_local_box(bm, ou, ov, theta_rad, bx, 0.22, m_z1 - 0.08, m_z1, mw + 0.14, 0.30, mat_idx=mat_frame)
        for mx_f in (-mw * 0.5, 0.0, mw * 0.5):
            add_local_box(bm, ou, ov, theta_rad, bx + mx_f, 0.22, m_z0, m_z1, 0.08, 0.30, mat_idx=mat_frame)
        add_local_box(bm, ou, ov, theta_rad, bx, 0.28, (m_z0 + m_z1) * 0.5 - 0.03, (m_z0 + m_z1) * 0.5 + 0.03, mw + 0.06, 0.06, mat_idx=mat_frame)
    # Continuous projecting L2 roof eave overhang
    add_local_box(bm, ou, ov, theta_rad, 0.0, 0.25, z_l2 - 0.05, z_l2 + 0.65, length_x + 0.4, 1.45, mat_idx=mat_wall)


def _uv_face_axes(face_dir):
    """Return ((tu, tv), (nu, nv)) unit along-wall tangent and outward normal in campus UV space."""
    axes = {
        "+u": ((0.0, 1.0), (1.0, 0.0)),
        "-u": ((0.0, -1.0), (-1.0, 0.0)),
        "+v": ((-1.0, 0.0), (0.0, 1.0)),
        "-v": ((1.0, 0.0), (0.0, -1.0)),
    }
    if face_dir not in axes:
        raise ValueError(f"Unsupported face_dir: {face_dir}")
    return axes[face_dir]


def _uv_to_world_box_center(face_dir, u_base, v_base, along_off, out_off):
    """Offset (u_base, v_base) along tangent and outward face normal."""
    (tu, tv), (nu, nv) = _uv_face_axes(face_dir)
    return (
        u_base + along_off * tu + out_off * nu,
        v_base + along_off * tv + out_off * nv,
    )


def _add_face_oriented_box(bm, face_dir, u_base, v_base, along_off, out_off,
                           s_along, s_out, z0, z1, mat_idx=0):
    """Add an axis-aligned UV box sized by (along-wall, outward-normal) regardless of face_dir."""
    cu, cv = _uv_to_world_box_center(face_dir, u_base, v_base, along_off, out_off)
    if face_dir in ("+u", "-u"):
        su, sv = s_out, s_along
    else:
        su, sv = s_along, s_out
    add_uv_box(bm, cu, cv, su, sv, z0, z1, mat_idx=mat_idx)


def add_prism_uv(bm, uv_pts, z0, z1, mat_idx=0):
    """Create a manifold extruded prism over clean 2D polygon uv_pts between z0 and z1."""
    if z1 <= z0 + 1e-4 or len(uv_pts) < 3:
        return
    clean = []
    for u, v in uv_pts:
        if not clean or math.hypot(u - clean[-1][0], v - clean[-1][1]) > 1e-4:
            clean.append((float(u), float(v)))
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 1e-4:
        clean.pop()
    if len(clean) < 3:
        return
    # Ensure CCW winding in UV space for consistent normals
    area2 = sum(clean[i][0] * clean[(i + 1) % len(clean)][1] - clean[(i + 1) % len(clean)][0] * clean[i][1]
                for i in range(len(clean)))
    if abs(area2) < 1e-6:
        return
    if area2 < 0:
        clean = list(reversed(clean))
    n = len(clean)
    bot_v = [bm.verts.new(uv_point_3d(u, v, z0)) for u, v in clean]
    top_v = [bm.verts.new(uv_point_3d(u, v, z1)) for u, v in clean]
    f_bot = bm.faces.new(list(reversed(bot_v)))
    f_bot.material_index = mat_idx
    f_top = bm.faces.new(top_v)
    f_top.material_index = mat_idx
    for i in range(n):
        j = (i + 1) % n
        f_side = bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]])
        f_side.material_index = mat_idx


def _trap_uv_pts(face_dir, u_wall, v_wall, along_off, out_base, proj, w_base, angle_frac):
    """Compute 4-corner trapezoid vertices extending from out_base by proj along face_dir."""
    (tu, tv), (nu, nv) = _uv_face_axes(face_dir)
    hw0 = 0.5 * w_base
    hw1 = 0.5 * w_base * max(0.25, 1.0 - 2.0 * angle_frac)
    cu = u_wall + along_off * tu + out_base * nu
    cv = v_wall + along_off * tv + out_base * nv
    return [
        (cu - hw0 * tu, cv - hw0 * tv),
        (cu + hw0 * tu, cv + hw0 * tv),
        (cu + hw1 * tu + proj * nu, cv + hw1 * tv + proj * nv),
        (cu - hw1 * tu + proj * nu, cv - hw1 * tv + proj * nv),
    ]


def add_trapezoidal_oriel_wall(bm, face_dir, u_wall, v_wall, bay_len, wall_thick, z0, z1,
                               num_bays, win_w, win_h, win_sill,
                               mat_wall, mat_frame, mat_glass,
                               add_teal_band=False, mat_teal=0,
                               oriel_proj=0.28, angle_frac=0.22,
                               center_sash_splits=2):
    """Block A 3-facet trapezoidal bowed oriel bays with real sill/head projections & recessed piers.

    (u_wall, v_wall) lies on the outer masonry plane centered across num_bays * bay_len.
    """
    total_len = num_bays * bay_len
    start = -0.5 * total_len + 0.5 * bay_len
    wz0 = z0 + win_sill
    wz1 = wz0 + win_h
    pier_w = max(0.18, bay_len - win_w)

    # Recessed solid backing behind the windows + end piers
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick,
                           total_len, wall_thick, z0, wz0, mat_wall)
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick,
                           total_len, wall_thick, wz1, z1, mat_wall)
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick - 0.06,
                           total_len, wall_thick - 0.12, wz0, wz1, mat_wall)

    if add_teal_band:
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, 0.02,
                               total_len + 0.06, 0.08, z1 - 0.18, z1 - 0.02, mat_teal)

    # Full-height piers between bays (recessed plane so bays pop cleanly)
    for idx in range(num_bays + 1):
        p_off = -0.5 * total_len + idx * bay_len
        pw = pier_w * (0.5 if idx in (0, num_bays) else 1.0)
        shift = (0.25 * pier_w if idx == 0 else (-0.25 * pier_w if idx == num_bays else 0.0))
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, p_off + shift, -0.5 * wall_thick,
                               pw, wall_thick, wz0 - 0.01, wz1 + 0.01, mat_wall)

    # Bowed 3-facet trapezoidal projecting oriel per bay
    (tu, tv), (nu, nv) = _uv_face_axes(face_dir)
    for i in range(num_bays):
        off = start + i * bay_len
        # Projecting stone sill apron & upper head cornice hood
        sill_pts = _trap_uv_pts(face_dir, u_wall, v_wall, off, -0.02, oriel_proj + 0.05, win_w + 0.08, angle_frac)
        add_prism_uv(bm, sill_pts, wz0 - 0.14, wz0, mat_wall)
        hood_pts = _trap_uv_pts(face_dir, u_wall, v_wall, off, -0.02, oriel_proj + 0.06, win_w + 0.08, angle_frac)
        add_prism_uv(bm, hood_pts, wz1, wz1 + 0.14, mat_wall)

        # Dark glazed trapezoidal core slightly inset inside frame
        glass_pts = _trap_uv_pts(face_dir, u_wall, v_wall, off, -0.04, oriel_proj - 0.02, win_w - 0.10, angle_frac)
        add_prism_uv(bm, glass_pts, wz0 + 0.02, wz1 - 0.02, mat_glass)

        # Horizontal transom bar & top/bottom frame rims (proud of glass by 0.03 m)
        frame_pts = _trap_uv_pts(face_dir, u_wall, v_wall, off, -0.02, oriel_proj + 0.01, win_w - 0.02, angle_frac)
        add_prism_uv(bm, frame_pts, wz0, wz0 + 0.06, mat_frame)
        add_prism_uv(bm, frame_pts, wz1 - 0.06, wz1, mat_frame)
        mid_z = wz0 + 0.62 * win_h
        add_prism_uv(bm, frame_pts, mid_z - 0.03, mid_z + 0.03, mat_frame)

        # Vertical mullions at trapezoid corners and central sash splits
        p_bl, p_br, p_fr, p_fl = frame_pts
        for pu, pv in (p_bl, p_br, p_fr, p_fl):
            add_uv_box(bm, pu, pv, 0.065, 0.065, wz0, wz1, mat_idx=mat_frame)
        front_w = win_w * max(0.25, 1.0 - 2.0 * angle_frac)
        for s in range(1, center_sash_splits):
            frac = s / float(center_sash_splits)
            mu = p_fl[0] * (1.0 - frac) + p_fr[0] * frac
            mv = p_fl[1] * (1.0 - frac) + p_fr[1] * frac
            add_uv_box(bm, mu, mv, 0.055 if front_w > 1.2 else 0.045, 0.055 if front_w > 1.2 else 0.045,
                       wz0, wz1, mat_idx=mat_frame)


def add_projecting_box_window_wall(bm, face_dir, u_wall, v_wall, bay_len, wall_thick, z0, z1,
                                   num_bays, win_w, win_h, win_sill,
                                   mat_wall, mat_frame, mat_glass,
                                   proj=0.22, bay_win_widths=None, panes_per_bay=None):
    """Upper-floor rectangular projecting window bays (e.g. Block A L3 overhanging box bays)."""
    total_len = num_bays * bay_len
    start = -0.5 * total_len + 0.5 * bay_len
    wz0 = z0 + win_sill
    wz1 = wz0 + win_h

    # Base continuous wall behind & around bays
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick,
                           total_len, wall_thick, z0, wz0, mat_wall)
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick,
                           total_len, wall_thick, wz1, z1, mat_wall)
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick - 0.04,
                           total_len, wall_thick - 0.08, wz0, wz1, mat_wall)

    for i in range(num_bays):
        off = start + i * bay_len
        ww = bay_win_widths[i] if (bay_win_widths and i < len(bay_win_widths)) else win_w
        n_panes = panes_per_bay[i] if (panes_per_bay and i < len(panes_per_bay)) else (3 if ww >= 2.3 else 2)
        pier_each = max(0.18, 0.5 * (bay_len - ww))
        for side_s in (-1.0, 1.0):
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall,
                                   off + side_s * (0.5 * ww + 0.5 * pier_each), -0.5 * wall_thick,
                                   pier_each + 0.02, wall_thick, wz0, wz1, mat_wall)
        # Projecting stone sill + head frame + recessed glass + mullions
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, 0.5 * (proj + 0.05) - 0.02,
                               ww + 0.14, proj + 0.07, wz0 - 0.12, wz0, mat_wall)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, 0.5 * (proj + 0.04) - 0.02,
                               ww + 0.12, proj + 0.06, wz1, wz1 + 0.12, mat_wall)
        # Outer cheek jambs & frame surround
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off - 0.5 * ww + 0.03, 0.5 * proj - 0.02,
                               0.08, proj + 0.02, wz0, wz1, mat_frame)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off + 0.5 * ww - 0.03, 0.5 * proj - 0.02,
                               0.08, proj + 0.02, wz0, wz1, mat_frame)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, 0.5 * proj - 0.02,
                               ww, proj + 0.02, wz0, wz0 + 0.06, mat_frame)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, 0.5 * proj - 0.02,
                               ww, proj + 0.02, wz1 - 0.06, wz1, mat_frame)
        # Glass pane & vertical/transom mullions
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, 0.5 * (proj - 0.05),
                               ww - 0.12, proj - 0.03, wz0 + 0.04, wz1 - 0.04, mat_glass)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, proj - 0.01,
                               ww - 0.06, 0.05, wz0 + 0.62 * win_h - 0.025, wz0 + 0.62 * win_h + 0.025, mat_frame)
        for s in range(1, n_panes):
            mx = -0.5 * ww + (s / float(n_panes)) * ww
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off + mx, proj - 0.01,
                                   0.055, 0.055, wz0 + 0.03, wz1 - 0.03, mat_frame)


def add_arched_arcade_wall(bm, face_dir, u_wall, v_wall, bay_len, wall_thick, corridor_depth,
                           z0, z1, num_bays, arch_w, spring_h, crown_h,
                           mat_wall, mat_brick, mat_frame, mat_glass,
                           open_bays=None, seg_steps=8):
    """Segmental-arch ground-floor arcade: open 2m shaded corridor on open_bays, recessed masonry + windows elsewhere."""
    total_len = num_bays * bay_len
    start = -0.5 * total_len + 0.5 * bay_len
    open_set = set(open_bays) if open_bays is not None else set()
    z_spring = z0 + spring_h
    z_crown = z0 + crown_h
    rise = max(0.08, crown_h - spring_h)
    half_aw = 0.5 * arch_w
    (tu, tv), (nu, nv) = _uv_face_axes(face_dir)

    # Continuous spandrel beam above arch crown up to L1 slab
    _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -0.5 * wall_thick,
                           total_len, wall_thick, z_crown, z1, mat_wall)
    # Continuous ceiling & walk floor inside open corridor if any bays are open
    if open_set:
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -wall_thick - 0.5 * corridor_depth,
                               total_len, corridor_depth + 0.1, z0, z0 + 0.14, mat_wall)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, 0.0, -wall_thick - 0.5 * corridor_depth,
                               total_len, corridor_depth + 0.1, z1 - 0.18, z1, mat_wall)

    for i in range(num_bays):
        off = start + i * bay_len
        pier_each = max(0.22, 0.5 * (bay_len - arch_w))
        # Flanking full-height stone piers
        for sgn in (-1.0, 1.0):
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall,
                                   off + sgn * (half_aw + 0.5 * pier_each), -0.5 * wall_thick,
                                   pier_each + 0.02, wall_thick, z0, z_crown + 0.02, mat_wall)
        # Segmental arch spandrel segments from z_arch(x) up to z_crown
        seg_w = arch_w / float(seg_steps)
        for k in range(seg_steps):
            t0 = -1.0 + 2.0 * (k / float(seg_steps))
            t1 = -1.0 + 2.0 * ((k + 1) / float(seg_steps))
            t_mid = 0.5 * (t0 + t1)
            # Elliptical/parabolic arch profile matching Block A's shallow flat-segmental arches
            z_low = z_spring + rise * max(0.0, 1.0 - t_mid * t_mid)
            seg_off = off + t_mid * half_aw
            if z_crown > z_low + 0.02:
                _add_face_oriented_box(bm, face_dir, u_wall, v_wall, seg_off, -0.5 * wall_thick,
                                       seg_w + 0.02, wall_thick, z_low, z_crown + 0.02, mat_wall)
            # Brick header arch ring along underside of segmental curve
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, seg_off, -0.10,
                                   seg_w + 0.02, 0.24, z_low - 0.02, min(z_crown, z_low + 0.16), mat_brick)

        if i in open_set:
            # Open corridor: inner back wall recessed by wall_thick + corridor_depth with dark classroom glazing
            inner_out = -(wall_thick + corridor_depth)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, inner_out - 0.20,
                                   bay_len + 0.02, 0.40, z0, z1, mat_wall)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, inner_out + 0.02,
                                   1.85, 0.08, z0 + 0.90, z0 + 3.00, mat_glass)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, inner_out + 0.05,
                                   1.95, 0.05, z0 + 0.88, z0 + 3.04, mat_frame)
            # Low peach-brick dado step / base trim on pier plinths
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.5 * wall_thick,
                                   bay_len, wall_thick + 0.06, z0, z0 + 0.18, mat_brick)
        else:
            # Enclosed North wing / bay: recessed masonry infill wall + dark rectangular multi-pane window
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.55,
                                   arch_w + 0.06, 0.42, z0, z_crown + 0.02, mat_wall)
            wz0, wz1 = z0 + 0.92, z0 + 3.02
            ww = min(arch_w - 0.24, 2.05)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.28,
                                   ww + 0.10, 0.10, wz0 - 0.10, wz0, mat_wall)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.32,
                                   ww, 0.08, wz0, wz1, mat_glass)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.26,
                                   ww + 0.06, 0.06, wz0, wz0 + 0.05, mat_frame)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.26,
                                   ww + 0.06, 0.06, wz1 - 0.05, wz1, mat_frame)
            for mx in (-0.5 * ww, 0.0, 0.5 * ww):
                _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off + mx, -0.26,
                                       0.055, 0.06, wz0, wz1, mat_frame)
            _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, -0.26,
                                   ww, 0.05, wz0 + 1.32, wz0 + 1.38, mat_frame)


def add_corbel_brackets(bm, face_dir, u_wall, v_wall, along_offsets, out_base, out_proj, z_top, h_corbel, w_corbel, mat_idx=0):
    """Add stepped stone corbel brackets under projecting L3 cornices / Pavilion overhang."""
    for off in along_offsets:
        # Upper wider half + lower narrower bracket tongue for realistic corbel silhouette
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, out_base + 0.5 * out_proj,
                               w_corbel, out_proj, z_top - 0.5 * h_corbel, z_top, mat_idx)
        _add_face_oriented_box(bm, face_dir, u_wall, v_wall, off, out_base + 0.30 * out_proj,
                               w_corbel * 0.85, 0.60 * out_proj, z_top - h_corbel, z_top - 0.5 * h_corbel, mat_idx)


def add_block_a_dome(bm, cu, cv, z_roof, radius=3.70, drum_h=2.45, cap_h=2.65,
                     mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=8):
    """Calibrated Block A faceted 12-sided windowed drum + turquoise diamond-lozenge dome & spire."""
    segs = 12
    # Stepped square/octagonal base plinth & circular drum ring
    add_uv_box(bm, cu, cv, radius * 2.18, radius * 2.18, z_roof - 0.15, z_roof + 0.38, mat_idx=mat_drum)
    add_cylinder_uv(bm, cu, cv, radius + 0.24, z_roof + 0.35, z_roof + 0.62, segs=segs, mat_idx=mat_drum)
    # 12-sided drum wall + projecting upper cornice ring
    add_cylinder_uv(bm, cu, cv, radius, z_roof + 0.60, z_roof + drum_h, segs=segs, mat_idx=mat_drum)
    add_cylinder_uv(bm, cu, cv, radius + 0.26, z_roof + drum_h - 0.24, z_roof + drum_h + 0.08, segs=segs, mat_idx=mat_drum)

    # 12 dark-glazed vertical drum windows with white pier mullions between them (seated cleanly inside 12-gon apothem)
    r_apothem = radius * math.cos(math.pi / float(segs))
    wz0 = z_roof + 0.78
    wz1 = z_roof + drum_h - 0.34
    for i in range(segs):
        ang = (i + 0.5) * (2.0 * math.pi / segs)
        ang_next = (i + 1) * (2.0 * math.pi / segs)
        wu = cu + (r_apothem - 0.02) * math.cos(ang)
        wv = cv + (r_apothem - 0.02) * math.sin(ang)
        add_local_box(bm, wu, wv, ang, 0.0, 0.0, wz0, wz1, 0.24, radius * 0.28, mat_idx=mat_glass)
        pu = cu + (radius - 0.04) * math.cos(ang_next)
        pv = cv + (radius - 0.04) * math.sin(ang_next)
        add_local_box(bm, pu, pv, ang_next, 0.0, 0.0, z_roof + 0.58, z_roof + drum_h - 0.18, 0.24, 0.18, mat_idx=mat_drum)

    # Turquoise cupola dome (smooth 24-gon lathe)
    dome_segs = 24
    rings = 10
    z_base = z_roof + drum_h + 0.06
    ring_verts = []
    for r_i in range(rings + 1):
        t = r_i / float(rings)
        phi = t * (0.5 * math.pi)
        rr = max(0.08, radius * 0.96 * math.cos(phi) * (1.0 - 0.04 * t))
        zz = z_base + cap_h * math.sin(phi)
        row = []
        for s_i in range(dome_segs):
            th = (s_i / float(dome_segs)) * 2.0 * math.pi
            row.append(bm.verts.new(uv_point_3d(cu + rr * math.cos(th), cv + rr * math.sin(th), zz)))
        ring_verts.append(row)
    for r_i in range(rings):
        for s_i in range(dome_segs):
            s_n = (s_i + 1) % dome_segs
            f = bm.faces.new([ring_verts[r_i][s_i], ring_verts[r_i][s_n],
                              ring_verts[r_i + 1][s_n], ring_verts[r_i + 1][s_i]])
            f.material_index = mat_dome
    f_cap = bm.faces.new(ring_verts[-1])
    f_cap.material_index = mat_dome

    # White diamond lozenge / meridian rib pattern cues across lower/mid dome tiers
    for k in range(12):
        th = (k / 12.0) * 2.0 * math.pi
        for tier_a, tier_b, dth in ((0.12, 0.36, 0.24), (0.36, 0.60, 0.22)):
            p0 = uv_point_3d(
                cu + (radius * 0.98 * math.cos(tier_a * 0.5 * math.pi)) * math.cos(th),
                cv + (radius * 0.98 * math.cos(tier_a * 0.5 * math.pi)) * math.sin(th),
                z_base + cap_h * math.sin(tier_a * 0.5 * math.pi),
            )
            p1 = uv_point_3d(
                cu + (radius * 0.98 * math.cos(tier_b * 0.5 * math.pi)) * math.cos(th + dth),
                cv + (radius * 0.98 * math.cos(tier_b * 0.5 * math.pi)) * math.sin(th + dth),
                z_base + cap_h * math.sin(tier_b * 0.5 * math.pi),
            )
            add_oriented_strut(bm, p0, p1, 0.055, 0.055, mat_idx=mat_trim)
            p2 = uv_point_3d(
                cu + (radius * 0.98 * math.cos(tier_b * 0.5 * math.pi)) * math.cos(th - dth),
                cv + (radius * 0.98 * math.cos(tier_b * 0.5 * math.pi)) * math.sin(th - dth),
                z_base + cap_h * math.sin(tier_b * 0.5 * math.pi),
            )
            add_oriented_strut(bm, p0, p2, 0.055, 0.055, mat_idx=mat_trim)

    # Top lantern boss & spire finial
    z_apex = z_base + cap_h
    add_cylinder_uv(bm, cu, cv, 0.34, z_apex - 0.12, z_apex + 0.18, segs=12, mat_idx=mat_trim)
    add_cylinder_uv(bm, cu, cv, 0.05, z_apex + 0.16, z_apex + 1.05, segs=8, mat_idx=mat_trim)


def _local_uv_pt(ou, ov, theta_rad, lu, lv, z):
    """Transform local (lu, lv, z) around (ou, ov, theta_rad) into world 3D Vector."""
    c, s = math.cos(theta_rad), math.sin(theta_rad)
    return uv_point_3d(ou + lu * c - lv * s, ov + lu * s + lv * c, z)


def _sweep_quad_ribbon(bm, sections, mat_idx=0):
    """Create a watertight closed manifold swept beam/slab from consecutive 4-point cross sections."""
    if len(sections) < 2:
        return
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    # End caps
    f_start = bm.faces.new(list(reversed(rings[0])))
    f_start.material_index = mat_idx
    f_end = bm.faces.new(rings[-1])
    f_end.material_index = mat_idx
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
            f.material_index = mat_idx


def add_helical_stair_ribbon(bm, ou, ov, theta_rad, z0, z1, r_in, r_out,
                             ang_start, ang_end, steps=20, slab_t=0.34,
                             mat_conc=0, mat_tread=8, mat_rail=4):
    """Build a continuous smooth-soffit cantilevered helical stair flight with integrated steps and balusters.

    Every tread and baluster overlaps cleanly into the swept helical slab so zero floating parts occur.
    """
    sections = []
    outer_rail_pts = []
    inner_rail_pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        ang = ang_start + t * (ang_end - ang_start)
        zz = z0 + t * (z1 - z0)
        ca, sa = math.cos(ang), math.sin(ang)
        # 4 corners of radial cross section (CCW looking forward along flight)
        p_in_b = _local_uv_pt(ou, ov, theta_rad, r_in * ca, r_in * sa, zz - slab_t)
        p_out_b = _local_uv_pt(ou, ov, theta_rad, r_out * ca, r_out * sa, zz - slab_t)
        p_out_t = _local_uv_pt(ou, ov, theta_rad, r_out * ca, r_out * sa, zz)
        p_in_t = _local_uv_pt(ou, ov, theta_rad, r_in * ca, r_in * sa, zz)
        sections.append([p_in_b, p_out_b, p_out_t, p_in_t])

        # Handrail curve samples (6cm inside slab rim, matching radial balusters)
        r_or = r_out - 0.06
        r_ir = r_in + 0.06
        outer_rail_pts.append(_local_uv_pt(ou, ov, theta_rad, r_or * ca, r_or * sa, zz + 0.96))
        inner_rail_pts.append(_local_uv_pt(ou, ov, theta_rad, r_ir * ca, r_ir * sa, zz + 0.96))

    _sweep_quad_ribbon(bm, sections, mat_idx=mat_conc)

    # Marble step treads & vertical balusters anchored directly into the continuous slab
    d_ang = (ang_end - ang_start) / float(steps)
    dz_step = (z1 - z0) / float(steps)
    for i in range(steps):
        ang_mid = ang_start + (i + 0.5) * d_ang
        zz_top = z0 + (i + 1) * dz_step
        r_mid = 0.5 * (r_in + r_out)
        rad_w = (r_out - r_in) - 0.14
        tread_d = max(0.28, r_mid * abs(d_ang) * 1.12)
        lu_m = r_mid * math.cos(ang_mid)
        lv_m = r_mid * math.sin(ang_mid)
        # Orient step box radially via combined angle
        c_t, s_t = math.cos(theta_rad), math.sin(theta_rad)
        cu_s = ou + lu_m * c_t - lv_m * s_t
        cv_s = ov + lu_m * s_t + lv_m * c_t
        add_local_box(bm, cu_s, cv_s, theta_rad + ang_mid, 0.0, 0.0,
                      zz_top - dz_step - 0.18, zz_top + 0.02, rad_w, tread_d, mat_idx=mat_tread)

        # Vertical balusters oriented radially 6cm inside slab rims (never coplanar with slab chords)
        ca_m, sa_m = math.cos(ang_mid), math.sin(ang_mid)
        c_t, s_t = math.cos(theta_rad), math.sin(theta_rad)
        for rr_b in (r_out - 0.06, r_in + 0.06):
            bu_l = rr_b * ca_m
            bv_l = rr_b * sa_m
            cu_b = ou + bu_l * c_t - bv_l * s_t
            cv_b = ov + bu_l * s_t + bv_l * c_t
            add_local_box(bm, cu_b, cv_b, theta_rad + ang_mid, 0.0, 0.0,
                          zz_top - dz_step - 0.16, zz_top + 0.96, 0.042, 0.042, mat_idx=mat_rail)

    # Continuous swept handrails (inner & outer)
    for pts_rail in (outer_rail_pts, inner_rail_pts):
        rail_secs = []
        hw, hh = 0.048, 0.040
        for idx, p in enumerate(pts_rail):
            p_prev = pts_rail[max(0, idx - 1)]
            p_next = pts_rail[min(len(pts_rail) - 1, idx + 1)]
            tang = p_next - p_prev
            if tang.length < 1e-4:
                tang = Vector((1.0, 0.0, 0.0))
            else:
                tang.normalize()
            side = tang.cross(Vector((0.0, 0.0, 1.0)))
            if side.length < 1e-4:
                side = Vector((1.0, 0.0, 0.0))
            else:
                side.normalize()
            up_v = side.cross(tang).normalized()
            rail_secs.append([
                p - side * hw - up_v * hh,
                p + side * hw - up_v * hh,
                p + side * hw + up_v * hh,
                p - side * hw + up_v * hh,
            ])
        _sweep_quad_ribbon(bm, rail_secs, mat_idx=mat_rail)


def add_segmental_arch_veranda_bay(bm, ou, ov, theta_rad, bx, bay_w, depth_veranda,
                                    z_g0, g_h, l1_h, l2_h, is_wide_center=False,
                                    mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4,
                                    add_left_pier=False, seg_steps=16):
    """Build one clean Block B courtyard veranda bay (G + L1 smooth segmental arches, L1 jali, L2 mashrabiya).

    Uses continuous polygonal arch spandrels & inset joints so adjacent bays never coplanar z-fight.
    """
    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    pier_w = 0.78
    arch_w = bay_w - pier_w
    half_aw = 0.5 * arch_w
    wall_t = 0.68
    g = 0.008  # 8mm expansion gap between adjacent bay slabs/walls prevents z-fighting & back-to-back

    # Inner back classroom wall & recessed corridor glazing (embedded 5cm into wall -> 0 floating islands)
    add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda - 0.36, z_g0 + 0.02, z_l2 - 0.04, bay_w - g, 0.70, mat_idx=mat_wall)
    if is_wide_center:
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda - 0.02, z_g0 + 0.06, z_g1 - 0.65, bay_w * 0.58, 0.12, mat_idx=mat_glass)
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda + 0.02, z_g0 + 0.04, z_g1 - 0.62, bay_w * 0.60, 0.06, mat_idx=mat_frame)
        for m_x in (-bay_w * 0.14, 0.0, bay_w * 0.14):
            add_local_box(bm, ou, ov, theta_rad, bx + m_x, -depth_veranda + 0.04, z_g0 + 0.07, z_g1 - 0.66, 0.07, 0.04, mat_idx=mat_frame)
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda - 0.02, z_g1 + 0.06, z_l1 - 0.55, bay_w * 0.58, 0.12, mat_idx=mat_glass)
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda + 0.02, z_g1 + 0.04, z_l1 - 0.52, bay_w * 0.60, 0.06, mat_idx=mat_frame)
        for m_x in (-bay_w * 0.14, 0.0, bay_w * 0.14):
            add_local_box(bm, ou, ov, theta_rad, bx + m_x, -depth_veranda + 0.04, z_g1 + 0.07, z_l1 - 0.56, 0.07, 0.04, mat_idx=mat_frame)
    else:
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda - 0.02, z_g0 + 0.90, z_g1 - 0.85, min(2.0, bay_w * 0.45), 0.12, mat_idx=mat_glass)
        add_local_box(bm, ou, ov, theta_rad, bx, -depth_veranda - 0.02, z_g1 + 0.95, z_l1 - 0.80, min(2.0, bay_w * 0.45), 0.12, mat_idx=mat_glass)

    # Corridor floor/ceiling slabs clear of front wall & back wall (non-overlapping)
    add_local_box(bm, ou, ov, theta_rad, bx, -0.5 * depth_veranda + 0.18, z_g1 - 0.24, z_g1 + 0.04, bay_w - g, depth_veranda - 0.38, mat_idx=mat_wall)
    add_local_box(bm, ou, ov, theta_rad, bx, -0.5 * depth_veranda + 0.18, z_l1 - 0.24, z_l1 + 0.04, bay_w - g, depth_veranda - 0.38, mat_idx=mat_wall)
    # Molded projecting L1-to-L2 horizontal cornice ledge proud of front wall
    add_local_box(bm, ou, ov, theta_rad, bx, 0.42, z_l1 - 0.14, z_l1 + 0.04, bay_w - g, 0.16, mat_idx=mat_wall)

    # Full-height front piers (only left edge on bay 0, right edge on every bay -> zero overlap!)
    pier_xs = [bx + 0.5 * bay_w]
    if add_left_pier:
        pier_xs.insert(0, bx - 0.5 * bay_w)
    for px in pier_xs:
        add_local_box(bm, ou, ov, theta_rad, px, 0.0, z_g0 - 0.04, z_l2 - 0.04, pier_w, wall_t, mat_idx=mat_wall)
        add_local_box(bm, ou, ov, theta_rad, px, 0.05, z_g0 - 0.02, z_g0 + 0.48, pier_w + 0.08, wall_t + 0.04, mat_idx=mat_wall)
        add_local_box(bm, ou, ov, theta_rad, px, 0.0, z_g0 + 1.85, z_g0 + 2.02, pier_w + 0.06, wall_t + 0.06, mat_idx=mat_teal)
        add_local_box(bm, ou, ov, theta_rad, px, 0.0, z_g1 + 2.05, z_g1 + 2.22, pier_w + 0.06, wall_t + 0.06, mat_idx=mat_teal)

    # True Smooth Polygonal Segmental Arch Spandrel + Raised Archivolt Header (zero voxel stairs!)
    for z_fl, fl_h in ((z_g0, g_h), (z_g1, l1_h)):
        z_spring = z_fl + fl_h - 1.15
        z_crown = z_fl + fl_h - 0.54
        z_top = (z_fl + fl_h - 0.03) if z_fl > z_g0 + 1.0 else (z_fl + fl_h - 0.25)
        rise = z_crown - z_spring
        hy = 0.5 * wall_t - 0.02
        lx0 = bx - half_aw + g
        lx1 = bx + half_aw - g
        # Build front & back smooth curved arch profile extruded across wall_t - 0.04
        curve_bot = []
        for k in range(seg_steps + 1):
            tk = -1.0 + 2.0 * (k / float(seg_steps))
            xk = bx + tk * (half_aw - g)
            zk = z_spring + rise * (1.0 - tk * tk)
            curve_bot.append((xk, zk))
        pts_front = [_local_uv_pt(ou, ov, theta_rad, lx0, hy, z_top),
                     _local_uv_pt(ou, ov, theta_rad, lx1, hy, z_top)] + [
            _local_uv_pt(ou, ov, theta_rad, xk, hy, zk) for xk, zk in reversed(curve_bot)
        ]
        pts_back = [_local_uv_pt(ou, ov, theta_rad, lx0, -hy, z_top),
                    _local_uv_pt(ou, ov, theta_rad, lx1, -hy, z_top)] + [
            _local_uv_pt(ou, ov, theta_rad, xk, -hy, zk) for xk, zk in reversed(curve_bot)
        ]
        vf = [bm.verts.new(p) for p in pts_front]
        vb = [bm.verts.new(p) for p in pts_back]
        bm.faces.new(vf).material_index = mat_wall
        bm.faces.new(list(reversed(vb))).material_index = mat_wall
        m_n = len(vf)
        for k in range(m_n):
            kn = (k + 1) % m_n
            bm.faces.new([vf[kn], vf[k], vb[k], vb[kn]]).material_index = mat_wall
        # Smooth continuous stone/brick archivolt header band proud of front arch curve
        band_secs = []
        for xk, zk in curve_bot:
            band_secs.append([
                _local_uv_pt(ou, ov, theta_rad, xk, hy, zk - 0.01),
                _local_uv_pt(ou, ov, theta_rad, xk, hy + 0.07, zk - 0.01),
                _local_uv_pt(ou, ov, theta_rad, xk, hy + 0.07, zk + 0.14),
                _local_uv_pt(ou, ov, theta_rad, xk, hy, zk + 0.14),
            ])
        _sweep_quad_ribbon(bm, band_secs, mat_idx=mat_brick)

    # L1 Stone Jali Balustrade (base rail + perforated frame stiles + jali infill + top coping, staggered Z -> 0 zfighting)
    add_local_box(bm, ou, ov, theta_rad, bx, 0.12, z_g1 + 0.04, z_g1 + 0.18, arch_w, 0.22, mat_idx=mat_wall)
    add_local_box(bm, ou, ov, theta_rad, bx, 0.12, z_g1 + 0.96, z_g1 + 1.08, arch_w + 0.02, 0.26, mat_idx=mat_wall)
    add_local_box(bm, ou, ov, theta_rad, bx, 0.12, z_g1 + 0.16, z_g1 + 0.98, arch_w - 0.12, 0.12, mat_idx=mat_brick)
    for st_f in (-0.34, 0.0, 0.34):
        add_local_box(bm, ou, ov, theta_rad, bx + st_f * arch_w, 0.12, z_g1 + 0.14, z_g1 + 1.00, 0.12, 0.18, mat_idx=mat_wall)

    # L2 Solid wall spandrel + recessed/projecting Mashrabiya lattice window box on stone sill
    wz0 = z_l1 + 0.78
    wz1 = z_l2 - 0.62
    add_local_box(bm, ou, ov, theta_rad, bx, 0.0, z_l1 + 0.04, wz0, arch_w, wall_t, mat_idx=mat_wall)
    add_local_box(bm, ou, ov, theta_rad, bx, 0.0, wz1, z_l2 - 0.02, arch_w, wall_t, mat_idx=mat_wall)
    ww = arch_w * (0.86 if is_wide_center else 0.74)
    side_p = max(0.12, 0.5 * (arch_w - ww))
    for sgn in (-1.0, 1.0):
        add_local_box(bm, ou, ov, theta_rad, bx + sgn * (0.5 * ww + 0.5 * side_p), 0.0, wz0, wz1, side_p, wall_t, mat_idx=mat_wall)
    # Recessed dark backing + glass
    add_local_box(bm, ou, ov, theta_rad, bx, -0.18, wz0, wz1, ww, 0.12, mat_idx=mat_glass)
    # Projecting stone sill shelf & head hood + deeper 3D black steel mashrabiya bay cage (fse2 & px1_005)
    proj = 0.34
    add_local_box(bm, ou, ov, theta_rad, bx, 0.5 * wall_t + 0.5 * proj, wz0 - 0.12, wz0, ww + 0.24, proj + 0.10, mat_idx=mat_wall)
    add_local_box(bm, ou, ov, theta_rad, bx, 0.5 * wall_t + 0.45 * proj, wz1, wz1 + 0.09, ww + 0.18, proj + 0.06, mat_idx=mat_wall)
    # Perimeter frame + staggered lattice bars proud of glass (0 coplanar shared faces)
    f_y = 0.5 * wall_t + 0.5 * proj
    add_local_box(bm, ou, ov, theta_rad, bx, f_y, wz0, wz0 + 0.07, ww, proj, mat_idx=mat_frame)
    add_local_box(bm, ou, ov, theta_rad, bx, f_y, wz1 - 0.07, wz1, ww, proj, mat_idx=mat_frame)
    n_v_mull = 4 if is_wide_center else 3
    for m_i in range(n_v_mull + 1):
        mx = -0.5 * ww + (m_i / float(n_v_mull)) * ww
        w_m = 0.075 if m_i in (0, n_v_mull) else 0.065
        add_local_box(bm, ou, ov, theta_rad, bx + mx, f_y, wz0 + 0.069, wz1 - 0.069, w_m, proj - 0.03, mat_idx=mat_frame)
    for hz in (wz0 + 0.34 * (wz1 - wz0), wz0 + 0.68 * (wz1 - wz0)):
        add_local_box(bm, ou, ov, theta_rad, bx, 0.5 * wall_t + proj - 0.025, hz - 0.03, hz + 0.03, ww - 0.02, 0.035, mat_idx=mat_frame)
    for s_i in range(n_v_mull):
        sx = -0.5 * ww + (s_i + 0.5) * (ww / float(n_v_mull))
        add_local_box(bm, ou, ov, theta_rad, bx + sx, 0.5 * wall_t + proj - 0.045, wz0 + 0.069, wz1 - 0.069, 0.035, 0.04, mat_idx=mat_frame)


def add_block_b_dome(bm, cu, cv, z_roof, radius=3.25, podium_h=1.45, drum_h=3.10, cap_h=3.00,
                     mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=8):
    """Build Block B's signature clerestory podium + turquoise 12-sided windowed drum + diamond cupola."""
    segs = 12
    # Stepped atrium clerestory podium above main roof deck (aligns drum base cleanly above portal cornice)
    add_uv_box(bm, cu, cv, radius * 2.25, radius * 2.25, z_roof - 0.05, z_roof + podium_h, mat_idx=mat_drum)
    add_uv_box(bm, cu, cv, radius * 2.34, radius * 2.34, z_roof + podium_h - 0.22, z_roof + podium_h + 0.06, mat_idx=mat_dome)
    z_d0 = z_roof + podium_h
    add_cylinder_uv(bm, cu, cv, radius + 0.22, z_d0 + 0.04, z_d0 + 0.34, segs=segs, mat_idx=mat_trim)
    # 12-sided turquoise-painted drum + stepped projecting white molded cornice collar
    add_cylinder_uv(bm, cu, cv, radius, z_d0 + 0.30, z_d0 + drum_h - 0.18, segs=segs, mat_idx=mat_dome)
    add_cylinder_uv(bm, cu, cv, radius + 0.24, z_d0 + drum_h - 0.24, z_d0 + drum_h - 0.06, segs=segs, mat_idx=mat_trim)
    add_cylinder_uv(bm, cu, cv, radius + 0.34, z_d0 + drum_h - 0.08, z_d0 + drum_h + 0.12, segs=segs, mat_idx=mat_trim)

    # 12 bright blue-glazed tall arched drum windows framed by crisp white pilasters
    r_apothem = radius * math.cos(math.pi / float(segs))
    wz0 = z_d0 + 0.48
    wz1 = z_d0 + drum_h - 0.40
    for i in range(segs):
        ang = (i + 0.5) * (2.0 * math.pi / segs)
        ang_next = (i + 1) * (2.0 * math.pi / segs)
        wu = cu + (r_apothem - 0.01) * math.cos(ang)
        wv = cv + (r_apothem - 0.01) * math.sin(ang)
        add_local_box(bm, wu, wv, ang, 0.0, 0.0, wz0, wz1, 0.16, radius * 0.29, mat_idx=mat_glass)
        add_local_box(bm, wu, wv, ang, 0.0, 0.0, wz1 + 0.01, wz1 + 0.10, 0.19, radius * 0.33, mat_idx=mat_trim)
        add_local_box(bm, wu, wv, ang, 0.0, 0.0, wz0 - 0.06, wz0, 0.19, radius * 0.33, mat_idx=mat_trim)
        pu = cu + (radius + 0.01) * math.cos(ang_next)
        pv = cv + (radius + 0.01) * math.sin(ang_next)
        add_local_box(bm, pu, pv, ang_next, 0.0, 0.0, z_d0 + 0.34, z_d0 + drum_h - 0.24, 0.18, 0.16, mat_idx=mat_trim)

    # Smooth 24-gon bulbous-ogive turquoise cupola dome + embedded diamond rib lattice
    dome_segs = 24
    rings = 12
    z_base = z_d0 + drum_h + 0.10
    def _dome_rz(t_val):
        phi = t_val * (0.5 * math.pi)
        rr_val = max(0.08, radius * 0.96 * (math.cos(phi) ** 0.86) * (1.0 + 0.05 * math.sin(2.0 * phi)))
        zz_val = z_base + cap_h * (math.sin(phi) ** 0.94)
        return rr_val, zz_val

    ring_verts = []
    for r_i in range(rings + 1):
        t = r_i / float(rings)
        rr, zz = _dome_rz(t)
        row = []
        for s_i in range(dome_segs):
            th = (s_i / float(dome_segs)) * 2.0 * math.pi
            row.append(bm.verts.new(uv_point_3d(cu + rr * math.cos(th), cv + rr * math.sin(th), zz)))
        ring_verts.append(row)
    for r_i in range(rings):
        for s_i in range(dome_segs):
            s_n = (s_i + 1) % dome_segs
            f = bm.faces.new([ring_verts[r_i][s_i], ring_verts[r_i][s_n],
                              ring_verts[r_i + 1][s_n], ring_verts[r_i + 1][s_i]])
            f.material_index = mat_dome
    f_cap = bm.faces.new(ring_verts[-1])
    f_cap.material_index = mat_dome

    # Meridian white rib lines + diamond lozenge pattern (embedded into cupola shell)
    for k in range(12):
        th = (k / 12.0) * 2.0 * math.pi
        for r_i in range(rings - 1):
            r0, z0_r = _dome_rz(r_i / float(rings))
            r1, z1_r = _dome_rz((r_i + 1) / float(rings))
            p_m0 = uv_point_3d(cu + r0 * 0.995 * math.cos(th), cv + r0 * 0.995 * math.sin(th), z0_r)
            p_m1 = uv_point_3d(cu + r1 * 0.995 * math.cos(th), cv + r1 * 0.995 * math.sin(th), z1_r)
            add_oriented_strut(bm, p_m0, p_m1, 0.055, 0.048, mat_idx=mat_trim)
        for tier_a, tier_b, dth in ((0.14, 0.40, 0.22), (0.40, 0.66, 0.20)):
            ra, za_r = _dome_rz(tier_a)
            rb, zb_r = _dome_rz(tier_b)
            p0 = uv_point_3d(cu + ra * 0.995 * math.cos(th), cv + ra * 0.995 * math.sin(th), za_r)
            for sgn_d in (-1.0, 1.0):
                p1 = uv_point_3d(cu + rb * 0.995 * math.cos(th + sgn_d * dth),
                                 cv + rb * 0.995 * math.sin(th + sgn_d * dth), zb_r)
                add_oriented_strut(bm, p0, p1, 0.055, 0.048, mat_idx=mat_trim)

    z_apex = z_base + cap_h
    add_cylinder_uv(bm, cu, cv, 0.36, z_apex - 0.12, z_apex + 0.10, segs=12, mat_idx=mat_trim)
    add_cylinder_uv(bm, cu, cv, 0.22, z_apex + 0.08, z_apex + 0.26, segs=12, mat_idx=mat_dome)
    add_cylinder_uv(bm, cu, cv, 0.055, z_apex + 0.24, z_apex + 1.05, segs=8, mat_idx=mat_trim)


def add_elevated_solar_canopy(bm, u0, u1, v0, v1, z_deck, canopy_h=1.95,
                              row_spacing=3.4, panel_depth=2.6, tilt_deg=20,
                              mat_pv=5, mat_steel=6, along_u=True):
    """Build Block B's elevated steel portal-frame solar PV canopies (~2.0 m above roof deck)."""
    tilt = math.radians(tilt_deg)
    dz = panel_depth * math.sin(tilt)
    dh = panel_depth * math.cos(tilt)
    if along_u:
        n_rows = max(1, int((v1 - v0) / row_spacing))
        n_cols = max(2, int((u1 - u0) / 5.5) + 1)
        for r in range(n_rows):
            vc = v0 + (r + 0.5) * (v1 - v0) / n_rows
            z_low = z_deck + canopy_h - 0.25 * dz
            z_hi = z_low + dz
            p_low_l = uv_point_3d(u0, vc - 0.5 * dh, z_low)
            p_low_r = uv_point_3d(u1, vc - 0.5 * dh, z_low)
            p_hi_r = uv_point_3d(u1, vc + 0.5 * dh, z_hi)
            p_hi_l = uv_point_3d(u0, vc + 0.5 * dh, z_hi)
            pts_t = [bm.verts.new(p) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            pts_b = [bm.verts.new((p.x, p.y, p.z - 0.07)) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            bm.faces.new(pts_t).material_index = mat_pv
            bm.faces.new(list(reversed(pts_b))).material_index = mat_steel
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([pts_b[k], pts_b[kn], pts_t[kn], pts_t[k]]).material_index = mat_steel
            for k in range(n_cols):
                uk = u0 + 0.35 + (u1 - u0 - 0.70) * k / float(max(1, n_cols - 1))
                add_uv_box(bm, uk, vc - 0.32 * dh, 0.12, 0.12, z_deck - 0.04, z_low + 0.15 * dz, mat_idx=mat_steel)
                add_uv_box(bm, uk, vc + 0.32 * dh, 0.12, 0.12, z_deck - 0.04, z_hi - 0.15 * dz, mat_idx=mat_steel)
                add_oriented_strut(bm, uv_point_3d(uk, vc - 0.32 * dh, z_deck + 0.4),
                                   uv_point_3d(uk, vc + 0.32 * dh, z_hi - 0.3), 0.07, 0.07, mat_idx=mat_steel)
    else:
        n_rows = max(1, int((u1 - u0) / row_spacing))
        n_cols = max(2, int((v1 - v0) / 5.5) + 1)
        for r in range(n_rows):
            uc = u0 + (r + 0.5) * (u1 - u0) / n_rows
            z_low = z_deck + canopy_h - 0.25 * dz
            z_hi = z_low + dz
            p_low_l = uv_point_3d(uc - 0.5 * dh, v0, z_low)
            p_low_r = uv_point_3d(uc - 0.5 * dh, v1, z_low)
            p_hi_r = uv_point_3d(uc + 0.5 * dh, v1, z_hi)
            p_hi_l = uv_point_3d(uc + 0.5 * dh, v0, z_hi)
            pts_t = [bm.verts.new(p) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            pts_b = [bm.verts.new((p.x, p.y, p.z - 0.07)) for p in (p_low_l, p_low_r, p_hi_r, p_hi_l)]
            bm.faces.new(pts_t).material_index = mat_pv
            bm.faces.new(list(reversed(pts_b))).material_index = mat_steel
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([pts_b[k], pts_b[kn], pts_t[kn], pts_t[k]]).material_index = mat_steel
            for k in range(n_cols):
                vk = v0 + 0.35 + (v1 - v0 - 0.70) * k / float(max(1, n_cols - 1))
                add_uv_box(bm, uc - 0.32 * dh, vk, 0.12, 0.12, z_deck - 0.04, z_low + 0.15 * dz, mat_idx=mat_steel)
                add_uv_box(bm, uc + 0.32 * dh, vk, 0.12, 0.12, z_deck - 0.04, z_hi - 0.15 * dz, mat_idx=mat_steel)
                add_oriented_strut(bm, uv_point_3d(uc - 0.32 * dh, vk, z_deck + 0.4),
                                   uv_point_3d(uc + 0.32 * dh, vk, z_hi - 0.3), 0.07, 0.07, mat_idx=mat_steel)


