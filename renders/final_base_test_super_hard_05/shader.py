import bpy
import math

def create_snow_cobblestone_material():
    mat_name = "SnowDustedCobblestone"
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
    else:
        mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    # Output & Principled BSDF
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1200, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Texture Coordinates
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1200, 0)

    # Organic distortion for stone edges
    edge_noise = nodes.new("ShaderNodeTexNoise")
    edge_noise.location = (-950, -200)
    edge_noise.inputs["Scale"].default_value = 8.0
    edge_noise.inputs["Detail"].default_value = 4.0
    edge_noise.inputs["Roughness"].default_value = 0.6
    links.new(tex_coord.outputs["Object"], edge_noise.inputs["Vector"])

    vec_mix = nodes.new("ShaderNodeMix")
    vec_mix.data_type = 'VECTOR'
    vec_mix.location = (-750, 0)
    vec_mix.inputs["Factor"].default_value = 0.04
    links.new(tex_coord.outputs["Object"], vec_mix.inputs["A"])
    links.new(edge_noise.outputs["Color"], vec_mix.inputs["B"])

    # Voronoi: Distance to Edge (for mortar & rounded stone profile)
    vor_edge = nodes.new("ShaderNodeTexVoronoi")
    vor_edge.location = (-550, 100)
    vor_edge.feature = 'DISTANCE_TO_EDGE'
    vor_edge.inputs["Scale"].default_value = 5.5
    vor_edge.inputs["Randomness"].default_value = 0.85
    links.new(vec_mix.outputs["Result"], vor_edge.inputs["Vector"])

    # Voronoi: F1 (for per-stone color variation)
    vor_id = nodes.new("ShaderNodeTexVoronoi")
    vor_id.location = (-550, -150)
    vor_id.feature = 'F1'
    vor_id.inputs["Scale"].default_value = 5.5
    vor_id.inputs["Randomness"].default_value = 0.85
    links.new(vec_mix.outputs["Result"], vor_id.inputs["Vector"])

    # Rounded stone profile ColorRamp
    stone_profile = nodes.new("ShaderNodeValToRGB")
    stone_profile.location = (-300, 150)
    stone_profile.color_ramp.interpolation = 'EASE'
    stone_profile.color_ramp.elements[0].position = 0.04
    stone_profile.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    stone_profile.color_ramp.elements[1].position = 0.24
    stone_profile.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(vor_edge.outputs["Distance"], stone_profile.inputs["Fac"])

    # Multi-tone granite Noise
    granite_noise = nodes.new("ShaderNodeTexNoise")
    granite_noise.location = (-550, -400)
    granite_noise.inputs["Scale"].default_value = 28.0
    granite_noise.inputs["Detail"].default_value = 8.0
    granite_noise.inputs["Roughness"].default_value = 0.7
    links.new(tex_coord.outputs["Object"], granite_noise.inputs["Vector"])

    granite_ramp = nodes.new("ShaderNodeValToRGB")
    granite_ramp.location = (-300, -400)
    granite_ramp.color_ramp.elements[0].position = 0.25
    granite_ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.07, 1.0)
    e1 = granite_ramp.color_ramp.elements.new(0.55)
    e1.color = (0.18, 0.17, 0.17, 1.0)
    granite_ramp.color_ramp.elements[2].position = 0.8
    granite_ramp.color_ramp.elements[2].color = (0.32, 0.30, 0.28, 1.0)
    links.new(granite_noise.outputs["Fac"], granite_ramp.inputs["Fac"])

    # Per-stone tinting
    stone_tint = nodes.new("ShaderNodeValToRGB")
    stone_tint.location = (-300, -150)
    stone_tint.color_ramp.elements[0].position = 0.0
    stone_tint.color_ramp.elements[0].color = (0.55, 0.55, 0.58, 1.0)
    stone_tint.color_ramp.elements[1].position = 1.0
    stone_tint.color_ramp.elements[1].color = (1.0, 0.96, 0.92, 1.0)
    links.new(vor_id.outputs["Color"], stone_tint.inputs["Fac"])

    stone_color_mix = nodes.new("ShaderNodeMix")
    stone_color_mix.data_type = 'RGBA'
    stone_color_mix.blend_type = 'MULTIPLY'
    stone_color_mix.location = (-50, -250)
    stone_color_mix.inputs["Factor"].default_value = 0.85
    links.new(granite_ramp.outputs["Color"], stone_color_mix.inputs["A"])
    links.new(stone_tint.outputs["Color"], stone_color_mix.inputs["B"])

    # Mortar color mixed with stone color
    mortar_mix = nodes.new("ShaderNodeMix")
    mortar_mix.data_type = 'RGBA'
    mortar_mix.location = (150, -150)
    mortar_mix.inputs["A"].default_value = (0.03, 0.03, 0.035, 1.0)
    links.new(stone_profile.outputs["Color"], mortar_mix.inputs["Factor"])
    links.new(stone_color_mix.outputs["Result"], mortar_mix.inputs["B"])

    # Snow Mask: Ambient Occlusion + Upward Normal + Noise
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-550, 450)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.25

    ao_invert = nodes.new("ShaderNodeMath")
    ao_invert.operation = 'SUBTRACT'
    ao_invert.location = (-350, 450)
    ao_invert.inputs[0].default_value = 1.0
    links.new(ao.outputs["AO"], ao_invert.inputs[1])

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-550, 650)

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-350, 650)
    links.new(geom.outputs["Normal"], sep_xyz.inputs["Vector"])

    # Combine crevice (AO) and upward-facing pockets
    crevice_up = nodes.new("ShaderNodeMath")
    crevice_up.operation = 'ADD'
    crevice_up.location = (-150, 520)
    links.new(ao_invert.outputs["Value"], crevice_up.inputs[0])
    links.new(sep_xyz.outputs["Z"], crevice_up.inputs[1])

    # Powdery snow noise
    snow_noise = nodes.new("ShaderNodeTexNoise")
    snow_noise.location = (-350, 300)
    snow_noise.inputs["Scale"].default_value = 12.0
    snow_noise.inputs["Detail"].default_value = 6.0
    snow_noise.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Object"], snow_noise.inputs["Vector"])

    snow_combine = nodes.new("ShaderNodeMath")
    snow_combine.operation = 'MULTIPLY'
    snow_combine.location = (50, 420)
    links.new(crevice_up.outputs["Value"], snow_combine.inputs[0])
    links.new(snow_noise.outputs["Fac"], snow_combine.inputs[1])

    snow_ramp = nodes.new("ShaderNodeValToRGB")
    snow_ramp.location = (250, 420)
    snow_ramp.color_ramp.elements[0].position = 0.32
    snow_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    snow_ramp.color_ramp.elements[1].position = 0.55
    snow_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(snow_combine.outputs["Value"], snow_ramp.inputs["Fac"])

    # Final Base Color: Stone/Mortar vs Crisp White Snow
    final_color = nodes.new("ShaderNodeMix")
    final_color.data_type = 'RGBA'
    final_color.location = (550, 150)
    final_color.inputs["B"].default_value = (0.94, 0.96, 1.0, 1.0)
    links.new(snow_ramp.outputs["Color"], final_color.inputs["Factor"])
    links.new(mortar_mix.outputs["Result"], final_color.inputs["A"])
    links.new(final_color.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness: Icy glossy wet stone (0.15) vs matte fluffy snow (0.9)
    rough_mix = nodes.new("ShaderNodeMix")
    rough_mix.data_type = 'FLOAT'
    rough_mix.location = (550, -50)
    rough_mix.inputs["A"].default_value = 0.16
    rough_mix.inputs["B"].default_value = 0.90
    links.new(snow_ramp.outputs["Color"], rough_mix.inputs["Factor"])
    links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle Sheen for fluffy snow
    sheen_mul = nodes.new("ShaderNodeMath")
    sheen_mul.operation = 'MULTIPLY'
    sheen_mul.location = (550, -220)
    sheen_mul.inputs[1].default_value = 0.45
    links.new(snow_ramp.outputs["Color"], sheen_mul.inputs[0])
    links.new(sheen_mul.outputs["Value"], bsdf.inputs["Sheen Weight"])

    # Deep mortar + granite Bump
    bump_granite = nodes.new("ShaderNodeMath")
    bump_granite.operation = 'MULTIPLY'
    bump_granite.location = (150, -380)
    bump_granite.inputs[1].default_value = 0.08
    links.new(granite_noise.outputs["Fac"], bump_granite.inputs[0])

    bump_add = nodes.new("ShaderNodeMath")
    bump_add.operation = 'ADD'
    bump_add.location = (350, -320)
    links.new(stone_profile.outputs["Color"], bump_add.inputs[0])
    links.new(bump_granite.outputs["Value"], bump_add.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (600, -380)
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.06
    links.new(bump_add.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Assign to ShaderBall
    obj = bpy.data.objects.get("ShaderBall")
    if obj is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat

create_snow_cobblestone_material()
