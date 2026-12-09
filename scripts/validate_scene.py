"""Phase 2+ Independent Technical, Architectural, and Geometric Validation Script.
Evaluates metric scale, shell dimensions vs campus_parameters.json & OSM baselines,
cross-building height/datum coherence, spatial non-overlap invariants, camera-matched
comparison deltas vs main baseline, and mesh/material integrity."""
import json
import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.gis_loader import BASE_DIR, load_campus_parameters, load_scene_data, xy_to_uv


def _uvz_bounds(obj):
    mw = obj.matrix_world
    us, vs, zs = [], [], []
    for v in obj.data.vertices:
        wp = mw @ v.co
        u, vv = xy_to_uv(wp.x, wp.y)
        us.append(u); vs.append(vv); zs.append(wp.z)
    if not us:
        return None
    return {
        "u_min": min(us), "u_max": max(us), "u_span": max(us) - min(us),
        "v_min": min(vs), "v_max": max(vs), "v_span": max(vs) - min(vs),
        "z_min": min(zs), "z_max": max(zs), "height": max(zs) - min(zs),
    }


def run_validation(blend_path=None):
    if blend_path:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    data = load_scene_data()
    params = load_campus_parameters()
    feats = {ft["id"]: ft for ft in data["osm_features"]}

    report = {
        "blend_file": bpy.data.filepath,
        "units": {
            "system": scene.unit_settings.system,
            "scale_length": scene.unit_settings.scale_length,
            "length_unit": scene.unit_settings.length_unit,
        },
        "scene_totals": {
            "objects": len(bpy.data.objects),
            "meshes": len(bpy.data.meshes),
            "materials": len(bpy.data.materials),
            "collections": [c.name for c in bpy.data.collections],
        },
        "mesh_checks": [],
        "dimensional_verification": [],
        "architectural_coherence_checks": [],
        "camera_comparison_deltas": {},
        "material_checks": [],
        "issues_found": [],
    }

    if scene.unit_settings.system != 'METRIC' or abs(scene.unit_settings.scale_length - 1.0) > 1e-6:
        report["issues_found"].append(f"Invalid units: {scene.unit_settings.system} scale={scene.unit_settings.scale_length}")

    total_polys = 0
    total_verts = 0
    bounds_map = {}

    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        me = obj.data
        n_v, n_p = len(me.vertices), len(me.polygons)
        total_polys += n_p
        total_verts += n_v

        sc = obj.scale
        if any(s <= 0 for s in sc):
            report["issues_found"].append(f"Negative/zero scale on {obj.name}: {tuple(sc)}")

        zero_faces = sum(1 for p in me.polygons if p.area < 1e-7)
        empty_slots = sum(1 for s in obj.material_slots if s.material is None)
        if empty_slots > 0:
            report["issues_found"].append(f"Empty material slot on {obj.name}")

        b = _uvz_bounds(obj)
        entry = {
            "name": obj.name,
            "verts": n_v,
            "polys": n_p,
            "zero_area_faces": zero_faces,
            "confidence": obj.get("confidence", "UNSET"),
            "sources": obj.get("evidence_sources", ""),
        }
        if b:
            bounds_map[obj.name] = b
            entry.update({
                "u_span_m": round(b["u_span"], 2),
                "v_span_m": round(b["v_span"], 2),
                "z_min_m": round(b["z_min"], 2),
                "z_max_m": round(b["z_max"], 2),
                "height_m": round(b["height"], 2),
            })
        report["mesh_checks"].append(entry)
        if entry["confidence"] == "UNSET":
            report["issues_found"].append(f"Missing confidence metadata on {obj.name}")

    report["scene_totals"]["total_vertices"] = total_verts
    report["scene_totals"]["total_polygons"] = total_polys

    # 1. Compare buildings vs OSM + campus_parameters.json calibrated envelopes
    def uv_bounds(pts):
        uvs = [xy_to_uv(*p) for p in pts]
        us = [p[0] for p in uvs]; vs = [p[1] for p in uvs]
        return (min(us), max(us), min(vs), max(vs))

    blds = params["buildings"]
    checks = [
        ("Block_A_FSM", 979951495, "Measured", blds["Block_A_FSM"]["heights_above_plinth_m"]["eave_uncertainty_m"]),
        ("Block_B_FSE", 979951496, "Measured", blds["Block_B_FSE"]["heights_above_plinth_m"]["eave_uncertainty_m"]),
        ("Block_C_Computing", 1213959846, "Measured", blds["Block_C_Computing"]["heights_above_plaza_m"]["uncertainty_m"]),
        ("Lawn_FSM", 1213959864, "Verified", 0.2),
        ("Pitch_Cricket_Ground", 1213959858, "Verified", 0.2),
    ]
    for obj_name, fid, conf, unc in checks:
        if obj_name not in bounds_map:
            report["issues_found"].append(f"Missing expected object: {obj_name}")
            continue
        u0, u1, v0, v1 = uv_bounds(feats[fid]["local_pts"])
        ref_w, ref_d = round(u1 - u0, 2), round(v1 - v0, 2)
        b = bounds_map[obj_name]
        report["dimensional_verification"].append({
            "object": obj_name,
            "osm_id": fid,
            "ref_u_span_m": ref_w,
            "ref_v_span_m": ref_d,
            "model_u_span_m": round(b["u_span"], 2),
            "model_v_span_m": round(b["v_span"], 2),
            "delta_u_m": round(b["u_span"] - ref_w, 2),
            "delta_v_m": round(b["v_span"] - ref_d, 2),
            "z_max_m": round(b["z_max"], 2),
            "model_height_m": round(b["height"], 2),
            "height_uncertainty_1sigma_m": unc,
            "confidence": conf,
        })

    # Calibrated non-OSM entities (Block D + Relocated Mosque)
    bd_cfg = blds["Block_D_Computing"]
    if "Block_D_Computing" in bounds_map:
        b = bounds_map["Block_D_Computing"]
        report["dimensional_verification"].append({
            "object": "Block_D_Computing",
            "osm_id": None,
            "ref_u_span_m": bd_cfg["footprint_uv"]["su"],
            "ref_v_span_m": bd_cfg["footprint_uv"]["sv"],
            "model_u_span_m": round(b["u_span"], 2),
            "model_v_span_m": round(b["v_span"], 2),
            "z_max_m": round(b["z_max"], 2),
            "model_height_m": round(b["height"], 2),
            "height_uncertainty_1sigma_m": bd_cfg["heights_above_plaza_m"]["uncertainty_m"],
            "confidence": bd_cfg["confidence"],
        })
    mq_cfg = blds["FAST_Mosque_Relocated"]
    if "FAST_Mosque_Relocated" in bounds_map:
        b = bounds_map["FAST_Mosque_Relocated"]
        report["dimensional_verification"].append({
            "object": "FAST_Mosque_Relocated",
            "osm_id": None,
            "ref_u_min_m": mq_cfg["footprint_uv"]["u_min"],
            "ref_v_min_m": mq_cfg["footprint_uv"]["v_min"],
            "model_u_range": [round(b["u_min"], 2), round(b["u_max"], 2)],
            "model_v_range": [round(b["v_min"], 2), round(b["v_max"], 2)],
            "z_max_m": round(b["z_max"], 2),
            "height_uncertainty_1sigma_m": mq_cfg["heights_m"]["uncertainty_m"],
            "confidence": mq_cfg["confidence"],
        })

    # 2. Architectural Coherence Checks (skyline datum, Mosque clearance, Carport/CS Lawn separation)
    if "Block_C_Computing" in bounds_map and "Block_D_Computing" in bounds_map:
        zc, zd = bounds_map["Block_C_Computing"]["z_max"], bounds_map["Block_D_Computing"]["z_max"]
        dz = abs(zd - zc)
        ok_sky = dz <= 1.0
        report["architectural_coherence_checks"].append({
            "check": "Block_C_vs_Block_D_Skyline_Match",
            "block_c_zmax_m": round(zc, 2),
            "block_d_zmax_m": round(zd, 2),
            "delta_z_m": round(dz, 2),
            "pass": ok_sky,
        })
        if not ok_sky:
            report["issues_found"].append(f"Block C vs Block D skyline mismatch: dz={dz:.2f}m")

    if "FAST_Mosque_Relocated" in bounds_map:
        bmq = bounds_map["FAST_Mosque_Relocated"]
        courts_n_v = 48.8
        clear_m = bmq["v_min"] - courts_n_v
        ok_mq = 1.5 <= clear_m <= 12.0 and 10.0 <= bmq["u_min"] <= 16.0
        report["architectural_coherence_checks"].append({
            "check": "Relocated_Mosque_North_of_Courts",
            "mosque_u_min_m": round(bmq["u_min"], 2),
            "mosque_v_min_m": round(bmq["v_min"], 2),
            "clearance_north_of_basketball_m": round(clear_m, 2),
            "pass": ok_mq,
        })
        if not ok_mq:
            report["issues_found"].append(f"Relocated Mosque clearance anomaly: {clear_m:.2f}m north of court")

    if "Lawn_CS" in bounds_map and "Site_Gates_Carports_Gazebos" in bounds_map:
        cs_vmax = bounds_map["Lawn_CS"]["v_max"]
        min_cp_v = min(cp["cv"] - cp["width_v"] * 0.5 for cp in params["site"]["solar_carports"])
        ok_cp = min_cp_v > cs_vmax + 2.0
        report["architectural_coherence_checks"].append({
            "check": "Solar_Carports_Clear_of_CS_Lawn",
            "cs_lawn_vmax_m": round(cs_vmax, 2),
            "carports_vmin_m": round(min_cp_v, 2),
            "gap_m": round(min_cp_v - cs_vmax, 2),
            "pass": ok_cp,
        })
        if not ok_cp:
            report["issues_found"].append(f"Solar carports overlap CS Lawn: gap={min_cp_v - cs_vmax:.2f}m")

    # 3. Camera Comparison Improvement vs Baseline
    base_m_p = os.path.join(BASE_DIR, "renders", "validation", "comparison_metrics_baseline.json")
    p2_m_p = os.path.join(BASE_DIR, "renders", "validation", "comparison_metrics_p2_final.json")
    if not os.path.exists(p2_m_p):
        p2_m_p = os.path.join(BASE_DIR, "renders", "validation", "comparison_metrics_p2_r2.json")
    if os.path.exists(base_m_p) and os.path.exists(p2_m_p):
        with open(base_m_p) as f: bm_d = json.load(f)
        with open(p2_m_p) as f: pm_d = json.load(f)
        for cam_k, vals in pm_d.items():
            b_f1 = bm_d.get(cam_k, {}).get("edge_f1_3px")
            p_f1 = vals.get("edge_f1_3px")
            report["camera_comparison_deltas"][cam_k] = {
                "pnp_rms_px": vals.get("pnp_rms_px"),
                "baseline_edge_f1": b_f1,
                "phase2_edge_f1": p_f1,
                "edge_f1_delta": round(p_f1 - b_f1, 3) if (b_f1 is not None and p_f1 is not None) else None,
            }

    # 4. Material Integrity Check
    for mat in bpy.data.materials:
        has_bsdf = bool(mat.use_nodes and any(n.type == 'BSDF_PRINCIPLED' for n in mat.node_tree.nodes))
        missing_imgs = []
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and not os.path.exists(bpy.path.abspath(n.image.filepath)):
                    missing_imgs.append(n.image.filepath)
        report["material_checks"].append({"name": mat.name, "has_principled": has_bsdf, "missing_images": missing_imgs})
        if not has_bsdf or missing_imgs:
            report["issues_found"].append(f"Material issue on {mat.name}: bsdf={has_bsdf}, missing={missing_imgs}")

    out_path = os.path.join(BASE_DIR, "validation", "technical_audit.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print("Validation written to:", out_path)
    print("Total vertices:", total_verts, "Total polys:", total_polys, "Issues:", len(report["issues_found"]))
    for iss in report["issues_found"]:
        print("  ISSUE:", iss)
    for cc in report["architectural_coherence_checks"]:
        print("  COHERENCE:", cc)
    for dv in report["dimensional_verification"]:
        print("  DIM:", dv)


if __name__ == "__main__":
    target = sys.argv[-1] if len(sys.argv) > 1 and sys.argv[-1].endswith(".blend") else os.path.join(BASE_DIR, "blend", "FAST_Islamabad_Phase2_Geometry.blend")
    run_validation(target)
