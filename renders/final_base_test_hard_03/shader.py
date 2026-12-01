import bpy

mat = bpy.data.materials.new(name="Rusted_Corrugated_Iron")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (600, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (300, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinate
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-900, 0)

# Wave Texture for Corrugation Ridges
wave = nodes.new(type='ShaderNodeTexWave')
wave.location = (-600, -300)
wave.wave_type = 'BANDS'
wave.bands_direction = 'X'
wave.wave_profile = 'SIN'
wave.inputs['Scale'].default_value = 6.0
wave.inputs['Distortion'].default_value = 0.0
links.new(tex_coord.outputs['Object'], wave.inputs['Vector'])

# Noise Texture for Rust Patches
noise_rust = nodes.new(type='ShaderNodeTexNoise')
noise_rust.location = (-600, 200)
noise_rust.inputs['Scale'].default_value = 4.5
noise_rust.inputs['Detail'].default_value = 8.0
noise_rust.inputs['Roughness'].default_value = 0.65
links.new(tex_coord.outputs['Object'], noise_rust.inputs['Vector'])

# Color Ramp for Rust Mask
ramp_mask = nodes.new(type='ShaderNodeValToRGB')
ramp_mask.location = (-350, 200)
ramp_mask.color_ramp.elements[0].position = 0.42
ramp_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_mask.color_ramp.elements[1].position = 0.58
ramp_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_rust.outputs['Fac'], ramp_mask.inputs['Fac'])

# Base Color Mix (Dark Gray Steel vs Orange-Brown Rust)
mix_color = nodes.new(type='ShaderNodeMix')
mix_color.data_type = 'RGBA'
mix_color.location = (0, 250)
mix_color.inputs['A'].default_value = (0.12, 0.13, 0.14, 1.0)
mix_color.inputs['B'].default_value = (0.38, 0.13, 0.03, 1.0)
links.new(ramp_mask.outputs['Color'], mix_color.inputs['Factor'])
links.new(mix_color.outputs['Result'], bsdf.inputs['Base Color'])

# Metallic Mix (Steel = 1.0, Rust = 0.0)
mix_metallic = nodes.new(type='ShaderNodeMix')
mix_metallic.data_type = 'FLOAT'
mix_metallic.location = (0, 50)
mix_metallic.inputs['A'].default_value = 1.0
mix_metallic.inputs['B'].default_value = 0.0
links.new(ramp_mask.outputs['Color'], mix_metallic.inputs['Factor'])
links.new(mix_metallic.outputs['Result'], bsdf.inputs['Metallic'])

# Roughness Mix (Steel = 0.35, Rust = 0.88)
mix_rough = nodes.new(type='ShaderNodeMix')
mix_rough.data_type = 'FLOAT'
mix_rough.location = (0, -100)
mix_rough.inputs['A'].default_value = 0.35
mix_rough.inputs['B'].default_value = 0.88
links.new(ramp_mask.outputs['Color'], mix_rough.inputs['Factor'])
links.new(mix_rough.outputs['Result'], bsdf.inputs['Roughness'])

# High-Frequency Noise for Flaky Rust Bump
noise_flake = nodes.new(type='ShaderNodeTexNoise')
noise_flake.location = (-600, -50)
noise_flake.inputs['Scale'].default_value = 28.0
noise_flake.inputs['Detail'].default_value = 10.0
noise_flake.inputs['Roughness'].default_value = 0.75
links.new(tex_coord.outputs['Object'], noise_flake.inputs['Vector'])

# Multiply Flaky Noise by Rust Mask
math_flake = nodes.new(type='ShaderNodeMath')
math_flake.operation = 'MULTIPLY'
math_flake.location = (-350, -50)
links.new(noise_flake.outputs['Fac'], math_flake.inputs[0])
links.new(ramp_mask.outputs['Color'], math_flake.inputs[1])

# Bump 1: Corrugation Ridges
bump_wave = nodes.new(type='ShaderNodeBump')
bump_wave.location = (-150, -300)
bump_wave.inputs['Strength'].default_value = 0.65
bump_wave.inputs['Distance'].default_value = 0.05
links.new(wave.outputs['Fac'], bump_wave.inputs['Height'])

# Bump 2: Flaky Rust Surface
bump_flake = nodes.new(type='ShaderNodeBump')
bump_flake.location = (50, -300)
bump_flake.inputs['Strength'].default_value = 0.35
bump_flake.inputs['Distance'].default_value = 0.02
links.new(math_flake.outputs['Value'], bump_flake.inputs['Height'])
links.new(bump_wave.outputs['Normal'], bump_flake.inputs['Normal'])
links.new(bump_flake.outputs['Normal'], bsdf.inputs['Normal'])

# Assign to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
