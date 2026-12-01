import bpy

# Ensure we have the target object
obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise RuntimeError("Object 'ShaderBall' not found.")

# Create or reuse material
mat_name = "RadiantMagentaPlasma"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (550, 0)
bsdf.inputs["Base Color"].default_value = (0.015, 0.002, 0.025, 1.0)
bsdf.inputs["Metallic"].default_value = 0.2
bsdf.inputs["IOR"].default_value = 1.45
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (1.8, 1.8, 1.8)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Domain Warping Noise
warp_noise = nodes.new("ShaderNodeTexNoise")
warp_noise.location = (-600, 220)
warp_noise.inputs["Scale"].default_value = 2.2
warp_noise.inputs["Detail"].default_value = 6.0
warp_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

# Mix original vector with warp noise for swirling plasma
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-400, 120)
mix_vec.inputs["Factor"].default_value = 0.45
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(warp_noise.outputs["Color"], mix_vec.inputs["B"])

# Primary Plasma Noise
plasma_noise = nodes.new("ShaderNodeTexNoise")
plasma_noise.location = (-200, 200)
plasma_noise.inputs["Scale"].default_value = 3.5
plasma_noise.inputs["Detail"].default_value = 8.0
plasma_noise.inputs["Roughness"].default_value = 0.55
plasma_noise.inputs["Distortion"].default_value = 1.2
links.new(mix_vec.outputs["Result"], plasma_noise.inputs["Vector"])

# Secondary Wave Texture for energetic filaments
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-200, -100)
wave.wave_type = "RINGS"
wave.rings_direction = "SPHERICAL"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 2.8
wave.inputs["Distortion"].default_value = 6.5
wave.inputs["Detail"].default_value = 5.0
wave.inputs["Detail Scale"].default_value = 1.5
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Combine Noise and Wave for rich plasma structure (normalized-ish)
comb_math = nodes.new("ShaderNodeMath")
comb_math.operation = "MULTIPLY_ADD"
comb_math.location = (20, 100)
comb_math.inputs[1].default_value = 0.55
links.new(plasma_noise.outputs["Fac"], comb_math.inputs[0])
links.new(wave.outputs["Fac"], comb_math.inputs[2])

# ColorRamp for Plasma Emission Color (Deep Violet -> Rich Magenta -> Hot Magenta-Pink)
color_ramp = nodes.new("ShaderNodeValToRGB")
color_ramp.location = (220, 220)
cr_elems = color_ramp.color_ramp.elements
cr_elems[0].position = 0.30
cr_elems[0].color = (0.03, 0.0, 0.08, 1.0)
cr_elems[1].position = 0.96
cr_elems[1].color = (1.0, 0.22, 0.72, 1.0)

e_mid1 = color_ramp.color_ramp.elements.new(0.58)
e_mid1.color = (0.45, 0.01, 0.55, 1.0)

e_mid2 = color_ramp.color_ramp.elements.new(0.80)
e_mid2.color = (0.95, 0.04, 0.52, 1.0)

links.new(comb_math.outputs["Value"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Emission Color"])

# Layer Weight for Fresnel edge glow
layer_weight = nodes.new("ShaderNodeLayerWeight")
layer_weight.location = (-200, -350)
layer_weight.inputs["Blend"].default_value = 0.35

fresnel_scale = nodes.new("ShaderNodeMath")
fresnel_scale.operation = "MULTIPLY"
fresnel_scale.location = (20, -350)
fresnel_scale.inputs[1].default_value = 0.35
links.new(layer_weight.outputs["Fresnel"], fresnel_scale.inputs[0])

# Emission Strength Ramp (strong glow in filaments)
strength_ramp = nodes.new("ShaderNodeValToRGB")
strength_ramp.location = (20, -150)
sr_elems = strength_ramp.color_ramp.elements
sr_elems[0].position = 0.42
sr_elems[0].color = (0.02, 0.02, 0.02, 1.0)
sr_elems[1].position = 0.95
sr_elems[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(comb_math.outputs["Value"], strength_ramp.inputs["Fac"])

# Add scaled Fresnel contribution to plasma mask
add_fresnel = nodes.new("ShaderNodeMath")
add_fresnel.operation = "ADD"
add_fresnel.location = (220, -180)
links.new(strength_ramp.outputs["Color"], add_fresnel.inputs[0])
links.new(fresnel_scale.outputs["Value"], add_fresnel.inputs[1])

# Multiply by balanced emission intensity so it glows vibrantly without blowing out to white
em_mult = nodes.new("ShaderNodeMath")
em_mult.operation = "MULTIPLY"
em_mult.location = (380, -180)
em_mult.inputs[1].default_value = 7.5
links.new(add_fresnel.outputs["Value"], em_mult.inputs[0])
links.new(em_mult.outputs["Value"], bsdf.inputs["Emission Strength"])

# Roughness variation (smoother where hot, slightly rougher in dark areas)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (220, -360)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.32
rough_map.inputs["To Max"].default_value = 0.08
links.new(strength_ramp.outputs["Color"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle Bump for plasma energy ripples
bump = nodes.new("ShaderNodeBump")
bump.location = (350, -380)
bump.inputs["Strength"].default_value = 0.12
bump.inputs["Distance"].default_value = 0.02
links.new(comb_math.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
