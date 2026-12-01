import bpy

# Create or reuse material
mat_name = "Nero_Marquina_Marble"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Coat Weight"].default_value = 0.25
bsdf.inputs["Coat Roughness"].default_value = 0.03
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise Texture for organic lightning-vein distortion
noise_distort = nodes.new(type="ShaderNodeTexNoise")
noise_distort.location = (-400, -180)
noise_distort.inputs["Scale"].default_value = 4.5
noise_distort.inputs["Detail"].default_value = 10.0
noise_distort.inputs["Roughness"].default_value = 0.65
noise_distort.inputs["Distortion"].default_value = 0.4
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

# Mix Vector to distort coordinates
mix_vec = nodes.new(type="ShaderNodeMix")
mix_vec.data_type = 'VECTOR'
mix_vec.location = (-200, 0)
mix_vec.inputs["Factor"].default_value = 0.35
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_distort.outputs["Color"], mix_vec.inputs["B"])

# Wave Texture for primary lightning veins
wave = nodes.new(type="ShaderNodeTexWave")
wave.location = (0, 100)
wave.wave_type = 'BANDS'
wave.bands_direction = 'DIAGONAL'
wave.wave_profile = 'SAW'
wave.inputs["Scale"].default_value = 2.2
wave.inputs["Distortion"].default_value = 7.5
wave.inputs["Detail"].default_value = 8.0
wave.inputs["Detail Scale"].default_value = 2.2
wave.inputs["Detail Roughness"].default_value = 0.6
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# ColorRamp for crisp golden-white veins on deep charcoal-black base
ramp = nodes.new(type="ShaderNodeValToRGB")
ramp.location = (260, 180)
cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = (0.012, 0.012, 0.015, 1.0)
cr.elements[1].position = 0.88
cr.elements[1].color = (0.015, 0.015, 0.018, 1.0)

e2 = cr.elements.new(0.925)
e2.color = (0.76, 0.54, 0.20, 1.0)

e3 = cr.elements.new(0.965)
e3.color = (0.96, 0.90, 0.76, 1.0)

e4 = cr.elements.new(0.995)
e4.color = (1.0, 0.98, 0.92, 1.0)

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Glossy Roughness variation (0.05 - 0.12)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (260, -80)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.05
rough_map.inputs["To Max"].default_value = 0.12
links.new(noise_distort.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle micro-surface Bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (320, -280)
bump.inputs["Strength"].default_value = 0.035
bump.inputs["Distance"].default_value = 0.004
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
