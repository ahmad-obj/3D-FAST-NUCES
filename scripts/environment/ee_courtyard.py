"""Phase 4 faithful builder for Block B Front Garden & Courtyard (EE Lawn zone).

Reconstructs the complete Block B courtyard and front exterior garden (`u in [-124.0, -83.1]`,
`v in [-65.2, -22.5]`):
- Lawn_EE: Clean terrain-graded turf ground plane bridging Block B to Central Ave.
- Block_B_Courtyard: 45-deg chamfer marble landing & 4 steps + octagonal star inlay, 2 triangular
  hedged islands, axis-aligned notched-corner square fountain plaza + 3-tier fountain, E-W and
  N-S concrete/brick-curbed walkways, 3-ring stepped circular brick planter (-93.5, -34.0),
  wing perimeter aprons, benches, lamps, terracotta pots, and Block A-B curved teal canopy.
- Block_B_Courtyard_Foliage: Clipped boxwood perimeter hedges, circular planter conifer,
  ornamental topiary spheres, and flower beds.
"""

import math
import bmesh
from mathutils import Vector

from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import (
    uv_point_3d,
    _sweep_quad_ribbon,
    add_uv_box,
    add_local_box,
    add_cylinder_uv,
    add_prism_uv,
    add_oriented_strut,
    finalize_bmesh_object,
)


COURTYARD_MAT_KEYS = [
    "sandstone",       # 0: Marble steps, curbs, fountain pedestal, low walls
    "red_brick",       # 1: Red-brick coping rings, path borders, planters, pots
    "paver_grey",      # 2: Courtyard walkway & plaza pavers
    "turquoise_tile",  # 3: Fountain pool lining, A-B curved canopy, star inlay accent
    "water_fountain",  # 4: Fountain pool water surface
    "frame_dark",      # 5: Park benches & black garden lamp posts
    "steel",           # 6: A-B canopy support posts & lamp trims
    "plaque_white",    # 7: White marble step nosings, star inlay, lamp globes
    "grass",           # 8: Lawn turf / mounded earth under beds
    "turf_green",      # 9: Alternate flower-bed mounding
]

FOLIAGE_MAT_KEYS = [
    "bark_brown",      # 0: Pine trunk
    "foliage_green",   # 1: Clipped boxwood hedges, pine conifer, topiary spheres
    "chair_red",       # 2: Rose / floral accent clusters
]


def _tz(u, v, terrain_plane):
    return terrain_z(*uv_to_xy(u, v), terrain_plane)


def _add_chamfer_steps_and_star(bm, b_cfg, terrain_plane):
    """Build 4 wrap-around chamfer marble steps + central octagonal star inlay apron."""
    bay = b_cfg["courtyard_geometry"]
    ou, ov = bay["chamfer_portal_center_uv"]
    theta = math.radians(-45.0)
    ht = b_cfg["heights_above_plinth_m"]
    z_g0 = _tz(-122.0, -56.0, terrain_plane) + float(b_cfg.get("plinth_offset_m", 0.58))
    z_courtyard = _tz(ou + 3.5, ov + 3.5, terrain_plane) + 0.12

    # Main upper white marble landing slab projecting lv in [0.0, 2.35] from brick portal
    drop_total = max(0.45, z_g0 - z_courtyard)
    n_steps = 4
    step_dz = drop_total / float(n_steps)
    portal_w = float(bay["portal_brick_width_m"])
    # Upper white marble landing platform wrapping across chamfer portal & corner shafts
    add_local_box(bm, ou, ov, theta, 0.0, 1.15, z_courtyard - 0.18, z_g0, portal_w + 3.40, 2.50, mat_idx=7)
    # Central octagonal star inlay on upper landing (embedded -1cm into landing -> 0 coplanar faces!)
    c_u = ou - 1.75 * math.sin(theta)
    c_v = ov + 1.75 * math.cos(theta)
    add_cylinder_uv(bm, c_u, c_v, 1.12, z_g0 - 0.04, z_g0 + 0.015, segs=8, mat_idx=1)
    add_cylinder_uv(bm, c_u, c_v, 0.85, z_g0 - 0.03, z_g0 + 0.025, segs=8, mat_idx=7)
    add_cylinder_uv(bm, c_u, c_v, 0.45, z_g0 - 0.02, z_g0 + 0.032, segs=8, mat_idx=3)

    # 3 crisp descending wide white marble wrap-around steps (staggered bottom Z & widths -> 0 coplanar!)
    for s_i in range(1, n_steps):
        z_top = z_g0 - s_i * step_dz
        lv_f = 2.40 + s_i * 0.44
        lv_b = 2.38 - s_i * 0.04
        add_local_box(bm, ou, ov, theta, 0.0, 0.5 * (lv_f + lv_b), z_courtyard - 0.22 + s_i * 0.04, z_top,
                      portal_w + 3.40 + s_i * 0.90, lv_f - lv_b, mat_idx=7)

    # Diagonal paved approach apron linking chamfer steps to fountain plaza (single swept ribbon!)
    diag_secs = []
    for k in range(6):
        t = k / 5.0
        uc = -115.8 + t * 4.8
        vc = -57.0 + t * 4.8
        za = _tz(uc, vc, terrain_plane) + 0.10
        diag_secs.append([
            uv_point_3d(uc - 1.35, vc + 1.35, za - 0.24),
            uv_point_3d(uc + 1.35, vc - 1.35, za - 0.24),
            uv_point_3d(uc + 1.35, vc - 1.35, za),
            uv_point_3d(uc - 1.35, vc + 1.35, za),
        ])
    _sweep_quad_ribbon(bm, diag_secs, mat_idx=2)


