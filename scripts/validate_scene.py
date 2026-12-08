"""Phase 6: Independent Technical, Geometric, and Metric Validation Script."""
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.gis_loader import BASE_DIR, ROT_RAD, load_scene_data, xy_to_uv


def run_validation(blend_path=None):
    if blend_path:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    data = load_scene_data()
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
        "material_checks": [],
        "issues_found": [],
    }

    total_polys = 0
    total_verts = 0

    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        me = obj.data
        n_v = len(me.vertices)
        n_p = len(me.polygons)
        total_polys += n_p
        total_verts += n_v

        # Check transforms & negative scales
        sc = obj.scale
        if any(s <= 0 for s in sc):
            report["issues_found"].append(f"Negative/zero scale on {obj.name}: {tuple(sc)}")

        # Check empty material slots or zero-area faces
        zero_faces = sum(1 for p in me.polygons if p.area < 1e-7)
        empty_slots = sum(1 for s in obj.material_slots if s.material is None)
        if empty_slots > 0:
            report["issues_found"].append(f"Empty material slot on {obj.name}")

        # World UV bounding box
        us, vs, zs = [], [], []
        mw = obj.matrix_world
        for v in me.vertices:
            wp = mw @ v.co
            u, vv = xy_to_uv(wp.x, wp.y)
            us.append(u); vs.append(vv); zs.append(wp.z)

        entry = {
            "name": obj.name,
            "verts": n_v,
            "polys": n_p,
            "zero_area_faces": zero_faces,
            "confidence": obj.get("confidence", "UNSET"),
            "sources": obj.get("evidence_sources", ""),
        }
        if us:
            entry["u_span_m"] = round(max(us) - min(us), 2)
            entry["v_span_m"] = round(max(vs) - min(vs), 2)
            entry["z_min_m"] = round(min(zs), 2)
            entry["z_max_m"] = round(max(zs), 2)
            entry["height_m"] = round(max(zs) - min(zs), 2)
        report["mesh_checks"].append(entry)
        if entry["confidence"] == "UNSET":
            report["issues_found"].append(f"Missing confidence metadata on {obj.name}")

    report["scene_totals"]["total_vertices"] = total_verts
    report["scene_totals"]["total_polygons"] = total_polys

    # Compare key building footprints vs GIS reference
    def uv_bounds(pts):
        uvs = [xy_to_uv(*p) for p in pts]
        us = [p[0] for p in uvs]; vs = [p[1] for p in uvs]
        return (min(us), max(us), min(vs), max(vs))

    checks = [
        ("Block_A_FSM", 979951495, "Verified"),
        ("Block_B_FSE", 979951496, "Verified"),
        ("Block_C_Computing", 1213959846, "Verified"),
        ("Lawn_FSM", 1213959864, "Verified"),
        ("Pitch_Cricket_Ground", 1213959858, "Verified"),
    ]
    mesh_map = {m["name"]: m for m in report["mesh_checks"]}
    for obj_name, fid, conf in checks:
        if obj_name not in mesh_map:
            report["issues_found"].append(f"Missing expected object: {obj_name}")
            continue
        u0, u1, v0, v1 = uv_bounds(feats[fid]["local_pts"])
        ref_w, ref_d = round(u1 - u0, 2), round(v1 - v0, 2)
        mod_w, mod_d = mesh_map[obj_name]["u_span_m"], mesh_map[obj_name]["v_span_m"]
        #Note: Block_C includes West pergola patio (+8m) and North red plaza (+9m), document delta!
        report["dimensional_verification"].append({
            "object": obj_name,
            "osm_id": fid,
            "ref_u_span_m": ref_w,
            "ref_v_span_m": ref_d,
            "model_u_span_m": mod_w,
            "model_v_span_m": mod_d,
            "delta_u_m": round(mod_w - ref_w, 2),
            "delta_v_m": round(mod_d - ref_d, 2),
            "model_height_m": mesh_map[obj_name]["height_m"],
            "confidence": conf,
        })

    # Material integrity check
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
    for dv in report["dimensional_verification"]:
        print("  DIM:", dv)


if __name__ == "__main__":
    target = sys.argv[-1] if len(sys.argv) > 1 and sys.argv[-1].endswith(".blend") else os.path.join(BASE_DIR, "blend", "FAST_Islamabad_04_Photorealistic.blend")
    run_validation(target)
