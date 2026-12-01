import bpy

# Ensure material exists or create new
mat_name = "CharredCampfireEmbers"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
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
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# Mapping for elongated bark plates
mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.8, 1.8, 0.55)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise for organic distortion of bark cracks
distort_noise = nodes.new(type="ShaderNodeTexNoise")
distort_noise.location = (-700, -260)
distort_noise.inputs["Scale"].default_value = 4.2
distort_noise.inputs["Detail"].default_value = 7.0
distort_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], distort_noise.inputs["Vector"])

# Mix Mapping Vector with Noise Color for organic crack paths
mix_vec = nodes.new(type="ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-480, 0)
mix_vec.inputs["Factor"].default_value = 0.18
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(distort_noise.outputs["Color"], mix_vec.inputs["B"])

# Voronoi Texture (Distance to Edge) for deep bark cracks
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-260, 100)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 6.0
voronoi.inputs["Randomness"].default_value = 0.9
links.new(mix_vec.outputs["Result"], voronoi.inputs["Vector"])

# Fine Noise Texture for charred wood grain & ash detail
fine_noise = nodes.new(type="ShaderNodeTexNoise")
fine_noise.location = (-260, -180)
fine_noise.inputs["Scale"].default_value = 26.0
fine_noise.inputs["Detail"].default_value = 12.0
fine_noise.inputs["Roughness"].default_value = 0.78
links.new(mapping.outputs["Vector"], fine_noise.inputs["Vector"])

# --- Base Color (Matte Blackened Charcoal with subtle ash) ---
base_ramp = nodes.new(type="ShaderNodeValToRGB")
base_ramp.location = (100, 260)
base_ramp.color_ramp.elements[0].position = 0.22
base_ramp.color_ramp.elements[0].color = (0.006, 0.005, 0.005, 1.0)
base_ramp.color_ramp.elements[1].position = 0.82
base_ramp.color_ramp.elements[1].color = (0.032, 0.028, 0.025, 1.0)
links.new(fine_noise.outputs["Fac"], base_ramp.inputs["Fac"])
links.new(base_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# --- Roughness (High Matte 0.85 - 0.96) ---
rough_ramp = nodes.new(type="ShaderNodeValToRGB")
rough_ramp.location = (100, 40)
rough_ramp.color_ramp.elements[0].position = 0.2
rough_ramp.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
rough_ramp.color_ramp.elements[1].position = 0.8
rough_ramp.color_ramp.elements[1].color = (0.96, 0.96, 0.96, 1.0)
links.new(fine_noise.outputs["Fac"], rough_ramp.inputs["Fac"])
links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

# --- Bump (Voronoi Cracks + Fine Charred Detail) ---
crack_bump_ramp = nodes.new(type="ShaderNodeValToRGB")
crack_bump_ramp.location = (-20, -160)
crack_bump_ramp.color_ramp.elements[0].position = 0.0
crack_bump_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
crack_bump_ramp.color_ramp.elements[1].position = 0.18
crack_bump_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs["Distance"], crack_bump_ramp.inputs["Fac"])

# Combine Voronoi cracks with fine noise for bump height
bump_mix = nodes.new(type="ShaderNodeMath")
bump_mix.operation = "ADD"
bump_mix.location = (220, -180)
links.new(crack_bump_ramp.outputs["Color"], bump_mix.inputs[0])

fine_scale = nodes.new(type="ShaderNodeMath")
fine_scale.operation = "MULTIPLY"
fine_scale.location = (20, -360)
fine_scale.inputs[1].default_value = 0.35
links.new(fine_noise.outputs["Fac"], fine_scale.inputs[0])
links.new(fine_scale.outputs["Value"], bump_mix.inputs[1])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (400, -180)
bump.inputs["Strength"].default_value = 0.9
bump.inputs["Distance"].default_value = 0.045
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# --- Incandescent Glowing Cracks ---
# Tight ColorRamp on Voronoi Distance to isolate deepest crevices
ember_mask_ramp = nodes.new(type="ShaderNodeValToRGB")
ember_mask_ramp.location = (-20, -520)
ember_mask_ramp.color_ramp.elements[0].position = 0.0
ember_mask_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ember_mask_ramp.color_ramp.elements[1].position = 0.032
ember_mask_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], ember_mask_ramp.inputs["Fac"])

# Low-frequency heat variation so embers glow unevenly
heat_noise = nodes.new(type="ShaderNodeTexNoise")
heat_noise.location = (-260, -720)
heat_noise.inputs["Scale"].default_value = 2.5
heat_noise.inputs["Detail"].default_value = 4.0
links.new(mapping.outputs["Vector"], heat_noise.inputs["Vector"])

heat_ramp = nodes.new(type="ShaderNodeValToRGB")
heat_ramp.location = (-20, -720)
heat_ramp.color_ramp.elements[0].position = 0.32
heat_ramp.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
heat_ramp.color_ramp.elements[1].position = 0.72
heat_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(heat_noise.outputs["Fac"], heat_ramp.inputs["Fac"])

# Multiply crack mask by heat variation
ember_intensity = nodes.new(type="ShaderNodeMath")
ember_intensity.operation = "MULTIPLY"
ember_intensity.location = (220, -580)
links.new(ember_mask_ramp.outputs["Color"], ember_intensity.inputs[0])
links.new(heat_ramp.outputs["Color"], ember_intensity.inputs[1])

# Emission Color Ramp (deep red -> orange-red -> hot orange)
ember_color_ramp = nodes.new(type="ShaderNodeValToRGB")
ember_color_ramp.location = (380, -460)
ember_color_ramp.color_ramp.elements[0].position = 0.0
ember_color_ramp.color_ramp.elements[0].color = (0.5, 0.015, 0.001, 1.0)
e_mid = ember_color_ramp.color_ramp.elements.new(0.45)
e_mid.color = (1.0, 0.14, 0.005, 1.0)
ember_color_ramp.color_ramp.elements[2].position = 0.90
ember_color_ramp.color_ramp.elements[2].color = (1.0, 0.38, 0.03, 1.0)
links.new(ember_intensity.outputs["Value"], ember_color_ramp.inputs["Fac"])
links.new(ember_color_ramp.outputs["Color"], bsdf.inputs["Emission Color"])

# Emission Strength
ember_strength = nodes.new(type="ShaderNodeMath")
ember_strength.operation = "MULTIPLY"
ember_strength.location = (400, -640)
ember_strength.inputs[1].default_value = 11.0
links.new(ember_intensity.outputs["Value"], ember_strength.inputs[0])
links.new(ember_strength.outputs["Value"], bsdf.inputs["Emission Strength"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
