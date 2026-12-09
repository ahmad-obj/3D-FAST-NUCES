#!/usr/bin/env python3
"""
Phase 2.2a — PyCOLMAP Structure-from-Motion pipeline on campus drone sweeps.
Reconstructs sparse metric-scale-ready 3D geometry & camera poses (SINGLE camera mode),
exports compact JSON + PLY under validation/sfm_<seq>/, and cleans heavy SQLite .db files.
"""
import argparse
import glob
import json
import os
import sys
import time
import cv2
import numpy as np
import pycolmap

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def extract_6p8_drone_frames(out_dir: str) -> int:
    os.makedirs(out_dir, exist_ok=True)
    existing = sorted(glob.glob(os.path.join(out_dir, "*.jpg")))
    if len(existing) >= 45:
        return len(existing)
    vid = os.path.join(BASE_DIR, "references", "videos", "6P8L5t4QojY.mp4")
    cap = cv2.VideoCapture(vid)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    segments = [(16.0, 88.0, 0.8), (420.0, 444.0, 0.8)]
    saved = 0
    for t_start, t_end, dt in segments:
        t = t_start
        while t <= t_end:
            fidx = int(round(t * fps))
            if fidx >= total:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
            ok, frame = cap.read()
            if ok:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                lap = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                if lap > 65.0:
                    out = os.path.join(out_dir, f"f_{saved:03d}_t{t:05.1f}.jpg")
                    cv2.imwrite(out, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 94])
                    saved += 1
            t += dt
    cap.release()
    print(f"[extract_6p8] extracted {saved} drone frames -> {out_dir}")
    return saved


