import bpy

def create_victorian_cast_iron_material():
    mat_name = "VictorianCastIron"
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
    out.location = (900, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (600, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Coordinates
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1200, 0)

    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-1000, 0)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    # --- 1. Worn Silver Edges Mask (Pointiness + Noise) ---
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1000, 400)

    edge_noise = nodes.new("ShaderNodeTexNoise")
    edge_noise.location = (-800, 220)
    edge_noise.inputs["Scale"].default_value = 10.0
    edge_noise.inputs["Detail"].default_value = 8.0
    edge_noise.inputs["Roughness"].default_value = 0.65
    links.new(mapping.outputs["Vector"], edge_noise.inputs["Vector"])

    # Combine Pointiness with Noise for organic edge wear
    edge_mix = nodes.new("ShaderNodeMix")
    edge_mix.data_type = 'FLOAT'
    edge_mix.location = (-600, 350)
    edge_mix.inputs["Factor"].default_value = 0.25
    links.new(geom.outputs["Pointiness"], edge_mix.inputs["A"])
    links.new(edge_noise.outputs["Fac"], edge_mix.inputs["B"])

    edge_ramp = nodes.new("ShaderNodeValToRGB")
    edge_ramp.location = (-400, 350)
    edge_ramp.color_ramp.elements[0].position = 0.54
    edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    edge_ramp.color_ramp.elements[1].position = 0.62
    edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(edge_mix.outputs["Result"], edge_ramp.inputs["Fac"])

    # --- 2. Dark Rust Blooms in Recessed Crevices (AO + Noise) ---
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-1000, -250)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.25

    ao_invert = nodes.new("ShaderNodeMath")
    ao_invert.operation = 'SUBTRACT'
    ao_invert.location = (-800, -250)
    ao_invert.inputs[0].default_value = 1.0
    links.new(ao.outputs["AO"], ao_invert.inputs[1])

    rust_noise = nodes.new("ShaderNodeTexNoise")
    rust_noise.location = (-800, -450)
    rust_noise.inputs["Scale"].default_value = 7.0
    rust_noise.inputs["Detail"].default_value = 10.0
    rust_noise.inputs["Roughness"].default_value = 0.7
    links.new(mapping.outputs["Vector"], rust_noise.inputs["Vector"])

    rust_mult = nodes.new("ShaderNodeMath")
    rust_mult.operation = 'MULTIPLY'
    rust_mult.location = (-600, -350)
    links.new(ao_invert.outputs["Value"], rust_mult.inputs[0])
    links.new(rust_noise.outputs["Fac"], rust_mult.inputs[1])

    rust_ramp = nodes.new("ShaderNodeValToRGB")
    rust_ramp.location = (-400, -350)
    rust_ramp.color_ramp.elements[0].position = 0.12
    rust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rust_ramp.color_ramp.elements[1].position = 0.35
    rust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(rust_mult.outputs["Value"], rust_ramp.inputs["Fac"])

    # --- 3. Color Layers ---
    # Forest green paint
    paint_color = (0.015, 0.085, 0.032, 1.0)
    # Dark rust bloom color
    rust_color = (0.11, 0.032, 0.012, 1.0)
    # Worn silver metal color
    silver_color = (0.62, 0.64, 0.67, 1.0)

    mix_paint_rust = nodes.new("ShaderNodeMix")
    mix_paint_rust.data_type = 'RGBA'
    mix_paint_rust.location = (0, 150)
    mix_paint_rust.inputs["A"].default_value = paint_color
    mix_paint_rust.inputs["B"].default_value = rust_color
    links.new(rust_ramp.outputs["Color"], mix_paint_rust.inputs["Factor"])

    mix_silver = nodes.new("ShaderNodeMix")
    mix_silver.data_type = 'RGBA'
    mix_silver.location = (250, 150)
    mix_silver.inputs["B"].default_value = silver_color
    links.new(edge_ramp.outputs["Color"], mix_silver.inputs["Factor"])
    links.new(mix_paint_rust.outputs["Result"], mix_silver.inputs["A"])

    links.new(mix_silver.outputs["Result"], bsdf.inputs["Base Color"])

    # --- 4. Metallic (1.0 on worn silver, 0.0 on paint/rust) ---
    links.new(edge_ramp.outputs["Color"], bsdf.inputs["Metallic"])

    # --- 5. Roughness (Glossy paint vs. Rough chalky rust vs. Worn silver) ---
    rough_paint_rust = nodes.new("ShaderNodeMix")
    rough_paint_rust.data_type = 'FLOAT'
    rough_paint_rust.location = (0, -100)
    rough_paint_rust.inputs["A"].default_value = 0.22  # Glossy forest green paint
    rough_paint_rust.inputs["B"].default_value = 0.92  # Rough chalky rust
    links.new(rust_ramp.outputs["Color"], rough_paint_rust.inputs["Factor"])

    rough_final = nodes.new("ShaderNodeMix")
    rough_final.data_type = 'FLOAT'
    rough_final.location = (250, -100)
    rough_final.inputs["B"].default_value = 0.28  # Worn silver
    links.new(edge_ramp.outputs["Color"], rough_final.inputs["Factor"])
    links.new(rough_paint_rust.outputs["Result"], rough_final.inputs["A"])

    links.new(rough_final.outputs["Result"], bsdf.inputs["Roughness"])

    # --- 6. Granular Pitted Voronoi Micro-Bump ---
    voronoi = nodes.new("ShaderNodeTexVoronoi")
    voronoi.location = (-400, -650)
    voronoi.feature = 'F1'
    voronoi.inputs["Scale"].default_value = 55.0
    links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (250, -400)
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.005
    links.new(voronoi.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Assign to ShaderBall
    obj = bpy.data.objects.get("ShaderBall")
    if obj is not None:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)

create_victorian_cast_iron_material()
