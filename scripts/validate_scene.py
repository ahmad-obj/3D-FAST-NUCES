"""Phase 3 Four-Category Scene Validation Gate (`Spatial`, `Architectural`, `Camera`, `Mesh/QA`).

Derives 3D bounds & heights directly from actual Blender mesh vertices in the `.blend`
checkpoint rather than duplicating builder formulas.

Usage:
    blender -b blend/FAST_Islamabad_Phase3_Architectural_Fidelity.blend -P scripts/validate_scene.py -- --out validation/phase3_validation.json
"""
import argparse
import json
import math
import os
import sys
import bmesh
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.gis_loader import BASE_DIR, load_scene_data, load_campus_parameters, xy_to_uv, uv_to_xy, terrain_z


def _uvz_bounds(obj):
    if obj is None or obj.type != 'MESH' or not obj.data.vertices:
        return None
    mw = obj.matrix_world
    us, vs, zs = [], [], []
    for v in obj.data.vertices:
        w = mw @ v.co
        u, vv = xy_to_uv(w.x, w.y)
        us.append(u); vs.append(vv); zs.append(w.z)
    return {
        "u": [round(min(us), 3), round(max(us), 3)],
        "v": [round(min(vs), 3), round(max(vs), 3)],
        "z": [round(min(zs), 3), round(max(zs), 3)],
        "su": round(max(us) - min(us), 3),
        "sv": round(max(vs) - min(vs), 3),
        "sz": round(max(zs) - min(zs), 3),
        "verts": len(obj.data.vertices),
        "polys": len(obj.data.polygons),
    }


def _uv_bounds_pts(pts):
    uvs = [xy_to_uv(x, y) for x, y in pts]
    us = [p[0] for p in uvs]
    vs = [p[1] for p in uvs]
    return {"u": [round(min(us), 3), round(max(us), 3)], "v": [round(min(vs), 3), round(max(vs), 3)]}


