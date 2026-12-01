import bpy
import math

def create_wet_terracotta_material():
    mat = bpy.data.materials.new(name="WetTerracottaTiles")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    # Output & Principled BSDF
    output = nodes.new(type='ShaderNodeOutputMaterial')
    output.location = (900, 0)

    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (600, 0)
    bsdf.inputs['Coat Roughness'].default_value = 0.05
    bsdf.inputs['IOR'].default_value = 1.52
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

    # Texture Coordinates
    tex_coord = nodes.new(type='ShaderNodeTexCoord')
    tex_coord.location = (-1000, 0)

    # Curved tile distortion for Brick Texture
    sep_xyz = nodes.new(type='ShaderNodeSeparateXYZ')
    sep_xyz.location = (-800, 200)
    links.new(tex_coord.outputs['Object'], sep_xyz.inputs['Vector'])

    math_freq = nodes.new(type='ShaderNodeMath')
    math_freq.operation = 'MULTIPLY'
    math_freq.location = (-620, 260)
    math_freq.inputs[1].default_value = 18.0
    links.new(sep_xyz.outputs['X'], math_freq.inputs[0])

    math_sin = nodes.new(type='ShaderNodeMath')
    math_sin.operation = 'SINE'
    math_sin.location = (-460, 260)
    links.new(math_freq.outputs['Value'], math_sin.inputs[0])

    math_amp = nodes.new(type='ShaderNodeMath')
    math_amp.operation = 'MULTIPLY'
    math_amp.location = (-300, 260)
    math_amp.inputs[1].default_value = 0.04
    links.new(math_sin.outputs['Value'], math_amp.inputs[0])

    math_add_y = nodes.new(type='ShaderNodeMath')
    math_add_y.operation = 'ADD'
    math_add_y.location = (-140, 200)
    links.new(sep_xyz.outputs['Y'], math_add_y.inputs[0])
    links.new(math_amp.outputs['Value'], math_add_y.inputs[1])

    comb_xyz = nodes.new(type='ShaderNodeCombineXYZ')
    comb_xyz.location = (20, 200)
    links.new(sep_xyz.outputs['X'], comb_xyz.inputs['X'])
    links.new(math_add_y.outputs['Value'], comb_xyz.inputs['Y'])
    links.new(sep_xyz.outputs['Z'], comb_xyz.inputs['Z'])

    # Brick Texture for tile rows
    brick = nodes.new(type='ShaderNodeTexBrick')
    brick.location = (200, 300)
    brick.offset = 0.5
    brick.squash = 1.0
    brick.inputs['Scale'].default_value = 6.0
    brick.inputs['Mortar Size'].default_value = 0.025
    brick.inputs['Mortar Smooth'].default_value = 0.35
    brick.inputs['Brick Width'].default_value = 0.45
    brick.inputs['Row Height'].default_value = 0.25
    brick.inputs['Color1'].default_value = (0.7, 0.22, 0.08, 1.0)
    brick.inputs['Color2'].default_value = (0.48, 0.14, 0.05, 1.0)
    brick.inputs['Mortar'].default_value = (0.08, 0.04, 0.02, 1.0)
    links.new(comb_xyz.outputs['Vector'], brick.inputs['Vector'])

    # Clay color variation noise
    clay_noise = nodes.new(type='ShaderNodeTexNoise')
    clay_noise.location = (-300, 500)
    clay_noise.inputs['Scale'].default_value = 12.0
    clay_noise.inputs['Detail'].default_value = 8.0
    clay_noise.inputs['Roughness'].default_value = 0.65
    links.new(tex_coord.outputs['Object'], clay_noise.inputs['Vector'])

    clay_ramp = nodes.new(type='ShaderNodeValToRGB')
    clay_ramp.location = (-80, 500)
    clay_ramp.color_ramp.elements[0].position = 0.25
    clay_ramp.color_ramp.elements[0].color = (0.42, 0.11, 0.04, 1.0)
    elem_mid = clay_ramp.color_ramp.elements.new(0.55)
    elem_mid.color = (0.65, 0.20, 0.07, 1.0)
    clay_ramp.color_ramp.elements[2].position = 0.85
    clay_ramp.color_ramp.elements[2].color = (0.78, 0.30, 0.11, 1.0)
    links.new(clay_noise.outputs['Fac'], clay_ramp.inputs['Fac'])

    # Mix brick color variation with clay noise
    mix_clay = nodes.new(type='ShaderNodeMix')
    mix_clay.data_type = 'RGBA'
    mix_clay.blend_type = 'MULTIPLY'
    mix_clay.location = (200, 520)
    mix_clay.inputs['Factor'].default_value = 0.45
    links.new(clay_ramp.outputs['Color'], mix_clay.inputs[6])
    links.new(brick.outputs['Color'], mix_clay.inputs[7])

    # Ambient Occlusion for dark damp grime under overlaps
    ao = nodes.new(type='ShaderNodeAmbientOcclusion')
    ao.location = (-80, 720)
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.35

    ao_ramp = nodes.new(type='ShaderNodeValToRGB')
    ao_ramp.location = (120, 720)
    ao_ramp.color_ramp.elements[0].position = 0.25
    ao_ramp.color_ramp.elements[0].color = (0.12, 0.06, 0.03, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.85
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ao.outputs['AO'], ao_ramp.inputs['Fac'])

    mix_ao = nodes.new(type='ShaderNodeMix')
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.location = (380, 520)
    mix_ao.inputs['Factor'].default_value = 0.9
    links.new(mix_clay.outputs[2], mix_ao.inputs[6])
    links.new(ao_ramp.outputs['Color'], mix_ao.inputs[7])
    links.new(mix_ao.outputs[2], bsdf.inputs['Base Color'])

    # Stretched Noise for wet raindrop streaks
    streak_map = nodes.new(type='ShaderNodeMapping')
    streak_map.location = (-780, -150)
    streak_map.inputs['Scale'].default_value = (16.0, 16.0, 2.2)
    links.new(tex_coord.outputs['Object'], streak_map.inputs['Vector'])

    streak_noise = nodes.new(type='ShaderNodeTexNoise')
    streak_noise.location = (-560, -150)
    streak_noise.inputs['Scale'].default_value = 3.5
    streak_noise.inputs['Detail'].default_value = 6.0
    streak_noise.inputs['Roughness'].default_value = 0.55
    links.new(streak_map.outputs['Vector'], streak_noise.inputs['Vector'])

    streak_ramp = nodes.new(type='ShaderNodeValToRGB')
    streak_ramp.location = (-340, -150)
    streak_ramp.color_ramp.elements[0].position = 0.38
    streak_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    streak_ramp.color_ramp.elements[1].position = 0.62
    streak_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(streak_noise.outputs['Fac'], streak_ramp.inputs['Fac'])

    # Roughness from wet streaks (low roughness on streaks)
    rough_map = nodes.new(type='ShaderNodeMapRange')
    rough_map.location = (200, -100)
    rough_map.inputs['From Min'].default_value = 0.0
    rough_map.inputs['From Max'].default_value = 1.0
    rough_map.inputs['To Min'].default_value = 0.38
    rough_map.inputs['To Max'].default_value = 0.06
    links.new(streak_ramp.outputs['Color'], rough_map.inputs['Value'])
    links.new(rough_map.outputs['Result'], bsdf.inputs['Roughness'])

    # Coat Weight from wet streaks
    coat_map = nodes.new(type='ShaderNodeMapRange')
    coat_map.location = (200, -320)
    coat_map.inputs['From Min'].default_value = 0.0
    coat_map.inputs['From Max'].default_value = 1.0
    coat_map.inputs['To Min'].default_value = 0.35
    coat_map.inputs['To Max'].default_value = 1.0
    links.new(streak_ramp.outputs['Color'], coat_map.inputs['Value'])
    links.new(coat_map.outputs['Result'], bsdf.inputs['Coat Weight'])

    # Weathered clay Bump + tile overlap bump
    bump_math = nodes.new(type='ShaderNodeMath')
    bump_math.operation = 'ADD'
    bump_math.location = (200, -520)
    links.new(brick.outputs['Fac'], bump_math.inputs[0])

    bump_scale = nodes.new(type='ShaderNodeMath')
    bump_scale.operation = 'MULTIPLY'
    bump_scale.location = (0, -560)
    bump_scale.inputs[1].default_value = 0.35
    links.new(clay_noise.outputs['Fac'], bump_scale.inputs[0])
    links.new(bump_scale.outputs['Value'], bump_math.inputs[1])

    bump = nodes.new(type='ShaderNodeBump')
    bump.location = (400, -520)
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.02
    links.new(bump_math.outputs['Value'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    # Assign material to ShaderBall
    obj = bpy.data.objects.get('ShaderBall')
    if obj is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)

create_wet_terracotta_material()
