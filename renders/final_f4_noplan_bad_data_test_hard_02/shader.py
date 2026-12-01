import bpy

# Create or get the material
mat_name = "Glacier_Ice_Shattered"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (950, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.31
bsdf.inputs["Subsurface Weight"].default_value = 0.12
bsdf.inputs["Subsurface Scale"].default_value = 0.1
bsdf.inputs["Coat Weight"].default_value = 0.35
bsdf.inputs["Coat Roughness"].default_value = 0.03

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-950, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-750, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Primary Voronoi (Distance to Edge) for major fracture lines
voronoi_1 = nodes.new(type="ShaderNodeTexVoronoi")
voronoi_1.location = (-500, 250)
voronoi_1.voronoi_dimensions = "3D"
voronoi_1.feature = "DISTANCE_TO_EDGE"
voronoi_1.inputs["Scale"].default_value = 4.5
voronoi_1.inputs["Randomness"].default_value = 0.95
links.new(mapping.outputs["Vector"], voronoi_1.inputs["Vector"])

# Secondary Voronoi (Distance to Edge) for finer internal cracks
voronoi_2 = nodes.new(type="ShaderNodeTexVoronoi")
voronoi_2.location = (-500, -50)
voronoi_2.voronoi_dimensions = "3D"
voronoi_2.feature = "DISTANCE_TO_EDGE"
voronoi_2.inputs["Scale"].default_value = 11.5
voronoi_2.inputs["Randomness"].default_value = 0.9
links.new(mapping.outputs["Vector"], voronoi_2.inputs["Vector"])

# Combine cracks using Minimum
crack_min = nodes.new(type="ShaderNodeMath")
crack_min.location = (-250, 150)
crack_min.operation = "MINIMUM"
links.new(voronoi_1.outputs["Distance"], crack_min.inputs[0])
links.new(voronoi_2.outputs["Distance"], crack_min.inputs[1])

# ColorRamp to sharpen fracture lines (0 = crisp white crack, >0.026 = clear ice)
crack_ramp = nodes.new(type="ShaderNodeValToRGB")
crack_ramp.location = (-50, 200)
crack_ramp.color_ramp.elements[0].position = 0.006
crack_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
crack_ramp.color_ramp.elements[1].position = 0.026
crack_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(crack_min.outputs["Value"], crack_ramp.inputs["Fac"])

# Noise for glacier cyan-white base color variation
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-500, 500)
noise_color.inputs["Scale"].default_value = 3.2
noise_color.inputs["Detail"].default_value = 5.0
noise_color.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_color.inputs["Vector"])

ice_ramp = nodes.new(type="ShaderNodeValToRGB")
ice_ramp.location = (-250, 500)
ice_ramp.color_ramp.elements[0].position = 0.25
ice_ramp.color_ramp.elements[0].color = (0.24, 0.66, 0.90, 1.0)  # Luminous glacier cyan-blue
ice_ramp.color_ramp.elements[1].position = 0.78
ice_ramp.color_ramp.elements[1].color = (0.88, 0.97, 1.0, 1.0)   # Bright icy white
links.new(noise_color.outputs["Fac"], ice_ramp.inputs["Fac"])

# Mix base ice color with crisp bright white fracture lines
mix_color = nodes.new(type="ShaderNodeMix")
mix_color.location = (250, 300)
mix_color.data_type = "RGBA"
mix_color.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
links.new(crack_ramp.outputs["Color"], mix_color.inputs["Factor"])
links.new(ice_ramp.outputs["Color"], mix_color.inputs["A"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Modulate Transmission Weight: high translucency in ice (0.94), frosted/opaque in cracks (0.25)
trans_map = nodes.new(type="ShaderNodeMapRange")
trans_map.location = (250, 80)
trans_map.inputs["From Min"].default_value = 0.0
trans_map.inputs["From Max"].default_value = 1.0
trans_map.inputs["To Min"].default_value = 0.94
trans_map.inputs["To Max"].default_value = 0.25
links.new(crack_ramp.outputs["Color"], trans_map.inputs["Value"])
links.new(trans_map.outputs["Result"], bsdf.inputs["Transmission Weight"])

# Subtle Noise frost roughness variation
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-500, -320)
noise_rough.inputs["Scale"].default_value = 16.0
noise_rough.inputs["Detail"].default_value = 6.0
noise_rough.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_rough.inputs["Vector"])

rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-250, -320)
rough_map.inputs["From Min"].default_value = 0.3
rough_map.inputs["From Max"].default_value = 0.7
rough_map.inputs["To Min"].default_value = 0.02
rough_map.inputs["To Max"].default_value = 0.16
links.new(noise_rough.outputs["Fac"], rough_map.inputs["Value"])

# Rougher along fracture lines for crisp contrast
rough_mix = nodes.new(type="ShaderNodeMath")
rough_mix.location = (250, -150)
rough_mix.operation = "MAXIMUM"
links.new(rough_map.outputs["Result"], rough_mix.inputs[0])

crack_rough_scale = nodes.new(type="ShaderNodeMath")
crack_rough_scale.location = (20, -100)
crack_rough_scale.operation = "MULTIPLY"
crack_rough_scale.inputs[1].default_value = 0.45
links.new(crack_ramp.outputs["Color"], crack_rough_scale.inputs[0])
links.new(crack_rough_scale.outputs["Value"], rough_mix.inputs[1])

links.new(rough_mix.outputs["Value"], bsdf.inputs["Roughness"])

# Icy Bump: combine crack indentation and fine frost noise
bump_mix = nodes.new(type="ShaderNodeMath")
bump_mix.location = (50, -400)
bump_mix.operation = "ADD"
links.new(noise_rough.outputs["Fac"], bump_mix.inputs[0])

crack_bump_scale = nodes.new(type="ShaderNodeMath")
crack_bump_scale.location = (-150, -480)
crack_bump_scale.operation = "MULTIPLY"
crack_bump_scale.inputs[1].default_value = -0.9
links.new(crack_ramp.outputs["Color"], crack_bump_scale.inputs[0])
links.new(crack_bump_scale.outputs["Value"], bump_mix.inputs[1])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (300, -350)
bump.inputs["Strength"].default_value = 0.25
bump.inputs["Distance"].default_value = 0.02
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
