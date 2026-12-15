"""Extract 3D architectural landmarks & object bounds directly from generated Blender meshes.

Queries actual world-space vertices of named objects in a `.blend` file so camera
calibration, reprojection metrics, and spatial validation use true mesh geometry
instead of duplicating builder math.

Usage:
    blender -b blend/FAST_Islamabad_Phase3_Architectural_Fidelity.blend -P scripts/metrology/extract_mesh_landmarks.py -- --out validation/mesh_landmarks_phase3.json
"""
import argparse
import json
import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.gis_loader import uv_to_xy, xy_to_uv


# Semantic landmark queries in UVZ space (u_approx, v_approx, z_approx, radius_m, mode)
# mode: 'nearest' picks mesh vertex closest to target; 'max_z'/'min_z'/'max_u'/'max_v' picks extremum inside radius.
LANDMARK_QUERIES = {
    # Block A East facade & corners
    "A_SE_corner_roof":       ("Block_A_FSM", -120.7, -19.7, 19.4, 2.5, "max_z_max_u"),
    "A_SE_corner_base":       ("Block_A_FSM", -120.7, -19.7,  2.7, 2.5, "nearest"),
    "A_SE_glass_wrap_bot":    ("Block_A_FSM", -120.7, -18.2, 10.65, 1.0, "nearest"),
    "A_NE_corner_roof":       ("Block_A_FSM", -120.7,  55.9, 19.4, 2.5, "max_z_max_u"),
    "A_NE_corner_base":       ("Block_A_FSM", -120.7,  55.9,  2.7, 2.5, "nearest"),
    "A_NE_glass_wrap_bot":    ("Block_A_FSM", -120.7,  54.2, 10.65, 1.0, "nearest"),
    "A_Pav_S_eave":           ("Block_A_FSM", -119.9,   5.9, 19.7, 2.2, "max_z_max_u"),
    "A_Pav_N_eave":           ("Block_A_FSM", -119.9,  30.2, 19.7, 2.2, "max_z_max_u"),
    "A_Pav_S_base":           ("Block_A_FSM", -120.3,   6.5,  2.7, 2.0, "nearest"),
    "A_Pav_N_base":           ("Block_A_FSM", -120.3,  29.7,  2.7, 2.0, "nearest"),
    "A_Pav_L3_soffit_S":      ("Block_A_FSM", -119.9,   6.2, 14.7, 2.0, "nearest"),
    "A_Pav_L3_soffit_N":      ("Block_A_FSM", -119.9,  30.0, 14.7, 2.0, "nearest"),
    "A_Portal_S_cornice":     ("Block_A_FSM", -119.7,  12.8, 14.6, 1.8, "nearest"),
    "A_Portal_N_cornice":     ("Block_A_FSM", -119.7,  23.4, 14.6, 1.8, "nearest"),
    "A_Portal_open_top_S":    ("Block_A_FSM", -119.8,  15.9, 12.8, 1.8, "nearest"),
    "A_Portal_open_top_N":    ("Block_A_FSM", -119.8,  20.3, 12.8, 1.8, "nearest"),
    "A_Wing_L3_soffit_mid_S": ("Block_A_FSM", -120.4,  -6.5, 14.7, 2.2, "nearest"),
    "A_Wing_L3_soffit_mid_N": ("Block_A_FSM", -120.4,  42.7, 14.7, 2.2, "nearest"),
    # Block A North & West Corners / Roof
    "A_NW_corner_roof":       ("Block_A_FSM", -152.2,  55.9, 19.4, 2.5, "max_z"),
    "A_SW_corner_roof":       ("Block_A_FSM", -152.2, -19.7, 19.4, 2.5, "max_z"),
    "A_N_Portal_W_top":       ("Block_A_FSM", -140.2,  56.5, 14.6, 2.0, "nearest"),
    "A_N_Portal_E_top":       ("Block_A_FSM", -130.6,  56.5, 14.6, 2.0, "nearest"),
    "A_N_Pav_eave_W":         ("Block_A_FSM", -144.0,  56.4, 19.6, 2.2, "max_z"),
    "A_N_Pav_eave_E":         ("Block_A_FSM", -126.8,  56.4, 19.6, 2.2, "max_z"),
    "A_Dome_apex":            ("Block_A_Dome", -128.0, 18.1, 25.5, 2.5, "max_z"),
    "A_Dome_S_drum_top":      ("Block_A_Dome", -128.0, 14.4, 21.8, 2.2, "nearest"),
    "A_Dome_N_drum_top":      ("Block_A_Dome", -128.0, 21.8, 21.8, 2.2, "nearest"),
    "A_Roof_SW_penthouse":    ("Block_A_Roof_Structures", -144.0, -11.5, 22.0, 3.5, "max_z"),
    # East Landing & FSM Courtyard
    "A_East_Landing_SE":      ("Block_A_East_Landing", -115.6, 11.5, 2.6, 2.0, "nearest"),
    "A_East_Landing_NE":      ("Block_A_East_Landing", -115.6, 24.7, 2.6, 2.0, "nearest"),
    "Court_Fountain_apex":    ("FSM_Courtyard", -97.8,  18.1,  4.5, 2.0, "max_z"),
    "Court_Fountain_Rim_SE":  ("FSM_Courtyard", -95.4,  15.7,  2.6, 1.8, "nearest"),
    "Court_Fountain_Rim_NE":  ("FSM_Courtyard", -95.4,  20.5,  2.6, 1.8, "nearest"),
    "Court_Fountain_Rim_NW":  ("FSM_Courtyard", -100.2, 20.5,  2.6, 1.8, "nearest"),
    "Court_Steps_Ave_S":      ("FSM_Courtyard", -83.0,  15.7,  1.4, 2.2, "nearest"),
    "Court_Steps_Ave_N":      ("FSM_Courtyard", -83.0,  20.5,  1.4, 2.2, "nearest"),
    "Court_NE_Planter_S":     ("FSM_Courtyard", -96.0,  36.0,  2.2, 2.5, "nearest"),
    "Court_NE_Planter_E":     ("FSM_Courtyard", -90.2,  41.8,  2.2, 2.5, "nearest"),
    "Court_NE_Planter_N":     ("FSM_Courtyard", -96.0,  47.6,  2.2, 2.5, "nearest"),
    "Court_NE_Planter_W":     ("FSM_Courtyard", -101.8, 41.8,  2.2, 2.5, "nearest"),
    "Court_SE_Amphi_N":       ("FSM_Courtyard", -97.5,   2.5,  2.2, 2.5, "nearest"),
    "Court_Flagpole_top":     ("FSM_Courtyard", -101.5, -19.2, 10.6, 2.5, "max_z"),
    "Court_Fountain_Plaza_SE":("FSM_Courtyard", -93.1,  13.4,  2.0, 2.0, "nearest"),
    "Court_Fountain_Plaza_NE":("FSM_Courtyard", -93.1,  22.8,  2.0, 2.0, "nearest"),
    # Block B, C, D Macro Anchors (for cross-building scenes)
    "B_N_corner_roof":        ("Block_B_FSE", -104.5, -21.5, 18.0, 4.0, "max_z"),
    "C_NW_roof":              ("Block_C_Computing", -64.5, -54.96, 34.62, 4.5, "max_z"),
    "C_NE_roof":              ("Block_C_Computing", -17.0, -54.96, 34.62, 4.5, "max_z"),
    "C_plaque_center":        ("Block_C_Computing", -72.23, -55.50, 4.0, 2.0, "nearest"),
    "C_NW_tower_base":        ("Block_C_Computing", -71.67, -54.96, 1.25, 2.5, "nearest"),
    "C_NW_col_top":           ("Block_C_Computing", -63.57, -54.96, 10.55, 2.5, "nearest"),
    "C_NE_col_top":           ("Block_C_Computing", -18.07, -54.96, 10.55, 2.5, "nearest"),
    "C_Pergola_NW_top":       ("Block_C_Terraces_Canopies", -64.0, -47.10, 6.57, 1.0, "max_z"),
    "C_Pergola_Mid_top":      ("Block_C_Terraces_Canopies", -40.80, -47.10, 6.57, 1.0, "max_z"),
    "C_Pergola_NE_top":       ("Block_C_Terraces_Canopies", -17.6, -47.10, 6.57, 1.0, "max_z"),
    "C_Plaza_NW_curb":        ("Block_C_North_Plaza", -72.2, -45.5, 1.28, 2.5, "nearest"),
    # Phase 5 Block C Architectural & CS Lawn Landmarks (Pass 1 synced heights & 8.60m towers)
    "C_NW_Tower_Outer_Top":   ("Block_C_Computing", -72.17, -54.96, 34.62, 2.2, "max_z"),
    "C_NW_Tower_Inner_Top":   ("Block_C_Computing", -63.57, -54.96, 34.62, 2.2, "max_z"),
    "C_NE_Tower_Outer_Top":   ("Block_C_Computing",  -9.47, -54.96, 34.62, 2.2, "max_z"),
    "C_NE_Tower_Inner_Top":   ("Block_C_Computing", -18.07, -54.96, 34.62, 2.2, "max_z"),
    "C_L4_Cornice_NW":        ("Block_C_Computing", -72.62, -54.51, 22.86, 2.2, "max_z"),
    "C_L4_Cornice_NE":        ("Block_C_Computing",  -9.02, -54.51, 22.86, 2.2, "max_z"),
    "C_G1_Fascia_NW":         ("Block_C_Computing", -72.17, -54.96, 10.55, 2.2, "nearest"),
    "C_G1_Fascia_Mid":        ("Block_C_Computing", -40.82, -54.96, 10.55, 2.2, "nearest"),
    "C_G1_Fascia_NE":         ("Block_C_Computing",  -9.47, -54.96, 10.55, 2.2, "nearest"),
    "C_Fin_Bay0_Top":         ("Block_C_Computing", -63.57, -57.30, 34.60, 2.2, "max_z"),
    "C_Fin_Bay6_Top":         ("Block_C_Computing", -45.37, -57.30, 34.60, 2.2, "max_z"),
    "C_Fin_Bay12_Top":        ("Block_C_Computing", -27.17, -57.30, 34.60, 2.2, "max_z"),
    "C_SW_Corner_L7_Top":     ("Block_C_Computing", -72.17, -82.73, 34.55, 2.5, "max_z"),
    "C_SE_Corner_L7_Top":     ("Block_C_Computing",  -9.47, -82.73, 34.55, 2.5, "max_z"),
    "C_SW_L4_Cornice":        ("Block_C_Computing", -73.59, -83.21, 22.86, 2.5, "max_z"),
    "C_SE_L4_Cornice":        ("Block_C_Computing",  -8.99, -83.21, 22.86, 2.5, "max_z"),
    "C_Penthouse_NW_Canopy":  ("Block_C_Roof_Structures", -72.30, -54.64, 37.15, 2.2, "nearest"),
    "C_Penthouse_NE_Canopy":  ("Block_C_Roof_Structures",  -9.34, -54.64, 37.15, 2.2, "nearest"),
    "C_Penthouse_NW_Roof":    ("Block_C_Roof_Structures", -67.87, -54.64, 37.15, 2.5, "max_z"),
    "C_Penthouse_NE_Roof":    ("Block_C_Roof_Structures", -13.77, -54.64, 37.15, 2.5, "max_z"),
    "C_Penthouse_SW_Outer":   ("Block_C_Roof_Structures", -72.17, -82.19, 37.17, 1.5, "max_z"),
    "C_Penthouse_SW_Inner":   ("Block_C_Roof_Structures", -63.57, -82.19, 37.17, 1.5, "max_z"),
    "C_South_Roof_Bay6":      ("Block_C_Computing", -45.37, -82.73, 34.60, 2.2, "max_z"),
    "C_South_Roof_Bay12":     ("Block_C_Computing", -27.17, -82.73, 34.60, 2.2, "max_z"),
    "C_Skylight_W_Apex":      ("Block_C_Roof_Structures", -51.82, -69.85, 35.50, 2.8, "max_z"),
    "C_Skylight_E_Apex":      ("Block_C_Roof_Structures", -29.82, -69.85, 35.50, 2.8, "max_z"),
    "C_L2_Canopy_NW":         ("Block_C_Terraces_Canopies", -63.42, -54.61, 13.78, 2.0, "nearest"),
    "C_L2_Canopy_NE":         ("Block_C_Terraces_Canopies", -18.22, -54.61, 13.78, 2.0, "nearest"),
    "C_L3_Canopy_NW_W":       ("Block_C_Terraces_Canopies", -71.99, -54.64, 17.80, 2.0, "nearest"),
    "C_L3_Canopy_NE_E":       ("Block_C_Terraces_Canopies",  -9.65, -54.64, 17.80, 2.0, "nearest"),
    "C_Bridge_Roof_NW":       ("Block_C_BC_Bridge", -79.25, -71.60, 14.17, 2.2, "max_z"),
    "C_Bridge_Roof_NE":       ("Block_C_BC_Bridge", -71.90, -71.60, 14.17, 2.2, "max_z"),
    "C_Plaza_NE_Corner":      ("Block_C_North_Plaza",  -9.20, -45.50,  1.28, 2.5, "nearest"),
    "C_Lawn_Banyan_Center":   ("Lawn_CS", -64.00, -22.50, 2.90, 3.0, "max_z"),
    "C_Lawn_Gazebo_SW_Apex":  ("Lawn_CS", -68.20, -37.20, 6.90, 2.5, "max_z"),
    "C_Lawn_Gazebo_SE_Apex":  ("Lawn_CS", -14.20, -37.20, 6.80, 2.5, "max_z"),
    "D_NW_roof":              ("Block_D_Computing", -4.5,  -54.5, 20.0, 4.0, "max_z"),
    "D_NE_roof":              ("Block_D_Computing", 40.5,  -54.5, 20.0, 4.0, "max_z"),
    # Phase 4 Block B Architectural & Front Garden Landmarks
    "B_Ch_Portal_N_cornice":  ("Block_B_FSE", -124.0, -55.4, 15.4, 1.4, "max_z"),
    "B_Ch_Portal_E_cornice":  ("Block_B_FSE", -114.2, -65.2, 15.4, 1.4, "max_z"),
    "B_Ch_Portal_Crown_N":    ("Block_B_FSE", -122.0, -56.2, 15.4, 1.5, "max_z"),
    "B_Ch_Portal_Crown_E":    ("Block_B_FSE", -115.2, -63.2, 15.4, 1.5, "max_z"),
    "B_Ch_Portal_base_N":     ("Block_B_FSE", -122.0, -56.2,  2.75, 2.2, "nearest"),
    "B_Ch_Portal_base_E":     ("Block_B_FSE", -115.2, -63.2,  2.75, 2.2, "nearest"),
    "B_Ch_Portal_L2_N":       ("Block_B_FSE", -122.0, -56.2, 14.10, 1.8, "nearest"),
    "B_Ch_Portal_L2_E":       ("Block_B_FSE", -115.2, -63.2, 14.10, 1.8, "nearest"),
    "B_Ch_Portal_L1_N":       ("Block_B_FSE", -122.0, -56.2, 10.48, 1.8, "nearest"),
    "B_Ch_Portal_L1_E":       ("Block_B_FSE", -115.2, -63.2, 10.48, 1.8, "nearest"),
    "B_Ch_Door_bot_N":        ("Block_B_FSE", -120.2, -58.0,  2.75, 1.8, "nearest"),
    "B_Ch_Door_bot_E":        ("Block_B_FSE", -117.0, -61.2,  2.75, 1.8, "nearest"),
    "B_Ch_Door_top_N":        ("Block_B_FSE", -120.2, -58.0, 11.40, 1.8, "nearest"),
    "B_Ch_Door_top_E":        ("Block_B_FSE", -117.0, -61.2, 11.40, 1.8, "nearest"),
    "B_N_Wing_mid_L1":        ("Block_B_FSE", -123.6, -46.6, 10.5, 2.0, "nearest"),
    "B_E_Wing_mid_L1":        ("Block_B_FSE", -105.4, -64.8, 10.5, 2.0, "nearest"),
    "B_NStair_S_cornice":     ("Block_B_Stair_North", -120.4, -37.8, 15.4, 2.0, "max_z"),
    "B_NStair_N_cornice":     ("Block_B_Stair_North", -120.4, -30.2, 15.4, 2.0, "max_z"),
    "B_NStair_S_L1":          ("Block_B_Stair_North", -120.4, -37.8, 10.3, 1.8, "nearest"),
    "B_NStair_N_L1":          ("Block_B_Stair_North", -120.4, -30.2, 10.3, 1.8, "nearest"),
    "B_NStair_S_base":        ("Block_B_Stair_North", -120.4, -37.8,  2.8, 2.0, "nearest"),
    "B_NStair_N_base":        ("Block_B_Stair_North", -120.4, -30.2,  2.8, 2.0, "nearest"),
    "B_EStair_W_cornice":     ("Block_B_Stair_East",  -96.6, -61.6, 15.4, 2.0, "max_z"),
    "B_EStair_E_cornice":     ("Block_B_Stair_East",  -89.0, -61.6, 15.4, 2.0, "max_z"),
    "B_EStair_W_base":        ("Block_B_Stair_East",  -96.6, -61.6,  2.8, 2.0, "nearest"),
    "B_EStair_E_base":        ("Block_B_Stair_East",  -89.0, -61.6,  2.8, 2.0, "nearest"),
    "B_Corner_NE_North_roof": ("Block_B_FSE", -124.0, -22.5, 15.4, 2.2, "max_z"),
    "B_Corner_NE_North_base": ("Block_B_FSE", -124.0, -22.5,  2.9, 2.2, "nearest"),
    "B_Corner_NE_East_roof":  ("Block_B_FSE",  -79.0, -65.2, 15.4, 2.2, "max_z"),
    "B_Corner_NE_East_base":  ("Block_B_FSE",  -79.0, -65.2,  2.8, 2.2, "nearest"),
    "B_Corner_SE_roof":       ("Block_B_FSE",  -79.0, -87.0, 15.4, 2.2, "max_z"),
    "B_Corner_SE_base":       ("Block_B_FSE",  -79.0, -87.0,  2.8, 2.2, "nearest"),
    "B_Corner_SW_roof":       ("Block_B_FSE", -149.4, -87.0, 15.4, 2.2, "max_z"),
    "B_Corner_SW_base":       ("Block_B_FSE", -149.4, -87.0,  2.8, 2.2, "nearest"),
    "B_Corner_NW_roof":       ("Block_B_FSE", -149.4, -22.5, 15.4, 2.2, "max_z"),
    "B_Corner_NW_base":       ("Block_B_FSE", -149.4, -22.5,  2.9, 2.2, "nearest"),
    "B_Dome_apex":            ("Block_B_Dome", -124.2, -65.4, 23.0, 2.8, "max_z"),
    "B_Dome_drum_NE":         ("Block_B_Dome", -122.0, -63.2, 19.0, 2.4, "nearest"),
    "B_Domelet_North_apex":   ("Block_B_Dome", -125.55, -24.05, 17.5, 2.0, "max_z"),
    "B_Domelet_East_apex":    ("Block_B_Dome",  -80.55, -66.75, 17.5, 2.0, "max_z"),
    "B_Domelet_SE_apex":      ("Block_B_Dome",  -80.55, -85.45, 17.5, 2.0, "max_z"),
    "B_Domelet_SW_apex":      ("Block_B_Dome", -147.85, -85.45, 17.5, 2.0, "max_z"),
    "B_Pavilion_SW_apex":     ("Block_B_Roof_Structures", -136.5, -75.0, 18.6, 2.2, "max_z"),
    "B_Fount_apex":           ("Block_B_Courtyard", -107.2, -49.2,  4.8, 2.2, "max_z"),
    "B_Fount_Rim_NE":         ("Block_B_Courtyard", -104.8, -46.8,  2.7, 2.0, "nearest"),
    "B_Fount_Rim_SW":         ("Block_B_Courtyard", -109.6, -51.6,  2.7, 2.0, "nearest"),
    "B_Planter_E":            ("Block_B_Courtyard",  -88.4, -34.5,  2.2, 2.4, "nearest"),
    "B_Planter_W":            ("Block_B_Courtyard",  -99.6, -34.5,  2.2, 2.4, "nearest"),
    "B_Planter_Pine_top":     ("Block_B_Courtyard_Foliage", -94.0, -34.5,  8.2, 2.6, "max_z"),
    "B_BC_Bridge_roof_W":     ("Block_C_Computing", -79.0, -74.6, 15.2, 2.4, "max_z"),
    "B_BC_Bridge_roof_E":     ("Block_C_Computing", -72.2, -74.6, 15.2, 2.4, "max_z"),
    "B_N_EndBay_E_L1":        ("Block_B_FSE", -128.0, -24.5, 10.48, 2.0, "nearest"),
    "B_Corner_NE_North_L1":   ("Block_B_FSE", -128.0, -22.5, 10.48, 2.0, "nearest"),
}


