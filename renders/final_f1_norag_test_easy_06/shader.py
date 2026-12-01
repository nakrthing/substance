import bpy

# Create or reuse material
mat_name = "Champagne_Titanium_Satin"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 1.0
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate & Mapping (Object space)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Fine Noise Texture for satin anodized grain
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-380, 0)
noise.inputs["Scale"].default_value = 180.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Subtle Base Color modulation (pale warm silver-beige / champagne titanium)
color_mix = nodes.new(type="ShaderNodeMix")
color_mix.data_type = "RGBA"
color_mix.location = (-80, 180)
color_mix.inputs["A"].default_value = (0.88, 0.82, 0.72, 1.0)
color_mix.inputs["B"].default_value = (0.84, 0.78, 0.68, 1.0)
links.new(noise.outputs["Fac"], color_mix.inputs["Factor"])
links.new(color_mix.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness variation around 0.28 (0.24 - 0.32)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-80, -40)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.24
rough_map.inputs["To Max"].default_value = 0.32
links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle micro-bump for anodized surface
bump = nodes.new(type="ShaderNodeBump")
bump.location = (40, -240)
bump.inputs["Strength"].default_value = 0.03
bump.inputs["Distance"].default_value = 0.002
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
