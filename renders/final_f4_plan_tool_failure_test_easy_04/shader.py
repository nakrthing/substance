import bpy

mat_name = "CobaltBlueGlossyEnamel"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.015
bsdf.inputs["Coat IOR"].default_value = 1.5

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Object coordinates for subtle enamel micro-variation
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-450, 150)
noise_color.inputs["Scale"].default_value = 18.0
noise_color.inputs["Detail"].default_value = 4.0
noise_color.inputs["Roughness"].default_value = 0.5
links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])

# Subtle deep cobalt blue color variation
mix_color = nodes.new(type="ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (-150, 200)
mix_color.inputs["A"].default_value = (0.008, 0.032, 0.24, 1.0)
mix_color.inputs["B"].default_value = (0.016, 0.058, 0.34, 1.0)
links.new(noise_color.outputs["Fac"], mix_color.inputs["Factor"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Low base roughness with subtle variation
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-150, -20)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.07
map_rough.inputs["To Max"].default_value = 0.13
links.new(noise_color.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Very subtle micro-bump for realistic enamel surface
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-450, -220)
noise_bump.inputs["Scale"].default_value = 65.0
noise_bump.inputs["Detail"].default_value = 3.0
noise_bump.inputs["Roughness"].default_value = 0.45
links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-150, -220)
bump.inputs["Strength"].default_value = 0.015
bump.inputs["Distance"].default_value = 0.002
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
