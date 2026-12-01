import bpy

# Ensure material exists and clear existing nodes
mat_name = "Glacier_Ice"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (700, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (400, 0)
bsdf.inputs["IOR"].default_value = 1.31
bsdf.inputs["Subsurface Weight"].default_value = 0.14
bsdf.inputs["Subsurface Scale"].default_value = 0.08
bsdf.inputs["Subsurface Radius"].default_value = (0.35, 0.78, 1.0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-950, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-750, 0)
mapping.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Voronoi Texture (Distance to Edge for sharp internal fracture lines)
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-500, 240)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 3.6
voronoi.inputs["Randomness"].default_value = 1.0
links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])

# ColorRamp for sharp white-blue fracture lines
fracture_ramp = nodes.new("ShaderNodeValToRGB")
fracture_ramp.location = (-240, 240)
fracture_ramp.color_ramp.elements[0].position = 0.0
fracture_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
fracture_ramp.color_ramp.elements[1].position = 0.075
fracture_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], fracture_ramp.inputs["Fac"])

# Base Color: bright glacier cyan-blue mixed with pure white fracture lines
color_mix = nodes.new("ShaderNodeMix")
color_mix.data_type = "RGBA"
color_mix.location = (80, 260)
color_mix.inputs["A"].default_value = (0.70, 0.90, 1.0, 1.0)
color_mix.inputs["B"].default_value = (0.98, 0.99, 1.0, 1.0)
links.new(fracture_ramp.outputs["Color"], color_mix.inputs["Factor"])
links.new(color_mix.outputs["Result"], bsdf.inputs["Base Color"])

# Transmission Weight: clear ice (0.92) vs opaque/milky fracture lines (0.15)
trans_map = nodes.new("ShaderNodeMapRange")
trans_map.location = (80, 60)
trans_map.inputs["From Min"].default_value = 0.0
trans_map.inputs["From Max"].default_value = 1.0
trans_map.inputs["To Min"].default_value = 0.92
trans_map.inputs["To Max"].default_value = 0.15
links.new(fracture_ramp.outputs["Color"], trans_map.inputs["Value"])
links.new(trans_map.outputs["Result"], bsdf.inputs["Transmission Weight"])

# Noise Texture for subtle frost roughness & icy bump
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-500, -140)
noise.inputs["Scale"].default_value = 14.0
noise.inputs["Detail"].default_value = 9.0
noise.inputs["Roughness"].default_value = 0.68
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Map Range for non-uniform frost roughness (0.04 - 0.30)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (-220, -80)
rough_map.inputs["From Min"].default_value = 0.25
rough_map.inputs["From Max"].default_value = 0.75
rough_map.inputs["To Min"].default_value = 0.04
rough_map.inputs["To Max"].default_value = 0.30
links.new(noise.outputs["Fac"], rough_map.inputs["Value"])

# Add fracture roughness so cracks are frostier
rough_add = nodes.new("ShaderNodeMath")
rough_add.operation = "MULTIPLY_ADD"
rough_add.use_clamp = True
rough_add.location = (80, -100)
rough_add.inputs[1].default_value = 0.25
links.new(fracture_ramp.outputs["Color"], rough_add.inputs[0])
links.new(rough_map.outputs["Result"], rough_add.inputs[2])
links.new(rough_add.outputs["Value"], bsdf.inputs["Roughness"])

# Combine fracture mask and noise for crisp icy bump
bump_math = nodes.new("ShaderNodeMath")
bump_math.operation = "MULTIPLY_ADD"
bump_math.location = (-160, -280)
bump_math.inputs[1].default_value = 0.55
links.new(fracture_ramp.outputs["Color"], bump_math.inputs[0])
links.new(noise.outputs["Fac"], bump_math.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (100, -280)
bump.inputs["Strength"].default_value = 0.42
bump.inputs["Distance"].default_value = 0.03
links.new(bump_math.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
