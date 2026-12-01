import bpy

# Ensure clean material creation
mat_name = "GlacierIce"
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
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
bsdf.inputs['IOR'].default_value = 1.31
bsdf.inputs['Subsurface Weight'].default_value = 0.45
bsdf.inputs['Subsurface Scale'].default_value = 0.15
bsdf.inputs['Coat Weight'].default_value = 0.35
bsdf.inputs['Coat Roughness'].default_value = 0.05
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1000, 0)

# Subtle noise to distort fracture coordinates for organic shattering
warp_noise = nodes.new(type='ShaderNodeTexNoise')
warp_noise.location = (-800, 200)
warp_noise.inputs['Scale'].default_value = 4.0
warp_noise.inputs['Detail'].default_value = 5.0
links.new(tex_coord.outputs['Object'], warp_noise.inputs['Vector'])

warp_mix = nodes.new(type='ShaderNodeMix')
warp_mix.data_type = 'VECTOR'
warp_mix.location = (-600, 100)
warp_mix.inputs['Factor'].default_value = 0.08
links.new(tex_coord.outputs['Object'], warp_mix.inputs['A'])
links.new(warp_noise.outputs['Color'], warp_mix.inputs['B'])

# Voronoi Distance to Edge for sharp internal fracture lines
voronoi = nodes.new(type='ShaderNodeTexVoronoi')
voronoi.location = (-400, 100)
voronoi.feature = 'DISTANCE_TO_EDGE'
voronoi.inputs['Scale'].default_value = 5.5
links.new(warp_mix.outputs['Result'], voronoi.inputs['Vector'])

# Tight ColorRamp to isolate sharp fracture lines (1.0 at edge, 0.0 away)
fracture_ramp = nodes.new(type='ShaderNodeValToRGB')
fracture_ramp.location = (-150, 150)
fracture_ramp.color_ramp.elements[0].position = 0.0
fracture_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
fracture_ramp.color_ramp.elements[1].position = 0.03
fracture_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs['Distance'], fracture_ramp.inputs['Fac'])

# Bright glacier cyan-blue to pale ice-white variation
base_noise = nodes.new(type='ShaderNodeTexNoise')
base_noise.location = (-400, 400)
base_noise.inputs['Scale'].default_value = 3.0
base_noise.inputs['Detail'].default_value = 4.0
links.new(tex_coord.outputs['Object'], base_noise.inputs['Vector'])

ice_color_ramp = nodes.new(type='ShaderNodeValToRGB')
ice_color_ramp.location = (-150, 400)
ice_color_ramp.color_ramp.elements[0].position = 0.25
ice_color_ramp.color_ramp.elements[0].color = (0.45, 0.80, 0.96, 1.0)
ice_color_ramp.color_ramp.elements[1].position = 0.75
ice_color_ramp.color_ramp.elements[1].color = (0.90, 0.97, 1.0, 1.0)
links.new(base_noise.outputs['Fac'], ice_color_ramp.inputs['Fac'])

# Mix base ice color with crisp white fracture lines
color_mix = nodes.new(type='ShaderNodeMix')
color_mix.data_type = 'RGBA'
color_mix.location = (250, 300)
color_mix.inputs['B'].default_value = (0.98, 0.99, 1.0, 1.0)
links.new(fracture_ramp.outputs['Color'], color_mix.inputs['Factor'])
links.new(ice_color_ramp.outputs['Color'], color_mix.inputs['A'])
links.new(color_mix.outputs['Result'], bsdf.inputs['Base Color'])

# Transmission: 0.95 in clear ice, reduced to 0.55 at white fracture lines
trans_mix = nodes.new(type='ShaderNodeMix')
trans_mix.data_type = 'FLOAT'
trans_mix.location = (250, 50)
trans_mix.inputs['A'].default_value = 0.95
trans_mix.inputs['B'].default_value = 0.55
links.new(fracture_ramp.outputs['Color'], trans_mix.inputs['Factor'])
links.new(trans_mix.outputs['Result'], bsdf.inputs['Transmission Weight'])

# Fine Noise for frost roughness variation (0.05 - 0.35)
frost_noise = nodes.new(type='ShaderNodeTexNoise')
frost_noise.location = (-400, -200)
frost_noise.inputs['Scale'].default_value = 18.0
frost_noise.inputs['Detail'].default_value = 8.0
frost_noise.inputs['Roughness'].default_value = 0.6
links.new(tex_coord.outputs['Object'], frost_noise.inputs['Vector'])

rough_map = nodes.new(type='ShaderNodeMapRange')
rough_map.location = (0, -200)
rough_map.inputs['From Min'].default_value = 0.25
rough_map.inputs['From Max'].default_value = 0.75
rough_map.inputs['To Min'].default_value = 0.05
rough_map.inputs['To Max'].default_value = 0.35
links.new(frost_noise.outputs['Fac'], rough_map.inputs['Value'])
links.new(rough_map.outputs['Result'], bsdf.inputs['Roughness'])

# Combine fracture edges and frost noise for icy Bump
bump_add = nodes.new(type='ShaderNodeMath')
bump_add.operation = 'ADD'
bump_add.location = (150, -380)
links.new(fracture_ramp.outputs['Color'], bump_add.inputs[0])
links.new(frost_noise.outputs['Fac'], bump_add.inputs[1])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (350, -350)
bump.inputs['Strength'].default_value = 0.12
bump.inputs['Distance'].default_value = 0.015
links.new(bump_add.outputs['Value'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
