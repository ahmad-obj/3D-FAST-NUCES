"""GIS and terrain loader for FAST-NUCES Islamabad (pure Python for Blender)."""
import json
import math
import os


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCENE_DATA_PATH = os.path.join(BASE_DIR, "gis", "campus_scene_data.json")
PARAMS_PATH = os.path.join(BASE_DIR, "measurements", "campus_parameters.json")
ROT_RAD = math.radians(30.0)
COS_R = math.cos(ROT_RAD)
SIN_R = math.sin(ROT_RAD)


def load_scene_data():
    with open(SCENE_DATA_PATH, "r") as f:
        return json.load(f)


def load_campus_parameters():
    with open(PARAMS_PATH, "r") as f:
        return json.load(f)


def uv_to_xy(u, v):
    return (u * COS_R - v * SIN_R, u * SIN_R + v * COS_R)


def xy_to_uv(x, y):
    return (x * COS_R + y * SIN_R, -x * SIN_R + y * COS_R)


def terrain_z(x, y, terrain_plane):
    """Smooth macro campus elevation (m) relative to origin datum (542.61m ASL).
    Combines DEM macro SW-to-NE slope with gentle flattening across main campus terrace.
    """
    c0, cx, cy = terrain_plane
    # Clamp extreme outer corners so distant roads stay well-behaved
    u, v = xy_to_uv(x, y)
    # Observed campus grade: FSM/Block A/B plateau ~ +2.0 to +2.8m; CS Lawn ~ +0.4m;
    # Cricket/East Parking ~ -1.8m. Macro plane gives ~1.6x stronger slope on outer edges;
    # scale gently (0.65x) so internal terraced retaining walls stay realistic (~0.5-1.5m).
    z_macro = (cx * x + cy * y) * 0.65
    return max(-3.5, min(4.5, z_macro))


def feature_ground_z(pts_2d, terrain_plane):
    cx = sum(p[0] for p in pts_2d) / len(pts_2d)
    cy = sum(p[1] for p in pts_2d) / len(pts_2d)
    return terrain_z(cx, cy, terrain_plane)
