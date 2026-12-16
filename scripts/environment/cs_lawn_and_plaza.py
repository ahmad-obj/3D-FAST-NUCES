"""Phase 5 Builder for Block C Exterior Environment: North Cafeteria Plaza, CS Lawn & Foliage.

Builds 3 clean, watertight, modular Blender objects tied strictly to Block C's
real architectural datum and verified reference imagery (2019-2026):
  1. Block_C_North_Plaza  — Elevated red-brick north cafeteria terrace (`z_top = 1.265m`),
                            9-bay (10-truss) pergola beams & purlins + retracted center-west
                            fabric awnings, West-half badminton court + net (`u=[-63.6,-50.2]`),
                            Center-East 3x6 dark-green circular picnic tables, NW/West stainless
                            balustrade, terracotta/brick planters & bins.
  2. Lawn_CS              — Undulating graded CS Lawn plateau rising smoothly from North/East
                            terrain_z (~0.0..0.9m) up to ~2.05m behind Block C's north plaza,
                            3-tier stepped brick embankment + 3 stair flights (`u=-64.5,-40.8,-16.8`),
                            paved walkways & diagonal paths, 3-ring stepped circular brick Banyan
                            planter (`u=-64.0, v=-22.5`), SW & SE octagonal gazebos, benches, lamps.
  3. CS_Lawn_Foliage      — Iconic Giant Banyan tree (`-64.0, -22.5`) with aerial prop roots
                            and 8.4m spreading canopy, painted-trunk Central Ave edge trees
                            (`u=-76.4`), East/North lawn border shade trees, and South planter palms/shrubs.
"""
import math
import random
import bmesh
from mathutils import Vector, Matrix

from core.gis_loader import load_campus_parameters, terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_oriented_strut,
    _sweep_quad_ribbon, uv_point_3d, finalize_bmesh_object,
)
from buildings.block_c_computing import _add_steel_railing_uv, _compact_finalize


def _cs_lawn_surface_z(u: float, v: float, terrain_plane) -> float:
    """Compute smooth continuous elevation (m) for CS Lawn & perimeter walkways.

    Rises to a ~2.02-2.08m landscaped plateau along the southern edge behind Block C's
    north plaza retaining embankment (v ~ -42.5..-40.0), and smoothly grades down to
    match real GIS terrain_z along the North (v=52.5) and East (u=-8.44) borders.
    """
    x, y = uv_to_xy(u, v)
    tz = terrain_z(x, y, terrain_plane)
    # Plateau target along south edge (~2.08 West to ~1.92 East)
    u_frac = max(0.0, min(1.0, (u - (-78.05)) / ( -8.44 - (-78.05))))
    z_south = 2.08 - 0.16 * u_frac
    # Smooth northward blend from v=-38 to v=48 down to tz + 0.08
    vt = max(0.0, min(1.0, (v - (-38.0)) / (48.0 - (-38.0))))
    sv = vt * vt * (3.0 - 2.0 * vt)
    # Smooth eastward edge taper along u in [-13.0, -8.44] where East footpath meets courts
    ut = max(0.0, min(1.0, (u - (-13.5)) / (-8.44 - (-13.5))))
    su = ut * ut * (3.0 - 2.0 * ut) * 0.65
    w_terr = max(sv, su * (0.45 + 0.55 * sv))
    return max(tz + 0.06, z_south * (1.0 - w_terr) + (tz + 0.08) * w_terr)


