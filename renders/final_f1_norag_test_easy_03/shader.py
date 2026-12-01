import bpy

# Ensure material exists or create new
mat_name = "AmberHoneyResin"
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

# Resin physical properties - brighter, more translucent golden-amber honey
bsdf.inputs["IOR"].default_value = 1.54
bsdf.inputs["Transmission Weight"].default_value = 0.90
bsdf.inputs["Subsurface Weight"].default_value = 0.55
bsdf.inputs["Subsurface Scale"].default_value = 0.12
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.15)
bsdf.inputs["Coat Weight"].default_value = 0.7
bsdf.inputs["Coat Roughness"].default_value = 0.015
bsdf.inputs["Coat IOR"].default_value = 1.54

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# Noise for subtle internal color & roughness variation
noise_var = nodes.new(type="ShaderNodeTexNoise")
noise_var.location = (-450, 150)
noise_var.inputs["Scale"].default_value = 3.5
noise_var.inputs["Detail"].default_value = 4.0
noise_var.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise_var.inputs["Vector"])

# Color Mix for warm golden-amber honey variation
mix_color = nodes.new(type="ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (-100, 220)
mix_color.inputs["A"].default_value = (0.95, 0.58, 0.08, 1.0)  # Bright golden honey
mix_color.inputs["B"].default_value = (0.82, 0.38, 0.03, 1.0)  # Warm amber
links.new(noise_var.outputs["Fac"], mix_color.inputs["Factor"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Map Range for smooth glossy roughness variation
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-100, -20)
map_rough.inputs["From Min"].default_value = 0.2
map_rough.inputs["From Max"].default_value = 0.8
map_rough.inputs["To Min"].default_value = 0.02
map_rough.inputs["To Max"].default_value = 0.05
links.new(noise_var.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Fine micro-bump for organic resin polish
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-450, -220)
noise_bump.inputs["Scale"].default_value = 28.0
noise_bump.inputs["Detail"].default_value = 3.0
links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-100, -250)
bump.inputs["Strength"].default_value = 0.012
bump.inputs["Distance"].default_value = 0.002
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
