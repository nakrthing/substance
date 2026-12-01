import bpy

# Create or reuse material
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
bsdf.location = (250, 0)

# Resin dielectric & optical properties
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Transmission Weight"].default_value = 0.85
bsdf.inputs["Subsurface Weight"].default_value = 0.42
bsdf.inputs["Subsurface Scale"].default_value = 0.14
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.48, 0.14)
bsdf.inputs["Coat Weight"].default_value = 0.75
bsdf.inputs["Coat Roughness"].default_value = 0.02
bsdf.inputs["Coat IOR"].default_value = 1.54

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-750, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-550, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Low-frequency noise for internal honey-amber variation
noise_macro = nodes.new(type="ShaderNodeTexNoise")
noise_macro.location = (-320, 150)
noise_macro.inputs["Scale"].default_value = 3.0
noise_macro.inputs["Detail"].default_value = 4.0
noise_macro.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_macro.inputs["Vector"])

# ColorRamp for warm amber honey tones
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-60, 220)
color_ramp.color_ramp.elements[0].position = 0.25
color_ramp.color_ramp.elements[0].color = (0.58, 0.18, 0.015, 1.0)  # Deep warm amber
color_ramp.color_ramp.elements[1].position = 0.78
color_ramp.color_ramp.elements[1].color = (0.96, 0.56, 0.06, 1.0)  # Golden honey
links.new(noise_macro.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle roughness variation for glossy polish
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-60, -20)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.025
rough_map.inputs["To Max"].default_value = 0.075
links.new(noise_macro.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Micro-bump for subtle organic resin surface
noise_micro = nodes.new(type="ShaderNodeTexNoise")
noise_micro.location = (-320, -220)
noise_micro.inputs["Scale"].default_value = 32.0
noise_micro.inputs["Detail"].default_value = 3.0
noise_micro.inputs["Roughness"].default_value = 0.5
links.new(mapping.outputs["Vector"], noise_micro.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-40, -240)
bump.inputs["Strength"].default_value = 0.012
bump.inputs["Distance"].default_value = 0.01
links.new(noise_micro.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
