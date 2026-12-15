"""Phase 5: Authentic FAST-NUCES Islamabad Landscaping, Iconic Trees, Street Furniture & Horizon Context."""
import math
import random
import bmesh
import bpy
from mathutils import Vector
from core.gis_loader import terrain_z, uv_to_xy
from core.scene_utils import get_or_create_collection, link_obj, set_confidence
from core.arch_primitives import add_uv_box, add_cylinder_uv, uv_point_3d, finalize_bmesh_object


def _add_tree_canopy_uv(bm, cu, cv, z0, trunk_h, canopy_r, mat_trunk, mat_canopy,
                        painted_trunk=False, mat_white=0, mat_red=0, seed=1):
    """Build an organic clustered-canopy shade tree, optionally with FAST's signature white+red trunk."""
    rng = random.Random(seed)
    r_trunk = max(0.18, canopy_r * 0.085)
    if painted_trunk:
        add_cylinder_uv(bm, cu, cv, r_trunk, z0, z0 + 1.35, segs=8, mat_idx=mat_white)
        add_cylinder_uv(bm, cu, cv, r_trunk + 0.01, z0 + 1.35, z0 + 1.75, segs=8, mat_idx=mat_red)
        add_cylinder_uv(bm, cu, cv, r_trunk * 0.92, z0 + 1.75, z0 + trunk_h, segs=8, mat_idx=mat_trunk)
    else:
        add_cylinder_uv(bm, cu, cv, r_trunk, z0, z0 + trunk_h, segs=8, mat_idx=mat_trunk)

    # Multi-lobe icosphere cluster in bmesh for natural light-catching foliage silhouette
    cx, cy = uv_to_xy(cu, cv)
    cz = z0 + trunk_h + canopy_r * 0.45
    lobes = [(0.0, 0.0, 0.25 * canopy_r, 0.92 * canopy_r)]
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0 + rng.uniform(-0.25, 0.25)
        dist = canopy_r * rng.uniform(0.35, 0.52)
        lobes.append((dist * math.cos(a), dist * math.sin(a), rng.uniform(-0.1, 0.25) * canopy_r, canopy_r * rng.uniform(0.58, 0.72)))
    for dx, dy, dz, rr in lobes:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rr)
        for v in ret["verts"]:
            v.co.x = v.co.x * 1.05 + cx + dx
            v.co.y = v.co.y * 1.05 + cy + dy
            v.co.z = v.co.z * 0.78 + cz + dz
        for f in bm.faces:
            if all(v in ret["verts"] for v in f.verts):
                f.material_index = mat_canopy
                f.smooth = True


def _add_pine_tree_uv(bm, cu, cv, z0, height, base_r, mat_trunk, mat_pine):
    """Build the tiered conical Araucaria/Pine tree in the circular planter north of FSM Lawn."""
    add_cylinder_uv(bm, cu, cv, 0.30, z0, z0 + height * 0.7, segs=8, mat_idx=mat_trunk)
    cx, cy = uv_to_xy(cu, cv)
    tiers = 6
    for t in range(tiers):
        frac = t / float(tiers)
        tz0 = z0 + 1.8 + frac * (height - 2.4)
        tz1 = tz0 + (height / tiers) * 1.25
        rr = base_r * (1.0 - frac * 0.78)
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=rr, radius2=rr * 0.15, depth=tz1 - tz0)
        for v in ret["verts"]:
            v.co.x += cx
            v.co.y += cy
            v.co.z += (tz0 + tz1) * 0.5
        for f in bm.faces:
            if all(v in ret["verts"] for v in f.verts):
                f.material_index = mat_pine
                f.smooth = True