def query_mesh_landmarks():
    out_lm = {}
    missing = []
    # Fallback mapping so older Phase 2 monoliths still resolve Dome/Landing/Courtyard
    fallback_objs = {
        "Block_A_Dome": "Block_A_FSM",
        "Block_A_East_Landing": "Block_A_FSM",
        "Block_A_Roof_Structures": "Block_A_FSM",
        "FSM_Courtyard": "Site_Sports_Courts_And_Fountain",
    }
    # Cache world-space vertices + uvz per referenced object
    obj_verts = {}
    for obj_name in set(v[0] for v in LANDMARK_QUERIES.values()):
        obj = bpy.data.objects.get(obj_name) or bpy.data.objects.get(fallback_objs.get(obj_name, ""))
        if obj is None or obj.type != "MESH":
            obj_verts[obj_name] = []
            continue
        mw = obj.matrix_world
        pts = []
        for vert in obj.data.vertices:
            w = mw @ vert.co
            u, v = xy_to_uv(w.x, w.y)
            pts.append((w.x, w.y, w.z, u, v))
        obj_verts[obj_name] = pts

    for lm_name, (obj_name, tu, tv, tz, rad, mode) in LANDMARK_QUERIES.items():
        pts = obj_verts.get(obj_name, [])
        if not pts:
            missing.append((lm_name, f"missing object {obj_name}"))
            continue
        cands = [p for p in pts if math.sqrt((p[3] - tu)**2 + (p[4] - tv)**2 + (p[2] - tz)**2) <= rad]
        if not cands:
            # Fallback to closest vertex anywhere in object if slightly outside search radius
            cands = [min(pts, key=lambda p: (p[3] - tu)**2 + (p[4] - tv)**2 + (p[2] - tz)**2)]
        if mode == "max_z":
            best = max(cands, key=lambda p: p[2])
        elif mode == "max_z_max_u":
            mz = max(p[2] for p in cands)
            top = [p for p in cands if p[2] >= mz - 0.15]
            best = max(top, key=lambda p: p[3])
        else:
            best = min(cands, key=lambda p: (p[3] - tu)**2 + (p[4] - tv)**2 + (p[2] - tz)**2)

        dist = math.sqrt((best[3] - tu)**2 + (best[4] - tv)**2 + (best[2] - tz)**2)
        out_lm[lm_name] = {
            "object": obj_name,
            "world_xyz": [round(best[0], 4), round(best[1], 4), round(best[2], 4)],
            "uvz": [round(best[3], 4), round(best[4], 4), round(best[2], 4)],
            "query_offset_m": round(dist, 4),
        }

    bounds = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data.vertices:
            continue
        mw = obj.matrix_world
        us, vs, zs = [], [], []
        for vert in obj.data.vertices:
            w = mw @ vert.co
            u, v = xy_to_uv(w.x, w.y)
            us.append(u); vs.append(v); zs.append(w.z)
        bounds[obj.name] = {
            "u_range": [round(min(us), 3), round(max(us), 3)],
            "v_range": [round(min(vs), 3), round(max(vs), 3)],
            "z_range": [round(min(zs), 3), round(max(zs), 3)],
        }
    return {"landmarks": out_lm, "bounds": bounds, "missing": missing}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="validation/mesh_landmarks_phase3.json")
    args = ap.parse_args(argv)
    res = query_mesh_landmarks()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(res, f, indent=2)
    print(f"Extracted {len(res['landmarks'])} mesh-derived landmarks and {len(res['bounds'])} object bounds -> {args.out}")
    if res["missing"]:
        print("Missing:", res["missing"])


if __name__ == "__main__":
    main()
