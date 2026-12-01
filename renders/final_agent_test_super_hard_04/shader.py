import bpy

# Create or get material
mat = bpy.data.materials.new(name="HeirloomWalnutBrass")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output and Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Coat Roughness"].default_value = 0.06
bsdf.inputs["Coat IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates and Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise for wood grain distortion
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-600, 250)
noise.inputs["Scale"].default_value = 3.5
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

noise_scale = nodes.new("ShaderNodeVectorMath")
noise_scale.operation = 'SCALE'
noise_scale.location = (-420, 250)
noise_scale.inputs["Scale"].default_value = 0.18
links.new(noise.outputs["Color"], noise_scale.inputs[0])

vec_add = nodes.new("ShaderNodeVectorMath")
vec_add.operation = 'ADD'
vec_add.location = (-240, 150)
links.new(mapping.outputs["Vector"], vec_add.inputs[0])
links.new(noise_scale.outputs["Vector"], vec_add.inputs[1])

# Wave Texture for walnut grain
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-60, 150)
wave.wave_type = 'RINGS'
wave.rings_direction = 'X'
wave.wave_profile = 'SIN'
wave.inputs["Scale"].default_value = 4.5
wave.inputs["Distortion"].default_value = 5.5
wave.inputs["Detail"].default_value = 4.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(vec_add.outputs["Vector"], wave.inputs["Vector"])

# ColorRamp for rich dark walnut (warm dark browns, no bright streaks)
walnut_ramp = nodes.new("ShaderNodeValToRGB")
walnut_ramp.location = (140, 220)
cr = walnut_ramp.color_ramp
cr.elements[0].position = 0.15
cr.elements[0].color = (0.025, 0.009, 0.003, 1.0)  # Deep espresso walnut
e1 = cr.elements.new(0.55)
e1.color = (0.075, 0.028, 0.010, 1.0)  # Rich medium walnut
cr.elements[1].position = 0.90
cr.elements[1].color = (0.130, 0.050, 0.018, 1.0)  # Warm dark walnut highlight
links.new(wave.outputs["Fac"], walnut_ramp.inputs["Fac"])

# Brick Texture for geometric brass marquetry inlay
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-300, -250)
brick.offset = 0.5
brick.inputs["Scale"].default_value = 3.2
brick.inputs["Mortar Size"].default_value = 0.04
brick.inputs["Mortar Smooth"].default_value = 0.0
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.6
brick.inputs["Row Height"].default_value = 0.35
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Crisp brass mask (1.0 = brass inlay, 0.0 = walnut)
brass_mask = nodes.new("ShaderNodeMath")
brass_mask.operation = 'GREATER_THAN'
brass_mask.location = (-60, -250)
brass_mask.inputs[1].default_value = 0.5
links.new(brick.outputs["Fac"], brass_mask.inputs[0])

# Mix Base Color: Walnut vs. Bright Brass
mix_col = nodes.new("ShaderNodeMix")
mix_col.data_type = 'RGBA'
mix_col.location = (380, 150)
mix_col.inputs[7].default_value = (0.88, 0.66, 0.26, 1.0)  # Bright polished brass
links.new(brass_mask.outputs["Value"], mix_col.inputs[0])
links.new(walnut_ramp.outputs["Color"], mix_col.inputs[6])
links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

# Metallic: 0.0 for wood, 1.0 for brass
links.new(brass_mask.outputs["Value"], bsdf.inputs["Metallic"])

# Roughness: 0.32 for wood (under lacquer), 0.15 for brass
mix_rough = nodes.new("ShaderNodeMix")
mix_rough.data_type = 'FLOAT'
mix_rough.location = (380, -40)
mix_rough.inputs[2].default_value = 0.32
mix_rough.inputs[3].default_value = 0.15
links.new(brass_mask.outputs["Value"], mix_rough.inputs[0])
links.new(mix_rough.outputs[0], bsdf.inputs["Roughness"])

# Coat Weight: 1.0 over wood, 0.0 over brass
inv_mask = nodes.new("ShaderNodeMath")
inv_mask.operation = 'SUBTRACT'
inv_mask.location = (160, -180)
inv_mask.inputs[0].default_value = 1.0
links.new(brass_mask.outputs["Value"], inv_mask.inputs[1])
links.new(inv_mask.outputs["Value"], bsdf.inputs["Coat Weight"])

# Bump: subtle wood grain + crisp inlay seam
grain_bump_mul = nodes.new("ShaderNodeMath")
grain_bump_mul.operation = 'MULTIPLY'
grain_bump_mul.location = (160, -340)
grain_bump_mul.inputs[1].default_value = 0.25
links.new(wave.outputs["Fac"], grain_bump_mul.inputs[0])

seam_bump_mul = nodes.new("ShaderNodeMath")
seam_bump_mul.operation = 'MULTIPLY'
seam_bump_mul.location = (160, -480)
seam_bump_mul.inputs[1].default_value = -0.6
links.new(brass_mask.outputs["Value"], seam_bump_mul.inputs[0])

bump_add = nodes.new("ShaderNodeMath")
bump_add.operation = 'ADD'
bump_add.location = (340, -400)
links.new(grain_bump_mul.outputs["Value"], bump_add.inputs[0])
links.new(seam_bump_mul.outputs["Value"], bump_add.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (460, -260)
bump.inputs["Strength"].default_value = 0.15
bump.inputs["Distance"].default_value = 0.004
links.new(bump_add.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