def _add_notched_fountain_plaza(bm, ee_cfg, terrain_plane):
    """Build axis-aligned notched-corner square fountain plaza + red-brick coping + 3-tier fountain."""
    cu, cv = ee_cfg["fountain_center_uv"]
    z0 = _tz(cu, cv, terrain_plane) + 0.08
    plaza_w = float(ee_cfg["fountain_plaza_w"])      # 9.20
    out_w = float(ee_cfg["fountain_pool_outer_w"])   # 4.80
    in_w = float(ee_cfg["fountain_pool_inner_w"])    # 4.20
    notch = float(ee_cfg["fountain_notch_w"])        # 0.60

    # Surrounding paved plaza slab + outer brick border (1cm clearance from slab/corners -> 0 zfighting)
    add_uv_box(bm, cu, cv, plaza_w, plaza_w, z0 - 0.22, z0 + 0.02, mat_idx=2)
    half_p = 0.5 * plaza_w
    border_w = 0.24
    gap = 0.01
    for du, dv, su, sv in (
        (0.0, half_p + gap + 0.5 * border_w, plaza_w + 2 * (border_w + gap), border_w),
        (0.0, -(half_p + gap + 0.5 * border_w), plaza_w + 2 * (border_w + gap), border_w),
        (half_p + gap + 0.5 * border_w, 0.0, border_w, plaza_w),
        (-(half_p + gap + 0.5 * border_w), 0.0, border_w, plaza_w),
    ):
        add_uv_box(bm, cu + du, cv + dv, su, sv, z0 - 0.24, z0 + 0.04, mat_idx=1)

    def _notched_square_pts(half_s, n_cut):
        h, c = half_s, half_s - n_cut
        return [
            (cu - c, cv - h), (cu + c, cv - h),
            (cu + c, cv - c), (cu + h, cv - c),
            (cu + h, cv + c), (cu + c, cv + c),
            (cu + c, cv + h), (cu - c, cv + h),
            (cu - c, cv + c), (cu - h, cv + c),
            (cu - h, cv - c), (cu - c, cv - c),
        ]

    # Axis-aligned notched-corner brick pool rim ring (annular perimeter walls + coping, NEVER occluding interior!)
    def _notched_wall_ring(bm_t, outer_pts, inner_pts, z_b, z_t, mat_idx):
        n = len(outer_pts)
        vbo = [bm_t.verts.new(uv_point_3d(u, v, z_b)) for u, v in outer_pts]
        vto = [bm_t.verts.new(uv_point_3d(u, v, z_t)) for u, v in outer_pts]
        vbi = [bm_t.verts.new(uv_point_3d(u, v, z_b)) for u, v in inner_pts]
        vti = [bm_t.verts.new(uv_point_3d(u, v, z_t)) for u, v in inner_pts]
        for i in range(n):
            inext = (i + 1) % n
            bm_t.faces.new([vbo[i], vbo[inext], vto[inext], vto[i]]).material_index = mat_idx
            bm_t.faces.new([vbi[inext], vbi[i], vti[i], vti[inext]]).material_index = mat_idx
            bm_t.faces.new([vto[i], vto[inext], vti[inext], vti[i]]).material_index = mat_idx
            bm_t.faces.new([vbi[i], vbi[inext], vbo[inext], vbo[i]]).material_index = mat_idx

    pts_out = _notched_square_pts(0.5 * out_w, notch)
    pts_in = _notched_square_pts(0.5 * in_w, notch * 0.85)
    pts_cop_out = _notched_square_pts(0.5 * out_w + 0.06, notch)
    pts_cop_in = _notched_square_pts(0.5 * in_w - 0.04, notch * 0.85)
    _notched_wall_ring(bm, pts_out, pts_in, z0 - 0.12, z0 + 0.36, mat_idx=3)
    _notched_wall_ring(bm, pts_cop_out, pts_cop_in, z0 + 0.37, z0 + 0.48, mat_idx=1)
    # Recessed pool floor & water surface strictly inside inner wall ring (embedded into plaza -> 0 floating!)
    pts_water = _notched_square_pts(0.5 * in_w - 0.06, notch * 0.82)
    add_prism_uv(bm, pts_water, z0 - 0.12, z0 + 0.24, mat_idx=3)
    add_prism_uv(bm, pts_water, z0 + 0.26, z0 + 0.38, mat_idx=4)

    # Central 3-Tier Sleek Carved Sandstone Fountain Pedestal (matching omh_010 silhouette)
    add_cylinder_uv(bm, cu, cv, 0.44, z0 + 0.18, z0 + 0.52, segs=12, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.16, z0 + 0.50, z0 + 1.08, segs=12, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.88, z0 + 1.06, z0 + 1.16, segs=16, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.13, z0 + 1.14, z0 + 1.62, segs=12, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.54, z0 + 1.60, z0 + 1.69, segs=14, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.10, z0 + 1.67, z0 + 2.04, segs=10, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.28, z0 + 2.02, z0 + 2.10, segs=12, mat_idx=0)
    add_cylinder_uv(bm, cu, cv, 0.06, z0 + 2.08, z0 + 2.34, segs=8, mat_idx=7)


