#!/usr/bin/env python3
"""Register sfm_0w (0.279 px error) to campus (u, v, z) using known horizontal/vertical anchors
and read out triangulated 3D heights & offsets for Block A roof, dome, and pavilion."""
import json
import os
import sys
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from core.gis_loader import load_scene_data, uv_to_xy, xy_to_uv, terrain_z

with open(os.path.join(BASE_DIR, "validation/sfm_0w/reconstruction.json")) as f:
    rec = json.load(f)

pts_sfm = np.array(rec["points3D_xyz"], dtype=np.float64)
rgb_sfm = np.array(rec["points3D_rgb"], dtype=np.uint8)
cam = rec["cameras"]["1"]
fx, cx, cy, k1 = cam["params"]
K = np.array([[fx, 0, cx], [0, fx, cy], [0, 0, 1]], dtype=np.float64)

frames = {fr["name"]: fr for fr in rec["frames"]}

# Use 2 frames with strong 3D coverage: f_085 (full courtyard) and f_094 (Block A front + roof + dome)
# Known 2D->3D correspondence in campus (u, v, z):
data = load_scene_data()
tp = data["terrain_plane"]
z_g0 = terrain_z(*uv_to_xy(-136.48, 18.08), tp) + 0.85  # ~2.726 m
z_court = z_g0 - 0.60  # ~2.126 m

def uvz(u, v, z):
    x, y = uv_to_xy(u, v)
    return np.array([x, y, z], dtype=np.float64)

# In f_085 (same framing as tour_0w/f_022):
#   L col base (-120.0, 6.53, z_g0): (229, 14)
#   R col base (-120.0, 29.63, z_g0): (422, 19)
#   Fountain center (-97.8, 18.08, z_court): (326, 186)
#   Pine planter center (-96.5, 39.2, z_court): (530, 192)
#   Central Ave steps (-83.1, 18.08, z_court-0.45): (321, 334)
# In f_094 (same framing as tour_0w/f_024):
#   L col base (-120.0, 6.53, z_g0): (217, 166)
#   R col base (-120.0, 29.63, z_g0): (438, 171)
#   Landing SE (-114.4, 11.4, z_court): (266, 223)
#   Landing NE (-114.4, 24.8, z_court): (390, 226)
#   NS/EW intersection (-109.75, 18.08, z_court): (327, 278)

# Wait: we can triangulate the 5 shared points or simply find camera poses of f_085 & f_094 in BOTH frames!
def cam_pose_world(fr_name, obs_dict):
    fr = frames[fr_name]
    pts3d = np.array([k for k in obs_dict.keys()], dtype=np.float64)
    pts2d = np.array([obs_dict[k] for k in obs_dict.keys()], dtype=np.float64)
    ok, rv, tv = cv2.solvePnP(pts3d, pts2d, K, np.array([k1, 0, 0, 0]), flags=cv2.SOLVEPNP_ITERATIVE)
    R_w, _ = cv2.Rodrigues(rv)
    C_w = -(R_w.T @ tv.ravel())
    R_sfm = np.array(fr["R_world_to_cam"], dtype=np.float64)
    C_sfm = np.array(fr["cam_center_sfm"], dtype=np.float64)
    return C_w, R_w, C_sfm, R_sfm

obs85 = {
    tuple(uvz(-120.0, 6.53, z_g0)): (229.0, 14.0),
    tuple(uvz(-120.0, 29.63, z_g0)): (422.0, 19.0),
    tuple(uvz(-97.8, 18.08, z_court)): (326.0, 186.0),
    tuple(uvz(-96.5, 39.2, z_court)): (530.0, 192.0),
    tuple(uvz(-83.1, 18.08, z_court - 0.45)): (321.0, 334.0),
}
obs94 = {
    tuple(uvz(-120.0, 6.53, z_g0)): (217.0, 166.0),
    tuple(uvz(-120.0, 29.63, z_g0)): (438.0, 171.0),
    tuple(uvz(-114.4, 11.4, z_court)): (266.0, 223.0),
    tuple(uvz(-114.4, 24.8, z_court)): (390.0, 226.0),
    tuple(uvz(-109.75, 18.08, z_court)): (327.0, 278.0),
    tuple(uvz(-120.0, 6.53, z_g0 + 12.15)): (208.0, 79.0),
    tuple(uvz(-120.0, 29.63, z_g0 + 12.15)): (453.0, 84.0),
}
Cw85, Rw85, Cs85, Rs85 = cam_pose_world("f_085_t085.0.jpg", obs85)
Cw94, Rw94, Cs94, Rs94 = cam_pose_world("f_094_t094.0.jpg", obs94)
print("World cam f_085:", np.round(Cw85, 2), "uvz:", (*[round(v,2) for v in xy_to_uv(Cw85[0], Cw85[1])], round(Cw85[2],2)))
print("World cam f_094:", np.round(Cw94, 2), "uvz:", (*[round(v,2) for v in xy_to_uv(Cw94[0], Cw94[1])], round(Cw94[2],2)))

