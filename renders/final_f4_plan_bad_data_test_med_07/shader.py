import bpy

# Get or create material
mat = bpy.data.materials.get("BrushedStainlessSteel")
if mat is None:
    mat = bpy.data.materials.new(name="BrushedStainlessSteel")
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (700, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (400, 0)
bsdf.inputs["Base Color"].default_value = (0.72, 0.74, 0.77, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Anisotropic"].default_value = 0.85
bsdf.inputs["Anisotropic Rotation"].default_value = 0.0

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# Tangent (Radial Z for concentric brushing)
tangent = nodes.new("ShaderNodeTangent")
tangent.location = (100, -350)
tangent.direction_type = 'RADIAL'
tangent.axis = 'Z'

# Wave Texture (Concentric Rings)
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-400, 150)
wave.wave_type = 'RINGS'
wave.rings_direction = 'Z'
wave.wave_profile = 'SIN'
wave.inputs["Scale"].default_value = 35.0
wave.inputs["Distortion"].default_value = 0.35
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Detail Scale"].default_value = 2.0

# Noise Texture (Subtle machined variation)
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-400, -150)
noise.inputs["Scale"].default_value = 12.0
noise.inputs["Detail"].default_value = 5.0
noise.inputs["Roughness"].default_value = 0.6

# Mix Wave and Noise for realistic variation
mix_tex = nodes.new("ShaderNodeMix")
mix_tex.location = (-150, 50)
mix_tex.data_type = 'FLOAT'
mix_tex.inputs["Factor"].default_value = 0.2

# Map Range for Anisotropic Roughness (0.15 - 0.35)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (100, 120)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.15
map_rough.inputs["To Max"].default_value = 0.35

# Bump for micro-grooves
bump = nodes.new("ShaderNodeBump")
bump.location = (100, -120)
bump.inputs["Strength"].default_value = 0.08
bump.inputs["Distance"].default_value = 0.002

# Links
links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

links.new(wave.outputs["Fac"], mix_tex.inputs["A"])
links.new(noise.outputs["Fac"], mix_tex.inputs["B"])

links.new(mix_tex.outputs["Result"], map_rough.inputs["Value"])
links.new(mix_tex.outputs["Result"], bump.inputs["Height"])

links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
links.new(tangent.outputs["Tangent"], bsdf.inputs["Tangent"])

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
