import bpy

# Create or replace material
mat_name = "Amber_Honey_Resin"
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
output.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Transmission Weight"].default_value = 0.85
bsdf.inputs["Subsurface Weight"].default_value = 0.25
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.12)
bsdf.inputs["Subsurface Scale"].default_value = 0.05
bsdf.inputs["Coat Weight"].default_value = 0.5
bsdf.inputs["Coat Roughness"].default_value = 0.03

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-750, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-550, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Low-frequency Noise for internal amber/honey color variation
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-320, 150)
noise_color.inputs["Scale"].default_value = 2.5
noise_color.inputs["Detail"].default_value = 3.0
noise_color.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_color.inputs["Vector"])

ramp_color = nodes.new(type="ShaderNodeValToRGB")
ramp_color.location = (-80, 150)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.55, 0.18, 0.015, 1.0)  # Deep warm amber
ramp_color.color_ramp.elements[1].position = 0.78
ramp_color.color_ramp.elements[1].color = (0.95, 0.52, 0.06, 1.0)   # Golden honey
links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle micro-noise for surface roughness
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-320, -150)
noise_rough.inputs["Scale"].default_value = 18.0
noise_rough.inputs["Detail"].default_value = 2.0
links.new(mapping.outputs["Vector"], noise_rough.inputs["Vector"])

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-80, -150)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.07
map_rough.inputs["To Max"].default_value = 0.12
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
