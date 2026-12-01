import bpy

mat_name = "AlienObsidianGeode"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (950, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Base Color"].default_value = (0.008, 0.010, 0.014, 1.0)
bsdf.inputs["IOR"].default_value = 1.56
bsdf.inputs["Coat Weight"].default_value = 0.8
bsdf.inputs["Coat Roughness"].default_value = 0.02
bsdf.inputs["Coat IOR"].default_value = 1.62
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1050, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-850, 0)
mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Sharp Crystalline Facets (Voronoi Distance to Edge)
voronoi_facets = nodes.new("ShaderNodeTexVoronoi")
voronoi_facets.location = (-450, 240)
voronoi_facets.feature = "DISTANCE_TO_EDGE"
voronoi_facets.inputs["Scale"].default_value = 3.2
voronoi_facets.inputs["Randomness"].default_value = 0.85
links.new(mapping.outputs["Vector"], voronoi_facets.inputs["Vector"])

# Crisp Facet Bump
facet_ramp = nodes.new("ShaderNodeValToRGB")
facet_ramp.location = (-200, 240)
facet_ramp.color_ramp.elements[0].position = 0.0
facet_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
facet_ramp.color_ramp.elements[1].position = 0.05
facet_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi_facets.outputs["Distance"], facet_ramp.inputs["Fac"])

bump = nodes.new("ShaderNodeBump")
bump.location = (280, -200)
bump.inputs["Strength"].default_value = 0.75
bump.inputs["Distance"].default_value = 0.04
links.new(facet_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Noise-distorted Voronoi for Bioluminescent Veins
noise_vein = nodes.new("ShaderNodeTexNoise")
noise_vein.location = (-600, -180)
noise_vein.inputs["Scale"].default_value = 4.2
noise_vein.inputs["Detail"].default_value = 6.0
noise_vein.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_vein.inputs["Vector"])

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.location = (-380, -140)
mix_vec.data_type = "VECTOR"
mix_vec.inputs["Factor"].default_value = 0.14
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_vein.outputs["Color"], mix_vec.inputs["B"])

voronoi_veins = nodes.new("ShaderNodeTexVoronoi")
voronoi_veins.location = (-180, -140)
voronoi_veins.feature = "DISTANCE_TO_EDGE"
voronoi_veins.inputs["Scale"].default_value = 2.8
voronoi_veins.inputs["Randomness"].default_value = 0.95
links.new(mix_vec.outputs["Result"], voronoi_veins.inputs["Vector"])

# Very tight ColorRamp for thin glowing cracks
vein_ramp = nodes.new("ShaderNodeValToRGB")
vein_ramp.location = (20, -20)
vein_ramp.color_ramp.elements[0].position = 0.0
vein_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
vein_ramp.color_ramp.elements[1].position = 0.018
vein_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi_veins.outputs["Distance"], vein_ramp.inputs["Fac"])

# Modulate vein intensity with Noise so cracks pulse non-uniformly
pulse_ramp = nodes.new("ShaderNodeValToRGB")
pulse_ramp.location = (20, -240)
pulse_ramp.color_ramp.elements[0].position = 0.35
pulse_ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.05, 1.0)
pulse_ramp.color_ramp.elements[1].position = 0.72
pulse_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_vein.outputs["Fac"], pulse_ramp.inputs["Fac"])

vein_mod = nodes.new("ShaderNodeMath")
vein_mod.location = (240, -60)
vein_mod.operation = "MULTIPLY"
links.new(vein_ramp.outputs["Color"], vein_mod.inputs[0])
links.new(pulse_ramp.outputs["Color"], vein_mod.inputs[1])

# Roughness variation: mirror-dark facets (0.025), slightly rougher cracks (0.25)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (350, 140)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.025
rough_map.inputs["To Max"].default_value = 0.25
links.new(vein_ramp.outputs["Color"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Emission Color (bioluminescent teal) & Strength
bsdf.inputs["Emission Color"].default_value = (0.02, 0.95, 0.82, 1.0)

emit_mult = nodes.new("ShaderNodeMath")
emit_mult.location = (400, -40)
emit_mult.operation = "MULTIPLY"
emit_mult.inputs[1].default_value = 14.0
links.new(vein_mod.outputs["Value"], emit_mult.inputs[0])
links.new(emit_mult.outputs["Value"], bsdf.inputs["Emission Strength"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
