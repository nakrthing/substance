import bpy

# Clear existing materials on ShaderBall or create a new one
mat_name = "Rusted_Corrugated_Iron"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Corrugated ridges via Wave Texture
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-450, 250)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 6.0
wave.inputs["Distortion"].default_value = 0.0
wave.inputs["Detail"].default_value = 0.0
links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

# 2. Rust mask via Noise Texture + ColorRamp
noise_rust = nodes.new("ShaderNodeTexNoise")
noise_rust.location = (-450, -50)
noise_rust.inputs["Scale"].default_value = 3.5
noise_rust.inputs["Detail"].default_value = 8.0
noise_rust.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_rust.inputs["Vector"])

ramp_rust = nodes.new("ShaderNodeValToRGB")
ramp_rust.location = (-200, -50)
ramp_rust.color_ramp.elements[0].position = 0.42
ramp_rust.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # Steel
ramp_rust.color_ramp.elements[1].position = 0.62
ramp_rust.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Rust
links.new(noise_rust.outputs["Fac"], ramp_rust.inputs["Fac"])

# 3. Rust color variation (orange-brown)
noise_rust_col = nodes.new("ShaderNodeTexNoise")
noise_rust_col.location = (-450, -300)
noise_rust_col.inputs["Scale"].default_value = 12.0
noise_rust_col.inputs["Detail"].default_value = 6.0
links.new(mapping.outputs["Vector"], noise_rust_col.inputs["Vector"])

ramp_rust_col = nodes.new("ShaderNodeValToRGB")
ramp_rust_col.location = (-200, -300)
ramp_rust_col.color_ramp.elements[0].position = 0.25
ramp_rust_col.color_ramp.elements[0].color = (0.14, 0.04, 0.015, 1.0)  # Dark brown rust
ramp_rust_col.color_ramp.elements[1].position = 0.75
ramp_rust_col.color_ramp.elements[1].color = (0.45, 0.14, 0.03, 1.0)   # Orange-brown rust
links.new(noise_rust_col.outputs["Fac"], ramp_rust_col.inputs["Fac"])

# Mix Base Color: Dark gray steel vs. Rust color
mix_color = nodes.new("ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (150, 150)
mix_color.inputs["A"].default_value = (0.12, 0.13, 0.14, 1.0)  # Dark gray steel
links.new(ramp_rust.outputs["Color"], mix_color.inputs["Factor"])
links.new(ramp_rust_col.outputs["Color"], mix_color.inputs["B"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Mix Metallic: 0.92 for steel, 0.05 for matte rust
mix_metallic = nodes.new("ShaderNodeMix")
mix_metallic.data_type = "FLOAT"
mix_metallic.location = (150, -20)
mix_metallic.inputs["A"].default_value = 0.92
mix_metallic.inputs["B"].default_value = 0.05
links.new(ramp_rust.outputs["Color"], mix_metallic.inputs["Factor"])
links.new(mix_metallic.outputs["Result"], bsdf.inputs["Metallic"])

# Mix Roughness: 0.35 for steel, 0.88 for matte rust
mix_roughness = nodes.new("ShaderNodeMix")
mix_roughness.data_type = "FLOAT"
mix_roughness.location = (150, -180)
mix_roughness.inputs["A"].default_value = 0.35
mix_roughness.inputs["B"].default_value = 0.88
links.new(ramp_rust.outputs["Color"], mix_roughness.inputs["Factor"])
links.new(mix_roughness.outputs["Result"], bsdf.inputs["Roughness"])

# 4. Flaky Bump: Combine Wave ridges + high-frequency flaky noise
noise_flake = nodes.new("ShaderNodeTexNoise")
noise_flake.location = (-450, -520)
noise_flake.inputs["Scale"].default_value = 28.0
noise_flake.inputs["Detail"].default_value = 10.0
noise_flake.inputs["Roughness"].default_value = 0.75
links.new(mapping.outputs["Vector"], noise_flake.inputs["Vector"])

# Multiply flaky noise by rust mask so flakes are strongest on rust
math_flake_mask = nodes.new("ShaderNodeMath")
math_flake_mask.operation = "MULTIPLY"
math_flake_mask.location = (-100, -480)
links.new(noise_flake.outputs["Fac"], math_flake_mask.inputs[0])
links.new(ramp_rust.outputs["Color"], math_flake_mask.inputs[1])

# Scale down flake height relative to wave ridges
math_flake_scale = nodes.new("ShaderNodeMath")
math_flake_scale.operation = "MULTIPLY"
math_flake_scale.location = (50, -480)
math_flake_scale.inputs[1].default_value = 0.25
links.new(math_flake_mask.outputs["Value"], math_flake_scale.inputs[0])

# Add Wave ridges and flaky rust height
math_bump_add = nodes.new("ShaderNodeMath")
math_bump_add.operation = "ADD"
math_bump_add.location = (200, -350)
links.new(wave.outputs["Fac"], math_bump_add.inputs[0])
links.new(math_flake_scale.outputs["Value"], math_bump_add.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (350, -350)
bump.inputs["Strength"].default_value = 0.65
bump.inputs["Distance"].default_value = 0.05
links.new(math_bump_add.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