def build_landscaping_and_details(parent_col, mats, terrain_plane, osm_features, include_block_c_and_cs_lawn=True):
    """Add authentic FAST Islamabad trees, hedges, planters, benches, lamps, rooftop AC units, cars, and Margalla backdrop."""
    mat_list = [
        mats["bark_brown"],     # 0 tree trunks
        mats["foliage_green"],  # 1 green tree canopy / hedges
        mats["foliage_banyan"], # 2 iconic CS Lawn banyan olive/gold foliage
        mats["plaque_white"],   # 3 whitewashed trunk base / AC boxes
        mats["chair_red"],      # 4 red trunk band / red flower pots
        mats["red_brick"],      # 5 circular brick tree planters
        mats["frame_dark"],     # 6 black lamp posts / benches
        mats["steel"],          # 7 brushed metal / parked car trim
        mats["court_blue"],     # 8 blue cars
        mats["soil_ground"],    # 9 distant terrain / hills
    ]

    # --- 1. Trees & Planters ---
    bm_t = bmesh.new()
    # Iconic Giant Banyan/Fig Tree in CS Lawn (Phase 5 relocates this accurately inside CS_Lawn_Foliage)
    if include_block_c_and_cs_lawn:
        bx, by = uv_to_xy(-42.0, -22.0)
        bz = terrain_z(bx, by, terrain_plane) + 0.10
        add_cylinder_uv(bm_t, -42.0, -22.0, 5.4, bz - 0.2, bz + 0.48, segs=24, mat_idx=5)
        add_cylinder_uv(bm_t, -42.0, -22.0, 4.9, bz + 0.45, bz + 0.52, segs=24, mat_idx=9)
        _add_tree_canopy_uv(bm_t, -42.0, -22.0, bz + 0.5, trunk_h=3.6, canopy_r=8.2, mat_trunk=0, mat_canopy=2, seed=42)

    # Iconic Pine/Araucaria in Circular Planter North of FSM Lawn (u=-98.8, v=+44.0, drone_wm8/frame_002)
    px, py = uv_to_xy(-98.8, 44.0)
    pz = terrain_z(px, py, terrain_plane) + 0.25
    add_cylinder_uv(bm_t, -98.8, 44.0, 4.2, pz - 0.2, pz + 0.42, segs=24, mat_idx=5)
    _add_pine_tree_uv(bm_t, -98.8, 44.0, pz + 0.4, height=11.5, base_r=3.2, mat_trunk=0, mat_pine=1)

    # White-and-red painted avenue trees lining Central Walkway (u=-84.5 & -77.2, v=-38..+64)
    for idx, tv in enumerate(range(-36, 66, 9)):
        for tu_off in (-3.8, 3.6):
            if (not include_block_c_and_cs_lawn) and tu_off > 0 and tv <= 52:
                continue
            tu = -80.8 + tu_off
            tx, ty = uv_to_xy(tu, tv)
            tz = terrain_z(tx, ty, terrain_plane) + 0.15
            _add_tree_canopy_uv(bm_t, tu, tv, tz, trunk_h=3.4, canopy_r=3.3 + (idx % 3) * 0.45,
                                mat_trunk=0, mat_canopy=1, painted_trunk=True, mat_white=3, mat_red=4, seed=100 + idx * 7 + int(tu_off))

    # Trees along East footpath of CS Lawn & around Basketball/Tennis courts & North boundary
    extra_trees = [
        (-28.0, 74.0, 3.5), (-46.0, 74.0, 3.8), (-64.0, 74.0, 3.6), (-102.0, 78.0, 3.4),
        (8.0, 58.0, 3.0), (50.0, 56.0, 3.4), (50.0, 76.0, 3.2), (-5.0, -40.0, 3.2),
        (-112.0, -10.0, 2.8), (-112.0, 42.0, 2.8),
    ]
    if include_block_c_and_cs_lawn:
        extra_trees = [(-12.0, -32.0, 3.4), (-12.0, -14.0, 3.2), (-12.0, 8.0, 3.6), (-12.0, 26.0, 3.4)] + extra_trees
    for idx, (tu, tv, cr) in enumerate(extra_trees):
        tx, ty = uv_to_xy(tu, tv)
        tz = terrain_z(tx, ty, terrain_plane) + 0.12
        _add_tree_canopy_uv(bm_t, tu, tv, tz, trunk_h=3.0, canopy_r=cr, mat_trunk=0, mat_canopy=1, seed=300 + idx)

    finalize_bmesh_object(bm_t, "Landscaping_Trees_And_Planters", parent_col, mat_list,
                          confidence="Estimated", sources=["IMG-OFF-03", "VID-01", "VID-02", "VID-03"])

    # --- 2. FSM Courtyard Hedges, Flower Pots, Lamp Posts, Park Benches & Rooftop AC Condensers ---
    bm_f = bmesh.new()
    fz = terrain_z(*uv_to_xy(-99.0, 17.5), terrain_plane) + 0.30
    # Trimmed boxwood hedge borders along FSM fountain cross walkways
    for hv_off in (-3.2, 3.2):
        add_uv_box(bm_f, -109.0, 17.5 + hv_off, 10.0, 0.75, fz, fz + 0.72, mat_idx=1)
        add_uv_box(bm_f, -89.5, 17.5 + hv_off, 9.0, 0.75, fz, fz + 0.72, mat_idx=1)
    # Rows of red terracotta flower pots flanking the walkway to Block A entrance (fsm-photo-3.webp)
    for pu in range(-116, -104, 2):
        for pv_off in (-1.9, 1.9):
            add_cylinder_uv(bm_f, pu, 17.5 + pv_off, 0.24, fz + 0.08, fz + 0.48, segs=8, mat_idx=4)
            add_cylinder_uv(bm_f, pu, 17.5 + pv_off, 0.30, fz + 0.48, fz + 0.80, segs=8, mat_idx=1)
    # Park benches & black street lamps along central avenue & FSM lawn
    for bv in range(-28, 52, 16):
        bz_l = terrain_z(*uv_to_xy(-84.0, bv), terrain_plane) + 0.15
        add_uv_box(bm_f, -84.2, bv, 0.55, 1.8, bz_l + 0.40, bz_l + 0.48, mat_idx=6)
        add_uv_box(bm_f, -84.4, bv, 0.08, 1.8, bz_l + 0.48, bz_l + 0.92, mat_idx=6)
        add_cylinder_uv(bm_f, -83.2, bv + 4.0, 0.07, bz_l, bz_l + 3.8, segs=8, mat_idx=6)
        add_uv_box(bm_f, -83.2, bv + 4.0, 0.32, 0.32, bz_l + 3.8, bz_l + 4.25, mat_idx=3)

    # Rooftop AC condenser units along Block A & Block C cornices (campus-100.webp, solar_bq/f_004)
    ba_roof_z = terrain_z(*uv_to_xy(-136.45, 18.1), terrain_plane) + 0.35 + 15.75
    for av in range(-14, 52, 4):
        add_uv_box(bm_f, -121.6, av, 0.55, 0.95, ba_roof_z, ba_roof_z + 0.72, mat_idx=3)
    if include_block_c_and_cs_lawn:
        bc_roof_z = terrain_z(*uv_to_xy(-40.82, -55.0), terrain_plane) + 0.25 + 31.65
        for au in range(-68, -12, 3):
            add_uv_box(bm_f, au, -57.2, 0.95, 0.55, bc_roof_z, bc_roof_z + 0.72, mat_idx=3)

    # Representative parked cars under North solar carports (drone_wm8/frame_002)
    car_cols = [3, 7, 8]
    for c_row, cv_p in enumerate((45.0, 54.0, 63.0)):
        for k in range(7):
            cu_p = -74.0 + k * 7.2
            cz_p = terrain_z(*uv_to_xy(cu_p, cv_p), terrain_plane) + 0.08
            m_c = car_cols[(c_row + k) % 3]
            add_uv_box(bm_f, cu_p, cv_p, 1.75, 4.1, cz_p + 0.18, cz_p + 0.95, mat_idx=m_c)
            add_uv_box(bm_f, cu_p, cv_p - 0.1, 1.55, 2.2, cz_p + 0.95, cz_p + 1.48, mat_idx=m_c)

    finalize_bmesh_object(bm_f, "Site_Furniture_Hedges_And_Details", parent_col, mat_list,
                          confidence="Estimated", sources=["IMG-OFF-03", "IMG-OFF-04", "VID-01", "VID-02"])

    # --- 3. Surrounding Context (Al-Huda Building West + Margalla Hills Northern Horizon Ridge) ---
    bm_ctx = bmesh.new()
    # Neighboring Al-Huda Welfare Foundation building across West road (OSM WAY 436946348)
    for ft in osm_features:
        if ft["id"] == 436946348:
            pts = ft["local_pts"][:-1]
            hz = terrain_z(pts[0][0], pts[0][1], terrain_plane)
            vb = [bm_ctx.verts.new((p[0], p[1], hz - 1.0)) for p in pts]
            vt = [bm_ctx.verts.new((p[0], p[1], hz + 14.0)) for p in pts]
            bm_ctx.faces.new(list(reversed(vb))).material_index = 3
            bm_ctx.faces.new(vt).material_index = 3
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                bm_ctx.faces.new([vb[i], vb[j], vt[j], vt[i]]).material_index = 3

    # Smooth Distant Margalla Hills Horizon Ridge (~2.2 km North, organic multi-peak silhouette)
    ridge_pts = []
    for i in range(49):
        x = -3200.0 + i * 135.0
        y = 2200.0 + 180.0 * math.sin(i * 0.25)
        h = 155.0 + 90.0 * math.sin(i * 0.28) + 48.0 * math.cos(i * 0.62) + 22.0 * math.sin(i * 1.15)
        ridge_pts.append((x, y, h))
    base_f = [bm_ctx.verts.new((p[0], p[1] - 750.0, -4.0)) for p in ridge_pts]
    peak_v = [bm_ctx.verts.new(p) for p in ridge_pts]
    base_b = [bm_ctx.verts.new((p[0], p[1] + 950.0, -4.0)) for p in ridge_pts]
    for i in range(len(ridge_pts) - 1):
        f1 = bm_ctx.faces.new([base_f[i], base_f[i+1], peak_v[i+1], peak_v[i]])
        f2 = bm_ctx.faces.new([peak_v[i], peak_v[i+1], base_b[i+1], base_b[i]])
        f1.material_index = 9; f1.smooth = True
        f2.material_index = 9; f2.smooth = True

    finalize_bmesh_object(bm_ctx, "Context_Neighbor_And_Margalla_Hills", parent_col, mat_list,
                          confidence="Inferred", sources=["GIS-01", "VID-01", "VID-03 (e_022)"])
