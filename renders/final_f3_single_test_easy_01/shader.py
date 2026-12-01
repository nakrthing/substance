import bpy

# Create or replace material
mat_name = "MatteChalkySageCeramic"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Specular IOR Level"].default_value = 0.45

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# Low-frequency Noise for chalky mineral color variation
noise_macro = nodes.new("ShaderNodeTexNoise")
noise_macro.location = (-450, 200)
noise_macro.inputs["Scale"].default_value = 4.5
noise_macro.inputs["Detail"].default_value = 4.0
noise_macro.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_macro.inputs["Vector"])

# Mix two muted sage-green tones
mix_color = nodes.new("ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (0, 200)
mix_color.inputs["A"].default_value = (0.31, 0.41, 0.32, 1.0)  # Muted sage green
mix_color.inputs["B"].default_value = (0.39, 0.49, 0.40, 1.0)  # Chalky lighter sage
links.new(noise_macro.outputs["Fac"], mix_color.inputs["Factor"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# High-frequency Noise for fine unglazed ceramic micro-texture
noise_micro = nodes.new("ShaderNodeTexNoise")
noise_micro.location = (-450, -150)
noise_micro.inputs["Scale"].default_value = 140.0
noise_micro.inputs["Detail"].default_value = 8.0
noise_micro.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_micro.inputs["Vector"])

# Map micro noise to high roughness (~0.88, range 0.82 - 0.94)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (-150, -50)
map_rough.clamp = True
map_rough.inputs["From Min"].default_value = 0.25
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.82
map_rough.inputs["To Max"].default_value = 0.94
links.new(noise_micro.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle Bump for chalky ceramic surface
bump = nodes.new("ShaderNodeBump")
bump.location = (50, -250)
bump.inputs["Strength"].default_value = 0.06
bump.inputs["Distance"].default_value = 0.002
links.new(noise_micro.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
