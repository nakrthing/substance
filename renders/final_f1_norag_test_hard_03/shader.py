import bpy

# Clear or create material
mat_name = "RustedCorrugatedIron"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Corrugated Ridges (Wave Texture)
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-450, 250)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 6.0
wave.inputs["Distortion"].default_value = 0.4
wave.inputs["Detail"].default_value = 1.0
links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

# 2. Rust Mask (Noise Texture + Color Ramp)
noise_mask = nodes.new("ShaderNodeTexNoise")
noise_mask.location = (-450, -50)
noise_mask.inputs["Scale"].default_value = 4.5
noise_mask.inputs["Detail"].default_value = 8.0
noise_mask.inputs["Roughness"].default_value = 0.65
noise_mask.inputs["Distortion"].default_value = 0.2
links.new(mapping.outputs["Vector"], noise_mask.inputs["Vector"])

mask_ramp = nodes.new("ShaderNodeValToRGB")
mask_ramp.location = (-200, -50)
mask_ramp.color_ramp.elements[0].position = 0.42
mask_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # Steel
mask_ramp.color_ramp.elements[1].position = 0.62
mask_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Rust
links.new(noise_mask.outputs["Fac"], mask_ramp.inputs["Fac"])

# 3. Rust Color Variation (Orange-Brown)
rust_noise = nodes.new("ShaderNodeTexNoise")
rust_noise.location = (-450, -320)
rust_noise.inputs["Scale"].default_value = 18.0
rust_noise.inputs["Detail"].default_value = 10.0
rust_noise.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], rust_noise.inputs["Vector"])

rust_ramp = nodes.new("ShaderNodeValToRGB")
rust_ramp.location = (-200, -320)
rust_ramp.color_ramp.elements[0].position = 0.25
rust_ramp.color_ramp.elements[0].color = (0.14, 0.035, 0.01, 1.0)  # Dark brown rust
rust_ramp.color_ramp.elements[1].position = 0.78
rust_ramp.color_ramp.elements[1].color = (0.45, 0.14, 0.03, 1.0)   # Orange-brown rust
links.new(rust_noise.outputs["Fac"], rust_ramp.inputs["Fac"])

# 4. Mix Base Color: Dark Gray Steel vs Orange-Brown Rust
mix_color = nodes.new("ShaderNodeMix")
mix_color.location = (180, 120)
mix_color.data_type = "RGBA"
mix_color.inputs["A"].default_value = (0.12, 0.13, 0.14, 1.0)  # Dark gray steel
links.new(mask_ramp.outputs["Color"], mix_color.inputs["Factor"])
links.new(rust_ramp.outputs["Color"], mix_color.inputs["B"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# 5. Mix Metallic: Steel (0.95) vs Rust (0.05)
mix_metallic = nodes.new("ShaderNodeMix")
mix_metallic.location = (180, -80)
mix_metallic.data_type = "FLOAT"
mix_metallic.inputs["A"].default_value = 0.95
mix_metallic.inputs["B"].default_value = 0.05
links.new(mask_ramp.outputs["Color"], mix_metallic.inputs["Factor"])
links.new(mix_metallic.outputs["Result"], bsdf.inputs["Metallic"])

# 6. Mix Roughness: Steel (0.35) vs Rust (0.88)
mix_roughness = nodes.new("ShaderNodeMix")
mix_roughness.location = (180, -260)
mix_roughness.data_type = "FLOAT"
mix_roughness.inputs["A"].default_value = 0.35
mix_roughness.inputs["B"].default_value = 0.88
links.new(mask_ramp.outputs["Color"], mix_roughness.inputs["Factor"])
links.new(mix_roughness.outputs["Result"], bsdf.inputs["Roughness"])

# 7. Flaky Bump: Combine Wave Ridges + Flaky Noise (masked by rust)
flake_noise = nodes.new("ShaderNodeTexNoise")
flake_noise.location = (-450, -560)
flake_noise.inputs["Scale"].default_value = 35.0
flake_noise.inputs["Detail"].default_value = 12.0
flake_noise.inputs["Roughness"].default_value = 0.8
links.new(mapping.outputs["Vector"], flake_noise.inputs["Vector"])

flake_scale = nodes.new("ShaderNodeMath")
flake_scale.location = (-180, -560)
flake_scale.operation = "MULTIPLY"
flake_scale.inputs[1].default_value = 0.35
links.new(flake_noise.outputs["Fac"], flake_scale.inputs[0])

mask_flake = nodes.new("ShaderNodeMath")
mask_flake.location = (0, -500)
mask_flake.operation = "MULTIPLY"
links.new(flake_scale.outputs["Value"], mask_flake.inputs[0])
links.new(mask_ramp.outputs["Color"], mask_flake.inputs[1])

combine_height = nodes.new("ShaderNodeMath")
combine_height.location = (180, -450)
combine_height.operation = "ADD"
links.new(wave.outputs["Fac"], combine_height.inputs[0])
links.new(mask_flake.outputs["Value"], combine_height.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (340, -450)
bump.inputs["Strength"].default_value = 0.65
bump.inputs["Distance"].default_value = 0.03
links.new(combine_height.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
