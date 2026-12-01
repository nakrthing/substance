import bpy

def create_snowy_cobblestone_material():
    mat_name = "SnowDustedCobblestone"
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
    else:
        mat = bpy.data.materials.new(name=mat_name)

    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    nodes = nt.nodes
    links = nt.links

    # Output & Principled BSDF
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1200, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 1. Coordinates & Domain Warping
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1200, 0)

    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-1000, 0)
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    warp_noise = nodes.new("ShaderNodeTexNoise")
    warp_noise.location = (-800, -200)
    warp_noise.inputs["Scale"].default_value = 3.5
    warp_noise.inputs["Detail"].default_value = 4.0
    links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

    warp_mix = nodes.new("ShaderNodeMix")
    warp_mix.data_type = 'VECTOR'
    warp_mix.location = (-600, 0)
    warp_mix.inputs[0].default_value = 0.06  # Factor
    links.new(mapping.outputs["Vector"], warp_mix.inputs[4])  # A (Vector)
    links.new(warp_noise.outputs["Color"], warp_mix.inputs[5])  # B (Vector)

    # 2. Cobblestone Voronoi (Distance to Edge for mortar, F1 for per-stone variation)
    vor_edge = nodes.new("ShaderNodeTexVoronoi")
    vor_edge.feature = 'DISTANCE_TO_EDGE'
    vor_edge.location = (-400, 200)
    vor_edge.inputs["Scale"].default_value = 4.5
    vor_edge.inputs["Randomness"].default_value = 0.85
    links.new(warp_mix.outputs[1], vor_edge.inputs["Vector"])

    stone_ramp = nodes.new("ShaderNodeValToRGB")
    stone_ramp.location = (-200, 200)
    stone_ramp.color_ramp.interpolation = 'EASE'
    stone_ramp.color_ramp.elements[0].position = 0.025
    stone_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    stone_ramp.color_ramp.elements[1].position = 0.13
    stone_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(vor_edge.outputs["Distance"], stone_ramp.inputs["Fac"])

    vor_f1 = nodes.new("ShaderNodeTexVoronoi")
    vor_f1.feature = 'F1'
    vor_f1.location = (-400, -50)
    vor_f1.inputs["Scale"].default_value = 4.5
    vor_f1.inputs["Randomness"].default_value = 0.85
    links.new(warp_mix.outputs[1], vor_f1.inputs["Vector"])

    # 3. Granite Noise Color
    granite_noise = nodes.new("ShaderNodeTexNoise")
    granite_noise.location = (-400, -300)
    granite_noise.inputs["Scale"].default_value = 28.0
    granite_noise.inputs["Detail"].default_value = 10.0
    granite_noise.inputs["Roughness"].default_value = 0.65
    links.new(mapping.outputs["Vector"], granite_noise.inputs["Vector"])

    granite_ramp = nodes.new("ShaderNodeValToRGB")
    granite_ramp.location = (-200, -300)
    granite_ramp.color_ramp.elements[0].position = 0.25
    granite_ramp.color_ramp.elements[0].color = (0.05, 0.055, 0.06, 1.0)
    granite_ramp.color_ramp.elements[1].position = 0.78
    granite_ramp.color_ramp.elements[1].color = (0.24, 0.23, 0.22, 1.0)
    e_mid = granite_ramp.color_ramp.elements.new(0.52)
    e_mid.color = (0.12, 0.115, 0.11, 1.0)
    links.new(granite_noise.outputs["Fac"], granite_ramp.inputs["Fac"])

    # Per-stone tint variation
    stone_tint = nodes.new("ShaderNodeMix")
    stone_tint.data_type = 'RGBA'
    stone_tint.blend_type = 'OVERLAY'
    stone_tint.location = (50, -150)
    stone_tint.inputs[0].default_value = 0.22
    links.new(granite_ramp.outputs["Color"], stone_tint.inputs[6])
    links.new(vor_f1.outputs["Color"], stone_tint.inputs[7])

    # Mix Mortar and Stone
    mortar_mix = nodes.new("ShaderNodeMix")
    mortar_mix.data_type = 'RGBA'
    mortar_mix.location = (250, 0)
    mortar_mix.inputs[6].default_value = (0.025, 0.025, 0.03, 1.0)  # Dark frozen mortar
    links.new(stone_ramp.outputs["Color"], mortar_mix.inputs[0])
    links.new(stone_tint.outputs[2], mortar_mix.inputs[7])

    # 4. Snow Mask (Ambient Occlusion crevices + Z-normal upward pockets + Noise)
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.location = (-400, 500)
    ao.inputs["Distance"].default_value = 0.25

    ao_ramp = nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (-200, 500)
    # Low AO (crevices) -> 1.0 snow, High AO -> 0.0
    ao_ramp.color_ramp.elements[0].position = 0.35
    ao_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.85
    ao_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-600, 700)

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-400, 700)
    links.new(geom.outputs["Normal"], sep_xyz.inputs["Vector"])

    up_ramp = nodes.new("ShaderNodeValToRGB")
    up_ramp.location = (-200, 700)
    up_ramp.color_ramp.elements[0].position = 0.25
    up_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    up_ramp.color_ramp.elements[1].position = 0.72
    up_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(sep_xyz.outputs["Z"], up_ramp.inputs["Fac"])

    snow_noise = nodes.new("ShaderNodeTexNoise")
    snow_noise.location = (-400, 900)
    snow_noise.inputs["Scale"].default_value = 7.5
    snow_noise.inputs["Detail"].default_value = 8.0
    snow_noise.inputs["Roughness"].default_value = 0.6
    links.new(mapping.outputs["Vector"], snow_noise.inputs["Vector"])

    # Combine AO crevices + Upward pockets
    snow_add = nodes.new("ShaderNodeMath")
    snow_add.operation = 'ADD'
    snow_add.use_clamp = True
    snow_add.location = (50, 600)
    links.new(ao_ramp.outputs["Color"], snow_add.inputs[0])
    links.new(up_ramp.outputs["Color"], snow_add.inputs[1])

    # Multiply by Noise for patchy snow
    snow_mul = nodes.new("ShaderNodeMath")
    snow_mul.operation = 'MULTIPLY'
    snow_mul.use_clamp = True
    snow_mul.location = (220, 650)
    links.new(snow_add.outputs["Value"], snow_mul.inputs[0])
    links.new(snow_noise.outputs["Fac"], snow_mul.inputs[1])

    snow_mask_ramp = nodes.new("ShaderNodeValToRGB")
    snow_mask_ramp.location = (400, 650)
    snow_mask_ramp.color_ramp.elements[0].position = 0.32
    snow_mask_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    snow_mask_ramp.color_ramp.elements[1].position = 0.62
    snow_mask_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(snow_mul.outputs["Value"], snow_mask_ramp.inputs["Fac"])

    # Mix Base Color with Crisp White Snow
    snow_color_mix = nodes.new("ShaderNodeMix")
    snow_color_mix.data_type = 'RGBA'
    snow_color_mix.location = (650, 150)
    snow_color_mix.inputs[7].default_value = (0.92, 0.95, 0.99, 1.0)
    links.new(snow_mask_ramp.outputs["Color"], snow_color_mix.inputs[0])
    links.new(mortar_mix.outputs[2], snow_color_mix.inputs[6])
    links.new(snow_color_mix.outputs[2], bsdf.inputs["Base Color"])

    # 5. Roughness: Icy glossy wet stone (~0.15) vs Matte fluffy snow (~0.85)
    stone_rough_ramp = nodes.new("ShaderNodeValToRGB")
    stone_rough_ramp.location = (200, -350)
    stone_rough_ramp.color_ramp.elements[0].position = 0.3
    stone_rough_ramp.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
    stone_rough_ramp.color_ramp.elements[1].position = 0.75
    stone_rough_ramp.color_ramp.elements[1].color = (0.22, 0.22, 0.22, 1.0)
    links.new(granite_noise.outputs["Fac"], stone_rough_ramp.inputs["Fac"])

    rough_mix = nodes.new("ShaderNodeMix")
    rough_mix.data_type = 'FLOAT'
    rough_mix.location = (650, -100)
    rough_mix.inputs[3].default_value = 0.85  # Fluffy matte snow
    links.new(snow_mask_ramp.outputs["Color"], rough_mix.inputs[0])
    links.new(stone_rough_ramp.outputs["Color"], rough_mix.inputs[2])
    links.new(rough_mix.outputs[0], bsdf.inputs["Roughness"])

    # Icy Coat on exposed stone (inverted snow mask)
    coat_inv = nodes.new("ShaderNodeMath")
    coat_inv.operation = 'SUBTRACT'
    coat_inv.use_clamp = True
    coat_inv.location = (650, -280)
    coat_inv.inputs[0].default_value = 0.8
    links.new(snow_mask_ramp.outputs["Color"], coat_inv.inputs[1])
    links.new(coat_inv.outputs["Value"], bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.08

    # 6. Bump: Deep mortar + Granite micro-bump + Snow thickness
    granite_bump_mul = nodes.new("ShaderNodeMath")
    granite_bump_mul.operation = 'MULTIPLY'
    granite_bump_mul.location = (200, -520)
    granite_bump_mul.inputs[1].default_value = 0.15
    links.new(granite_noise.outputs["Fac"], granite_bump_mul.inputs[0])

    stone_height_add = nodes.new("ShaderNodeMath")
    stone_height_add.operation = 'ADD'
    stone_height_add.location = (380, -480)
    links.new(stone_ramp.outputs["Color"], stone_height_add.inputs[0])
    links.new(granite_bump_mul.outputs["Value"], stone_height_add.inputs[1])

    snow_height_mul = nodes.new("ShaderNodeMath")
    snow_height_mul.operation = 'MULTIPLY'
    snow_height_mul.location = (380, -640)
    snow_height_mul.inputs[1].default_value = 0.35
    links.new(snow_mask_ramp.outputs["Color"], snow_height_mul.inputs[0])

    total_height = nodes.new("ShaderNodeMath")
    total_height.operation = 'ADD'
    total_height.location = (550, -550)
    links.new(stone_height_add.outputs["Value"], total_height.inputs[0])
    links.new(snow_height_mul.outputs["Value"], total_height.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (720, -450)
    bump.inputs["Strength"].default_value = 0.7
    bump.inputs["Distance"].default_value = 0.04
    links.new(total_height.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Assign to ShaderBall
    obj = bpy.data.objects.get("ShaderBall")
    if obj:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)

create_snowy_cobblestone_material()
