import bpy

mat = bpy.data.materials.new(name="CobaltBlueEnamel")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (300, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (0, 0)

# Deep cobalt blue base color
bsdf.inputs["Base Color"].default_value = (0.012, 0.045, 0.35, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.12
bsdf.inputs["IOR"].default_value = 1.52

# Clear glossy coat layer with very low coat roughness
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.015
bsdf.inputs["Coat IOR"].default_value = 1.5

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) > 0:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
