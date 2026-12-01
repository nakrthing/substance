import bpy

# Ensure we have a clean material
mat_name = "Concentric_Machined_Stainless_Steel"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nt = mat.node_tree
nodes = nt.nodes
links = nt.links

# Output
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (600, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Base Color"].default_value = (0.84, 0.86, 0.88, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Anisotropic"].default_value = 0.95
bsdf.inputs["Anisotropic Rotation"].default_value = 0.25
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate (Object space for concentric rings)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Mapping to center/scale if needed
mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Concentric Wave Texture (Rings)
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-350, 100)
wave.wave_type = 'RINGS'
wave.rings_direction = 'Z'
wave.wave_profile = 'SIN'
wave.inputs["Scale"].default_value = 65.0
wave.inputs["Distortion"].default_value = 0.25
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Detail Scale"].default_value = 2.0
wave.inputs["Detail Roughness"].default_value = 0.5
links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

# Fine secondary Noise for micro-variation along the rings
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-350, -200)
noise.inputs["Scale"].default_value = 60.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Mix Wave and Noise slightly for realistic machined variation
mix_val = nodes.new("ShaderNodeMix")
mix_val.data_type = 'FLOAT'
mix_val.location = (-120, 50)
mix_val.inputs["Factor"].default_value = 0.12
links.new(wave.outputs["Fac"], mix_val.inputs["A"])
links.new(noise.outputs["Fac"], mix_val.inputs["B"])

# Map to Roughness (0.14 to 0.30)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (80, 120)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.14
map_rough.inputs["To Max"].default_value = 0.30
links.new(mix_val.outputs["Result"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Micro-bump from concentric rings
bump = nodes.new("ShaderNodeBump")
bump.location = (80, -140)
bump.inputs["Strength"].default_value = 0.16
bump.inputs["Distance"].default_value = 0.0015
links.new(mix_val.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Radial Tangent for concentric anisotropic highlights
tangent = nodes.new("ShaderNodeTangent")
tangent.location = (80, -340)
tangent.direction_type = 'RADIAL'
tangent.axis = 'Z'
links.new(tangent.outputs["Tangent"], bsdf.inputs["Tangent"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