def run_colmap_seq(seq_name: str, image_dir: str, exhaustive_limit: int = 110) -> dict:
    t0 = time.time()
    out_dir = os.path.join(BASE_DIR, "validation", f"sfm_{seq_name}")
    os.makedirs(out_dir, exist_ok=True)
    db_path = os.path.join(out_dir, "database.db")
    sparse_dir = os.path.join(out_dir, "sparse")
    os.makedirs(sparse_dir, exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    imgs = sorted(glob.glob(os.path.join(image_dir, "*.jpg")))
    if not imgs:
        raise RuntimeError(f"No images in {image_dir}")
    print(f"[SfM:{seq_name}] {len(imgs)} images")

    ext_opts = pycolmap.FeatureExtractionOptions()
    ext_opts.use_gpu = False
    ext_opts.num_threads = 8
    ext_opts.max_image_size = 1280
    ext_opts.sift.max_num_features = 4096

    reader_opts = pycolmap.ImageReaderOptions()
    reader_opts.camera_model = "SIMPLE_RADIAL"

    pycolmap.extract_features(
        db_path,
        image_dir,
        camera_mode=pycolmap.CameraMode.SINGLE,
        reader_options=reader_opts,
        extraction_options=ext_opts,
        device=pycolmap.Device.cpu,
    )

    match_opts = pycolmap.FeatureMatchingOptions()
    match_opts.use_gpu = False
    match_opts.num_threads = 8

    if len(imgs) <= exhaustive_limit:
        pair_opts = pycolmap.ExhaustivePairingOptions()
        pair_opts.block_size = 50
        pycolmap.match_exhaustive(
            db_path,
            matching_options=match_opts,
            pairing_options=pair_opts,
            device=pycolmap.Device.cpu,
        )
    else:
        pair_opts = pycolmap.SequentialPairingOptions()
        pair_opts.overlap = 12
        pair_opts.quadratic_overlap = True
        pycolmap.match_sequential(
            db_path,
            matching_options=match_opts,
            pairing_options=pair_opts,
            device=pycolmap.Device.cpu,
        )

    pipe_opts = pycolmap.IncrementalPipelineOptions()
    pipe_opts.num_threads = 8
    maps = pycolmap.incremental_mapping(db_path, image_dir, sparse_dir, pipe_opts)

    if not maps:
        print(f"[SfM:{seq_name}] FAILED: no models reconstructed")
        return {"sequence": seq_name, "status": "failed"}

    best_id = max(maps.keys(), key=lambda k: maps[k].num_reg_images())
    rec = maps[best_id]
    print(
        f"[SfM:{seq_name}] Best submodel #{best_id}: {rec.num_reg_images()}/{len(imgs)} reg images, "
        f"{rec.num_points3D()} 3D points, mean_reproj={rec.compute_mean_reprojection_error():.3f} px "
        f"({time.time()-t0:.1f}s)"
    )

    def _export_rec(r, suffix=""):
        ply_path = os.path.join(out_dir, f"sparse{suffix}.ply")
        r.export_PLY(ply_path)
        cams = {}
        for cid, cam in r.cameras.items():
            cams[int(cid)] = {
                "model": str(cam.model),
                "width": int(cam.width),
                "height": int(cam.height),
                "params": [float(x) for x in cam.params],
            }
        frames = []
        for iid, img in sorted(r.images.items(), key=lambda kv: kv[1].name):
            T = img.cam_from_world() if callable(getattr(img, "cam_from_world", None)) else img.cam_from_world
            R = np.asarray(T.rotation.matrix(), dtype=float)
            t = np.asarray(T.translation, dtype=float)
            C = (-R.T @ t).tolist()
            n2d = int(img.num_points2D()) if callable(img.num_points2D) else int(img.num_points2D)
            n3d = int(img.num_points3D()) if callable(img.num_points3D) else int(img.num_points3D)
            frames.append(
                {
                    "image_id": int(iid),
                    "name": img.name,
                    "camera_id": int(img.camera_id),
                    "R_world_to_cam": R.tolist(),
                    "t_world_to_cam": t.tolist(),
                    "cam_center_sfm": C,
                    "num_points2D": n2d,
                    "num_points3D": n3d,
                }
            )
        pts_xyz, pts_rgb, pts_err, pts_track = [], [], [], []
        for pid, pt in r.points3D.items():
            pts_xyz.append([float(pt.xyz[0]), float(pt.xyz[1]), float(pt.xyz[2])])
            pts_rgb.append([int(pt.color[0]), int(pt.color[1]), int(pt.color[2])])
            pts_err.append(float(pt.error))
            pts_track.append(int(pt.track.length() if callable(pt.track.length) else pt.track.length))
        return {
            "sequence": f"{seq_name}{suffix}",
            "status": "ok",
            "num_input_images": len(imgs),
            "num_reg_images": int(r.num_reg_images()),
            "num_points3D": int(r.num_points3D()),
            "mean_reprojection_error_px": float(r.compute_mean_reprojection_error()),
            "mean_track_length": float(np.mean(pts_track)) if pts_track else 0.0,
            "elapsed_sec": round(time.time() - t0, 2),
            "cameras": cams,
            "frames": frames,
            "points3D_xyz": pts_xyz,
            "points3D_rgb": pts_rgb,
            "points3D_err": pts_err,
            "points3D_track": pts_track,
        }

    summary = _export_rec(rec, "")
    sum_path = os.path.join(out_dir, "reconstruction.json")
    with open(sum_path, "w") as f:
        json.dump(summary, f)
    print(f"[SfM:{seq_name}] Saved {sum_path}")

    for mid, mrec in sorted(maps.items()):
        if mid != best_id and mrec.num_reg_images() >= 8:
            sub = _export_rec(mrec, f"_sub{mid}")
            with open(os.path.join(out_dir, f"reconstruction_sub{mid}.json"), "w") as f:
                json.dump(sub, f)

    if os.path.exists(db_path):
        os.remove(db_path)
    return {k: summary[k] for k in ("sequence", "status", "num_input_images", "num_reg_images", "num_points3D", "mean_reprojection_error_px", "mean_track_length", "elapsed_sec")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seqs", nargs="+", default=["wm8", "6p8", "l93"])
    args = ap.parse_args()

    seq_dirs = {
        "wm8": os.path.join(BASE_DIR, "references", "images", "sfm_wm8"),
        "l93": os.path.join(BASE_DIR, "references", "images", "sfm_l93"),
        "0w": os.path.join(BASE_DIR, "references", "images", "sfm_0w"),
        "bq": os.path.join(BASE_DIR, "references", "images", "sfm_bq"),
        "6p8": os.path.join(BASE_DIR, "references", "images", "sfm_6p8"),
    }
    if "6p8" in args.seqs:
        extract_6p8_drone_frames(seq_dirs["6p8"])

    results = []
    for s in args.seqs:
        results.append(run_colmap_seq(s, seq_dirs[s]))
    print("\n=== SfM Summary ===")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
