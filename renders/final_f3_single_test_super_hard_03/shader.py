import bpy

# Ensure we have a clean material
mat_name = "AlienObsidianGeode"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output node
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (550, 0)
bsdf.inputs["Base Color"].default_value = (0.012, 0.015, 0.02, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.04
bsdf.inputs["IOR"].default_value = 1.65
if "Specular IOR Level" in bsdf.inputs:
    bsdf.inputs["Specular IOR Level"].default_value = 0.85
if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 0.6
    bsdf.inputs["Coat Roughness"].default_value = 0.02

links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Texture Coordinate (Object)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# 1. Sharp crystalline facets (Voronoi DISTANCE_TO_EDGE)
voronoi_facets = nodes.new("ShaderNodeTexVoronoi")
voronoi_facets.location = (-600, 250)
voronoi_facets.feature = 'DISTANCE_TO_EDGE'
voronoi_facets.inputs["Scale"].default_value = 4.5
voronoi_facets.inputs["Randomness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], voronoi_facets.inputs["Vector"])

# Ramp to sharpen facet edges for bump & subtle color variation
ramp_facets = nodes.new("ShaderNodeValToRGB")
ramp_facets.location = (-350, 250)
ramp_facets.color_ramp.elements[0].position = 0.0
ramp_facets.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_facets.color_ramp.elements[1].position = 0.12
ramp_facets.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi_facets.outputs["Distance"], ramp_facets.inputs["Fac"])

# 2. Fresnel rim sheen (Layer Weight)
layer_weight = nodes.new("ShaderNodeLayerWeight")
layer_weight.location = (-350, 480)
layer_weight.inputs["Blend"].default_value = 0.25

ramp_fresnel = nodes.new("ShaderNodeValToRGB")
ramp_fresnel.location = (-100, 480)
ramp_fresnel.color_ramp.elements[0].position = 0.35
ramp_fresnel.color_ramp.elements[0].color = (0.01, 0.012, 0.016, 1.0)  # Deep obsidian
ramp_fresnel.color_ramp.elements[1].position = 0.92
ramp_fresnel.color_ramp.elements[1].color = (0.04, 0.22, 0.26, 1.0)    # Subtle teal-obsidian rim sheen
links.new(layer_weight.outputs["Fresnel"], ramp_fresnel.inputs["Fac"])
links.new(ramp_fresnel.outputs["Color"], bsdf.inputs["Base Color"])

# 3. Noise-distorted Voronoi for bioluminescent teal energy veins
noise_distort = nodes.new("ShaderNodeTexNoise")
noise_distort.location = (-650, -150)
noise_distort.inputs["Scale"].default_value = 5.0
noise_distort.inputs["Detail"].default_value = 6.0
noise_distort.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_distort.inputs["Vector"])

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = 'VECTOR'
mix_vec.location = (-450, -100)
mix_vec.inputs["Factor"].default_value = 0.14
links.new(tex_coord.outputs["Object"], mix_vec.inputs["A"])
links.new(noise_distort.outputs["Color"], mix_vec.inputs["B"])

voronoi_veins = nodes.new("ShaderNodeTexVoronoi")
voronoi_veins.location = (-250, -100)
voronoi_veins.feature = 'DISTANCE_TO_EDGE'
voronoi_veins.inputs["Scale"].default_value = 3.8
voronoi_veins.inputs["Randomness"].default_value = 0.9
links.new(mix_vec.outputs["Result"], voronoi_veins.inputs["Vector"])

# Invert & tighten crack mask for glowing veins
ramp_veins = nodes.new("ShaderNodeValToRGB")
ramp_veins.location = (0, -100)
ramp_veins.color_ramp.elements[0].position = 0.0
ramp_veins.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ramp_veins.color_ramp.elements[1].position = 0.045
ramp_veins.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi_veins.outputs["Distance"], ramp_veins.inputs["Fac"])

# Bioluminescent teal emission color
mix_em_color = nodes.new("ShaderNodeMix")
mix_em_color.data_type = 'RGBA'
mix_em_color.location = (260, -80)
mix_em_color.inputs["A"].default_value = (0.0, 0.0, 0.0, 1.0)
mix_em_color.inputs["B"].default_value = (0.02, 0.95, 0.85, 1.0)  # Glowing bioluminescent teal
links.new(ramp_veins.outputs["Color"], mix_em_color.inputs["Factor"])
links.new(mix_em_color.outputs["Result"], bsdf.inputs["Emission Color"])

# Emission strength driven by vein mask
math_em_str = nodes.new("ShaderNodeMath")
math_em_str.operation = 'MULTIPLY'
math_em_str.location = (260, -240)
math_em_str.inputs[1].default_value = 12.0
links.new(ramp_veins.outputs["Color"], math_em_str.inputs[0])
links.new(math_em_str.outputs["Value"], bsdf.inputs["Emission Strength"])

# 4. Crisp faceted Bump
bump = nodes.new("ShaderNodeBump")
bump.location = (260, 200)
bump.inputs["Strength"].default_value = 0.45
bump.inputs["Distance"].default_value = 0.04
links.new(ramp_facets.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
