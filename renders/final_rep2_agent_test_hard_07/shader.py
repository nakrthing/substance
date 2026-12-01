import bpy

def create_limestone_lichen_material():
    mat_name = "LichenLimestoneCliff"
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # Output & Principled BSDF
    out_node = nodes.new(type='ShaderNodeOutputMaterial')
    out_node.location = (800, 0)

    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (500, 0)
    links.new(bsdf.outputs['BSDF'], out_node.inputs['Surface'])

    # 1. Coordinates
    tex_coord = nodes.new(type='ShaderNodeTexCoord')
    tex_coord.location = (-1200, 0)

    mapping_base = nodes.new(type='ShaderNodeMapping')
    mapping_base.location = (-1000, 0)
    links.new(tex_coord.outputs['Object'], mapping_base.inputs['Vector'])

    # Stretched mapping for horizontal sedimentary bands
    mapping_sediment = nodes.new(type='ShaderNodeMapping')
    mapping_sediment.location = (-1000, 300)
    mapping_sediment.inputs['Scale'].default_value = (1.0, 1.0, 5.5)
    links.new(tex_coord.outputs['Object'], mapping_sediment.inputs['Vector'])

    # 2. Limestone Base (Sedimentary Noise + Color Ramp)
    noise_sediment = nodes.new(type='ShaderNodeTexNoise')
    noise_sediment.location = (-750, 300)
    noise_sediment.inputs['Scale'].default_value = 3.2
    noise_sediment.inputs['Detail'].default_value = 10.0
    noise_sediment.inputs['Roughness'].default_value = 0.68
    links.new(mapping_sediment.outputs['Vector'], noise_sediment.inputs['Vector'])

    ramp_limestone = nodes.new(type='ShaderNodeValToRGB')
    ramp_limestone.location = (-450, 300)
    elts = ramp_limestone.color_ramp.elements
    elts[0].position = 0.25
    elts[0].color = (0.48, 0.45, 0.40, 1.0)  # Warm gray
    elts[1].position = 0.78
    elts[1].color = (0.84, 0.79, 0.68, 1.0)  # Cream
    e_mid = ramp_limestone.color_ramp.elements.new(0.50)
    e_mid.color = (0.73, 0.67, 0.55, 1.0)    # Pale beige
    links.new(noise_sediment.outputs['Fac'], ramp_limestone.inputs['Fac'])

    # 3. Lichen Colonies (Noise-warped Voronoi + Noise-broken Mask)
    noise_warp = nodes.new(type='ShaderNodeTexNoise')
    noise_warp.location = (-850, -50)
    noise_warp.inputs['Scale'].default_value = 8.0
    noise_warp.inputs['Detail'].default_value = 8.0
    noise_warp.inputs['Roughness'].default_value = 0.75
    links.new(mapping_base.outputs['Vector'], noise_warp.inputs['Vector'])

    mix_warp = nodes.new(type='ShaderNodeMix')
    mix_warp.data_type = 'VECTOR'
    mix_warp.location = (-650, -50)
    mix_warp.inputs['Factor'].default_value = 0.28
    links.new(mapping_base.outputs['Vector'], mix_warp.inputs['A'])
    links.new(noise_warp.outputs['Color'], mix_warp.inputs['B'])

    voronoi_lichen = nodes.new(type='ShaderNodeTexVoronoi')
    voronoi_lichen.location = (-480, -50)
    voronoi_lichen.feature = 'F1'
    voronoi_lichen.inputs['Scale'].default_value = 4.2
    voronoi_lichen.inputs['Randomness'].default_value = 1.0
    links.new(mix_warp.outputs['Result'], voronoi_lichen.inputs['Vector'])

    # Break up Voronoi distance with high-detail noise for organic, crusty edges
    noise_edge = nodes.new(type='ShaderNodeTexNoise')
    noise_edge.location = (-480, -240)
    noise_edge.inputs['Scale'].default_value = 18.0
    noise_edge.inputs['Detail'].default_value = 10.0
    noise_edge.inputs['Roughness'].default_value = 0.8
    links.new(mapping_base.outputs['Vector'], noise_edge.inputs['Vector'])

    math_lichen_breakup = nodes.new(type='ShaderNodeMath')
    math_lichen_breakup.operation = 'ADD'
    math_lichen_breakup.location = (-280, -100)
    links.new(voronoi_lichen.outputs['Distance'], math_lichen_breakup.inputs[0])

    math_edge_scale = nodes.new(type='ShaderNodeMath')
    math_edge_scale.operation = 'MULTIPLY'
    math_edge_scale.location = (-280, -240)
    math_edge_scale.inputs[1].default_value = 0.35
    links.new(noise_edge.outputs['Fac'], math_edge_scale.inputs[0])
    links.new(math_edge_scale.outputs['Value'], math_lichen_breakup.inputs[1])

    ramp_lichen_mask = nodes.new(type='ShaderNodeValToRGB')
    ramp_lichen_mask.location = (-100, -100)
    m_elts = ramp_lichen_mask.color_ramp.elements
    m_elts[0].position = 0.36
    m_elts[0].color = (1.0, 1.0, 1.0, 1.0)    # Lichen colony
    m_elts[1].position = 0.44
    m_elts[1].color = (0.0, 0.0, 0.0, 1.0)    # Limestone exposed
    links.new(math_lichen_breakup.outputs['Value'], ramp_lichen_mask.inputs['Fac'])

    # Lichen Color Variation (powdery yellow-green)
    noise_lichen_col = nodes.new(type='ShaderNodeTexNoise')
    noise_lichen_col.location = (-480, -430)
    noise_lichen_col.inputs['Scale'].default_value = 24.0
    noise_lichen_col.inputs['Detail'].default_value = 8.0
    links.new(mapping_base.outputs['Vector'], noise_lichen_col.inputs['Vector'])

    ramp_lichen_col = nodes.new(type='ShaderNodeValToRGB')
    ramp_lichen_col.location = (-220, -430)
    l_elts = ramp_lichen_col.color_ramp.elements
    l_elts[0].position = 0.30
    l_elts[0].color = (0.38, 0.45, 0.14, 1.0)  # Olive yellow-green
    l_elts[1].position = 0.72
    l_elts[1].color = (0.66, 0.70, 0.28, 1.0)  # Powdery chartreuse
    links.new(noise_lichen_col.outputs['Fac'], ramp_lichen_col.inputs['Fac'])

    # Mix Limestone & Lichen Albedo
    mix_albedo = nodes.new(type='ShaderNodeMix')
    mix_albedo.data_type = 'RGBA'
    mix_albedo.location = (200, 150)
    links.new(ramp_lichen_mask.outputs['Color'], mix_albedo.inputs['Factor'])
    links.new(ramp_limestone.outputs['Color'], mix_albedo.inputs['A'])
    links.new(ramp_lichen_col.outputs['Color'], mix_albedo.inputs['B'])
    links.new(mix_albedo.outputs['Result'], bsdf.inputs['Base Color'])

    # 4. Surface Roughness (0.65-0.85 limestone, 0.85-0.95 powdery lichen)
    map_rough_rock = nodes.new(type='ShaderNodeMapRange')
    map_rough_rock.location = (-50, 50)
    map_rough_rock.inputs['From Min'].default_value = 0.2
    map_rough_rock.inputs['From Max'].default_value = 0.8
    map_rough_rock.inputs['To Min'].default_value = 0.65
    map_rough_rock.inputs['To Max'].default_value = 0.85
    links.new(noise_sediment.outputs['Fac'], map_rough_rock.inputs['Value'])

    mix_rough = nodes.new(type='ShaderNodeMix')
    mix_rough.data_type = 'FLOAT'
    mix_rough.location = (200, -100)
    mix_rough.inputs['B'].default_value = 0.92
    links.new(ramp_lichen_mask.outputs['Color'], mix_rough.inputs['Factor'])
    links.new(map_rough_rock.outputs['Result'], mix_rough.inputs['A'])
    links.new(mix_rough.outputs['Result'], bsdf.inputs['Roughness'])

    # 5. Multi-scale Gritty Bump (macro sedimentary + micro grit + lichen crust)
    noise_grit = nodes.new(type='ShaderNodeTexNoise')
    noise_grit.location = (-480, -620)
    noise_grit.inputs['Scale'].default_value = 55.0
    noise_grit.inputs['Detail'].default_value = 14.0
    noise_grit.inputs['Roughness'].default_value = 0.80
    links.new(mapping_base.outputs['Vector'], noise_grit.inputs['Vector'])

    math_bump_sed_grit = nodes.new(type='ShaderNodeMath')
    math_bump_sed_grit.operation = 'ADD'
    math_bump_sed_grit.location = (-100, -550)
    links.new(noise_sediment.outputs['Fac'], math_bump_sed_grit.inputs[0])
    links.new(noise_grit.outputs['Fac'], math_bump_sed_grit.inputs[1])

    # Add slight raised crust height for lichen
    math_lichen_height = nodes.new(type='ShaderNodeMath')
    math_lichen_height.operation = 'MULTIPLY'
    math_lichen_height.location = (20, -360)
    math_lichen_height.inputs[1].default_value = 0.25
    links.new(ramp_lichen_mask.outputs['Color'], math_lichen_height.inputs[0])

    math_bump_total = nodes.new(type='ShaderNodeMath')
    math_bump_total.operation = 'ADD'
    math_bump_total.location = (120, -500)
    links.new(math_bump_sed_grit.outputs['Value'], math_bump_total.inputs[0])
    links.new(math_lichen_height.outputs['Value'], math_bump_total.inputs[1])

    bump_node = nodes.new(type='ShaderNodeBump')
    bump_node.location = (280, -350)
    bump_node.inputs['Strength'].default_value = 0.80
    bump_node.inputs['Distance'].default_value = 0.03
    links.new(math_bump_total.outputs['Value'], bump_node.inputs['Height'])
    links.new(bump_node.outputs['Normal'], bsdf.inputs['Normal'])

    # Assign to ShaderBall
    obj = bpy.data.objects.get('ShaderBall')
    if obj:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)

create_limestone_lichen_material()
