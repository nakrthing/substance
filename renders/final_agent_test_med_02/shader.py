import bpy

# Create or replace material
mat_name = "Weathered_Cinder_Block"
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
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (950, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (650, 0)
bsdf.inputs["IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# 1. Coordinates with subtle noise distortion
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 100)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 100)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

edge_noise = nodes.new("ShaderNodeTexNoise")
edge_noise.location = (-800, -150)
edge_noise.inputs["Scale"].default_value = 12.0
edge_noise.inputs["Detail"].default_value = 5.0
edge_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], edge_noise.inputs["Vector"])

distort_mix = nodes.new("ShaderNodeMix")
distort_mix.data_type = "VECTOR"
distort_mix.location = (-580, 100)
distort_mix.inputs["Factor"].default_value = 0.02
links.new(mapping.outputs["Vector"], distort_mix.inputs["A"])
links.new(edge_noise.outputs["Color"], distort_mix.inputs["B"])

# 2. Brick Texture
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-350, 150)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.squash_frequency = 2
brick.inputs["Scale"].default_value = 3.5
brick.inputs["Mortar Size"].default_value = 0.025
brick.inputs["Mortar Smooth"].default_value = 0.15
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.25
brick.inputs["Color1"].default_value = (0.31, 0.32, 0.33, 1.0)
brick.inputs["Color2"].default_value = (0.19, 0.20, 0.21, 1.0)
brick.inputs["Mortar"].default_value = (0.06, 0.06, 0.065, 1.0)
links.new(distort_mix.outputs["Result"], brick.inputs["Vector"])

# 3. Tonal variation & Weathering (Macro + Micro)
macro_noise = nodes.new("ShaderNodeTexNoise")
macro_noise.location = (-580, -150)
macro_noise.inputs["Scale"].default_value = 2.8
macro_noise.inputs["Detail"].default_value = 6.0
macro_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], macro_noise.inputs["Vector"])

stain_noise = nodes.new("ShaderNodeTexNoise")
stain_noise.location = (-580, -350)
stain_noise.inputs["Scale"].default_value = 11.0
stain_noise.inputs["Detail"].default_value = 10.0
stain_noise.inputs["Roughness"].default_value = 0.72
links.new(mapping.outputs["Vector"], stain_noise.inputs["Vector"])

weather_mix = nodes.new("ShaderNodeMix")
weather_mix.data_type = "FLOAT"
weather_mix.location = (-350, -180)
weather_mix.inputs["Factor"].default_value = 0.5
links.new(macro_noise.outputs["Fac"], weather_mix.inputs["A"])
links.new(stain_noise.outputs["Fac"], weather_mix.inputs["B"])

stain_ramp = nodes.new("ShaderNodeValToRGB")
stain_ramp.location = (-120, -150)
stain_ramp.color_ramp.elements[0].position = 0.28
stain_ramp.color_ramp.elements[0].color = (0.42, 0.43, 0.40, 1.0)
stain_ramp.color_ramp.elements[1].position = 0.72
stain_ramp.color_ramp.elements[1].color = (1.18, 1.18, 1.15, 1.0)
links.new(weather_mix.outputs["Result"], stain_ramp.inputs["Fac"])

color_mod = nodes.new("ShaderNodeMix")
color_mod.data_type = "RGBA"
color_mod.blend_type = "MULTIPLY"
color_mod.location = (150, 150)
color_mod.inputs["Factor"].default_value = 0.95
links.new(brick.outputs["Color"], color_mod.inputs["A"])
links.new(stain_ramp.outputs["Color"], color_mod.inputs["B"])

# Ambient Occlusion for crevice grime
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (150, -50)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.3
links.new(color_mod.outputs["Result"], ao.inputs["Color"])

ao_mix = nodes.new("ShaderNodeMix")
ao_mix.data_type = "RGBA"
ao_mix.blend_type = "MULTIPLY"
ao_mix.location = (380, 150)
ao_mix.inputs["Factor"].default_value = 0.65
links.new(color_mod.outputs["Result"], ao_mix.inputs["A"])
links.new(ao.outputs["AO"], ao_mix.inputs["B"])

links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])

# 4. Roughness (0.72 - 0.98)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (380, -100)
rough_map.inputs["From Min"].default_value = 0.25
rough_map.inputs["From Max"].default_value = 0.75
rough_map.inputs["To Min"].default_value = 0.72
rough_map.inputs["To Max"].default_value = 0.98
links.new(weather_mix.outputs["Result"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# 5. Multi-scale Bump (Coarse stone + Pitted pores + Fine grain + Mortar recess)
coarse_noise = nodes.new("ShaderNodeTexNoise")
coarse_noise.location = (-350, -400)
coarse_noise.inputs["Scale"].default_value = 28.0
coarse_noise.inputs["Detail"].default_value = 12.0
coarse_noise.inputs["Roughness"].default_value = 0.8
links.new(mapping.outputs["Vector"], coarse_noise.inputs["Vector"])

fine_noise = nodes.new("ShaderNodeTexNoise")
fine_noise.location = (-350, -620)
fine_noise.inputs["Scale"].default_value = 110.0
fine_noise.inputs["Detail"].default_value = 8.0
fine_noise.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], fine_noise.inputs["Vector"])

stone_mix = nodes.new("ShaderNodeMath")
stone_mix.operation = "ADD"
stone_mix.location = (-100, -450)
links.new(coarse_noise.outputs["Fac"], stone_mix.inputs[0])

fine_scale = nodes.new("ShaderNodeMath")
fine_scale.operation = "MULTIPLY"
fine_scale.location = (-150, -620)
fine_scale.inputs[1].default_value = 0.5
links.new(fine_noise.outputs["Fac"], fine_scale.inputs[0])
links.new(fine_scale.outputs["Value"], stone_mix.inputs[1])

# Invert brick Fac so mortar (1.0) becomes recessed (0.0)
mortar_invert = nodes.new("ShaderNodeMath")
mortar_invert.operation = "SUBTRACT"
mortar_invert.location = (-100, -280)
mortar_invert.inputs[0].default_value = 1.0
links.new(brick.outputs["Fac"], mortar_invert.inputs[1])

mortar_scale = nodes.new("ShaderNodeMath")
mortar_scale.operation = "MULTIPLY"
mortar_scale.location = (80, -280)
mortar_scale.inputs[1].default_value = 0.9
links.new(mortar_invert.outputs["Value"], mortar_scale.inputs[0])

total_height = nodes.new("ShaderNodeMath")
total_height.operation = "ADD"
total_height.location = (220, -400)
links.new(mortar_scale.outputs["Value"], total_height.inputs[0])
links.new(stone_mix.outputs["Value"], total_height.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (420, -350)
bump.inputs["Strength"].default_value = 0.85
bump.inputs["Distance"].default_value = 0.035
links.new(total_height.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
