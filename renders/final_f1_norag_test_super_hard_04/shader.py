import bpy

# Clear existing materials on ShaderBall or create new
obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise RuntimeError("Object 'ShaderBall' not found")

mat = bpy.data.materials.get("Heirloom_Walnut_Brass")
if mat is None:
    mat = bpy.data.materials.new(name="Heirloom_Walnut_Brass")

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
out_node = nodes.new("ShaderNodeOutputMaterial")
out_node.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (550, 0)
bsdf.inputs["Coat Roughness"].default_value = 0.04
links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise for grain distortion
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-450, 250)
noise.inputs["Scale"].default_value = 3.5
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Mix Vector for subtle distortion
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-250, 200)
mix_vec.inputs[0].default_value = 0.08  # Factor
links.new(mapping.outputs["Vector"], mix_vec.inputs[4])  # A (Vector)
links.new(noise.outputs["Color"], mix_vec.inputs[5])     # B (Vector)

# Wave Texture for Walnut Grain
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-50, 250)
wave.wave_type = "RINGS"
wave.rings_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 4.0
wave.inputs["Distortion"].default_value = 6.5
wave.inputs["Detail"].default_value = 6.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(mix_vec.outputs[1], wave.inputs["Vector"])

# Walnut ColorRamp
walnut_ramp = nodes.new("ShaderNodeValToRGB")
walnut_ramp.location = (150, 250)
elems = walnut_ramp.color_ramp.elements
elems[0].position = 0.15
elems[0].color = (0.032, 0.012, 0.005, 1.0)  # Deep espresso walnut
elems[1].position = 0.85
elems[1].color = (0.16, 0.068, 0.025, 1.0)   # Rich warm walnut
mid = elems.new(0.5)
mid.color = (0.085, 0.032, 0.012, 1.0)       # Medium dark walnut
links.new(wave.outputs["Fac"], walnut_ramp.inputs["Fac"])

# Brass Marquetry Mask (Brick Texture)
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-50, -150)
brick.offset = 0.5
brick.inputs["Scale"].default_value = 3.5
brick.inputs["Mortar Size"].default_value = 0.022
brick.inputs["Mortar Smooth"].default_value = 0.004
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.25
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Mix Base Color (Wood vs Brass)
mix_col = nodes.new("ShaderNodeMix")
mix_col.data_type = "RGBA"
mix_col.location = (350, 200)
mix_col.inputs[7].default_value = (0.82, 0.58, 0.22, 1.0)  # Warm heirloom brass
links.new(brick.outputs["Fac"], mix_col.inputs[0])
links.new(walnut_ramp.outputs["Color"], mix_col.inputs[6])
links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

# Metallic (0 on wood, 1 on brass)
links.new(brick.outputs["Fac"], bsdf.inputs["Metallic"])

# Roughness (0.28 on wood, 0.16 on brass)
mix_rough = nodes.new("ShaderNodeMix")
mix_rough.data_type = "FLOAT"
mix_rough.location = (350, 0)
mix_rough.inputs[2].default_value = 0.28  # Wood
mix_rough.inputs[3].default_value = 0.16  # Brass
links.new(brick.outputs["Fac"], mix_rough.inputs[0])
links.new(mix_rough.outputs[0], bsdf.inputs["Roughness"])

# Coat Weight (1.0 lacquer over wood, 0.2 over brass)
mix_coat = nodes.new("ShaderNodeMix")
mix_coat.data_type = "FLOAT"
mix_coat.location = (350, -160)
mix_coat.inputs[2].default_value = 1.0   # Wood lacquer
mix_coat.inputs[3].default_value = 0.2   # Brass
links.new(brick.outputs["Fac"], mix_coat.inputs[0])
links.new(mix_coat.outputs[0], bsdf.inputs["Coat Weight"])

# Subtle Grain vs. Seam Bump
math_grain = nodes.new("ShaderNodeMath")
math_grain.operation = "MULTIPLY"
math_grain.location = (150, -320)
math_grain.inputs[1].default_value = 0.2
links.new(wave.outputs["Fac"], math_grain.inputs[0])

math_seam = nodes.new("ShaderNodeMath")
math_seam.operation = "MULTIPLY"
math_seam.location = (150, -460)
math_seam.inputs[1].default_value = -0.35
links.new(brick.outputs["Fac"], math_seam.inputs[0])

math_add = nodes.new("ShaderNodeMath")
math_add.operation = "ADD"
math_add.location = (320, -380)
links.new(math_grain.outputs["Value"], math_add.inputs[0])
links.new(math_seam.outputs["Value"], math_add.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (450, -380)
bump.inputs["Strength"].default_value = 0.08
bump.inputs["Distance"].default_value = 0.005
links.new(math_add.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
