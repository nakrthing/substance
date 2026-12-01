import bpy

# Ensure we have the target object
obj = bpy.data.objects.get('ShaderBall')
if obj is None:
    raise RuntimeError("Object 'ShaderBall' not found")

# Create or get material
mat_name = "FlakingSafetyPaint"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new('ShaderNodeOutputMaterial')
out.location = (900, 0)

bsdf = nodes.new('ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

# Coordinates
tex_coord = nodes.new('ShaderNodeTexCoord')
tex_coord.location = (-1100, 0)

mapping = nodes.new('ShaderNodeMapping')
mapping.location = (-900, 0)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

# --- 1. Paint-Chip Mask (Multi-scale Voronoi + Clustering Noise -> Sharp ColorRamp) ---
voronoi_large = nodes.new('ShaderNodeTexVoronoi')
voronoi_large.location = (-650, 420)
voronoi_large.feature = 'F1'
voronoi_large.inputs['Scale'].default_value = 4.5
links.new(mapping.outputs['Vector'], voronoi_large.inputs['Vector'])

voronoi_small = nodes.new('ShaderNodeTexVoronoi')
voronoi_small.location = (-650, 220)
voronoi_small.feature = 'F1'
voronoi_small.inputs['Scale'].default_value = 13.5
links.new(mapping.outputs['Vector'], voronoi_small.inputs['Vector'])

chip_noise = nodes.new('ShaderNodeTexNoise')
chip_noise.location = (-650, 20)
chip_noise.inputs['Scale'].default_value = 6.0
chip_noise.inputs['Detail'].default_value = 10.0
chip_noise.inputs['Roughness'].default_value = 0.72
links.new(mapping.outputs['Vector'], chip_noise.inputs['Vector'])

cluster_noise = nodes.new('ShaderNodeTexNoise')
cluster_noise.location = (-650, -180)
cluster_noise.inputs['Scale'].default_value = 1.6
cluster_noise.inputs['Detail'].default_value = 4.0
cluster_noise.inputs['Roughness'].default_value = 0.55
links.new(mapping.outputs['Vector'], cluster_noise.inputs['Vector'])

# Blend large and small Voronoi
vor_mix = nodes.new('ShaderNodeMath')
vor_mix.location = (-420, 320)
vor_mix.operation = 'MULTIPLY_ADD'
vor_mix.inputs[1].default_value = 0.65
links.new(voronoi_large.outputs['Distance'], vor_mix.inputs[0])
links.new(voronoi_small.outputs['Distance'], vor_mix.inputs[2])

# Add high-detail chip noise
mask_detail = nodes.new('ShaderNodeMath')
mask_detail.location = (-240, 240)
mask_detail.operation = 'MULTIPLY_ADD'
mask_detail.inputs[1].default_value = 0.45
links.new(vor_mix.outputs['Value'], mask_detail.inputs[0])
links.new(chip_noise.outputs['Fac'], mask_detail.inputs[2])

# Modulate with low-frequency cluster noise for non-uniform flaking
mask_cluster = nodes.new('ShaderNodeMath')
mask_cluster.location = (-60, 200)
mask_cluster.operation = 'MULTIPLY_ADD'
mask_cluster.inputs[1].default_value = 0.65
links.new(mask_detail.outputs['Value'], mask_cluster.inputs[0])
links.new(cluster_noise.outputs['Fac'], mask_cluster.inputs[2])

# Sharp ColorRamp: 0 = bare aluminum, 1 = yellow paint
chip_ramp = nodes.new('ShaderNodeValToRGB')
chip_ramp.location = (120, 200)
cr = chip_ramp.color_ramp
cr.elements[0].position = 0.72
cr.elements[0].color = (0.0, 0.0, 0.0, 1.0)
cr.elements[1].position = 0.745
cr.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(mask_cluster.outputs['Value'], chip_ramp.inputs['Fac'])

# --- 2. Bare Scratched Aluminum (Fine Directional Scratches) ---
scratch_map = nodes.new('ShaderNodeMapping')
scratch_map.location = (-650, -400)
scratch_map.inputs['Scale'].default_value = (1.0, 48.0, 1.0)
scratch_map.inputs['Rotation'].default_value = (0.0, 0.0, 0.35)
links.new(mapping.outputs['Vector'], scratch_map.inputs['Vector'])

scratch_noise = nodes.new('ShaderNodeTexNoise')
scratch_noise.location = (-420, -400)
scratch_noise.inputs['Scale'].default_value = 22.0
scratch_noise.inputs['Detail'].default_value = 12.0
scratch_noise.inputs['Roughness'].default_value = 0.75
links.new(scratch_map.outputs['Vector'], scratch_noise.inputs['Vector'])

# Crisp scratch lines
scratch_ramp = nodes.new('ShaderNodeValToRGB')
scratch_ramp.location = (-200, -400)
scratch_ramp.color_ramp.elements[0].position = 0.42
scratch_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
scratch_ramp.color_ramp.elements[1].position = 0.62
scratch_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(scratch_noise.outputs['Fac'], scratch_ramp.inputs['Fac'])

metal_col_ramp = nodes.new('ShaderNodeValToRGB')
metal_col_ramp.location = (80, -180)
metal_col_ramp.color_ramp.elements[0].position = 0.0
metal_col_ramp.color_ramp.elements[0].color = (0.56, 0.58, 0.62, 1.0)
metal_col_ramp.color_ramp.elements[1].position = 1.0
metal_col_ramp.color_ramp.elements[1].color = (0.84, 0.86, 0.88, 1.0)
links.new(scratch_ramp.outputs['Color'], metal_col_ramp.inputs['Fac'])

metal_rough_ramp = nodes.new('ShaderNodeValToRGB')
metal_rough_ramp.location = (80, -380)
metal_rough_ramp.color_ramp.elements[0].position = 0.0
metal_rough_ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
metal_rough_ramp.color_ramp.elements[1].position = 1.0
metal_rough_ramp.color_ramp.elements[1].color = (0.32, 0.32, 0.32, 1.0)
links.new(scratch_ramp.outputs['Color'], metal_rough_ramp.inputs['Fac'])

# --- 3. Industrial Safety Yellow Paint ---
paint_noise = nodes.new('ShaderNodeTexNoise')
paint_noise.location = (-250, 480)
paint_noise.inputs['Scale'].default_value = 8.0
paint_noise.inputs['Detail'].default_value = 4.0
links.new(mapping.outputs['Vector'], paint_noise.inputs['Vector'])

paint_col_ramp = nodes.new('ShaderNodeValToRGB')
paint_col_ramp.location = (80, 480)
paint_col_ramp.color_ramp.elements[0].position = 0.3
paint_col_ramp.color_ramp.elements[0].color = (0.78, 0.48, 0.01, 1.0)
paint_col_ramp.color_ramp.elements[1].position = 0.7
paint_col_ramp.color_ramp.elements[1].color = (0.92, 0.62, 0.02, 1.0)
links.new(paint_noise.outputs['Fac'], paint_col_ramp.inputs['Fac'])

# --- 4. Blend Layers via Chip Mask ---
# Base Color
mix_col = nodes.new('ShaderNodeMix')
mix_col.data_type = 'RGBA'
mix_col.location = (360, 220)
links.new(chip_ramp.outputs['Color'], mix_col.inputs[0])
links.new(metal_col_ramp.outputs['Color'], mix_col.inputs[6])
links.new(paint_col_ramp.outputs['Color'], mix_col.inputs[7])
links.new(mix_col.outputs[2], bsdf.inputs['Base Color'])

# Metallic (1.0 for aluminum, 0.0 for paint)
mix_met = nodes.new('ShaderNodeMix')
mix_met.data_type = 'FLOAT'
mix_met.location = (360, 40)
mix_met.inputs[2].default_value = 1.0
mix_met.inputs[3].default_value = 0.0
links.new(chip_ramp.outputs['Color'], mix_met.inputs[0])
links.new(mix_met.outputs[0], bsdf.inputs['Metallic'])

# Roughness (glossy bare metal vs matte paint ~0.62)
mix_rough = nodes.new('ShaderNodeMix')
mix_rough.data_type = 'FLOAT'
mix_rough.location = (360, -140)
mix_rough.inputs[3].default_value = 0.62
links.new(chip_ramp.outputs['Color'], mix_rough.inputs[0])
links.new(metal_rough_ramp.outputs['Color'], mix_rough.inputs[2])
links.new(mix_rough.outputs[0], bsdf.inputs['Roughness'])

# --- 5. Chipped-Edge + Exposed Metal Scratch Bump ---
# Mask scratches so they only appear on exposed aluminum (1 - chip_ramp)
inv_chip = nodes.new('ShaderNodeMath')
inv_chip.location = (80, -560)
inv_chip.operation = 'SUBTRACT'
inv_chip.inputs[0].default_value = 1.0
links.new(chip_ramp.outputs['Color'], inv_chip.inputs[1])

metal_scratch_mask = nodes.new('ShaderNodeMath')
metal_scratch_mask.location = (220, -500)
metal_scratch_mask.operation = 'MULTIPLY'
links.new(scratch_ramp.outputs['Color'], metal_scratch_mask.inputs[0])
links.new(inv_chip.outputs['Value'], metal_scratch_mask.inputs[1])

bump_height = nodes.new('ShaderNodeMath')
bump_height.location = (340, -340)
bump_height.operation = 'MULTIPLY_ADD'
bump_height.inputs[1].default_value = 0.25  # Fine scratch depth on metal
links.new(metal_scratch_mask.outputs['Value'], bump_height.inputs[0])
links.new(chip_ramp.outputs['Color'], bump_height.inputs[2])

bump = nodes.new('ShaderNodeBump')
bump.location = (480, -340)
bump.inputs['Strength'].default_value = 0.4
bump.inputs['Distance'].default_value = 0.015
links.new(bump_height.outputs['Value'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
if len(obj.data.materials) == 0:
    obj.data.materials.append(mat)
else:
    obj.data.materials[0] = mat
