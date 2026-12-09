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
