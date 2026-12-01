import bpy

# Clear or create material
mat_name = "RadiantMagentaPlasma"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True

nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Base Color"].default_value = (0.02, 0.005, 0.025, 1.0)
bsdf.inputs["Roughness"].default_value = 0.25
bsdf.inputs["Specular IOR Level"].default_value = 0.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Domain Warp Noise
warp_noise = nodes.new(type="ShaderNodeTexNoise")
warp_noise.location = (-500, 200)
warp_noise.inputs["Scale"].default_value = 2.5
warp_noise.inputs["Detail"].default_value = 6.0
warp_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

warp_mix = nodes.new(type="ShaderNodeMix")
warp_mix.data_type = "VECTOR"
warp_mix.location = (-300, 100)
warp_mix.inputs["Factor"].default_value = 0.35
links.new(mapping.outputs["Vector"], warp_mix.inputs["A"])
links.new(warp_noise.outputs["Color"], warp_mix.inputs["B"])

# Swirling Plasma Noise
plasma_noise = nodes.new(type="ShaderNodeTexNoise")
plasma_noise.location = (-100, 250)
plasma_noise.inputs["Scale"].default_value = 4.2
plasma_noise.inputs["Detail"].default_value = 10.0
plasma_noise.inputs["Roughness"].default_value = 0.55
plasma_noise.inputs["Distortion"].default_value = 1.2
links.new(warp_mix.outputs["Result"], plasma_noise.inputs["Vector"])

# Voronoi Filaments (Distance to Edge)
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-100, -50)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 5.5
links.new(warp_mix.outputs["Result"], voronoi.inputs["Vector"])

# Invert and sharpen Voronoi edges
filament_ramp = nodes.new(type="ShaderNodeValToRGB")
filament_ramp.location = (100, -50)
filament_ramp.color_ramp.elements[0].position = 0.0
filament_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
filament_ramp.color_ramp.elements[1].position = 0.18
filament_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], filament_ramp.inputs["Fac"])

# Combine Plasma Noise and Filaments
plasma_mix = nodes.new(type="ShaderNodeMath")
plasma_mix.operation = "MAXIMUM"
plasma_mix.location = (150, 180)
links.new(plasma_noise.outputs["Fac"], plasma_mix.inputs[0])
links.new(filament_ramp.outputs["Color"], plasma_mix.inputs[1])

# Layer Weight for energetic edge glow
layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-100, -300)
layer_weight.inputs["Blend"].default_value = 0.35

fresnel_pow = nodes.new(type="ShaderNodeMath")
fresnel_pow.operation = "POWER"
fresnel_pow.location = (100, -300)
fresnel_pow.inputs[1].default_value = 2.0
links.new(layer_weight.outputs["Facing"], fresnel_pow.inputs[0])

# Add edge glow to plasma mask
mask_add = nodes.new(type="ShaderNodeMath")
mask_add.operation = "ADD"
mask_add.use_clamp = True
mask_add.location = (300, 100)
links.new(plasma_mix.outputs["Value"], mask_add.inputs[0])
links.new(fresnel_pow.outputs["Value"], mask_add.inputs[1])

# ColorRamp for Radiant Magenta Plasma
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (350, 320)
cr = color_ramp.color_ramp
cr.elements[0].position = 0.05
cr.elements[0].color = (0.04, 0.0, 0.07, 1.0)
cr.elements[1].position = 0.92
cr.elements[1].color = (1.0, 0.78, 0.96, 1.0)

e1 = cr.elements.new(0.35)
e1.color = (0.65, 0.015, 0.45, 1.0)
e2 = cr.elements.new(0.68)
e2.color = (1.0, 0.08, 0.72, 1.0)

links.new(mask_add.outputs["Value"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Emission Color"])

# Emission Strength: 2.0 + mask * 18.0
strength_mul = nodes.new(type="ShaderNodeMath")
strength_mul.operation = "MULTIPLY"
strength_mul.location = (350, -80)
strength_mul.inputs[1].default_value = 18.0
links.new(mask_add.outputs["Value"], strength_mul.inputs[0])

strength_add = nodes.new(type="ShaderNodeMath")
strength_add.operation = "ADD"
strength_add.location = (480, -80)
strength_add.inputs[1].default_value = 2.0
links.new(strength_mul.outputs["Value"], strength_add.inputs[0])
links.new(strength_add.outputs["Value"], bsdf.inputs["Emission Strength"])

# Subtle Bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (400, -250)
bump.inputs["Strength"].default_value = 0.15
bump.inputs["Distance"].default_value = 0.02
links.new(plasma_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