# Align SfM frame to World frame using R_align = Rw.T @ Rsfm (averaged across f_074..f_095 cameras!)
# Let's compute R_world_from_sfm from f_085 & f_094 rotations:
R_ws_85 = Rw85.T @ Rs85
R_ws_94 = Rw94.T @ Rs94
U, _, Vt = np.linalg.svd(R_ws_85 + R_ws_94)
R_ws = U @ Vt
if np.linalg.det(R_ws) < 0:
    U[:, -1] *= -1; R_ws = U @ Vt

# Compute scale from camera trajectory baseline (f_074..f_095 or f_085<->f_094)
# Wait: compare Cw94 - Cw85 vs R_ws @ (Cs94 - Cs85)
d_w = np.linalg.norm(Cw94 - Cw85)
d_s = np.linalg.norm(Cs94 - Cs85)
scale = d_w / d_s
# Translation from mean of f_085 and f_094:
t_ws = 0.5 * ((Cw85 - scale * (R_ws @ Cs85)) + (Cw94 - scale * (R_ws @ Cs94)))
print(f"Sim(3) scale = {scale:.3f}, baseline_w = {d_w:.2f}m, baseline_sfm = {d_s:.2f}")

pts_w = (scale * (R_ws @ pts_sfm.T)).T + t_ws
uvs = np.array([xy_to_uv(p[0], p[1]) for p in pts_w])
zs = pts_w[:, 2]

# Print vertical Z histogram on Block A roof & dome region (u in [-140, -118], v in [-20, 56])!
mask_a = (uvs[:, 0] > -145) & (uvs[:, 0] < -118) & (uvs[:, 1] > -20) & (uvs[:, 1] < 56) & (zs > z_g0 - 1.0)
print("Block A 3D points:", mask_a.sum())
# Dome region: u in [-136, -122], v in [12, 24], z > z_g0 + 16
mask_dome = mask_a & (uvs[:, 0] > -136) & (uvs[:, 0] < -122) & (uvs[:, 1] > 12) & (uvs[:, 1] < 24) & (zs > z_g0 + 16.5)
if mask_dome.sum() > 3:
    dp = pts_w[mask_dome]
    duv = uvs[mask_dome]
    dz = zs[mask_dome]
    print(f"Dome cluster ({mask_dome.sum()} pts):")
    print(f"  u range: [{duv[:,0].min():.2f}, {duv[:,0].max():.2f}] median={np.median(duv[:,0]):.2f}")
    print(f"  v range: [{duv[:,1].min():.2f}, {duv[:,1].max():.2f}] median={np.median(duv[:,1]):.2f}")
    print(f"  z max above z_g0: {(dz.max() - z_g0):.2f} m (95th pct: {(np.percentile(dz, 95) - z_g0):.2f} m)")

# Wing roof region: v in [-15, 3] or [33, 52], u in [-135, -119], z > z_g0 + 14
mask_wing_roof = mask_a & ((uvs[:, 1] < 3) | (uvs[:, 1] > 33)) & (uvs[:, 0] > -135) & (zs > z_g0 + 14.0) & (zs < z_g0 + 19.0)
if mask_wing_roof.sum() > 10:
    print(f"Wing roof ({mask_wing_roof.sum()} pts): z_rel_g0 median={np.median(zs[mask_wing_roof]) - z_g0:.2f} m, 90th={np.percentile(zs[mask_wing_roof], 90) - z_g0:.2f} m")
