import bpy

# Clear existing materials or create new one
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

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (1000, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (650, 0)
bsdf.inputs["Base Color"].default_value = (0.008, 0.010, 0.015, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.55
bsdf.inputs["Coat Weight"].default_value = 0.35
bsdf.inputs["Coat Roughness"].default_value = 0.03
bsdf.inputs["Coat IOR"].default_value = 1.6
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (2.2, 2.2, 2.2)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Crisp crystalline Voronoi (Distance to Edge) for facets & bump
voronoi_facets = nodes.new("ShaderNodeTexVoronoi")
voronoi_facets.location = (-500, 260)
voronoi_facets.feature = 'DISTANCE_TO_EDGE'
voronoi_facets.inputs["Scale"].default_value = 3.5
voronoi_facets.inputs["Randomness"].default_value = 0.85
links.new(mapping.outputs["Vector"], voronoi_facets.inputs["Vector"])

# Sharpen faceted bump profile
facet_ramp = nodes.new("ShaderNodeValToRGB")
facet_ramp.location = (-200, 260)
facet_ramp.color_ramp.elements[0].position = 0.0
facet_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
facet_ramp.color_ramp.elements[1].position = 0.22
facet_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi_facets.outputs["Distance"], facet_ramp.inputs["Fac"])

# 2. Noise-distorted vector for glowing energy veins
noise_distort = nodes.new("ShaderNodeTexNoise")
noise_distort.location = (-550, -120)
noise_distort.inputs["Scale"].default_value = 4.5
noise_distort.inputs["Detail"].default_value = 6.0
noise_distort.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

vec_mix = nodes.new("ShaderNodeMix")
vec_mix.location = (-320, -80)
vec_mix.data_type = 'VECTOR'
vec_mix.inputs["Factor"].default_value = 0.12
links.new(mapping.outputs["Vector"], vec_mix.inputs["A"])
links.new(noise_distort.outputs["Color"], vec_mix.inputs["B"])

voronoi_veins = nodes.new("ShaderNodeTexVoronoi")
voronoi_veins.location = (-120, -120)
voronoi_veins.feature = 'DISTANCE_TO_EDGE'
voronoi_veins.inputs["Scale"].default_value = 3.5
voronoi_veins.inputs["Randomness"].default_value = 0.85
links.new(vec_mix.outputs["Result"], voronoi_veins.inputs["Vector"])

# Isolate very thin crack mask from distorted Voronoi
crack_ramp = nodes.new("ShaderNodeValToRGB")
crack_ramp.location = (80, -120)
crack_ramp.color_ramp.elements[0].position = 0.0
crack_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
crack_ramp.color_ramp.elements[1].position = 0.018
crack_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi_veins.outputs["Distance"], crack_ramp.inputs["Fac"])

# 3. Pulsing intensity & color variation for bioluminescent veins
pulse_noise = nodes.new("ShaderNodeTexNoise")
pulse_noise.location = (-120, -340)
pulse_noise.inputs["Scale"].default_value = 2.8
pulse_noise.inputs["Detail"].default_value = 4.0
pulse_noise.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], pulse_noise.inputs["Vector"])

pulse_map = nodes.new("ShaderNodeMapRange")
pulse_map.location = (80, -340)
pulse_map.inputs["From Min"].default_value = 0.3
pulse_map.inputs["From Max"].default_value = 0.75
pulse_map.inputs["To Min"].default_value = 0.25
pulse_map.inputs["To Max"].default_value = 1.25
links.new(pulse_noise.outputs["Fac"], pulse_map.inputs["Value"])

emit_color_ramp = nodes.new("ShaderNodeValToRGB")
emit_color_ramp.location = (300, -480)
emit_color_ramp.color_ramp.elements[0].position = 0.3
emit_color_ramp.color_ramp.elements[0].color = (0.0, 0.38, 0.68, 1.0)
emit_color_ramp.color_ramp.elements[1].position = 0.72
emit_color_ramp.color_ramp.elements[1].color = (0.06, 1.0, 0.84, 1.0)
links.new(pulse_noise.outputs["Fac"], emit_color_ramp.inputs["Fac"])
links.new(emit_color_ramp.outputs["Color"], bsdf.inputs["Emission Color"])

# Roughness: smooth mirror-dark facets (0.04), rougher in cracks (0.35)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (400, 60)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.04
rough_map.inputs["To Max"].default_value = 0.35
links.new(crack_ramp.outputs["Color"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Fresnel rim sheen + bioluminescent teal emission
fresnel = nodes.new("ShaderNodeFresnel")
fresnel.location = (180, -580)
fresnel.inputs["IOR"].default_value = 1.55

fresnel_pow = nodes.new("ShaderNodeMath")
fresnel_pow.location = (340, -580)
fresnel_pow.operation = 'POWER'
fresnel_pow.inputs[1].default_value = 3.2
links.new(fresnel.outputs["Fac"], fresnel_pow.inputs[0])

# Emission strength: pulsing veins (18.0 * pulse) + subtle Fresnel rim (0.5)
vein_pulse = nodes.new("ShaderNodeMath")
vein_pulse.location = (280, -200)
vein_pulse.operation = 'MULTIPLY'
links.new(crack_ramp.outputs["Color"], vein_pulse.inputs[0])
links.new(pulse_map.outputs["Result"], vein_pulse.inputs[1])

vein_strength = nodes.new("ShaderNodeMath")
vein_strength.location = (440, -200)
vein_strength.operation = 'MULTIPLY'
vein_strength.inputs[1].default_value = 18.0
links.new(vein_pulse.outputs["Value"], vein_strength.inputs[0])

rim_strength = nodes.new("ShaderNodeMath")
rim_strength.location = (480, -580)
rim_strength.operation = 'MULTIPLY'
rim_strength.inputs[1].default_value = 0.5
links.new(fresnel_pow.outputs["Value"], rim_strength.inputs[0])

total_emit = nodes.new("ShaderNodeMath")
total_emit.location = (560, -260)
total_emit.operation = 'ADD'
links.new(vein_strength.outputs["Value"], total_emit.inputs[0])
links.new(rim_strength.outputs["Value"], total_emit.inputs[1])
links.new(total_emit.outputs["Value"], bsdf.inputs["Emission Strength"])

# Crisp faceted Bump
bump = nodes.new("ShaderNodeBump")
bump.location = (400, 240)
bump.inputs["Strength"].default_value = 0.9
bump.inputs["Distance"].default_value = 0.04
links.new(facet_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
