import bpy

mat = bpy.data.materials.new(name="VictorianCastIronGate")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1000, 0)

# Geometry & Ambient Occlusion
geom = nodes.new(type='ShaderNodeNewGeometry')
geom.location = (-800, 400)

ao = nodes.new(type='ShaderNodeAmbientOcclusion')
ao.samples = 16
ao.inputs['Distance'].default_value = 0.25
ao.location = (-800, 150)

# 1. Worn Silver Edges Mask (Pointiness)
edge_ramp = nodes.new(type='ShaderNodeValToRGB')
edge_ramp.location = (-550, 400)
edge_ramp.color_ramp.elements[0].position = 0.515
edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
edge_ramp.color_ramp.elements[1].position = 0.565
edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(geom.outputs['Pointiness'], edge_ramp.inputs['Fac'])

# 2. Recessed Crevices Rust Mask (AO + Noise)
ao_ramp = nodes.new(type='ShaderNodeValToRGB')
ao_ramp.location = (-550, 150)
ao_ramp.color_ramp.elements[0].position = 0.35
ao_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.85
ao_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(ao.outputs['AO'], ao_ramp.inputs['Fac'])

rust_noise = nodes.new(type='ShaderNodeTexNoise')
rust_noise.location = (-800, -100)
rust_noise.inputs['Scale'].default_value = 9.0
rust_noise.inputs['Detail'].default_value = 8.0
rust_noise.inputs['Roughness'].default_value = 0.65
links.new(tex_coord.outputs['Object'], rust_noise.inputs['Vector'])

rust_noise_ramp = nodes.new(type='ShaderNodeValToRGB')
rust_noise_ramp.location = (-550, -100)
rust_noise_ramp.color_ramp.elements[0].position = 0.38
rust_noise_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
rust_noise_ramp.color_ramp.elements[1].position = 0.68
rust_noise_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(rust_noise.outputs['Fac'], rust_noise_ramp.inputs['Fac'])

rust_mask = nodes.new(type='ShaderNodeMath')
rust_mask.operation = 'MULTIPLY'
rust_mask.use_clamp = True
rust_mask.location = (-300, 50)
links.new(ao_ramp.outputs['Color'], rust_mask.inputs[0])
links.new(rust_noise_ramp.outputs['Color'], rust_mask.inputs[1])

# 3. Base Colors (Forest Green Paint, Worn Silver, Dark Rust)
paint_color = (0.015, 0.075, 0.032, 1.0)
silver_color = (0.48, 0.50, 0.52, 1.0)
rust_color = (0.11, 0.025, 0.008, 1.0)

mix_paint_silver = nodes.new(type='ShaderNodeMix')
mix_paint_silver.data_type = 'RGBA'
mix_paint_silver.location = (0, 300)
mix_paint_silver.inputs[6].default_value = paint_color
mix_paint_silver.inputs[7].default_value = silver_color
links.new(edge_ramp.outputs['Color'], mix_paint_silver.inputs[0])

mix_final_color = nodes.new(type='ShaderNodeMix')
mix_final_color.data_type = 'RGBA'
mix_final_color.location = (250, 200)
mix_final_color.inputs[7].default_value = rust_color
links.new(rust_mask.outputs['Value'], mix_final_color.inputs[0])
links.new(mix_paint_silver.outputs[2], mix_final_color.inputs[6])
links.new(mix_final_color.outputs[2], bsdf.inputs['Base Color'])

# 4. Metallic (Silver edges = 1.0, Paint & Rust = 0.0)
metallic_mask = nodes.new(type='ShaderNodeMath')
metallic_mask.operation = 'SUBTRACT'
metallic_mask.use_clamp = True
metallic_mask.location = (250, 0)
links.new(edge_ramp.outputs['Color'], metallic_mask.inputs[0])
links.new(rust_mask.outputs['Value'], metallic_mask.inputs[1])
links.new(metallic_mask.outputs['Value'], bsdf.inputs['Metallic'])

# 5. Roughness (Glossy Paint ~0.24, Worn Silver ~0.35, Chalky Rust ~0.90)
rough_paint_silver = nodes.new(type='ShaderNodeMix')
rough_paint_silver.data_type = 'FLOAT'
rough_paint_silver.location = (0, -150)
rough_paint_silver.inputs[2].default_value = 0.24
rough_paint_silver.inputs[3].default_value = 0.35
links.new(edge_ramp.outputs['Color'], rough_paint_silver.inputs[0])

rough_final = nodes.new(type='ShaderNodeMix')
rough_final.data_type = 'FLOAT'
rough_final.location = (250, -150)
rough_final.inputs[3].default_value = 0.90
links.new(rust_mask.outputs['Value'], rough_final.inputs[0])
links.new(rough_paint_silver.outputs[0], rough_final.inputs[2])
links.new(rough_final.outputs[0], bsdf.inputs['Roughness'])

# 6. Granular Pitted Voronoi Micro-Bump
voronoi = nodes.new(type='ShaderNodeTexVoronoi')
voronoi.feature = 'F1'
voronoi.location = (-550, -350)
voronoi.inputs['Scale'].default_value = 140.0
links.new(tex_coord.outputs['Object'], voronoi.inputs['Vector'])

pit_ramp = nodes.new(type='ShaderNodeValToRGB')
pit_ramp.location = (-300, -350)
pit_ramp.color_ramp.elements[0].position = 0.0
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.35
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs['Distance'], pit_ramp.inputs['Fac'])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (250, -350)
bump.inputs['Strength'].default_value = 0.22
bump.inputs['Distance'].default_value = 0.004
links.new(pit_ramp.outputs['Color'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign to ShaderBall
obj = bpy.data.objects['ShaderBall']
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
