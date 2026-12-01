import bpy

def create_lichen_limestone_material():
    mat_name = "LichenLimestoneCliff"
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True

    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    # Output & Principled BSDF
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1000, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Coordinates
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1100, 0)

    # 1. Sedimentary Strata Mapping (stretched along Z for distinct horizontal bands)
    strata_map = nodes.new("ShaderNodeMapping")
    strata_map.location = (-900, 300)
    strata_map.inputs["Scale"].default_value = (1.0, 1.0, 5.5)
    links.new(tex_coord.outputs["Object"], strata_map.inputs["Vector"])

    strata_noise = nodes.new("ShaderNodeTexNoise")
    strata_noise.location = (-680, 300)
    strata_noise.inputs["Scale"].default_value = 2.6
    strata_noise.inputs["Detail"].default_value = 10.0
    strata_noise.inputs["Roughness"].default_value = 0.68
    strata_noise.inputs["Distortion"].default_value = 0.5
    links.new(strata_map.outputs["Vector"], strata_noise.inputs["Vector"])

    strata_ramp = nodes.new("ShaderNodeValToRGB")
    strata_ramp.location = (-400, 300)
    cr = strata_ramp.color_ramp
    cr.elements[0].position = 0.34
    cr.elements[0].color = (0.28, 0.25, 0.21, 1.0)  # Deep warm grey-beige crevice band
    cr.elements[1].position = 0.68
    cr.elements[1].color = (0.80, 0.75, 0.63, 1.0)  # Pale beige limestone
    e_mid1 = cr.elements.new(0.46)
    e_mid1.color = (0.56, 0.52, 0.43, 1.0)
    e_mid2 = cr.elements.new(0.58)
    e_mid2.color = (0.42, 0.38, 0.32, 1.0)
    links.new(strata_noise.outputs["Fac"], strata_ramp.inputs["Fac"])

    # 2. Lichen Colony Mask (Voronoi + High-Detail Noise for crisp encrusted patches)
    lichen_voronoi = nodes.new("ShaderNodeTexVoronoi")
    lichen_voronoi.location = (-900, -150)
    lichen_voronoi.feature = 'F1'
    lichen_voronoi.inputs["Scale"].default_value = 4.5
    lichen_voronoi.inputs["Randomness"].default_value = 1.0
    links.new(tex_coord.outputs["Object"], lichen_voronoi.inputs["Vector"])

    lichen_noise = nodes.new("ShaderNodeTexNoise")
    lichen_noise.location = (-900, -380)
    lichen_noise.inputs["Scale"].default_value = 18.0
    lichen_noise.inputs["Detail"].default_value = 12.0
    lichen_noise.inputs["Roughness"].default_value = 0.82
    links.new(tex_coord.outputs["Object"], lichen_noise.inputs["Vector"])

    # Combine Voronoi Distance with Noise to break up edges sharply
    mask_add = nodes.new("ShaderNodeMath")
    mask_add.location = (-650, -220)
    mask_add.operation = 'ADD'
    links.new(lichen_voronoi.outputs["Distance"], mask_add.inputs[0])

    mask_noise_scale = nodes.new("ShaderNodeMath")
    mask_noise_scale.location = (-650, -380)
    mask_noise_scale.operation = 'MULTIPLY'
    mask_noise_scale.inputs[1].default_value = 0.55
    links.new(lichen_noise.outputs["Fac"], mask_noise_scale.inputs[0])
    links.new(mask_noise_scale.outputs["Value"], mask_add.inputs[1])

    lichen_mask_ramp = nodes.new("ShaderNodeValToRGB")
    lichen_mask_ramp.location = (-400, -220)
    lm_cr = lichen_mask_ramp.color_ramp
    # Crisp, encrusted edges (narrow transition)
    lm_cr.elements[0].position = 0.47
    lm_cr.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    lm_cr.elements[1].position = 0.51
    lm_cr.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(mask_add.outputs["Value"], lichen_mask_ramp.inputs["Fac"])

    # Powdery Lichen Color Variation (yellow-green)
    lichen_col_ramp = nodes.new("ShaderNodeValToRGB")
    lichen_col_ramp.location = (-400, -450)
    lc_cr = lichen_col_ramp.color_ramp
    lc_cr.elements[0].position = 0.32
    lc_cr.elements[0].color = (0.32, 0.39, 0.11, 1.0)  # Deep olive-green lichen
    lc_cr.elements[1].position = 0.72
    lc_cr.elements[1].color = (0.68, 0.72, 0.25, 1.0)  # Powdery yellow-green
    links.new(lichen_noise.outputs["Fac"], lichen_col_ramp.inputs["Fac"])

    # Mix Limestone & Lichen Base Color
    color_mix = nodes.new("ShaderNodeMix")
    color_mix.location = (120, 120)
    color_mix.data_type = 'RGBA'
    links.new(lichen_mask_ramp.outputs["Color"], color_mix.inputs["Factor"])
    links.new(strata_ramp.outputs["Color"], color_mix.inputs["A"])
    links.new(lichen_col_ramp.outputs["Color"], color_mix.inputs["B"])
    links.new(color_mix.outputs["Result"], bsdf.inputs["Base Color"])

    # 3. Roughness (rough dielectric ~0.82-0.96)
    rough_mix = nodes.new("ShaderNodeMix")
    rough_mix.location = (120, -100)
    rough_mix.data_type = 'FLOAT'
    rough_mix.inputs["A"].default_value = 0.84  # Limestone
    rough_mix.inputs["B"].default_value = 0.96  # Powdery lichen
    links.new(lichen_mask_ramp.outputs["Color"], rough_mix.inputs["Factor"])
    links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    # 4. Multi-scale Gritty Bump
    # Medium rocky fracture noise
    rock_noise = nodes.new("ShaderNodeTexNoise")
    rock_noise.location = (-680, -640)
    rock_noise.inputs["Scale"].default_value = 11.0
    rock_noise.inputs["Detail"].default_value = 12.0
    rock_noise.inputs["Roughness"].default_value = 0.75
    links.new(tex_coord.outputs["Object"], rock_noise.inputs["Vector"])

    # Fine gritty limestone noise
    grit_noise = nodes.new("ShaderNodeTexNoise")
    grit_noise.location = (-680, -860)
    grit_noise.inputs["Scale"].default_value = 65.0
    grit_noise.inputs["Detail"].default_value = 14.0
    grit_noise.inputs["Roughness"].default_value = 0.85
    links.new(tex_coord.outputs["Object"], grit_noise.inputs["Vector"])

    # Macro strata bump
    bump_strata = nodes.new("ShaderNodeBump")
    bump_strata.location = (-120, -350)
    bump_strata.inputs["Strength"].default_value = 0.60
    bump_strata.inputs["Distance"].default_value = 0.08
    links.new(strata_noise.outputs["Fac"], bump_strata.inputs["Height"])

    # Medium rock fracture bump
    bump_rock = nodes.new("ShaderNodeBump")
    bump_rock.location = (80, -350)
    bump_rock.inputs["Strength"].default_value = 0.55
    bump_rock.inputs["Distance"].default_value = 0.04
    links.new(rock_noise.outputs["Fac"], bump_rock.inputs["Height"])
    links.new(bump_strata.outputs["Normal"], bump_rock.inputs["Normal"])

    # Fine gritty bump
    bump_grit = nodes.new("ShaderNodeBump")
    bump_grit.location = (280, -350)
    bump_grit.inputs["Strength"].default_value = 0.70
    bump_grit.inputs["Distance"].default_value = 0.02
    links.new(grit_noise.outputs["Fac"], bump_grit.inputs["Height"])
    links.new(bump_rock.outputs["Normal"], bump_grit.inputs["Normal"])

    # Lichen crust bump
    bump_lichen = nodes.new("ShaderNodeBump")
    bump_lichen.location = (480, -350)
    bump_lichen.inputs["Strength"].default_value = 0.65
    bump_lichen.inputs["Distance"].default_value = 0.025
    links.new(lichen_mask_ramp.outputs["Color"], bump_lichen.inputs["Height"])
    links.new(bump_grit.outputs["Normal"], bump_lichen.inputs["Normal"])

    links.new(bump_lichen.outputs["Normal"], bsdf.inputs["Normal"])

    # Assign to ShaderBall
    obj = bpy.data.objects.get("ShaderBall")
    if obj is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat

create_lichen_limestone_material()