def _add_solid_annulus(bm, cu: float, cv: float, r_in: float, r_out: float,
                       z0: float, z1: float, segs: int = 24, mat_idx: int = 0):
    """Build a watertight manifold cylindrical washer/ring between r_in and r_out."""
    top_in, top_out, bot_in, bot_out = [], [], [], []
    for k in range(segs):
        ang = 2.0 * math.pi * k / float(segs)
        ca, sa = math.cos(ang), math.sin(ang)
        xi, yi = uv_to_xy(cu + r_in * ca, cv + r_in * sa)
        xo, yo = uv_to_xy(cu + r_out * ca, cv + r_out * sa)
        top_in.append(bm.verts.new((xi, yi, z1)))
        top_out.append(bm.verts.new((xo, yo, z1)))
        bot_in.append(bm.verts.new((xi, yi, z0)))
        bot_out.append(bm.verts.new((xo, yo, z0)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new([top_in[k], top_out[k], top_out[kn], top_in[kn]]).material_index = mat_idx
        bm.faces.new([bot_out[k], bot_in[k], bot_in[kn], bot_out[kn]]).material_index = mat_idx
        bm.faces.new([bot_out[k], top_out[k], top_out[kn], bot_out[kn]]).material_index = mat_idx
        bm.faces.new([top_in[k], bot_in[k], bot_in[kn], top_in[kn]]).material_index = mat_idx


def _add_octagonal_gazebo(bm, cu: float, cv: float, z_ground: float, radius: float = 2.75,
                          mat_brick: int = 5, mat_wood: int = 6, mat_wall: int = 2,
                          mat_roof: int = 7, mat_steel: int = 4):
    """Build a clean octagonal campus gazebo on a raised circular brick podium."""
    # Raised brick plinth embedded 12cm below ground
    add_cylinder_uv(bm, cu, cv, radius + 0.35, z_ground - 0.14, z_ground + 0.30, segs=16, mat_idx=mat_brick)
    # 8 perimeter columns + low brick dado/wood bench seat inside
    n_sides = 8
    r_post = radius - 0.18
    r_eave = radius + 0.42
    z_floor = z_ground + 0.30
    z_eave = z_floor + 2.65
    z_peak = z_eave + 1.45

    for k in range(n_sides):
        ang = 2.0 * math.pi * (k + 0.5) / float(n_sides)
        pu = cu + r_post * math.cos(ang)
        pv = cv + r_post * math.sin(ang)
        add_cylinder_uv(bm, pu, pv, 0.085, z_floor - 0.02, z_eave + 0.04, segs=8, mat_idx=mat_wall)
        # Skip south doorway (k == 5 or 6 facing south-ish, keep 6 segments of bench)
        ang_next = 2.0 * math.pi * (k + 1.5) / float(n_sides)
        nu = cu + r_post * math.cos(ang_next)
        nv = cv + r_post * math.sin(ang_next)
        if k != 5:
            p0 = uv_point_3d(pu, pv, z_floor + 0.44)
            p1 = uv_point_3d(nu, nv, z_floor + 0.44)
            add_oriented_strut(bm, p0, p1, 0.42, 0.08, mat_idx=mat_wood)
            p0b = uv_point_3d(pu, pv, z_floor + 0.85)
            p1b = uv_point_3d(nu, nv, z_floor + 0.85)
            add_oriented_strut(bm, p0b, p1b, 0.06, 0.32, mat_idx=mat_wood)

    # Solid watertight octagonal conical hipped canopy (top & underside thickness = 0.08m)
    vt_ring, vb_ring = [], []
    for k in range(n_sides):
        ang = 2.0 * math.pi * (k + 0.5) / float(n_sides)
        ex, ey = uv_to_xy(cu + r_eave * math.cos(ang), cv + r_eave * math.sin(ang))
        vt_ring.append(bm.verts.new((ex, ey, z_eave + 0.08)))
        vb_ring.append(bm.verts.new((ex, ey, z_eave)))
    ax, ay = uv_to_xy(cu, cv)
    v_top_apex = bm.verts.new((ax, ay, z_peak + 0.08))
    v_bot_apex = bm.verts.new((ax, ay, z_peak))
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        bm.faces.new([vt_ring[k], vt_ring[kn], v_top_apex]).material_index = mat_roof
        bm.faces.new([vb_ring[kn], vb_ring[k], v_bot_apex]).material_index = mat_roof
        bm.faces.new([vb_ring[k], vb_ring[kn], vt_ring[kn], vt_ring[k]]).material_index = mat_roof
    # Decorative steel finial
    add_cylinder_uv(bm, cu, cv, 0.05, z_peak + 0.06, z_peak + 0.45, segs=8, mat_idx=mat_steel)


def _add_tree_lobe_uv(bm, cu: float, cv: float, z0: float, trunk_h: float, canopy_r: float,
                      mat_trunk: int, mat_canopy: int, painted_trunk: bool = False,
                      mat_white: int = 0, mat_red: int = 0, seed: int = 1):
    """Build a multi-lobe shade tree with optional painted white/red lower trunk."""
    rng = random.Random(seed)
    r_trunk = max(0.16, canopy_r * 0.08)
    if painted_trunk:
        add_cylinder_uv(bm, cu, cv, r_trunk, z0 - 0.10, z0 + 1.15, segs=8, mat_idx=mat_white)
        add_cylinder_uv(bm, cu, cv, r_trunk + 0.012, z0 + 1.15, z0 + 1.55, segs=8, mat_idx=mat_red)
        add_cylinder_uv(bm, cu, cv, r_trunk * 0.90, z0 + 1.55, z0 + trunk_h, segs=8, mat_idx=mat_trunk)
    else:
        add_cylinder_uv(bm, cu, cv, r_trunk, z0 - 0.10, z0 + trunk_h, segs=8, mat_idx=mat_trunk)

    cx, cy = uv_to_xy(cu, cv)
    cz = z0 + trunk_h + canopy_r * 0.42
    lobes = [(0.0, 0.0, 0.22 * canopy_r, 0.90 * canopy_r)]
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0 + rng.uniform(-0.25, 0.25)
        dist = canopy_r * rng.uniform(0.35, 0.52)
        lobes.append((
            dist * math.cos(a),
            dist * math.sin(a),
            canopy_r * rng.uniform(-0.12, 0.18),
            canopy_r * rng.uniform(0.45, 0.65),
        ))
    for idx_l, (lx, ly, lz, lr) in enumerate(lobes):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=lr)
        rot = (
            Matrix.Rotation(rng.uniform(0.15, 2.8) + idx_l * 0.43, 3, 'Z')
            @ Matrix.Rotation(rng.uniform(0.10, 0.9) + idx_l * 0.27, 3, 'X')
        )
        for v in ret["verts"]:
            p = rot @ v.co
            v.co.x = cx + lx + p.x
            v.co.y = cy + ly + p.y
            v.co.z = cz + lz + (p.z * 0.72)
        for f in bm.faces:
            if all(v in ret["verts"] for v in f.verts):
                f.material_index = mat_canopy
                f.smooth = True


def _add_picnic_table_uv(bm, cu: float, cv: float, z_ground: float, mat_green: int, mat_steel: int):
    """Build a dark-green circular cafeteria picnic table with concentric bench ring (zero coplanar bottoms)."""
    add_cylinder_uv(bm, cu, cv, 0.08, z_ground - 0.018, z_ground + 0.72, segs=10, mat_idx=mat_steel)
    add_cylinder_uv(bm, cu, cv, 0.30, z_ground - 0.008, z_ground + 0.032, segs=12, mat_idx=mat_steel)
    add_cylinder_uv(bm, cu, cv, 0.58, z_ground + 0.72, z_ground + 0.78, segs=16, mat_idx=mat_green)
    _add_solid_annulus(bm, cu, cv, 0.78, 1.04, z_ground + 0.42, z_ground + 0.47, segs=16, mat_idx=mat_green)
    for k in range(4):
        ang = 2.0 * math.pi * (k + 0.5) / 4.0
        su = cu + 0.91 * math.cos(ang)
        sv = cv + 0.91 * math.sin(ang)
        add_cylinder_uv(bm, su, sv, 0.032, z_ground - 0.013, z_ground + 0.42, segs=6, mat_idx=mat_steel)


def _add_paved_ribbon_uv(bm, u_pts, v_pts, width: float, terrain_plane, z_offset: float,
                         thick: float = 0.14, mat_idx: int = 0):
    """Build a continuous subdivided watertight paved path ribbon following _cs_lawn_surface_z cleanly."""
    # Subdivide polyline into <= 2.2m steps so curved turf never arches into long straight spans
    dense_u, dense_v = [u_pts[0]], [v_pts[0]]
    for i in range(len(u_pts) - 1):
        du, dv = u_pts[i + 1] - u_pts[i], v_pts[i + 1] - v_pts[i]
        n_seg = max(1, int(math.ceil(math.hypot(du, dv) / 2.2)))
        for s in range(1, n_seg + 1):
            t = s / float(n_seg)
            dense_u.append(u_pts[i] + du * t)
            dense_v.append(v_pts[i] + dv * t)

    sections = []
    n = len(dense_u)
    for i in range(n):
        u0, v0 = dense_u[i], dense_v[i]
        if i == 0:
            du, dv = dense_u[1] - u0, dense_v[1] - v0
        elif i == n - 1:
            du, dv = u0 - dense_u[-2], v0 - dense_v[-2]
        else:
            du, dv = dense_u[i + 1] - dense_u[i - 1], dense_v[i + 1] - dense_v[i - 1]
        L = max(1e-5, math.hypot(du, dv))
        nu, nv = -dv / L, du / L
        hw = 0.5 * width
        ul, vl = u0 + nu * hw, v0 + nv * hw
        ur, vr = u0 - nu * hw, v0 - nv * hw
        zl = _cs_lawn_surface_z(ul, vl, terrain_plane) + z_offset
        zr = _cs_lawn_surface_z(ur, vr, terrain_plane) + z_offset
        zc = _cs_lawn_surface_z(u0, v0, terrain_plane) + z_offset
        z_top = max(zl, zr, zc)
        z_bot = min(zl, zr, zc) - thick
        p_tl = uv_point_3d(ul, vl, z_top)
        p_tr = uv_point_3d(ur, vr, z_top)
        p_br = uv_point_3d(ur, vr, z_bot)
        p_bl = uv_point_3d(ul, vl, z_bot)
        sections.append([p_tl, p_tr, p_br, p_bl])
    _sweep_quad_ribbon(bm, sections, mat_idx=mat_idx)


def build_cs_lawn_and_plaza(col_ext, col_land, mats, terrain_plane, cs_cfg=None, c_cfg=None):
    """Build Block_C_North_Plaza, Lawn_CS, and CS_Lawn_Foliage cleanly for Phase 5."""
    all_params = load_campus_parameters()
    if cs_cfg is None:
        cs_cfg = all_params["site"]["cs_lawn"]
    if c_cfg is None:
        c_cfg = all_params["buildings"]["Block_C_Computing"]

    mat_plaza = [
        mats["red_brick"],     # 0 plaza red-brick herringbone slab & planters
        mats["paver_grey"],    # 1 stone/concrete walkway & court pad
        mats["canopy_white"],  # 2 cream-white steel pergola beams & white fabric awnings
        mats["picnic_green"],  # 3 dark green circular cafeteria tables
        mats["steel"],         # 4 brushed stainless steel railings & poles
        mats["white_line"],    # 5 crisp badminton court boundary lines
        mats["chair_red"],     # 6 terracotta pots & red accents
        mats["foliage_green"], # 7 potted plaza palms/shrubs
        mats["soil_ground"],   # 8 planter soil beds
        mats["frame_dark"],    # 9 bins & dark court net hardware
    ]

    z_plaza_datum = c_cfg["shared_datum_plaza_z_m"]  # 1.22
    z_brick_top = z_plaza_datum + 0.045              # 1.265m (slab bottom 1.230m -> clears 1.22m graded plaza & fixture bottoms!)
    perg = c_cfg["north_cafeteria_pergola"]
    pu0, pu1 = perg["u_min"], perg["u_max"]          # -68.5, -13.2
    pv_front = perg["v_max"]                         # -47.10
    pv_back = perg["v_min"]                          # -54.96
    z_perg = z_plaza_datum + perg["pergola_h_m"]     # 6.52m
    z_g2 = z_plaza_datum + c_cfg["heights_above_plaza_m"]["g_l1_top"]  # 9.82m
    n_trusses = c_cfg["bay_layout"]["diagonal_trusses"]  # 11

    # =========================================================================
    # OBJECT 1: Block_C_North_Plaza (Cafeteria Plaza, Pergola, Seating, Court)
    # =========================================================================
    bm_p = bmesh.new()

    # 1. Elevated Red-Brick Terrace Slab (u=[-72.5, -9.2], v=[-54.96, -45.50])
    plaza_u0, plaza_u1 = -72.50, -9.20
    plaza_v0, plaza_v1 = -54.96, -45.50
    add_uv_box(bm_p, 0.5 * (plaza_u0 + plaza_u1), 0.5 * (plaza_v0 + plaza_v1),
               plaza_u1 - plaza_u0, plaza_v1 - plaza_v0,
               z_plaza_datum + 0.010, z_brick_top, mat_idx=0)
    # Grey concrete promenade border inset 4cm from outer plaza edges & embedded below z_brick_top
    add_uv_box(bm_p, 0.5 * (plaza_u0 + plaza_u1), -45.78,
               plaza_u1 - plaza_u0 - 0.12, 0.46, z_brick_top - 0.028, z_brick_top + 0.016, mat_idx=1)
    add_uv_box(bm_p, plaza_u0 + 0.28, 0.5 * (plaza_v0 + (-46.04)),
               0.46, (-46.04) - plaza_v0 - 0.10, z_brick_top - 0.015, z_brick_top + 0.020, mat_idx=1)

    # 2. Integrated 9-Bay (10-Truss) North Cafeteria Pergola Tie-Beams, Purlins & Retracted Shade Pouches
    # Trusses span strictly u=[-64.0, -17.6] leaving NW/NE portals 100% open (drone_wm8/f_020, tour_px1/f_006, walk_6p8/f_024)!
    truss_us = [pu0 + (pu1 - pu0) * (k / float(n_trusses - 1)) for k in range(n_trusses)]
    for b in range(n_trusses - 1):
        bu0 = truss_us[b] + 0.02
        bu1 = truss_us[b + 1] - 0.02
        bu_c = 0.5 * (bu0 + bu1)
        bw = bu1 - bu0
        # Twin front eaves beams (depth 0.10m < 0.16m post, embedded into posts)
        add_uv_box(bm_p, bu_c, pv_front, bw, 0.10, z_perg + 0.01, z_perg + 0.11, mat_idx=2)
        add_uv_box(bm_p, bu_c, pv_front, bw, 0.10, z_perg + 0.25, z_perg + 0.35, mat_idx=2)

        # 5 sloped longitudinal steel purlins aligned cleanly to steep 35-deg truss chords
        z_wall_top = z_g2 - 0.14
        z_post_top = z_perg + 0.34
        n_rows = 4
        for r_i in range(n_rows + 1):
            tv = r_i / float(n_rows)
            vr = pv_front + (pv_back - pv_front) * tv
            zr = z_post_top + (z_wall_top - z_post_top) * tv
            pw_purlin = (bw - 0.03) if r_i == 0 else bw
            add_uv_box(bm_p, bu_c, vr, pw_purlin, 0.08, zr - 0.01, zr + 0.09, mat_idx=2)

        # Compact retracted white pleated awning bundles in central-west bays only (tour_px1/f_006, walk_6p8/f_024)
        if b in (2, 3, 4, 5):
            vf_s = pv_front
            vb_s = pv_front + (pv_back - pv_front) * 0.14
            zf_s = z_post_top + 0.04
            zb_s = z_post_top + (z_wall_top - z_post_top) * 0.14 + 0.05
            for p_k in range(3):
                pu_a = bu0 + 0.05 + (bw - 0.10) * (p_k / 3.0) + 0.02
                pu_b = bu0 + 0.05 + (bw - 0.10) * ((p_k + 1.0) / 3.0) - 0.02
                pu_m = 0.5 * (pu_a + pu_b)
                sections = []
                for uu, dz in ((pu_a, 0.0), (pu_m, -0.22), (pu_b, 0.0)):
                    p_tl = uv_point_3d(uu, vb_s, zb_s + dz + 0.024)
                    p_tr = uv_point_3d(uu, vf_s, zf_s + dz + 0.024)
                    p_br = uv_point_3d(uu, vf_s, zf_s + dz)
                    p_bl = uv_point_3d(uu, vb_s, zb_s + dz)
                    sections.append([p_tl, p_tr, p_br, p_bl])
                _sweep_quad_ribbon(bm_p, sections, mat_idx=2)

    # 3. Clean 3-Row x 6-Col Dark-Green Circular Picnic Tables on Center-East / East Half (Left side looking at Block C front; tour_wk/f_024, walk_omh/f_015, promo_3am/f_004)
    for r_i in range(3):
        tv_tab = -53.20 + r_i * 2.65
        for c_i in range(6):
            tu_tab = -47.60 + c_i * 5.80
            _add_picnic_table_uv(bm_p, tu_tab, tv_tab, z_brick_top, mat_green=3, mat_steel=4)

    # 4. West-Half Outdoor Badminton Court (Right side looking at Block C front; u=[-65.8, -52.4], v=[-51.8, -47.2] leaving colonnade promenade clear; tour_wk/f_024, walk_omh/f_015)
    c_u0, c_u1 = -65.8, -52.4
    c_v0, c_v1 = -51.8, -47.2
    c_uc, c_vc = 0.5 * (c_u0 + c_u1), 0.5 * (c_v0 + c_v1)
    add_uv_box(bm_p, c_uc, c_vc, 13.4, 4.6, z_brick_top - 0.024, z_brick_top + 0.012, mat_idx=1)
    lw = 0.06
    # All z planes >= 7mm apart: brick bottom=1.230, pad_bot=1.241, lv0=1.249, lu0=1.257, brick_top=1.265, pad_top=1.277, lu1=1.285, lv1=1.293
    z_lu0, z_lu1 = z_brick_top - 0.008, z_brick_top + 0.020
    z_lv0, z_lv1 = z_brick_top - 0.016, z_brick_top + 0.028
    for lv in (c_v0 + 0.15, c_v1 - 0.15):
        add_uv_box(bm_p, c_uc, lv, 13.0, lw, z_lu0, z_lu1, mat_idx=5)
    add_uv_box(bm_p, c_uc, c_vc, 13.0, lw, z_lu0, z_lu1, mat_idx=5)
    for lu in (c_u0 + 0.25, c_u0 + 1.00, c_uc - 1.98, c_uc + 1.98, c_u1 - 1.00, c_u1 - 0.25):
        add_uv_box(bm_p, lu, c_vc, lw, 4.3, z_lv0, z_lv1, mat_idx=5)
    for nv in (c_v0 + 0.08, c_v1 - 0.08):
        add_uv_box(bm_p, c_uc, nv, 0.068, 0.068, z_brick_top - 0.029, z_brick_top + 1.55, mat_idx=4)
    # Framed translucent-look badminton net (top white headband, bottom cord, vertical straps — strictly manifold & non-coplanar)
    v_span_net = (c_v1 - c_v0) - 0.20  # v in [c_v0+0.10, c_v1-0.10], anchored cleanly 1.4cm inside each steel post
    add_uv_box(bm_p, c_uc, c_vc, 0.032, v_span_net, z_brick_top + 1.49, z_brick_top + 1.54, mat_idx=5)
    add_uv_box(bm_p, c_uc, c_vc, 0.024, v_span_net, z_brick_top + 0.78, z_brick_top + 0.805, mat_idx=9)
    for z_grid in (z_brick_top + 0.96, z_brick_top + 1.14, z_brick_top + 1.32):
        add_uv_box(bm_p, c_uc, c_vc, 0.014, v_span_net, z_grid, z_grid + 0.018, mat_idx=9)
    for k_nv in range(1, 8):
        nv_bar = (c_v0 + 0.10) + v_span_net * (k_nv / 8.0)
        add_uv_box(bm_p, c_uc, nv_bar, 0.020, 0.018, z_brick_top + 0.792, z_brick_top + 1.502, mat_idx=9)

    # 5. West Central Ave Ground Terrace + Red-Curb + 3-Rail Stainless Balustrade (tour_wk/f_023, 6p8_c_15)
    add_uv_box(bm_p, -75.75, -50.10, 6.60, 9.10, z_plaza_datum - 0.35, z_plaza_datum - 0.012, mat_idx=1)
    add_uv_box(bm_p, -74.00, -50.10, 2.90, 8.85, z_plaza_datum - 0.025, z_plaza_datum + 0.025, mat_idx=8)
    add_uv_box(bm_p, -75.60, -50.10, 0.35, 8.95, z_plaza_datum - 0.030, z_brick_top + 0.14, mat_idx=6)
    _add_steel_railing_uv(bm_p, plaza_u0 + 0.28, plaza_u0 + 0.28, plaza_v0 + 0.48, -45.92,
                          z_brick_top + 0.038, height=1.02, n_bars=3, n_posts=5, mat_idx=4)
    for ru0, ru1 in ((-72.10, -66.70), (-62.30, -43.00), (-38.60, -19.00), (-14.60, -9.50)):
        _add_steel_railing_uv(bm_p, ru0, ru1, -45.78, -45.78,
                              z_brick_top + 0.038, height=1.02, n_bars=3, n_posts=max(3, int((ru1 - ru0) / 3.2)), mat_idx=4)
    for bu_bin in (-65.2, -48.5, -33.0, -14.5):
        add_cylinder_uv(bm_p, bu_bin, -46.8, 0.22, z_brick_top - 0.025, z_brick_top + 0.85, segs=10, mat_idx=9)

    _compact_finalize(
        bm_p, "Block_C_North_Plaza", col_ext, mat_plaza,
        confidence="Measured",
        sources=["walk_6p8/f_024", "tour_wk/f_023", "tour_wk/f_024", "walk_omh/f_015", "promo_3am/f_004", "drone_wm8/frame_020"],
        notes="Phase 5 Block C North Cafeteria Plaza: red-brick terrace, 9-bay (10-truss) open pergola + retracted center awnings, West-half badminton court, Center/East 18 green round tables (3x6), West red curb & 3-bar steel railings."
    )

    # =========================================================================
    # OBJECT 2: Lawn_CS (Graded CS Lawn, Stepped South Embankment, Walkways, Banyan Planter, Gazebos)
    # =========================================================================
    mat_lawn = [
        mats["grass"],         # 0 undulating CS Lawn turf
        mats["paver_grey"],    # 1 concrete paved walkways & stair treads
        mats["red_brick"],     # 2 brick retaining tiers, Banyan planter rings & curbs
        mats["canopy_white"],  # 3 gazebo cream columns
        mats["steel"],         # 4 stair handrails & lighting hardware
        mats["soil_ground"],   # 5 planter topsoil fill
        mats["wood_warm"],     # 6 wooden benches & gazebo seats
        mats["carport_teal"],  # 7 octagonal teal/aqua tiled gazebo roof
        mats["plaque_white"],  # 8 Victorian lamp globes
        mats["frame_dark"],    # 9 dark lamp posts & bench frames
    ]
    bm_l = bmesh.new()

    lu0, lu1 = cs_cfg["u_range"]   # -78.05, -8.44
    lv0, lv1 = cs_cfg["v_range"]   # -43.0, 52.5

    # 1. Closed Watertight Graded Lawn_CS Volume (top grid + bottom grid + 4 vertical skirts)
    nu, nv = 28, 34
    us = [lu0 + (lu1 - lu0) * (i / float(nu)) for i in range(nu + 1)]
    vs = [lv0 + (lv1 - lv0) * (j / float(nv)) for j in range(nv + 1)]
    top_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    bot_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            x, y = uv_to_xy(u, v)
            zt = _cs_lawn_surface_z(u, v, terrain_plane)
            zb = terrain_z(x, y, terrain_plane) - 0.18
            top_grid[i][j] = bm_l.verts.new((x, y, zt))
            bot_grid[i][j] = bm_l.verts.new((x, y, zb))
    for i in range(nu):
        for j in range(nv):
            bm_l.faces.new([top_grid[i][j], top_grid[i + 1][j], top_grid[i + 1][j + 1], top_grid[i][j + 1]]).material_index = 0
            bm_l.faces.new([bot_grid[i][j], bot_grid[i][j + 1], bot_grid[i + 1][j + 1], bot_grid[i + 1][j]]).material_index = 0
    for i in range(nu):
        bm_l.faces.new([bot_grid[i][0], bot_grid[i + 1][0], top_grid[i + 1][0], top_grid[i][0]]).material_index = 2
        bm_l.faces.new([top_grid[i][nv], top_grid[i + 1][nv], bot_grid[i + 1][nv], bot_grid[i][nv]]).material_index = 2
    for j in range(nv):
        bm_l.faces.new([top_grid[0][j], top_grid[0][j + 1], bot_grid[0][j + 1], bot_grid[0][j]]).material_index = 2
        bm_l.faces.new([bot_grid[nu][j], bot_grid[nu][j + 1], top_grid[nu][j + 1], top_grid[nu][j]]).material_index = 2

    # 2. Stepped South Retaining Embankment & 3 Staircase Flights (v = -45.45 -> -42.50)
    # Tier walls connect directly into stair sides (+0.08m embed into stair concrete stringers) & Lawn_CS north!
    stair_centers = [-64.5, -40.8, -16.8]
    stair_hw = 2.10
    segs_u = [
        (plaza_u0, stair_centers[0] - stair_hw),
        (stair_centers[0] + stair_hw, stair_centers[1] - stair_hw),
        (stair_centers[1] + stair_hw, stair_centers[2] - stair_hw),
        (stair_centers[2] + stair_hw, plaza_u1),
    ]
    for su0, su1 in segs_u:
        if su1 - su0 < 0.5:
            continue
        smid = 0.5 * (su0 + su1)
        swid = su1 - su0 + 0.06  # positive embed into adjacent stairways -> 0 floating parts!
        z_top_em = _cs_lawn_surface_z(smid, -42.5, terrain_plane) + 0.02
        for tier_i, (tv0, tv1, frac_h) in enumerate((
            (-45.45, -44.45, 0.34),
            (-44.50, -43.48, 0.68),
            (-43.52, -42.68, 1.00),
        )):
            zh_t = z_brick_top + (z_top_em - z_brick_top) * frac_h + 0.012
            z_base_t = z_brick_top - 0.028 - tier_i * 0.025
            add_uv_box(bm_l, smid, tv1 - 0.14, swid, 0.26, z_base_t, zh_t + 0.09, mat_idx=2)
            add_uv_box(bm_l, smid, 0.5 * (tv0 + (tv1 - 0.24)), swid - 0.06, (tv1 - 0.24) - tv0,
                       z_base_t + 0.018, zh_t - 0.04, mat_idx=5)

    for sc_u in stair_centers:
        z_hi = _cs_lawn_surface_z(sc_u, -42.55, terrain_plane) + 0.04
        n_steps = 6
        for st in range(n_steps):
            stv0 = -45.46 + st * (3.00 / float(n_steps))
            stv1 = -45.46 + (st + 1) * (3.00 / float(n_steps)) + 0.02
            zh_s = z_brick_top + (z_hi - z_brick_top) * ((st + 1) / float(n_steps))
            add_uv_box(bm_l, sc_u, 0.5 * (stv0 + stv1), 2.0 * stair_hw - 0.08, (stv1 - stv0),
                       z_brick_top - 0.028 + st * 0.015, zh_s, mat_idx=1)
        for side_s in (-1.0, 1.0):
            ru_s = sc_u + side_s * (stair_hw - 0.12)
            p_r0 = uv_point_3d(ru_s, -45.35, z_brick_top + 0.90)
            p_r1 = uv_point_3d(ru_s, -42.65, z_hi + 0.90)
            add_oriented_strut(bm_l, p_r0, p_r1, 0.045, 0.045, mat_idx=4)
            add_uv_box(bm_l, ru_s, -45.35, 0.065, 0.065, z_brick_top - 0.02, z_brick_top + 0.92, mat_idx=4)
            add_uv_box(bm_l, ru_s, -44.00, 0.065, 0.065, z_brick_top - 0.02, 0.5 * (z_brick_top + z_hi) + 0.92, mat_idx=4)
            add_uv_box(bm_l, ru_s, -42.65, 0.065, 0.065, z_brick_top - 0.02, z_hi + 0.92, mat_idx=4)

    # 3. Paved Walkways (perimeter South/East/West paths + Banyan access spur; central/eastern grass unbroken!)
    _add_paved_ribbon_uv(bm_l, [lu0 + 0.1 + i * ((lu1 - lu0 - 0.2) / 14.0) for i in range(15)],
                         [-41.4] * 15, width=2.40, terrain_plane=terrain_plane, z_offset=0.095, thick=0.18, mat_idx=1)
    _add_paved_ribbon_uv(bm_l, [-9.6] * 14, [-40.2 + j * ((51.8 - (-40.2)) / 13.0) for j in range(14)],
                         width=2.30, terrain_plane=terrain_plane, z_offset=0.075, thick=0.18, mat_idx=1)
    _add_paved_ribbon_uv(bm_l, [-76.9] * 14, [-40.2 + j * ((51.8 - (-40.2)) / 13.0) for j in range(14)],
                         width=2.10, terrain_plane=terrain_plane, z_offset=0.065, thick=0.18, mat_idx=1)
    _add_paved_ribbon_uv(bm_l, [-76.2, -72.0, -68.0], [-22.5, -22.5, -22.5],
                         width=1.80, terrain_plane=terrain_plane, z_offset=0.050, thick=0.18, mat_idx=1)

    # 4. Iconic Giant Banyan 3-Tier Circular Stepped Brick Planter at (-64.0, -22.5)
    bp = cs_cfg["banyan_planter"]
    bu, bv_c = bp["cu"], bp["cv"]
    bz0 = _cs_lawn_surface_z(bu, bv_c, terrain_plane)
    _add_solid_annulus(bm_l, bu, bv_c, bp["r_mid"] - 0.04, bp["r_outer"], bz0 - 0.08, bz0 + 0.36, segs=28, mat_idx=2)
    _add_solid_annulus(bm_l, bu, bv_c, bp["r_inner"] - 0.04, bp["r_mid"], bz0 - 0.06, bz0 + 0.72, segs=28, mat_idx=2)
    _add_solid_annulus(bm_l, bu, bv_c, bp["r_inner"] - 0.65, bp["r_inner"], bz0 - 0.04, bz0 + 1.06, segs=28, mat_idx=2)
    add_cylinder_uv(bm_l, bu, bv_c, bp["r_inner"] - 0.60, bz0 - 0.02, bz0 + 0.96, segs=24, mat_idx=5)

    for g_key, (g_u, g_v, g_r) in (("SW", (-68.2, -37.2, 2.75)), ("SE", (-14.2, -37.2, 2.65))):
        gz = _cs_lawn_surface_z(g_u, g_v, terrain_plane)
        _add_octagonal_gazebo(bm_l, g_u, g_v, gz - 0.08, radius=g_r,
                              mat_brick=2, mat_wood=6, mat_wall=3, mat_roof=7, mat_steel=4)

    for bx_u in (-56.0, -47.0, -34.0, -24.0):
        bz_w = _cs_lawn_surface_z(bx_u, -39.7, terrain_plane) + 0.04
        add_uv_box(bm_l, bx_u, -39.7, 1.85, 0.55, bz_w + 0.38, bz_w + 0.46, mat_idx=6)
        add_uv_box(bm_l, bx_u, -39.92, 1.85, 0.08, bz_w + 0.46, bz_w + 0.88, mat_idx=6)
        for leg_s in (-0.75, 0.75):
            add_uv_box(bm_l, bx_u + leg_s, -39.7, 0.08, 0.50, bz_w - 0.04, bz_w + 0.38, mat_idx=9)
    for lx_u in (-72.0, -52.0, -30.0, -10.5):
        lz_w = _cs_lawn_surface_z(lx_u, -40.1, terrain_plane) + 0.04
        add_cylinder_uv(bm_l, lx_u, -40.1, 0.065, lz_w - 0.04, lz_w + 3.60, segs=8, mat_idx=9)
        add_uv_box(bm_l, lx_u, -40.1, 0.30, 0.30, lz_w + 3.60, lz_w + 4.02, mat_idx=8)

    _compact_finalize(
        bm_l, "Lawn_CS", col_land, mat_lawn,
        confidence="Measured",
        sources=["walk_omh/f_015", "solar_bq/f_001", "solar_bq/f_002", "drone_wm8/frame_016", "drone_wm8/frame_020"],
        notes="Phase 5 graded CS Lawn plateau with 3-tier South brick embankment, 3 stair flights, Banyan stepped planter at (-64,-22.5), SW/SE octagonal gazebos, walkways & lamps."
    )

    # =========================================================================
    # OBJECT 3: CS_Lawn_Foliage (Giant Banyan, Central Ave Edge Trees, Planter Shrubs)
    # =========================================================================
    mat_fol = [
        mats["bark_brown"],     # 0 trunks & branches
        mats["foliage_banyan"], # 1 Banyan olive-gold dense crown
        mats["foliage_green"],  # 2 campus shade trees & ornamental shrubs
        mats["plaque_white"],   # 3 whitewashed avenue tree trunk base
        mats["chair_red"],      # 4 red painted trunk band
    ]
    bm_f = bmesh.new()

    # 1. Iconic Giant Banyan Tree at (-64.0, -22.5) — broad low-hanging umbrella dome per drone_wm8/frame_016 & frame_024
    bz_root = bz0 + 0.92
    add_cylinder_uv(bm_f, bu, bv_c, 0.85, bz_root - 0.15, bz_root + 2.60, segs=12, mat_idx=0)
    for k in range(5):
        ang = 2.0 * math.pi * (k + 0.35) / 5.0
        pu = bu + 2.25 * math.cos(ang)
        pv = bv_c + 2.25 * math.sin(ang)
        add_oriented_strut(bm_f, uv_point_3d(pu, pv, bz_root - 0.10),
                           uv_point_3d(bu + 0.45 * math.cos(ang), bv_c + 0.45 * math.sin(ang), bz_root + 2.4),
                           0.24, 0.24, mat_idx=0)
    # Broad low umbrella crown (height ~10.6m above lawn vs tall lollipop; outer skirt dips close to stepped brick ring)
    _add_tree_lobe_uv(bm_f, bu, bv_c, bz_root - 0.10, trunk_h=2.5, canopy_r=6.8,
                      mat_trunk=0, mat_canopy=1, seed=42)
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0 + 0.25
        _add_tree_lobe_uv(bm_f, bu + 3.6 * math.cos(ang), bv_c + 3.6 * math.sin(ang),
                          bz_root - 0.10, trunk_h=1.9, canopy_r=4.2, mat_trunk=0, mat_canopy=1, seed=50 + k)

    # 2. Central Ave East-side Painted-Trunk Trees (NW Plaza curb trees in tour_wk/f_023 + CS Lawn border u=-76.2)
    for idx, (tu, tv, cr) in enumerate([
        (-74.6, -52.8, 3.0), (-74.6, -46.8, 3.1),
        (-76.2, -32.0, 3.2), (-76.2, -20.0, 3.4), (-76.2, -8.0, 3.3),
        (-76.2, 4.0, 3.5), (-76.2, 16.0, 3.4), (-76.2, 28.0, 3.5), (-76.2, 40.0, 3.3),
    ]):
        tz_t = (z_plaza_datum + 0.04) if tv < -45.0 else _cs_lawn_surface_z(tu, tv, terrain_plane)
        _add_tree_lobe_uv(bm_f, tu, tv, tz_t, trunk_h=3.4, canopy_r=cr,
                          mat_trunk=0, mat_canopy=2, painted_trunk=True, mat_white=3, mat_red=4, seed=200 + idx)

    # 3. East Border & North Perimeter CS Lawn Trees (clear of Block C and courts)
    east_north_trees = [
        (-11.4, -30.0, 3.3), (-11.4, -14.0, 3.5), (-11.4, 4.0, 3.4), (-11.4, 22.0, 3.6),
        (-28.0, 47.0, 3.4), (-46.0, 47.0, 3.8), (-62.0, 47.0, 3.5),
    ]
    for idx, (tu, tv, cr) in enumerate(east_north_trees):
        tz_t = _cs_lawn_surface_z(tu, tv, terrain_plane)
        _add_tree_lobe_uv(bm_f, tu, tv, tz_t, trunk_h=3.1, canopy_r=cr,
                          mat_trunk=0, mat_canopy=2, seed=400 + idx)

    # 4. South Stepped Planter Ornamental Topiary Shrubs & Dwarf Palms (embedded cleanly into tier soil!)
    for idx, (su0, su1) in enumerate(segs_u):
        span_u = su1 - su0
        n_shrub = max(2, int(span_u / 4.2))
        smid = 0.5 * (su0 + su1)
        z_top_em = _cs_lawn_surface_z(smid, -42.5, terrain_plane) + 0.02
        for k in range(n_shrub):
            tu_s = su0 + (k + 0.5) * (span_u / float(n_shrub))
            is_t0 = (k % 2 == 0)
            tv_s = -44.95 if is_t0 else -43.98
            zh_tier = z_brick_top + (z_top_em - z_brick_top) * (0.34 if is_t0 else 0.68)
            tz_s = zh_tier - 0.06
            _add_tree_lobe_uv(bm_f, tu_s, tv_s, tz_s, trunk_h=0.65, canopy_r=0.72,
                              mat_trunk=0, mat_canopy=2, seed=600 + idx * 20 + k)

    _compact_finalize(
        bm_f, "CS_Lawn_Foliage", col_land, mat_fol,
        confidence="Measured",
        sources=["walk_omh/f_015", "drone_wm8/frame_016", "solar_bq/f_002"],
        notes="Phase 5 CS Lawn foliage: Giant Banyan at (-64,-22.5), painted-trunk Central Ave border trees, East/North lawn border trees, South planter shrubs."
    )
