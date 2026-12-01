import bpy

# Get or create material
mat_name = "MatteChalkySageCeramic"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.5

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates (Object)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Macro Noise for subtle sage-green tonal variation
macro_noise = nodes.new("ShaderNodeTexNoise")
macro_noise.location = (-550, 200)
macro_noise.inputs["Scale"].default_value = 3.5
macro_noise.inputs["Detail"].default_value = 4.0
macro_noise.inputs["Roughness"].default_value = 0.6

links.new(tex_coord.outputs["Object"], macro_noise.inputs["Vector"])

color_mix = nodes.new("ShaderNodeMix")
color_mix.data_type = "RGBA"
color_mix.location = (-200, 220)
color_mix.inputs[6].default_value = (0.36, 0.45, 0.37, 1.0)  # Darker sage-green
color_mix.inputs[7].default_value = (0.45, 0.54, 0.46, 1.0)  # Lighter sage-green

links.new(macro_noise.outputs["Fac"], color_mix.inputs[0])
links.new(color_mix.outputs[2], bsdf.inputs["Base Color"])

# Micro Noise for chalky matte roughness & subtle bump
micro_noise = nodes.new("ShaderNodeTexNoise")
micro_noise.location = (-550, -150)
micro_noise.inputs["Scale"].default_value = 85.0
micro_noise.inputs["Detail"].default_value = 8.0
micro_noise.inputs["Roughness"].default_value = 0.7

links.new(tex_coord.outputs["Object"], micro_noise.inputs["Vector"])

# Map Range for Roughness centered around 0.88
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (-200, -100)
rough_map.inputs["From Min"].default_value = 0.25
rough_map.inputs["From Max"].default_value = 0.75
rough_map.inputs["To Min"].default_value = 0.84
rough_map.inputs["To Max"].default_value = 0.92
rough_map.clamp = True

links.new(micro_noise.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle Bump for chalky ceramic surface
bump = nodes.new("ShaderNodeBump")
bump.location = (-200, -320)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.002

links.new(micro_noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
