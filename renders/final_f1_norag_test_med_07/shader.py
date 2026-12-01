import bpy

# Create or get material
mat_name = "BrushedConcentricStainlessSteel"
mat = bpy.data.materials.get(mat_name)
if mat is None:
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
bsdf.inputs["Base Color"].default_value = (0.85, 0.87, 0.89, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Anisotropic"].default_value = 0.88
bsdf.inputs["Anisotropic Rotation"].default_value = 0.0

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Radial Tangent for concentric brushed highlights
tangent = nodes.new("ShaderNodeTangent")
tangent.location = (20, -320)
tangent.direction_type = 'RADIAL'
tangent.axis = 'Z'
links.new(tangent.outputs["Tangent"], bsdf.inputs["Tangent"])

# Texture Coordinate
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# Wave Texture (Concentric Rings)
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-450, 100)
wave.wave_type = 'RINGS'
wave.rings_direction = 'Z'
wave.wave_profile = 'SIN'
wave.inputs["Scale"].default_value = 32.0
wave.inputs["Distortion"].default_value = 0.4
wave.inputs["Detail"].default_value = 4.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

# Fine Noise Texture for micro-variation
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-450, -180)
noise.inputs["Scale"].default_value = 120.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

# Mix Wave and Noise for subtle micro-surface variation
mix_tex = nodes.new("ShaderNodeMix")
mix_tex.data_type = 'FLOAT'
mix_tex.location = (-200, 0)
mix_tex.inputs["Factor"].default_value = 0.15
links.new(wave.outputs["Fac"], mix_tex.inputs["A"])
links.new(noise.outputs["Fac"], mix_tex.inputs["B"])

# Map Range for Anisotropic Roughness (0.12 - 0.24)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (20, 120)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.12
map_rough.inputs["To Max"].default_value = 0.24
links.new(mix_tex.outputs["Result"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Bump node for micro-grooves
bump = nodes.new("ShaderNodeBump")
bump.location = (20, -140)
bump.inputs["Strength"].default_value = 0.06
bump.inputs["Distance"].default_value = 0.002
links.new(mix_tex.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
