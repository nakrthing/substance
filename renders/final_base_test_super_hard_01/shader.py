import bpy

def create_victorian_cast_iron_material():
    mat_name = "Victorian_Cast_Iron_Gate"
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    # Output and Principled BSDF
    output = nodes.new(type='ShaderNodeOutputMaterial')
    output.location = (900, 0)

    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (600, 0)
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

    # Texture Coordinates
    tex_coord = nodes.new(type='ShaderNodeTexCoord')
    tex_coord.location = (-1000, 0)

    # 1. Granular Pitted Voronoi Micro-Bump
    voronoi = nodes.new(type='ShaderNodeTexVoronoi')
    voronoi.location = (-600, -450)
    voronoi.feature = 'F1'
    voronoi.inputs['Scale'].default_value = 85.0
    links.new(tex_coord.outputs['Object'], voronoi.inputs['Vector'])

    pit_ramp = nodes.new(type='ShaderNodeValToRGB')
    pit_ramp.location = (-350, -450)
    pit_ramp.color_ramp.elements[0].position = 0.0
    pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pit_ramp.color_ramp.elements[1].position = 0.35
    pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(voronoi.outputs['Distance'], pit_ramp.inputs['Fac'])

    bump = nodes.new(type='ShaderNodeBump')
    bump.location = (300, -350)
    bump.inputs['Strength'].default_value = 0.18
    bump.inputs['Distance'].default_value = 0.005
    links.new(pit_ramp.outputs['Color'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    # 2. Worn Silver Edges via Geometry Pointiness
    geom = nodes.new(type='ShaderNodeNewGeometry')
    geom.location = (-800, 350)

    edge_ramp = nodes.new(type='ShaderNodeValToRGB')
    edge_ramp.location = (-450, 350)
    edge_ramp.color_ramp.elements[0].position = 0.52
    edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    edge_ramp.color_ramp.elements[1].position = 0.58
    edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(geom.outputs['Pointiness'], edge_ramp.inputs['Fac'])

    # 3. Dark Rust Blooms in Recessed Crevices (AO + Noise)
    ao = nodes.new(type='ShaderNodeAmbientOcclusion')
    ao.location = (-800, 100)
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.15

    ao_ramp = nodes.new(type='ShaderNodeValToRGB')
    ao_ramp.location = (-550, 100)
    ao_ramp.color_ramp.elements[0].position = 0.25
    ao_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.75
    ao_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(ao.outputs['AO'], ao_ramp.inputs['Fac'])

    noise = nodes.new(type='ShaderNodeTexNoise')
    noise.location = (-800, -150)
    noise.inputs['Scale'].default_value = 6.5
    noise.inputs['Detail'].default_value = 8.0
    noise.inputs['Roughness'].default_value = 0.65
    links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

    noise_ramp = nodes.new(type='ShaderNodeValToRGB')
    noise_ramp.location = (-550, -150)
    noise_ramp.color_ramp.elements[0].position = 0.42
    noise_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    noise_ramp.color_ramp.elements[1].position = 0.68
    noise_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(noise.outputs['Fac'], noise_ramp.inputs['Fac'])

    rust_mask = nodes.new(type='ShaderNodeMath')
    rust_mask.location = (-250, 0)
    rust_mask.operation = 'MULTIPLY'
    links.new(ao_ramp.outputs['Color'], rust_mask.inputs[0])
    links.new(noise_ramp.outputs['Color'], rust_mask.inputs[1])

    # 4. Base Color Mixing (Forest Green Paint -> Worn Silver -> Dark Rust)
    mix_paint_silver = nodes.new(type='ShaderNodeMix')
    mix_paint_silver.location = (50, 250)
    mix_paint_silver.data_type = 'RGBA'
    mix_paint_silver.inputs[6].default_value = (0.018, 0.11, 0.035, 1.0)  # Forest Green
    mix_paint_silver.inputs[7].default_value = (0.65, 0.68, 0.70, 1.0)    # Worn Silver
    links.new(edge_ramp.outputs['Color'], mix_paint_silver.inputs[0])

    mix_rust_color = nodes.new(type='ShaderNodeMix')
    mix_rust_color.location = (300, 200)
    mix_rust_color.data_type = 'RGBA'
    mix_rust_color.inputs[7].default_value = (0.14, 0.035, 0.012, 1.0)    # Dark Rust
    links.new(rust_mask.outputs['Value'], mix_rust_color.inputs[0])
    links.new(mix_paint_silver.outputs[2], mix_rust_color.inputs[6])
    links.new(mix_rust_color.outputs[2], bsdf.inputs['Base Color'])

    # 5. Metallic Mixing (Paint: 0.0, Silver: 1.0, Rust: 0.0)
    mix_metal_rust = nodes.new(type='ShaderNodeMix')
    mix_metal_rust.location = (300, 0)
    mix_metal_rust.data_type = 'FLOAT'
    mix_metal_rust.inputs[3].default_value = 0.0
    links.new(rust_mask.outputs['Value'], mix_metal_rust.inputs[0])
    links.new(edge_ramp.outputs['Color'], mix_metal_rust.inputs[2])
    links.new(mix_metal_rust.outputs[0], bsdf.inputs['Metallic'])

    # 6. Roughness Mixing (Glossy Paint: 0.22, Silver: 0.30, Chalky Rust: 0.88)
    mix_rough_silver = nodes.new(type='ShaderNodeMix')
    mix_rough_silver.location = (50, -150)
    mix_rough_silver.data_type = 'FLOAT'
    mix_rough_silver.inputs[2].default_value = 0.22
    mix_rough_silver.inputs[3].default_value = 0.30
    links.new(edge_ramp.outputs['Color'], mix_rough_silver.inputs[0])

    mix_rough_rust = nodes.new(type='ShaderNodeMix')
    mix_rough_rust.location = (300, -150)
    mix_rough_rust.data_type = 'FLOAT'
    mix_rough_rust.inputs[3].default_value = 0.88
    links.new(rust_mask.outputs['Value'], mix_rough_rust.inputs[0])
    links.new(mix_rough_silver.outputs[0], mix_rough_rust.inputs[2])
    links.new(mix_rough_rust.outputs[0], bsdf.inputs['Roughness'])

    # Assign material to ShaderBall
    obj = bpy.data.objects.get('ShaderBall')
    if obj is not None:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)

create_victorian_cast_iron_material()
