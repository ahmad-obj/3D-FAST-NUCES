"""Calibrated PBR architectural material library for FAST-NUCES Islamabad."""
import bpy


def _ensure_principled(name):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat, nodes, links, bsdf


def _add_noise_bump(nodes, links, bsdf, base_col, rough_base, scale=18.0, bump_dist=0.015, col_var=0.05, metallic=0.0):
    tex_coord = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 6.0
    noise.inputs['Roughness'].default_value = 0.65
    links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

    mix = nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    c_dark = tuple(max(0.0, c * (1.0 - col_var)) for c in base_col) + (1.0,)
    c_light = tuple(min(1.0, c * (1.0 + col_var)) for c in base_col) + (1.0,)
    mix.inputs[6].default_value = c_dark
    mix.inputs[7].default_value = c_light
    links.new(noise.outputs['Fac'], mix.inputs[0])
    links.new(mix.outputs[2], bsdf.inputs['Base Color'])

    # Roughness variation
    mr = nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.25
    mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = max(0.05, rough_base - 0.08)
    mr.inputs['To Max'].default_value = min(1.0, rough_base + 0.08)
    links.new(noise.outputs['Fac'], mr.inputs['Value'])
    links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])

    bsdf.inputs['Metallic'].default_value = metallic

    if bump_dist > 0.0:
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.25
        bump.inputs['Distance'].default_value = bump_dist
        links.new(noise.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


def get_campus_materials():
    """Return dictionary of calibrated PBR materials for all campus elements."""
    mats = {}

    # 1. Block A & B Warm Sandstone / Cream Stucco
    m, n, l, b = _ensure_principled("Mat_Sandstone_Cream")
    _add_noise_bump(n, l, b, (0.72, 0.65, 0.54), 0.78, scale=12.0, bump_dist=0.012, col_var=0.06)
    m.diffuse_color = (0.72, 0.65, 0.54, 1.0)
    mats["sandstone"] = m

    # 2. Block A & B Peach / Terracotta Brick Cladding (Entrance Portals)
    m, n, l, b = _ensure_principled("Mat_Portal_Peach_Brick")
    _add_noise_bump(n, l, b, (0.76, 0.56, 0.44), 0.74, scale=28.0, bump_dist=0.015, col_var=0.08)
    m.diffuse_color = (0.76, 0.56, 0.44, 1.0)
    mats["peach_brick"] = m

    # 3. Block A & B Turquoise Mosaic Tile Trim & Domes
    m, n, l, b = _ensure_principled("Mat_Turquoise_Tile")
    _add_noise_bump(n, l, b, (0.04, 0.46, 0.50), 0.28, scale=45.0, bump_dist=0.005, col_var=0.10, metallic=0.05)
    m.diffuse_color = (0.04, 0.46, 0.50, 1.0)
    mats["turquoise_tile"] = m

    # 4. Block C & D Off-White / Ivory Stucco Facade
    m, n, l, b = _ensure_principled("Mat_Computing_White")
    _add_noise_bump(n, l, b, (0.84, 0.82, 0.77), 0.72, scale=14.0, bump_dist=0.008, col_var=0.04)
    m.diffuse_color = (0.84, 0.82, 0.77, 1.0)
    mats["comp_white"] = m

    # 5. Architectural Dark-Green / Blue-Teal Reflective Glass
    m, n, l, b = _ensure_principled("Mat_Glass_DarkGreen")
    b.inputs['Base Color'].default_value = (0.012, 0.042, 0.040, 1.0)
    b.inputs['Roughness'].default_value = 0.04
    b.inputs['Metallic'].default_value = 0.05
    if 'IOR' in b.inputs:
        b.inputs['IOR'].default_value = 1.52
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.75
        b.inputs['Coat Roughness'].default_value = 0.03
    m.diffuse_color = (0.012, 0.042, 0.040, 1.0)
    mats["glass_green"] = m

    # 6. Clear / Light-Tinted Interior Glass (with transparency for interiors/skylights)
    m, n, l, b = _ensure_principled("Mat_Glass_Clear")
    b.inputs['Base Color'].default_value = (0.72, 0.84, 0.88, 1.0)
    b.inputs['Roughness'].default_value = 0.04
    if 'Transmission Weight' in b.inputs:
        b.inputs['Transmission Weight'].default_value = 0.78
    if 'Alpha' in b.inputs:
        b.inputs['Alpha'].default_value = 0.35
    m.diffuse_color = (0.72, 0.84, 0.88, 0.35)
    mats["glass_clear"] = m

    # 7. Dark Charcoal Aluminum Mullions & Window Frames
    m, n, l, b = _ensure_principled("Mat_Frame_Charcoal")
    b.inputs['Base Color'].default_value = (0.10, 0.11, 0.12, 1.0)
    b.inputs['Roughness'].default_value = 0.38
    b.inputs['Metallic'].default_value = 0.75
    m.diffuse_color = (0.10, 0.11, 0.12, 1.0)
    mats["frame_dark"] = m

    # 8. Stainless Steel / Galvanized Metal (Railings, Pergolas, Solar Frames)
    m, n, l, b = _ensure_principled("Mat_Metal_Steel")
    b.inputs['Base Color'].default_value = (0.74, 0.75, 0.77, 1.0)
    b.inputs['Roughness'].default_value = 0.28
    b.inputs['Metallic'].default_value = 0.88
    m.diffuse_color = (0.74, 0.75, 0.77, 1.0)
    mats["steel"] = m

    # 9. Photovoltaic Solar Panel Array
    m, n, l, b = _ensure_principled("Mat_Solar_PV")
    _add_noise_bump(n, l, b, (0.03, 0.07, 0.16), 0.18, scale=60.0, bump_dist=0.002, col_var=0.08, metallic=0.35)
    m.diffuse_color = (0.03, 0.07, 0.16, 1.0)
    mats["solar_pv"] = m

    # 10. Solar Carport Teal/Blue Canopy Backing
    m, n, l, b = _ensure_principled("Mat_Carport_Teal")
    b.inputs['Base Color'].default_value = (0.02, 0.42, 0.46, 1.0)
    b.inputs['Roughness'].default_value = 0.35
    b.inputs['Metallic'].default_value = 0.25
    m.diffuse_color = (0.02, 0.42, 0.46, 1.0)
    mats["carport_teal"] = m

    # 11. Red Brick Paver Plaza & Curbs
    m, n, l, b = _ensure_principled("Mat_RedBrick_Plaza")
    _add_noise_bump(n, l, b, (0.48, 0.18, 0.16), 0.82, scale=22.0, bump_dist=0.015, col_var=0.12)
    m.diffuse_color = (0.48, 0.18, 0.16, 1.0)
    mats["red_brick"] = m

    # 12. Concrete / Stone Grey Interlocking Pavers
    m, n, l, b = _ensure_principled("Mat_Paver_Grey")
    _add_noise_bump(n, l, b, (0.50, 0.49, 0.47), 0.84, scale=24.0, bump_dist=0.012, col_var=0.08)
    m.diffuse_color = (0.50, 0.49, 0.47, 1.0)
    mats["paver_grey"] = m

    # 13. Asphalt Road & Parking
    m, n, l, b = _ensure_principled("Mat_Asphalt")
    _add_noise_bump(n, l, b, (0.14, 0.14, 0.15), 0.88, scale=35.0, bump_dist=0.010, col_var=0.10)
    m.diffuse_color = (0.14, 0.14, 0.15, 1.0)
    mats["asphalt"] = m

    # 14. Campus Grass Lawn
    m, n, l, b = _ensure_principled("Mat_Grass_Lawn")
    _add_noise_bump(n, l, b, (0.13, 0.32, 0.09), 0.92, scale=8.0, bump_dist=0.025, col_var=0.18)
    m.diffuse_color = (0.13, 0.32, 0.09, 1.0)
    mats["grass"] = m

    # 15. Dark Green Artificial Turf & Roof Canopy Green
    m, n, l, b = _ensure_principled("Mat_Green_Turf")
    _add_noise_bump(n, l, b, (0.06, 0.28, 0.12), 0.80, scale=18.0, bump_dist=0.010, col_var=0.10)
    m.diffuse_color = (0.06, 0.28, 0.12, 1.0)
    mats["turf_green"] = m

    # 16. Court Blue / Court Pink / Court Yellow / Canopy White / Plastic Blue / Red / Wood
    simple_specs = {
        "court_blue": ((0.14, 0.42, 0.65), 0.65, 0.0),
        "court_pink": ((0.68, 0.34, 0.38), 0.65, 0.0),
        "court_yellow": ((0.82, 0.62, 0.18), 0.65, 0.0),
        "white_line": ((0.92, 0.92, 0.90), 0.60, 0.0),
        "canopy_white": ((0.88, 0.89, 0.88), 0.48, 0.0),
        "roof_grey": ((0.44, 0.46, 0.48), 0.50, 0.55),
        "water_tank_blue": ((0.06, 0.32, 0.68), 0.32, 0.0),
        "water_fountain": ((0.04, 0.38, 0.46), 0.06, 0.0),
        "wood_warm": ((0.42, 0.25, 0.14), 0.55, 0.0),
        "chair_red": ((0.68, 0.08, 0.08), 0.38, 0.0),
        "picnic_green": ((0.10, 0.30, 0.18), 0.45, 0.0),
        "plaque_white": ((0.92, 0.92, 0.90), 0.40, 0.0),
        "bark_brown": ((0.24, 0.17, 0.12), 0.92, 0.0),
        "foliage_green": ((0.09, 0.26, 0.07), 0.85, 0.0),
        "foliage_banyan": ((0.22, 0.24, 0.12), 0.88, 0.0),
        "soil_ground": ((0.38, 0.35, 0.30), 0.94, 0.0),
    }
    for key, (col, rgh, met) in simple_specs.items():
        m, n, l, b = _ensure_principled(f"Mat_{key}")
        b.inputs['Base Color'].default_value = (*col, 1.0)
        b.inputs['Roughness'].default_value = rgh
        b.inputs['Metallic'].default_value = met
        m.diffuse_color = (*col, 1.0)
        mats[key] = m

    return mats


def get_phase2_clay_materials():
    """Return neutral architectural clay palette for Phase 2 geometry/proportion evaluation.
    Preserves clear tonal separation between walls, window recesses, drums, domes, and ground slabs
    without compensating for missing or inaccurate massing with decorative textures."""
    clay_specs = {
        "sandstone": ((0.76, 0.74, 0.71), 0.85),
        "peach_brick": ((0.64, 0.59, 0.54), 0.85),
        "turquoise_tile": ((0.46, 0.53, 0.55), 0.70),
        "comp_white": ((0.84, 0.83, 0.81), 0.82),
        "glass_green": ((0.14, 0.16, 0.17), 0.55),
        "glass_clear": ((0.35, 0.38, 0.40), 0.45),
        "frame_dark": ((0.20, 0.20, 0.21), 0.65),
        "steel": ((0.58, 0.59, 0.60), 0.55),
        "solar_pv": ((0.24, 0.26, 0.29), 0.55),
        "carport_teal": ((0.52, 0.56, 0.58), 0.78),
        "red_brick": ((0.56, 0.52, 0.49), 0.88),
        "paver_grey": ((0.55, 0.55, 0.54), 0.88),
        "asphalt": ((0.36, 0.36, 0.37), 0.90),
        "grass": ((0.52, 0.55, 0.48), 0.92),
        "turf_green": ((0.45, 0.50, 0.44), 0.88),
        "court_blue": ((0.48, 0.52, 0.56), 0.85),
        "court_pink": ((0.58, 0.52, 0.52), 0.85),
        "court_yellow": ((0.65, 0.62, 0.52), 0.85),
        "white_line": ((0.86, 0.86, 0.85), 0.78),
        "canopy_white": ((0.88, 0.88, 0.87), 0.75),
        "roof_grey": ((0.50, 0.51, 0.52), 0.80),
        "water_tank_blue": ((0.45, 0.50, 0.55), 0.70),
        "water_fountain": ((0.40, 0.46, 0.48), 0.50),
        "wood_warm": ((0.48, 0.44, 0.40), 0.82),
        "chair_red": ((0.55, 0.45, 0.44), 0.78),
        "picnic_green": ((0.48, 0.52, 0.48), 0.80),
        "plaque_white": ((0.88, 0.88, 0.88), 0.75),
        "bark_brown": ((0.40, 0.38, 0.36), 0.90),
        "foliage_green": ((0.44, 0.47, 0.42), 0.90),
        "foliage_banyan": ((0.44, 0.46, 0.41), 0.90),
        "soil_ground": ((0.56, 0.54, 0.51), 0.94),
    }
    mats = {}
    for key, (col, rgh) in clay_specs.items():
        m, n, l, b = _ensure_principled(f"Clay_{key}")
        b.inputs['Base Color'].default_value = (*col, 1.0)
        b.inputs['Roughness'].default_value = rgh
        b.inputs['Metallic'].default_value = 0.0
        m.diffuse_color = (*col, 1.0)
        mats[key] = m
    return mats
