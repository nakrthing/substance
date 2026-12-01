import bpy

# Create or get material
mat_name = "AmberHoneyResin"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Transmission Weight"].default_value = 0.95
bsdf.inputs["Subsurface Weight"].default_value = 0.45
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.15)
bsdf.inputs["Subsurface Scale"].default_value = 0.12
bsdf.inputs["Coat Weight"].default_value = 0.40
bsdf.inputs["Coat Roughness"].default_value = 0.015

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate (Object)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# Base Color Variation: 3D Noise + ColorRamp (brighter, warmer honey-amber)
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-450, 200)
noise_color.noise_dimensions = '3D'
noise_color.inputs["Scale"].default_value = 3.5
noise_color.inputs["Detail"].default_value = 4.0
noise_color.inputs["Roughness"].default_value = 0.55

ramp = nodes.new(type="ShaderNodeValToRGB")
ramp.location = (-200, 200)
ramp.color_ramp.elements[0].position = 0.25
ramp.color_ramp.elements[0].color = (0.72, 0.28, 0.03, 1.0)   # Warm amber
ramp.color_ramp.elements[1].position = 0.78
ramp.color_ramp.elements[1].color = (1.0, 0.62, 0.10, 1.0)    # Bright golden honey

links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])
links.new(noise_color.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle Roughness Variation (0.03 - 0.06)
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-450, -80)
noise_rough.noise_dimensions = '3D'
noise_rough.inputs["Scale"].default_value = 12.0
noise_rough.inputs["Detail"].default_value = 5.0

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-200, -80)
map_rough.inputs["From Min"].default_value = 0.3
map_rough.inputs["From Max"].default_value = 0.7
map_rough.inputs["To Min"].default_value = 0.03
map_rough.inputs["To Max"].default_value = 0.06

links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Fine Polish Bump
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-450, -320)
noise_bump.noise_dimensions = '3D'
noise_bump.inputs["Scale"].default_value = 28.0
noise_bump.inputs["Detail"].default_value = 6.0

bump = nodes.new(type="ShaderNodeBump")
bump.location = (0, -320)
bump.inputs["Strength"].default_value = 0.02
bump.inputs["Distance"].default_value = 0.005

links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
