import bpy

def create_alien_obsidian_geode_material():
    mat_name = "AlienObsidianCrystalGeode"
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()

    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    # Output & Principled BSDF
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (550, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.62
    bsdf.inputs["Coat Weight"].default_value = 0.7
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Texture Coordinates
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-900, 0)

    # --- 1. Sharp Voronoi Distance to Edge Crystalline Facets ---
    voronoi_facets = nodes.new("ShaderNodeTexVoronoi")
    voronoi_facets.location = (-550, 250)
    voronoi_facets.voronoi_dimensions = '3D'
    voronoi_facets.feature = 'DISTANCE_TO_EDGE'
    voronoi_facets.inputs["Scale"].default_value = 5.5
    voronoi_facets.inputs["Randomness"].default_value = 0.85
    links.new(tex_coord.outputs["Object"], voronoi_facets.inputs["Vector"])

    # Crisp Facet Edge Ramp for Bump
    ramp_bump = nodes.new("ShaderNodeValToRGB")
    ramp_bump.location = (-280, 250)
    ramp_bump.color_ramp.elements[0].position = 0.0
    ramp_bump.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_bump.color_ramp.elements[1].position = 0.045
    ramp_bump.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(voronoi_facets.outputs["Distance"], ramp_bump.inputs["Fac"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, 220)
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.04
    links.new(ramp_bump.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Subtle Roughness Variation (mirror-dark volcanic glass)
    map_rough = nodes.new("ShaderNodeMapRange")
    map_rough.location = (220, 380)
    map_rough.inputs["From Min"].default_value = 0.0
    map_rough.inputs["From Max"].default_value = 0.1
    map_rough.inputs["To Min"].default_value = 0.07
    map_rough.inputs["To Max"].default_value = 0.02
    links.new(voronoi_facets.outputs["Distance"], map_rough.inputs["Value"])
    links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

    # --- 2. Bioluminescent Teal Energy Veins (Noise-distorted Voronoi) ---
    noise_distort = nodes.new("ShaderNodeTexNoise")
    noise_distort.location = (-680, -150)
    noise_distort.inputs["Scale"].default_value = 4.2
    noise_distort.inputs["Detail"].default_value = 6.0
    noise_distort.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Object"], noise_distort.inputs["Vector"])

    mix_vec = nodes.new("ShaderNodeMix")
    mix_vec.location = (-480, -100)
    mix_vec.data_type = 'VECTOR'
    mix_vec.inputs["Factor"].default_value = 0.16
    links.new(tex_coord.outputs["Object"], mix_vec.inputs[4])
    links.new(noise_distort.outputs["Color"], mix_vec.inputs[5])

    voronoi_veins = nodes.new("ShaderNodeTexVoronoi")
    voronoi_veins.location = (-280, -120)
    voronoi_veins.voronoi_dimensions = '3D'
    voronoi_veins.feature = 'DISTANCE_TO_EDGE'
    voronoi_veins.inputs["Scale"].default_value = 5.0
    voronoi_veins.inputs["Randomness"].default_value = 1.0
    links.new(mix_vec.outputs[1], voronoi_veins.inputs["Vector"])

    # Vein Mask
    ramp_veins = nodes.new("ShaderNodeValToRGB")
    ramp_veins.location = (-50, -120)
    ramp_veins.color_ramp.elements[0].position = 0.0
    ramp_veins.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_veins.color_ramp.elements[1].position = 0.032
    ramp_veins.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(voronoi_veins.outputs["Distance"], ramp_veins.inputs["Fac"])

    # Pulsing Energy Variation along veins
    noise_pulse = nodes.new("ShaderNodeTexNoise")
    noise_pulse.location = (-280, -340)
    noise_pulse.inputs["Scale"].default_value = 2.2
    noise_pulse.inputs["Detail"].default_value = 3.0
    links.new(tex_coord.outputs["Object"], noise_pulse.inputs["Vector"])

    ramp_pulse = nodes.new("ShaderNodeValToRGB")
    ramp_pulse.location = (-50, -340)
    ramp_pulse.color_ramp.elements[0].position = 0.3
    ramp_pulse.color_ramp.elements[0].color = (0.15, 0.15, 0.15, 1.0)
    ramp_pulse.color_ramp.elements[1].position = 0.72
    ramp_pulse.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(noise_pulse.outputs["Fac"], ramp_pulse.inputs["Fac"])

    mult_pulse = nodes.new("ShaderNodeMath")
    mult_pulse.location = (200, -220)
    mult_pulse.operation = 'MULTIPLY'
    links.new(ramp_veins.outputs["Color"], mult_pulse.inputs[0])
    links.new(ramp_pulse.outputs["Color"], mult_pulse.inputs[1])

    mult_strength = nodes.new("ShaderNodeMath")
    mult_strength.location = (370, -220)
    mult_strength.operation = 'MULTIPLY'
    mult_strength.inputs[1].default_value = 14.0
    links.new(mult_pulse.outputs["Value"], mult_strength.inputs[0])

    # Bioluminescent Teal Emission Color
    bsdf.inputs["Emission Color"].default_value = (0.02, 0.95, 0.82, 1.0)
    links.new(mult_strength.outputs["Value"], bsdf.inputs["Emission Strength"])

    # --- 3. Fresnel Rim Sheen ---
    fresnel = nodes.new("ShaderNodeFresnel")
    fresnel.location = (-50, 480)
    fresnel.inputs["IOR"].default_value = 1.75
    links.new(bump.outputs["Normal"], fresnel.inputs["Normal"])

    ramp_fresnel = nodes.new("ShaderNodeValToRGB")
    ramp_fresnel.location = (130, 480)
    ramp_fresnel.color_ramp.elements[0].position = 0.45
    ramp_fresnel.color_ramp.elements[0].color = (0.006, 0.008, 0.012, 1.0)  # Mirror-dark obsidian
    ramp_fresnel.color_ramp.elements[1].position = 1.0
    ramp_fresnel.color_ramp.elements[1].color = (0.02, 0.14, 0.16, 1.0)    # Subtle teal rim sheen
    links.new(fresnel.outputs["Fac"], ramp_fresnel.inputs["Fac"])
    links.new(ramp_fresnel.outputs["Color"], bsdf.inputs["Base Color"])

    # Assign to ShaderBall
    obj = bpy.data.objects.get("ShaderBall")
    if obj is not None:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)

    return mat

create_alien_obsidian_geode_material()