def _add_brick_ring(bm, cu, cv, r_out, r_in, z_bot, z_top, segs=24, mat_idx=1):
    """Build watertight annular ring prism."""
    pts_out = [(cu + r_out * math.cos(2.0 * math.pi * i / segs),
                cv + r_out * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]
    pts_in = [(cu + r_in * math.cos(2.0 * math.pi * i / segs),
               cv + r_in * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]
    vbo = [bm.verts.new(uv_point_3d(u, v, z_bot)) for u, v in pts_out]
    vto = [bm.verts.new(uv_point_3d(u, v, z_top)) for u, v in pts_out]
    vbi = [bm.verts.new(uv_point_3d(u, v, z_bot)) for u, v in pts_in]
    vti = [bm.verts.new(uv_point_3d(u, v, z_top)) for u, v in pts_in]
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new([vbo[i], vbo[inext], vto[inext], vto[i]]).material_index = mat_idx
        bm.faces.new([vbi[inext], vbi[i], vti[i], vti[inext]]).material_index = mat_idx
        bm.faces.new([vto[i], vto[inext], vti[inext], vti[i]]).material_index = mat_idx
        bm.faces.new([vbi[i], vbi[inext], vbo[inext], vbo[i]]).material_index = mat_idx


def _add_walkway_segment(bm, u0, u1, v0, v1, terrain_plane, w_steps=6, with_curbs=True):
    """Add single smooth swept terrain-conforming grey-paver walkway with continuous red-brick curbs."""
    along_u = abs(u1 - u0) >= abs(v1 - v0)
    paver_secs = []
    curb_l_secs, curb_r_secs = [], []
    if along_u:
        vc, vw = 0.5 * (v0 + v1), (v1 - v0)
        for i in range(w_steps + 1):
            uu = u0 + (u1 - u0) * (i / float(w_steps))
            zz = _tz(uu, vc, terrain_plane) + 0.09
            paver_secs.append([
                uv_point_3d(uu, v0, zz - 0.24), uv_point_3d(uu, v1, zz - 0.24),
                uv_point_3d(uu, v1, zz), uv_point_3d(uu, v0, zz),
            ])
            if with_curbs:
                curb_l_secs.append([
                    uv_point_3d(uu, v0 - 0.22, zz - 0.22), uv_point_3d(uu, v0 - 0.01, zz - 0.22),
                    uv_point_3d(uu, v0 - 0.01, zz + 0.03), uv_point_3d(uu, v0 - 0.22, zz + 0.03),
                ])
                curb_r_secs.append([
                    uv_point_3d(uu, v1 + 0.01, zz - 0.22), uv_point_3d(uu, v1 + 0.22, zz - 0.22),
                    uv_point_3d(uu, v1 + 0.22, zz + 0.03), uv_point_3d(uu, v1 + 0.01, zz + 0.03),
                ])
    else:
        uc, uw = 0.5 * (u0 + u1), (u1 - u0)
        for i in range(w_steps + 1):
            vv = v0 + (v1 - v0) * (i / float(w_steps))
            zz = _tz(uc, vv, terrain_plane) + 0.09
            paver_secs.append([
                uv_point_3d(u1, vv, zz - 0.24), uv_point_3d(u0, vv, zz - 0.24),
                uv_point_3d(u0, vv, zz), uv_point_3d(u1, vv, zz),
            ])
            if with_curbs:
                curb_l_secs.append([
                    uv_point_3d(u0 - 0.01, vv, zz - 0.22), uv_point_3d(u0 - 0.22, vv, zz - 0.22),
                    uv_point_3d(u0 - 0.22, vv, zz + 0.03), uv_point_3d(u0 - 0.01, vv, zz + 0.03),
                ])
                curb_r_secs.append([
                    uv_point_3d(u1 + 0.22, vv, zz - 0.22), uv_point_3d(u1 + 0.01, vv, zz - 0.22),
                    uv_point_3d(u1 + 0.01, vv, zz + 0.03), uv_point_3d(u1 + 0.22, vv, zz + 0.03),
                ])
    _sweep_quad_ribbon(bm, paver_secs, mat_idx=2)
    if with_curbs:
        _sweep_quad_ribbon(bm, curb_l_secs, mat_idx=1)
        _sweep_quad_ribbon(bm, curb_r_secs, mat_idx=1)


def _add_park_bench(bm, cu, cv, theta, terrain_plane):
    """Build crisp slatted black iron/wood park bench with visible legs & paved alcove pad."""
    zz = _tz(cu, cv, terrain_plane) + 0.09
    add_local_box(bm, cu, cv, theta, 0.0, 0.0, zz - 0.16, zz + 0.01, 1.85, 0.85, mat_idx=2)
    # 2 side iron legs + slats (zero coplanar Y/Z faces between legs, seat, and backrest)
    for sx in (-0.68, 0.68):
        add_local_box(bm, cu, cv, theta, sx, 0.0, zz + 0.01, zz + 0.42, 0.08, 0.44, mat_idx=5)
        add_local_box(bm, cu, cv, theta, sx, -0.18, zz + 0.42, zz + 0.86, 0.08, 0.08, mat_idx=5)
    add_local_box(bm, cu, cv, theta, 0.0, 0.03, zz + 0.40, zz + 0.46, 1.56, 0.38, mat_idx=5)
    add_local_box(bm, cu, cv, theta, 0.0, -0.17, zz + 0.56, zz + 0.84, 1.56, 0.04, mat_idx=5)


def _add_lamp_post(bm, cu, cv, terrain_plane):
    """Authentic 2.25m Victorian tapered black garden lamppost with hex lantern (omh_010 & omh_011)."""
    zz = _tz(cu, cv, terrain_plane) + 0.06
    add_cylinder_uv(bm, cu, cv, 0.12, zz - 0.15, zz + 0.22, segs=8, mat_idx=5)
    add_cylinder_uv(bm, cu, cv, 0.042, zz + 0.20, zz + 1.92, segs=8, mat_idx=5)
    add_cylinder_uv(bm, cu, cv, 0.13, zz + 1.90, zz + 2.16, segs=6, mat_idx=7)
    add_cylinder_uv(bm, cu, cv, 0.15, zz + 2.14, zz + 2.25, segs=6, mat_idx=5)


def _add_ab_curved_canopy(bm, ab_cfg, terrain_plane):
    """Build Block A-B curved barrel-vaulted teal walkway canopy (campus-100.webp & 0w_b_16)."""
    cu = float(ab_cfg["cu"])
    cv = float(ab_cfg["cv"])
    su = float(ab_cfg["su"])
    sv = float(ab_cfg["sv"])
    z_bot = _tz(cu, cv, terrain_plane) + 0.10
    z_eave = z_bot + 3.05

    # Paved connecting floor slab
    add_uv_box(bm, cu, cv, su + 0.2, sv + 0.2, z_bot - 0.22, z_bot, mat_idx=2)
    # 4 corner tubular steel posts (embedded into beam without shared top Z!)
    for du in (-0.42 * su, 0.42 * su):
        for dv in (-0.42 * sv, 0.42 * sv):
            add_cylinder_uv(bm, cu + du, cv + dv, 0.08, z_bot - 0.10, z_eave + 0.04, segs=8, mat_idx=6)
    # Steel longitudinal eaves beams
    for du in (-0.42 * su, 0.42 * su):
        add_uv_box(bm, cu + du, cv, 0.14, sv, z_eave - 0.10, z_eave + 0.10, mat_idx=6)

    # Faceted turquoise barrel-vaulted canopy roof arching across u (along v)
    n_arc = 8
    hw = 0.52 * su
    arch_rise = 0.72
    pts_top = []
    pts_bot = []
    for k in range(n_arc + 1):
        t = -1.0 + 2.0 * (k / float(n_arc))
        uu = cu + t * hw
        zz = z_eave + 0.08 + arch_rise * (1.0 - t * t)
        pts_top.append((uu, zz))
        pts_bot.append((uu, zz - 0.08))
    for k in range(n_arc):
        u0, z0_t = pts_top[k]
        u1, z1_t = pts_top[k + 1]
        _, z0_b = pts_bot[k]
        _, z1_b = pts_bot[k + 1]
        va_t = bm.verts.new(uv_point_3d(u0, cv - 0.5 * sv, z0_t))
        vb_t = bm.verts.new(uv_point_3d(u1, cv - 0.5 * sv, z1_t))
        vc_t = bm.verts.new(uv_point_3d(u1, cv + 0.5 * sv, z1_t))
        vd_t = bm.verts.new(uv_point_3d(u0, cv + 0.5 * sv, z0_t))
        va_b = bm.verts.new(uv_point_3d(u0, cv - 0.5 * sv, z0_b))
        vb_b = bm.verts.new(uv_point_3d(u1, cv - 0.5 * sv, z1_b))
        vc_b = bm.verts.new(uv_point_3d(u1, cv + 0.5 * sv, z1_b))
        vd_b = bm.verts.new(uv_point_3d(u0, cv + 0.5 * sv, z0_b))
        bm.faces.new([va_t, vb_t, vc_t, vd_t]).material_index = 3
        bm.faces.new([vd_b, vc_b, vb_b, va_b]).material_index = 3
        bm.faces.new([va_b, va_t, vd_t, vd_b]).material_index = 6
        bm.faces.new([vb_b, vc_b, vc_t, vb_t]).material_index = 6
        bm.faces.new([va_b, vb_b, vb_t, va_t]).material_index = 6
        bm.faces.new([vd_b, vd_t, vc_t, vc_b]).material_index = 6


def _add_boxwood_hedge_run(bm, u0, u1, v0, v1, terrain_plane, h=0.58, w=0.50):
    """Add single smooth swept clipped boxwood hedge strip with softly tapered top following terrain."""
    along_u = abs(u1 - u0) >= abs(v1 - v0)
    steps = max(2, int(max(abs(u1 - u0), abs(v1 - v0)) / 4.0))
    secs = []
    hw = 0.5 * w
    hw_top = 0.36 * w
    if along_u:
        vc = 0.5 * (v0 + v1)
        for i in range(steps + 1):
            uu = u0 + (u1 - u0) * (i / float(steps))
            zz = _tz(uu, vc, terrain_plane) + 0.04
            secs.append([
                uv_point_3d(uu, vc - hw, zz - 0.07), uv_point_3d(uu, vc + hw, zz - 0.07),
                uv_point_3d(uu, vc + hw_top, zz + h), uv_point_3d(uu, vc - hw_top, zz + h),
            ])
    else:
        uc = 0.5 * (u0 + u1)
        for i in range(steps + 1):
            vv = v0 + (v1 - v0) * (i / float(steps))
            zz = _tz(uc, vv, terrain_plane) + 0.04
            secs.append([
                uv_point_3d(uc + hw, vv, zz - 0.07), uv_point_3d(uc - hw, vv, zz - 0.07),
                uv_point_3d(uc - hw_top, vv, zz + h), uv_point_3d(uc + hw_top, vv, zz + h),
            ])
    _sweep_quad_ribbon(bm, secs, mat_idx=1)


def _add_shrub_cluster(bm, cu, cv, r, terrain_plane, mat_idx=1):
    """Clean octagonal sculpted topiary shrub rooted cleanly below lawn plane."""
    zz = _tz(cu, cv, terrain_plane) + 0.06
    add_cylinder_uv(bm, cu, cv, r * 0.72, zz - 0.28, zz + 0.35 * r, segs=10, mat_idx=mat_idx)
    add_cylinder_uv(bm, cu, cv, r, zz + 0.30 * r, zz + 1.05 * r, segs=12, mat_idx=mat_idx)
    add_cylinder_uv(bm, cu, cv, r * 0.65, zz + 1.00 * r, zz + 1.48 * r, segs=10, mat_idx=mat_idx)


def _add_araucaria_pine(bm, cu, cv, r_base, h_tree, terrain_plane):
    """Build signature slender 12-tier Araucaria conifer matching promo_3am & walk_6p8."""
    zz = _tz(cu, cv, terrain_plane) + 0.54
    add_cylinder_uv(bm, cu, cv, 0.18, zz - 0.30, zz + h_tree * 0.94, segs=10, mat_idx=0)
    tiers = 12
    for t_i in range(tiers):
        frac = t_i / float(tiers)
        z0 = zz + 0.85 + frac * (h_tree - 1.10)
        z1 = z0 + 0.32
        rr = max(0.16, r_base * (1.0 - 0.88 * frac))
        add_cylinder_uv(bm, cu, cv, rr, z0, z1, segs=12, mat_idx=1)


def build_ee_courtyard(col_arch, col_land, mats, terrain_plane, ee_cfg, block_b_cfg):
    """Build Lawn_EE, Block_B_Courtyard, and Block_B_Courtyard_Foliage cleanly."""
    court_mats = [mats[k] for k in COURTYARD_MAT_KEYS]
    fol_mats = [mats[k] for k in FOLIAGE_MAT_KEYS]

    u0, u1 = ee_cfg["u_range"]   # [-124.0, -83.1]
    v0, v1 = ee_cfg["v_range"]   # [-65.2, -22.5]

    # 1. Lawn_EE (Closed 0.46m terrain-graded turf prism -> clear of all -0.24/-0.30m hardscape footings!)
    bm_lawn = bmesh.new()
    nu, nv = 24, 24
    du = (u1 + 0.04 - u0) / float(nu)
    dv = (v1 - v0) / float(nv)
    grid_top, grid_bot = [], []
    for i in range(nu + 1):
        row_t, row_b = [], []
        uu = u0 + i * du
        for j in range(nv + 1):
            vv = v0 + j * dv
            zz = _tz(uu, vv, terrain_plane) - 0.025
            row_t.append(bm_lawn.verts.new(uv_point_3d(uu, vv, zz)))
            row_b.append(bm_lawn.verts.new(uv_point_3d(uu, vv, zz - 0.48)))
        grid_top.append(row_t)
        grid_bot.append(row_b)
    active = set()
    for i in range(nu):
        for j in range(nv):
            # Exclude triangles deep under Block B's 45-deg chamfer footprint (-u - v > 179.4)
            uc = u0 + (i + 0.5) * du
            vc = v0 + (j + 0.5) * dv
            if (-uc - vc) > 179.4:
                continue
            active.add((i, j))
            bm_lawn.faces.new([grid_top[i][j], grid_top[i + 1][j], grid_top[i + 1][j + 1], grid_top[i][j + 1]]).material_index = 0
            bm_lawn.faces.new([grid_bot[i][j + 1], grid_bot[i + 1][j + 1], grid_bot[i + 1][j], grid_bot[i][j]]).material_index = 0
    for i, j in active:
        if (i - 1, j) not in active:
            bm_lawn.faces.new([grid_bot[i][j + 1], grid_bot[i][j], grid_top[i][j], grid_top[i][j + 1]]).material_index = 0
        if (i + 1, j) not in active:
            bm_lawn.faces.new([grid_bot[i + 1][j], grid_bot[i + 1][j + 1], grid_top[i + 1][j + 1], grid_top[i + 1][j]]).material_index = 0
        if (i, j - 1) not in active:
            bm_lawn.faces.new([grid_bot[i][j], grid_bot[i + 1][j], grid_top[i + 1][j], grid_top[i][j]]).material_index = 0
        if (i, j + 1) not in active:
            bm_lawn.faces.new([grid_bot[i + 1][j + 1], grid_bot[i][j + 1], grid_top[i][j + 1], grid_top[i + 1][j + 1]]).material_index = 0
    for v in list(bm_lawn.verts):
        if not v.link_faces:
            bm_lawn.verts.remove(v)
    lawn_obj = finalize_bmesh_object(
        bm_lawn, "Lawn_EE", col_land, [mats["grass"]],
        confidence="Measured",
        sources=["IMG-FSE-02", "VID-06 (tour_0w/f_028)", "VID-03 (walk_omh/f_010)"],
        notes="Phase 4 terrain-graded Block B front garden & courtyard lawn surface",
    )

    # 2. Block_B_Courtyard (Hardscape, steps, fountain, walkways, circular planter, furniture, A-B canopy)
    bm_c = bmesh.new()

    # Chamfer marble landing + 4 steps + octagonal star inlay
    _add_chamfer_steps_and_star(bm_c, block_b_cfg, terrain_plane)

    # Wing perimeter paved aprons cleanly framing North & East verandas and stairs (curb-free flush borders)
    _add_walkway_segment(bm_c, -123.6, -120.4, -55.4, -37.8, terrain_plane, w_steps=4, with_curbs=False)
    _add_walkway_segment(bm_c, -120.4, -117.2, -37.8, -30.2, terrain_plane, w_steps=2, with_curbs=False)
    _add_walkway_segment(bm_c, -123.6, -120.4, -30.2, -26.5, terrain_plane, w_steps=2, with_curbs=False)
    _add_walkway_segment(bm_c, -114.2, -96.6, -64.8, -61.8, terrain_plane, w_steps=4, with_curbs=False)
    _add_walkway_segment(bm_c, -96.6, -89.0, -61.8, -58.6, terrain_plane, w_steps=2, with_curbs=False)
    _add_walkway_segment(bm_c, -89.0, -83.12, -64.8, -61.8, terrain_plane, w_steps=2, with_curbs=False)

    # Notched-Corner Square Fountain Plaza (-107.2, -49.2)
    _add_notched_fountain_plaza(bm_c, ee_cfg, terrain_plane)

    # 4-Axis Cross Courtyard Walkways aligned straight on Fountain (-107.2, -49.2) & Stairs (-93.0, -34.0)
    ew_v = float(ee_cfg["ew_walkway_v"])              # -49.2
    ew_hw = 0.5 * float(ee_cfg["ew_walkway_w"])       # 1.10
    ns_u = float(ee_cfg["ns_walkway_u"])              # -107.2 (directly through fountain center!)
    ns_hw = 0.5 * float(ee_cfg["ns_walkway_w"])       # 1.10
    es_u = float(ee_cfg.get("east_stair_walkway_u", -93.0))
    ns_v = float(ee_cfg.get("north_stair_walkway_v", -34.0))
    f_cu, f_cv = ee_cfg["fountain_center_uv"]
    f_hp = 0.5 * float(ee_cfg["fountain_plaza_w"])    # 4.60

    # Fountain Axial N-S Path (u=-107.2): East Wing apron -> Fountain South; Fountain North -> N-Stair E-W; -> North Edge
    _add_walkway_segment(bm_c, ns_u - ns_hw, ns_u + ns_hw, -61.8, f_cv - f_hp, terrain_plane, w_steps=3)
    _add_walkway_segment(bm_c, ns_u - ns_hw, ns_u + ns_hw, f_cv + f_hp, ns_v - ew_hw, terrain_plane, w_steps=3)
    _add_walkway_segment(bm_c, ns_u - ns_hw, ns_u + ns_hw, ns_v + ew_hw, -26.5, terrain_plane, w_steps=2)
    # Fountain Axial E-W Path (v=-49.2): North Wing apron -> Fountain West; Fountain East -> East-Stair N-S; -> Central Ave curb
    _add_walkway_segment(bm_c, -120.4, f_cu - f_hp, ew_v - ew_hw, ew_v + ew_hw, terrain_plane, w_steps=3)
    _add_walkway_segment(bm_c, f_cu + f_hp, es_u - ns_hw, ew_v - ew_hw, ew_v + ew_hw, terrain_plane, w_steps=3)
    _add_walkway_segment(bm_c, es_u + ns_hw, -83.82, ew_v - ew_hw, ew_v + ew_hw, terrain_plane, w_steps=3)
    # Intersection pad at (es_u, ew_v) & (ns_u, ns_v)
    for ix_u, ix_v in ((es_u, ew_v), (ns_u, ns_v)):
        z_ix = _tz(ix_u, ix_v, terrain_plane) + 0.09
        add_uv_box(bm_c, ix_u, ix_v, 2.0 * ns_hw, 2.0 * ew_hw, z_ix - 0.24, z_ix, mat_idx=2)
    # East Stair N-S Path (u=-93.0): East stair apron (-58.6) -> (es_u, ew_v) -> Planter outer ring (-40.1)
    _add_walkway_segment(bm_c, es_u - ns_hw, es_u + ns_hw, -58.6, ew_v - ew_hw, terrain_plane, w_steps=3)
    _add_walkway_segment(bm_c, es_u - ns_hw, es_u + ns_hw, ew_v + ew_hw, -40.2, terrain_plane, w_steps=2)
    # North Stair E-W Path (v=-34.0): North stair apron (-117.2) -> (ns_u, ns_v) -> Planter west ring (-99.8)
    _add_walkway_segment(bm_c, -117.2, ns_u - ns_hw, ns_v - ew_hw, ns_v + ew_hw, terrain_plane, w_steps=2)
    _add_walkway_segment(bm_c, ns_u + ns_hw, -100.4, ns_v - ew_hw, ns_v + ew_hw, terrain_plane, w_steps=2)
    # Perimeter North Edge Path & Central Ave Western Curb Border (-83.1)
    _add_walkway_segment(bm_c, -120.4, u1 - 0.02, -26.5, -24.5, terrain_plane, w_steps=6, with_curbs=False)
    _add_walkway_segment(bm_c, -83.8, -83.12, -61.8, -50.3, terrain_plane, w_steps=3, with_curbs=False)
    _add_walkway_segment(bm_c, -83.8, -83.12, -48.1, -26.5, terrain_plane, w_steps=5, with_curbs=False)

    # 3-Ring Stepped Circular Red-Brick Planter (-94.0, -34.5) (calibrated on promo_3am/walk_6p8)
    cp = ee_cfg["circular_planter"]
    cp_u, cp_v = float(cp["cu"]), float(cp["cv"])
    z_cp = _tz(cp_u, cp_v, terrain_plane) + 0.06
    _add_brick_ring(bm_c, cp_u, cp_v, cp["r_outer"], cp["r_mid"] - 0.1, z_cp - 0.30, z_cp + 0.16, segs=28, mat_idx=1)
    _add_brick_ring(bm_c, cp_u, cp_v, cp["r_mid"], cp["r_inner"] - 0.1, z_cp - 0.26, z_cp + 0.36, segs=28, mat_idx=1)
    _add_brick_ring(bm_c, cp_u, cp_v, cp["r_inner"], cp["r_inner"] - 0.45, z_cp - 0.22, z_cp + 0.58, segs=24, mat_idx=1)
    add_cylinder_uv(bm_c, cp_u, cp_v, cp["r_inner"] - 0.42, z_cp, z_cp + 0.54, segs=24, mat_idx=8)
    _add_brick_ring(bm_c, cp_u, cp_v, cp["r_outer"] + 1.15, cp["r_outer"], z_cp - 0.32, z_cp + 0.04, segs=28, mat_idx=2)

    # 2 Triangular Hedged Planter Curbs flanking Chamfer Steps (ortho_block_b_0w28_uv)
    tri_n = [(-119.2, -51.8), (-113.5, -51.8), (-118.2, -47.2)]
    tri_e = [(-111.5, -60.2), (-106.5, -60.2), (-111.5, -55.4)]
    for tri in (tri_n, tri_e):
        zc = _tz(tri[0][0], tri[0][1], terrain_plane) + 0.06
        add_prism_uv(bm_c, tri, zc - 0.18, zc + 0.24, mat_idx=1)

    # Park Benches (seated neatly in path-side alcoves) & Sleek 2.25m Victorian Lamp Posts
    for bu, bv, bth in (
        (-100.2, -47.3, 0.0),
        (-97.5, -51.1, math.pi),
        (-104.2, -37.0, 0.5 * math.pi),
        (-110.2, -37.0, -0.5 * math.pi),
        (-91.2, -54.5, 0.5 * math.pi),
        (-87.2, -47.3, 0.0),
    ):
        _add_park_bench(bm_c, bu, bv, bth, terrain_plane)
    for lu, lv in (
        (-103.5, -52.8), (-88.5, -50.8), (-94.8, -55.5),
        (-105.4, -36.5), (-87.2, -34.5), (-115.5, -47.6),
    ):
        _add_lamp_post(bm_c, lu, lv, terrain_plane)

    # Terracotta flowerpot rows flanking glass doorway atop marble chamfer landing (omh_011) + corner stair pots
    bay_b = block_b_cfg["courtyard_geometry"]
    ch_ou, ch_ov = bay_b["chamfer_portal_center_uv"]
    z_land_top = _tz(-122.0, -56.0, terrain_plane) + float(block_b_cfg.get("plinth_offset_m", 0.58))
    th_c = math.radians(-45.0)
    pot_uvs = []
    for sgn_p in (-1.0, 1.0):
        for p_k in range(4):
            lx_p = sgn_p * (2.35 + p_k * 0.52)
            ly_p = 1.25
            pu_p = ch_ou + lx_p * math.cos(th_c) - ly_p * math.sin(th_c)
            pv_p = ch_ov + lx_p * math.sin(th_c) + ly_p * math.cos(th_c)
            pot_uvs.append((pu_p, pv_p, z_land_top, p_k))
            add_cylinder_uv(bm_c, pu_p, pv_p, 0.19, z_land_top - 0.03, z_land_top + 0.36, segs=8, mat_idx=1)
    for pu, pv in ((-119.5, -38.5), (-97.2, -60.5)):
        zp = _tz(pu, pv, terrain_plane) + 0.10
        pot_uvs.append((pu, pv, zp, 0))
        add_cylinder_uv(bm_c, pu, pv, 0.26, zp - 0.04, zp + 0.42, segs=8, mat_idx=1)

    # Block A-B Curved Barrel-Vaulted Teal Walkway Canopy
    _add_ab_curved_canopy(bm_c, ee_cfg["ab_canopy_uv"], terrain_plane)

    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    court_obj = finalize_bmesh_object(
        bm_c, "Block_B_Courtyard", col_arch, court_mats,
        confidence="Measured",
        sources=["IMG-FSE-02", "VID-06 (tour_0w/f_028)", "VID-03 (walk_omh/f_010)", "IMG-OFF-03 (campus-100)"],
        notes="Chamfer steps+star inlay, notched square fountain, orthogonal walkways, 3-ring brick planter, A-B canopy",
    )

    # 3. Block_B_Courtyard_Foliage (Clipped boxwood hedges, circular planter conifer, topiaries, flowers)
    bm_fol = bmesh.new()

    # Triangular hedges atop the 2 chamfer flanking beds
    for tri in (tri_n, tri_e):
        zc = _tz(tri[0][0], tri[0][1], terrain_plane) + 0.24
        # Slightly inset triangle for clipped hedge top
        cx_t = sum(p[0] for p in tri) / 3.0
        cy_t = sum(p[1] for p in tri) / 3.0
        tri_in = [(cx_t + 0.80 * (u - cx_t), cy_t + 0.80 * (v - cy_t)) for u, v in tri]
        add_prism_uv(bm_fol, tri_in, zc - 0.06, zc + 0.62, mat_idx=1)

    # Clipped Boxwood Hedge Perimeters framing the 4-axis cross walkways cleanly (non-overlapping!)
    hedge_runs = [
        # Fountain plaza L-corner hedges (non-overlapping L-joints!)
        (-112.0, -108.9, -54.0, -53.5), (-112.0, -111.5, -53.45, -50.8),
        (-105.5, -102.4, -54.0, -53.5), (-102.9, -102.4, -53.45, -50.8),
        (-112.0, -108.9, -44.9, -44.4), (-112.0, -111.5, -47.6, -44.95),
        (-105.5, -102.4, -44.9, -44.4), (-102.9, -102.4, -47.6, -44.95),
        # SE lawn boxwood perimeter (u in [-91.4, -84.2], v in [-60.5, -50.8])
        (-91.4, -84.2, -60.5, -60.0), (-91.4, -84.2, -51.3, -50.8),
        (-91.4, -90.9, -59.95, -51.35), (-84.7, -84.2, -59.95, -51.35),
        # SW lawn boxwood border (u in [-101.8, -94.6], clear of fountain SE corner hedge)
        (-101.8, -94.6, -60.5, -60.0), (-101.8, -94.6, -51.3, -50.8),
        (-95.1, -94.6, -59.95, -51.35),
        # NE lawn boxwood framing East of Circular Planter
        (-91.4, -84.2, -47.6, -47.1), (-84.7, -84.2, -47.05, -28.05), (-91.4, -84.2, -28.0, -27.5),
        # NW & Mid-North lawn borders (short perpendicular legs inset cleanly from horizontal runs)
        (-119.5, -108.8, -28.0, -27.5), (-119.5, -119.0, -32.4, -28.05),
        (-119.5, -108.8, -36.0, -35.5), (-119.5, -119.0, -44.5, -36.05),
        (-105.6, -100.8, -36.0, -35.5), (-105.6, -105.1, -44.2, -36.05),
        (-105.6, -100.8, -28.0, -27.5), (-105.6, -105.1, -32.4, -28.05),
    ]
    for hu0, hu1, hv0, hv1 in hedge_runs:
        _add_boxwood_hedge_run(bm_fol, hu0, hu1, hv0, hv1, terrain_plane, h=0.58, w=0.50)

    # Tall slender tiered Araucaria pine in center of 3-ring brick planter
    _add_araucaria_pine(bm_fol, cp_u, cp_v, r_base=1.18, h_tree=5.4, terrain_plane=terrain_plane)

    # Flower rings inside circular planter + rose bushes atop triangular beds + terracotta pot foliage
    n_fl = 16
    for k in range(n_fl):
        ang = 2.0 * math.pi * k / float(n_fl)
        fu = cp_u + 3.2 * math.cos(ang)
        fv = cp_v + 3.2 * math.sin(ang)
        add_cylinder_uv(bm_fol, fu, fv, 0.30, z_cp + 0.45, z_cp + 0.76, segs=6, mat_idx=2)
    for pu, pv, z_p_base, pk_i in pot_uvs:
        add_cylinder_uv(bm_fol, pu, pv, 0.21, z_p_base + 0.28, z_p_base + 0.72 + 0.03 * (pk_i % 2), segs=8, mat_idx=1)
    for tri in (tri_n, tri_e):
        cx_t = sum(p[0] for p in tri) / 3.0
        cy_t = sum(p[1] for p in tri) / 3.0
        zf = _tz(cx_t, cy_t, terrain_plane) + 0.80
        add_cylinder_uv(bm_fol, cx_t, cy_t, 0.45, zf - 0.06, zf + 0.36, segs=7, mat_idx=2)

    # Ornamental spherical topiary shrubs strictly centered in lawn beds (clear of hedges, paths & benches!)
    for su, sv, sr in (
        (-88.0, -55.5, 0.88), (-88.0, -40.5, 0.85), (-103.5, -31.5, 0.85),
        (-114.5, -30.5, 0.85), (-98.0, -56.0, 0.78), (-86.8, -32.0, 0.78),
        (-114.5, -41.5, 0.78),
    ):
        _add_shrub_cluster(bm_fol, su, sv, sr, terrain_plane, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_fol, faces=bm_fol.faces)
    fol_obj = finalize_bmesh_object(
        bm_fol, "Block_B_Courtyard_Foliage", col_land, fol_mats,
        confidence="Observed",
        sources=["IMG-FSE-02", "VID-06 (tour_0w/f_028)", "VID-03 (walk_omh/f_010)"],
        notes="Boxwood hedges, circular planter Araucaria conifer, topiary shrubs, floral borders",
    )

    return lawn_obj, court_obj, fol_obj
