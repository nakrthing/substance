import bpy

mat = bpy.data.materials.new(name="Victorian_CastIron_Green")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-900, 0)

# Micro-bump: granular pitted Voronoi + fine Noise
voronoi = nodes.new(type='ShaderNodeTexVoronoi')
voronoi.location = (-600, -400)
voronoi.feature = 'F1'
voronoi.inputs['Scale'].default_value = 140.0
links.new(tex_coord.outputs['Object'], voronoi.inputs['Vector'])

voronoi_ramp = nodes.new(type='ShaderNodeValToRGB')
voronoi_ramp.location = (-350, -400)
voronoi_ramp.color_ramp.elements[0].position = 0.0
voronoi_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
voronoi_ramp.color_ramp.elements[1].position = 0.35
voronoi_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs['Distance'], voronoi_ramp.inputs['Fac'])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (300, -350)
bump.inputs['Strength'].default_value = 0.18
bump.inputs['Distance'].default_value = 0.004
links.new(voronoi_ramp.outputs['Color'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Edge wear: Geometry Pointiness + Noise
geom = nodes.new(type='ShaderNodeNewGeometry')
geom.location = (-600, 400)

edge_ramp = nodes.new(type='ShaderNodeValToRGB')
edge_ramp.location = (-350, 400)
edge_ramp.color_ramp.elements[0].position = 0.515
edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
edge_ramp.color_ramp.elements[1].position = 0.585
edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(geom.outputs['Pointiness'], edge_ramp.inputs['Fac'])

edge_noise = nodes.new(type='ShaderNodeTexNoise')
edge_noise.location = (-600, 200)
edge_noise.inputs['Scale'].default_value = 14.0
edge_noise.inputs['Detail'].default_value = 6.0
edge_noise.inputs['Roughness'].default_value = 0.6
links.new(tex_coord.outputs['Object'], edge_noise.inputs['Vector'])

edge_mask = nodes.new(type='ShaderNodeMath')
edge_mask.location = (-100, 320)
edge_mask.operation = 'MULTIPLY'
edge_mask.use_clamp = True
links.new(edge_ramp.outputs['Color'], edge_mask.inputs[0])
links.new(edge_noise.outputs['Fac'], edge_mask.inputs[1])

# Rust blooms in recessed crevices: Ambient Occlusion + Noise + ColorRamp
ao = nodes.new(type='ShaderNodeAmbientOcclusion')
ao.location = (-600, -50)
ao.samples = 8
ao.inputs['Distance'].default_value = 0.18

ao_invert = nodes.new(type='ShaderNodeMath')
ao_invert.location = (-400, -50)
ao_invert.operation = 'SUBTRACT'
ao_invert.use_clamp = True
ao_invert.inputs[0].default_value = 1.0
links.new(ao.outputs['AO'], ao_invert.inputs[1])

rust_noise = nodes.new(type='ShaderNodeTexNoise')
rust_noise.location = (-600, -220)
rust_noise.inputs['Scale'].default_value = 9.0
rust_noise.inputs['Detail'].default_value = 8.0
rust_noise.inputs['Roughness'].default_value = 0.65
links.new(tex_coord.outputs['Object'], rust_noise.inputs['Vector'])

rust_mult = nodes.new(type='ShaderNodeMath')
rust_mult.location = (-220, -120)
rust_mult.operation = 'MULTIPLY'
rust_mult.use_clamp = True
links.new(ao_invert.outputs['Value'], rust_mult.inputs[0])
links.new(rust_noise.outputs['Fac'], rust_mult.inputs[1])

rust_ramp = nodes.new(type='ShaderNodeValToRGB')
rust_ramp.location = (-40, -120)
rust_ramp.color_ramp.elements[0].position = 0.18
rust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
rust_ramp.color_ramp.elements[1].position = 0.45
rust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(rust_mult.outputs['Value'], rust_ramp.inputs['Fac'])

# Base Color mixing: Forest Green -> Silver Edges -> Dark Rust
mix_col_edge = nodes.new(type='ShaderNodeMix')
mix_col_edge.data_type = 'RGBA'
mix_col_edge.location = (180, 260)
mix_col_edge.inputs[6].default_value = (0.015, 0.085, 0.035, 1.0)  # Forest green paint
mix_col_edge.inputs[7].default_value = (0.45, 0.47, 0.50, 1.0)    # Worn silver
links.new(edge_mask.outputs['Value'], mix_col_edge.inputs[0])

mix_col_rust = nodes.new(type='ShaderNodeMix')
mix_col_rust.data_type = 'RGBA'
mix_col_rust.location = (380, 220)
mix_col_rust.inputs[7].default_value = (0.08, 0.02, 0.008, 1.0)   # Dark rust
links.new(rust_ramp.outputs['Color'], mix_col_rust.inputs[0])
links.new(mix_col_edge.outputs[2], mix_col_rust.inputs[6])
links.new(mix_col_rust.outputs[2], bsdf.inputs['Base Color'])

# Metallic mixing: Paint (0.0) -> Silver (0.95) -> Rust (0.0)
mix_met_edge = nodes.new(type='ShaderNodeMix')
mix_met_edge.data_type = 'FLOAT'
mix_met_edge.location = (180, 60)
mix_met_edge.inputs[2].default_value = 0.0
mix_met_edge.inputs[3].default_value = 0.95
links.new(edge_mask.outputs['Value'], mix_met_edge.inputs[0])

mix_met_rust = nodes.new(type='ShaderNodeMix')
mix_met_rust.data_type = 'FLOAT'
mix_met_rust.location = (380, 40)
mix_met_rust.inputs[3].default_value = 0.0
links.new(rust_ramp.outputs['Color'], mix_met_rust.inputs[0])
links.new(mix_met_edge.outputs[0], mix_met_rust.inputs[2])
links.new(mix_met_rust.outputs[0], bsdf.inputs['Metallic'])

# Roughness mixing: Glossy Paint (0.22) -> Silver (0.32) -> Chalky Rust (0.88)
mix_rough_edge = nodes.new(type='ShaderNodeMix')
mix_rough_edge.data_type = 'FLOAT'
mix_rough_edge.location = (180, -140)
mix_rough_edge.inputs[2].default_value = 0.22
mix_rough_edge.inputs[3].default_value = 0.32
links.new(edge_mask.outputs['Value'], mix_rough_edge.inputs[0])

mix_rough_rust = nodes.new(type='ShaderNodeMix')
mix_rough_rust.data_type = 'FLOAT'
mix_rough_rust.location = (380, -160)
mix_rough_rust.inputs[3].default_value = 0.88
links.new(rust_ramp.outputs['Color'], mix_rough_rust.inputs[0])
links.new(mix_rough_edge.outputs[0], mix_rough_rust.inputs[2])
links.new(mix_rough_rust.outputs[0], bsdf.inputs['Roughness'])

# Assign to ShaderBall
obj = bpy.data.objects['ShaderBall']
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
