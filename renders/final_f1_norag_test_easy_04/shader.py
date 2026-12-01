import bpy

# Create or replace material
mat_name = "CobaltBlueEnamel"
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

# Output node
out = nodes.new(type="ShaderNodeOutputMaterial")
out.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Base Color"].default_value = (0.008, 0.035, 0.26, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.02
bsdf.inputs["Coat IOR"].default_value = 1.5

# Texture Coordinates (Object)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-550, 0)

# Subtle Noise Texture for micro-variation
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-320, 0)
noise.inputs["Scale"].default_value = 18.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.55

# Map Range for subtle base roughness variation (0.10 to 0.16)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-50, 80)
rough_map.inputs["From Min"].default_value = 0.3
rough_map.inputs["From Max"].default_value = 0.7
rough_map.inputs["To Min"].default_value = 0.10
rough_map.inputs["To Max"].default_value = 0.16

# Subtle micro-bump for the underlying enamel layer
bump = nodes.new(type="ShaderNodeBump")
bump.location = (-50, -140)
bump.inputs["Strength"].default_value = 0.015
bump.inputs["Distance"].default_value = 0.005

# Links
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