def _mesh_quality(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    zero_e = sum(1 for e in bm.edges if e.calc_length() < 1e-5)
    nonman = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    loose_v = sum(1 for v in bm.verts if not v.link_edges)
    scale_ok = all(abs(s - 1.0) < 1e-4 for s in obj.scale)
    bm.free()
    return {
        "verts": len(obj.data.vertices),
        "polys": len(obj.data.polygons),
        "degenerate_faces": degen,
        "zero_length_edges": zero_e,
        "nonmanifold_edges": nonman,
        "loose_verts": loose_v,
        "unit_scale": scale_ok,
        "materials": len(obj.data.materials),
    }


def _load_json_if_exists(rel_path):
    p = os.path.join(BASE_DIR, rel_path)
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return None


def run_validation(out_path=None):
    data = load_scene_data()
    params = load_campus_parameters()
    tp = data["terrain_plane"]
    feats = {ft["id"]: ft for ft in data["osm_features"]}
    scene_objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}

    report = {
        "blend_file": os.path.basename(bpy.data.filepath) if bpy.data.filepath else "in_memory",
        "categories": {
            "A_spatial_accuracy": {},
            "B_architectural_accuracy": {},
            "C_camera_and_alignment": {},
            "D_technical_mesh_quality": {},
        },
        "warnings": [],
        "failures": [],
    }

    # --- CATEGORY A: SPATIAL ACCURACY ---
    bounds_map = {name: _uvz_bounds(obj) for name, obj in scene_objs.items()}
    spatial_footprint_checks = []
    for name, fid, conf, tol_m, note_ext in [
        ("Block_A_FSM", 979951495, "Measured", 2.0, "Phase 3 calibrated shell"),
        ("Block_B_FSE", 979951496, "Measured", 6.0, "Includes -5.2m West carport canopy extension"),
        ("Block_C_Computing", 1213959846, "Measured", 10.5, "Includes +9.6m North Red-Brick Plaza & Pergola extension"),
        ("Lawn_EE", 1213959863, "Verified", 1.5, "GIS lawn polygon"),
        ("Pitch_Cricket_Ground", 1213959858, "Verified", 1.5, "GIS cricket pitch"),
    ]:
        mb = bounds_map.get(name)
        if mb is None or fid not in feats:
            report["failures"].append(f"Missing required spatial object or GIS feature: {name} ({fid})")
            continue
        gb = _uv_bounds_pts(feats[fid]["local_pts"])
        du0 = abs(mb["u"][0] - gb["u"][0])
        du1 = abs(mb["u"][1] - gb["u"][1])
        dv0 = abs(mb["v"][0] - gb["v"][0])
        dv1 = abs(mb["v"][1] - gb["v"][1])
        max_dev = round(max(du0, du1, dv0, dv1), 3)
        status = "PASS" if max_dev <= tol_m else "WARN"
        if max_dev > tol_m * 1.5 and conf != "Estimated":
            status = "FAIL"
            report["failures"].append(f"{name} deviates {max_dev} m from GIS footprint")
        spatial_footprint_checks.append({
            "object": name, "osm_id": fid, "confidence": conf, "note": note_ext,
            "mesh_uv": [mb["u"], mb["v"]], "gis_uv": [gb["u"], gb["v"]],
            "max_edge_deviation_m": max_dev, "status": status,
        })

    # Verify S-01 Spatial Correction: Cafeteria tables/pergola on Block C North Plaza, NONE in B-C alley south of v=-56
    c_obj = scene_objs.get("Block_C_Computing")
    perg_v_min, perg_v_max = -54.8, -45.5
    bc_alley_intruding_verts = 0
    plaza_perg_verts = 0
    if c_obj:
        mw = c_obj.matrix_world
        for v in c_obj.data.vertices:
            w = mw @ v.co
            u, vv = xy_to_uv(w.x, w.y)
            if -79.0 < u < -73.0 and -86.0 < vv < -56.0 and 0.2 < w.z < 6.5:
                bc_alley_intruding_verts += 1
            if -65.0 <= u <= -16.5 and perg_v_min <= vv <= perg_v_max and 1.2 < w.z < 7.0:
                plaza_perg_verts += 1

    # Verify FSM_Courtyard bounds
    court_b = bounds_map.get("FSM_Courtyard")
    court_ok = bool(court_b and court_b["u"][0] <= -120.0 and court_b["u"][1] >= -83.5 and court_b["v"][1] >= 55.0)
    if not court_ok:
        report["failures"].append("FSM_Courtyard spatial extent missing or incomplete")

    report["categories"]["A_spatial_accuracy"] = {
        "gis_footprint_checks": spatial_footprint_checks,
        "s01_cafeteria_correction": {
            "bc_alley_intruding_verts": bc_alley_intruding_verts,
            "block_c_north_plaza_pergola_verts": plaza_perg_verts,
            "status": "PASS" if (bc_alley_intruding_verts == 0 and plaza_perg_verts > 100) else "FAIL",
        },
        "fsm_courtyard_bounds": court_b,
        "east_kiosks_present": "Site_Sports_Courts_And_Fountain" in bounds_map,
        "block_a_ne_moto_shelter_present": "BlockA_NE_Moto_Shelter" in bounds_map,
    }
    if bc_alley_intruding_verts > 0 or plaza_perg_verts < 100:
        report["failures"].append(f"S-01 cafeteria check failed: alley={bc_alley_intruding_verts}, plaza={plaza_perg_verts}")

    # --- CATEGORY B: ARCHITECTURAL ACCURACY (BLOCK A + COURTYARD + HELD-OUT F1) ---
    ba_b = bounds_map.get("Block_A_FSM")
    ba_dome_b = bounds_map.get("Block_A_Dome")
    ba_land_b = bounds_map.get("Block_A_East_Landing")
    ba_roof_b = bounds_map.get("Block_A_Roof_Structures")

    b_p = params["buildings"]["Block_A_FSM"]
    z_g0_expected = terrain_z(*uv_to_xy(b_p["footprint_uv"]["uc"], b_p["footprint_uv"]["vc"]), tp) + b_p["plinth_step_h_m"]
    pav_eave_obs = round(ba_b["z"][1] - z_g0_expected, 3) if ba_b else None
    dome_apex_obs = round(ba_dome_b["z"][1] - z_g0_expected, 3) if ba_dome_b else None

    p3_dev_m = _load_json_if_exists("renders/validation/comparison_metrics_p3_dev_final.json") or {}
    p3_ho_m = _load_json_if_exists("renders/validation/comparison_metrics_p3_heldout.json") or {}
    p2_ho_m = _load_json_if_exists("renders/validation/comparison_metrics_p2_heldout_eval.json") or {}

    heldout_arch_summary = {}
    for k, v in p3_ho_m.items():
        p2_f1 = p2_ho_m.get(k, {}).get("arch_masked_edges", {}).get("f1")
        p3_f1 = v.get("arch_masked_edges", {}).get("f1")
        heldout_arch_summary[k] = {
            "phase2_arch_f1": p2_f1,
            "phase3_arch_f1": p3_f1,
            "delta_arch_f1": round(p3_f1 - p2_f1, 4) if (p3_f1 is not None and p2_f1 is not None) else None,
        }

    report["categories"]["B_architectural_accuracy"] = {
        "block_a_modular_subobjects": {
            "Block_A_FSM": ba_b is not None,
            "Block_A_Dome": ba_dome_b is not None,
            "Block_A_East_Landing": ba_land_b is not None,
            "Block_A_Roof_Structures": ba_roof_b is not None,
        },
        "block_a_measured_heights_above_g0": {
            "z_g0_datum_m": round(z_g0_expected, 3),
            "pavilion_eave_m": pav_eave_obs,
            "pavilion_eave_target_m": b_p["heights_above_plinth_m"]["total_pavilion_eave_h"],
            "dome_apex_m": dome_apex_obs,
            "dome_apex_target_m": b_p["dome"]["apex_above_plinth_m"],
        },
        "heldout_masked_edge_f1_phase2_vs_phase3": heldout_arch_summary,
        "dev_masked_edge_f1": {k: v.get("arch_masked_edges", {}).get("f1") for k, v in p3_dev_m.items()},
    }

    # --- CATEGORY C: CAMERA & IMAGE ALIGNMENT ---
    dev_cams = _load_json_if_exists("measurements/calibrated_cameras.json") or {}
    ho_cams = _load_json_if_exists("measurements/heldout_cameras_phase3.json") or {}
    report["categories"]["C_camera_and_alignment"] = {
        "development_cameras": {
            k: {
                "focal_35mm": v.get("focal_35mm_equiv"),
                "fit_rms_px": v.get("reproj_rms_px"),
                "unseen_eval_rms_px": v.get("unseen_eval_rms_px"),
                "unseen_pct_w": round(100.0 * v["unseen_eval_rms_px"] / v["width"], 2) if v.get("unseen_eval_rms_px") else None,
            }
            for k, v in dev_cams.items()
        },
        "heldout_cameras_strictly_independent": {
            k: {
                "focal_35mm": v.get("focal_35mm_equiv"),
                "fit_rms_px": v.get("reproj_rms_px"),
                "fit_pct_w": round(100.0 * v["reproj_rms_px"] / v["width"], 2) if v.get("reproj_rms_px") else None,
                "unseen_eval_rms_px": v.get("unseen_eval_rms_px"),
                "unseen_pct_w": round(100.0 * v["unseen_eval_rms_px"] / v["width"], 2) if v.get("unseen_eval_rms_px") else None,
            }
            for k, v in ho_cams.items()
        },
    }

    # --- CATEGORY D: TECHNICAL MESH QUALITY ---
    mesh_audit = {}
    p3_critical_objects = (
        "Block_A_FSM", "Block_A_Dome", "Block_A_East_Landing", "Block_A_Roof_Structures",
        "FSM_Courtyard", "FSM_Courtyard_Foliage", "Lawn_CS", "Lawn_EE",
        "Pitch_Cricket_Ground", "Court_Volleyball", "Court_Cricket_Nets",
        "Block_B_FSE", "Block_C_Computing", "Block_D_Computing",
    )
    total_degen_crit = 0
    total_nonman_crit = 0
    for name in p3_critical_objects:
        obj = scene_objs.get(name)
        if obj is None:
            report["warnings"].append(f"Missing critical object in mesh audit: {name}")
            continue
        mq = _mesh_quality(obj)
        mesh_audit[name] = mq
        if name.startswith(("Block_A", "FSM_Courtyard", "Lawn_", "Pitch_", "Court_")):
            total_degen_crit += mq["degenerate_faces"]
            total_nonman_crit += mq["nonmanifold_edges"]
        if not mq["unit_scale"]:
            report["failures"].append(f"Unapplied non-unit scale on {name}")

    report["categories"]["D_technical_mesh_quality"] = {
        "object_metrics": mesh_audit,
        "phase3_scope_degenerate_faces": total_degen_crit,
        "phase3_scope_nonmanifold_edges": total_nonman_crit,
    }
    if total_degen_crit > 0 or total_nonman_crit > 0:
        report["failures"].append(f"Phase 3 rebuilt objects have degenerate={total_degen_crit} nonmanifold={total_nonman_crit}")

    report["overall_status"] = "PASS" if not report["failures"] else "FAIL"

    if out_path is None:
        out_path = os.path.join(BASE_DIR, "validation", "phase3_validation.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"[Phase3 Validate] Overall={report['overall_status']} | Failures={len(report['failures'])} | Warnings={len(report['warnings'])} -> {out_path}")
    for fail in report["failures"]:
        print("  FAIL:", fail)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    run_validation(args.out)


if __name__ == "__main__":
    main()
