import bpy

# Create or get the material
mat_name = "RustedCorrugatedIron"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates & Mapping
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-800, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-600, 0)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

# 1. Wave Texture for corrugated iron ridges
wave = nodes.new(type='ShaderNodeTexWave')
wave.location = (-350, 250)
wave.wave_type = 'BANDS'
wave.bands_direction = 'X'
wave.wave_profile = 'SIN'
wave.inputs['Scale'].default_value = 6.0
wave.inputs['Distortion'].default_value = 0.2
wave.inputs['Detail'].default_value = 1.0
links.new(mapping.outputs['Vector'], wave.inputs['Vector'])

# 2. Noise Texture for rust patches mask
noise_rust = nodes.new(type='ShaderNodeTexNoise')
noise_rust.location = (-350, -50)
noise_rust.inputs['Scale'].default_value = 3.5
noise_rust.inputs['Detail'].default_value = 8.0
noise_rust.inputs['Roughness'].default_value = 0.65
links.new(mapping.outputs['Vector'], noise_rust.inputs['Vector'])

# Color Ramp to sharpen rust mask
ramp_mask = nodes.new(type='ShaderNodeValToRGB')
ramp_mask.location = (-100, -50)
ramp_mask.color_ramp.elements[0].position = 0.40
ramp_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_mask.color_ramp.elements[1].position = 0.56
ramp_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_rust.outputs['Fac'], ramp_mask.inputs['Fac'])

# 3. Color variation for rust (orange-brown)
noise_rust_col = nodes.new(type='ShaderNodeTexNoise')
noise_rust_col.location = (-350, -300)
noise_rust_col.inputs['Scale'].default_value = 12.0
noise_rust_col.inputs['Detail'].default_value = 6.0
links.new(mapping.outputs['Vector'], noise_rust_col.inputs['Vector'])

ramp_rust_col = nodes.new(type='ShaderNodeValToRGB')
ramp_rust_col.location = (-100, -300)
ramp_rust_col.color_ramp.elements[0].position = 0.3
ramp_rust_col.color_ramp.elements[0].color = (0.20, 0.06, 0.015, 1.0)  # Dark brown rust
ramp_rust_col.color_ramp.elements[1].position = 0.7
ramp_rust_col.color_ramp.elements[1].color = (0.52, 0.18, 0.035, 1.0)  # Orange-brown rust
links.new(noise_rust_col.outputs['Fac'], ramp_rust_col.inputs['Fac'])

# Mix Base Color: Dark gray steel vs Orange-brown rust
mix_col = nodes.new(type='ShaderNodeMix')
mix_col.data_type = 'RGBA'
mix_col.location = (250, 150)
mix_col.inputs['A'].default_value = (0.28, 0.30, 0.32, 1.0)  # Metallic dark gray steel
links.new(ramp_mask.outputs['Color'], mix_col.inputs['Factor'])
links.new(ramp_rust_col.outputs['Color'], mix_col.inputs['B'])
links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])

# Mix Metallic: 1.0 for steel, 0.0 for rust
mix_metal = nodes.new(type='ShaderNodeMix')
mix_metal.data_type = 'FLOAT'
mix_metal.location = (250, -50)
mix_metal.inputs['A'].default_value = 1.0
mix_metal.inputs['B'].default_value = 0.0
links.new(ramp_mask.outputs['Color'], mix_metal.inputs['Factor'])
links.new(mix_metal.outputs['Result'], bsdf.inputs['Metallic'])

# Mix Roughness: 0.38 for steel, 0.95 for matte rust
mix_rough = nodes.new(type='ShaderNodeMix')
mix_rough.data_type = 'FLOAT'
mix_rough.location = (250, -220)
mix_rough.inputs['A'].default_value = 0.38
mix_rough.inputs['B'].default_value = 0.95
links.new(ramp_mask.outputs['Color'], mix_rough.inputs['Factor'])
links.new(mix_rough.outputs['Result'], bsdf.inputs['Roughness'])

# 4. Flaky Bump: High-frequency noise for rust + Wave ridges
noise_flaky = nodes.new(type='ShaderNodeTexNoise')
noise_flaky.location = (-500, -550)
noise_flaky.inputs['Scale'].default_value = 40.0
noise_flaky.inputs['Detail'].default_value = 12.0
noise_flaky.inputs['Roughness'].default_value = 0.8
links.new(mapping.outputs['Vector'], noise_flaky.inputs['Vector'])

ramp_flaky = nodes.new(type='ShaderNodeValToRGB')
ramp_flaky.location = (-250, -550)
ramp_flaky.color_ramp.elements[0].position = 0.35
ramp_flaky.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_flaky.color_ramp.elements[1].position = 0.65
ramp_flaky.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_flaky.outputs['Fac'], ramp_flaky.inputs['Fac'])

# Mask flaky noise so it's stronger on rusted areas
mult_flaky = nodes.new(type='ShaderNodeMath')
mult_flaky.operation = 'MULTIPLY'
mult_flaky.location = (-20, -500)
links.new(ramp_flaky.outputs['Color'], mult_flaky.inputs[0])
links.new(ramp_mask.outputs['Color'], mult_flaky.inputs[1])

# Bump node for flaky rust
bump_flaky = nodes.new(type='ShaderNodeBump')
bump_flaky.location = (180, -450)
bump_flaky.inputs['Strength'].default_value = 0.85
bump_flaky.inputs['Distance'].default_value = 0.04
links.new(mult_flaky.outputs['Value'], bump_flaky.inputs['Height'])

# Bump node for corrugated ridges
bump_wave = nodes.new(type='ShaderNodeBump')
bump_wave.location = (380, -400)
bump_wave.inputs['Strength'].default_value = 0.85
bump_wave.inputs['Distance'].default_value = 0.08
links.new(wave.outputs['Fac'], bump_wave.inputs['Height'])
links.new(bump_flaky.outputs['Normal'], bump_wave.inputs['Normal'])
links.new(bump_wave.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
