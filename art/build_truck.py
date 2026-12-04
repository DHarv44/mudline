"""Builds the stadium truck as separate, named parts and exports it for the game.

Run inside Blender (workbench MCP: blender_run). +X is forward, +Z up, metres.

Naming is the contract with the game:
  body_root        everything that rides on the springs (body, cab, bed, bolt-on options)
  opt_<name>       bolt-on parts the game shows when the matching upgrade is fitted
  axle_f, axle_r   unsprung axles
  hub_fl ...       empties marking where each wheel sits
  tire_0..2, rim   one wheel's pieces at the origin; the game copies them to the four hubs
  shock            one shock, 1 m tall from its base; the game stretches it between axle and body
Materials named paint_* are the zones a player can repaint.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'models')
PREVIEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview')

WHEELBASE = 2.9
TRACK = 1.78
WHEEL_R = 0.52
WHEEL_W = 0.42
FRAME_Z = 0.62


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)
    MATS.clear()


MATS = {}


def mat(name, color, rough=0.6, metal=0.0, emit=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m
    return m


def materials():
    mat('paint_body', (0.75, 0.05, 0.04), 0.35, 0.1)
    mat('paint_accent', (0.92, 0.92, 0.9), 0.4, 0.1)
    mat('paint_frame', (0.06, 0.06, 0.07), 0.55, 0.3)
    mat('paint_wheel', (0.8, 0.8, 0.82), 0.3, 0.8)
    mat('glass', (0.04, 0.07, 0.12), 0.08, 0.2)
    mat('rubber', (0.025, 0.025, 0.028), 0.9)
    mat('chrome', (0.8, 0.8, 0.82), 0.15, 1.0)
    mat('dark', (0.03, 0.03, 0.035), 0.7)
    mat('shock', (0.95, 0.7, 0.05), 0.4, 0.3)
    mat('light_head', (1.0, 0.95, 0.8), 0.2, 0.0, 2.0)
    mat('light_tail', (0.9, 0.05, 0.03), 0.3, 0.0, 1.2)
    mat('bottle', (0.1, 0.35, 0.9), 0.3, 0.4)


def obj(name, bm, material, parent=None, loc=(0, 0, 0), bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.location = loc
    me.materials.append(MATS[material])
    bpy.context.scene.collection.objects.link(o)
    if bevel:
        mod = o.modifiers.new('bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
    if parent:
        o.parent = parent
    return o


def box(name, size, center, material, parent=None, bevel=0.03, taper=None):
    """A box by size and centre. `taper` (tx, ty) pulls the top face in, for cabs and hoods."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        if taper and v.co.z > 0:
            v.co.x *= taper[0]
            v.co.y *= taper[1]
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    return obj(name, bm, material, parent, center, bevel)


def cyl(name, radius, depth, center, material, parent=None, axis='Y', segments=28, bevel=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth)
    if axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 4, 'X'))
    elif axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 4, 'Y'))
    o = obj(name, bm, material, parent, center, bevel)
    if smooth:
        # Round the wall, keep the end caps flat.
        for p in o.data.polygons:
            n = p.normal
            along = abs(n.y) if axis == 'Y' else abs(n.x) if axis == 'X' else abs(n.z)
            p.use_smooth = along < 0.5
    return o


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    e.location = loc
    bpy.context.scene.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e


def join(name, parts, parent=None):
    """Merges several objects into one node, bevels baked in, keeping each piece's material."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = bmesh.new()
    mats = []
    for p in parts:
        ev = p.evaluated_get(dg)
        me = ev.to_mesh()
        m = p.data.materials[0]
        if m not in mats:
            mats.append(m)
        piece = bmesh.new()
        piece.from_mesh(me)
        bmesh.ops.transform(piece, matrix=p.matrix_world, verts=piece.verts)
        for f in piece.faces:
            f.material_index = mats.index(m)
        tmp = bpy.data.meshes.new('tmp')
        piece.to_mesh(tmp)
        piece.free()
        out.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        ev.to_mesh_clear()
    for p in parts:
        bpy.data.objects.remove(p, do_unlink=True)
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def build_body(root):
    # The body is modelled around the stadium truck's axles; other trucks stretch it to their own.
    half = 1.45
    parts = []
    # Frame rails and cross members.
    for y in (-0.42, 0.42):
        parts.append(box('rail', (4.5, 0.12, 0.16), (0, y, FRAME_Z), 'paint_frame', bevel=0.015))
    for x in (-1.9, -0.6, 0.7, 1.9):
        parts.append(box('cross', (0.1, 0.84, 0.1), (x, 0, FRAME_Z), 'paint_frame', bevel=0.01))
    frame = join('frame', parts, root)

    parts = []
    z0 = FRAME_Z + 0.1
    # Bed: floor, two sides, front wall, tailgate.
    parts.append(box('bedfloor', (1.9, 1.7, 0.08), (-1.3, 0, z0 + 0.04), 'dark', bevel=0.01))
    for y in (-0.84, 0.84):
        parts.append(box('bedside', (1.95, 0.1, 0.6), (-1.3, y, z0 + 0.3), 'paint_body'))
    parts.append(box('tailgate', (0.1, 1.78, 0.6), (-2.27, 0, z0 + 0.3), 'paint_body'))
    # Rear wheel arches flare out from the bed sides.
    for y in (-0.93, 0.93):
        parts.append(box('flare_r', (1.25, 0.12, 0.16), (-half, y, z0 + 0.52), 'paint_accent', bevel=0.04))
    # Cab: lower body, then the glasshouse tapering up to the roof.
    parts.append(box('cablow', (1.55, 1.78, 0.62), (0.42, 0, z0 + 0.31), 'paint_body'))
    parts.append(box('greenhouse', (1.36, 1.6, 0.56), (0.36, 0, z0 + 0.9), 'glass', bevel=0.05, taper=(0.72, 0.9)))
    parts.append(box('roof', (1.0, 1.46, 0.07), (0.34, 0, z0 + 1.2), 'paint_body', bevel=0.03))
    for y in (-0.72, 0.72):
        for x in (-0.3, 0.98):
            parts.append(box('pillar', (0.09, 0.07, 0.6), (x * 0.9 + 0.05, y * (0.98 if x > 0 else 1.0), z0 + 0.9), 'paint_body', bevel=0.02))
    # Door stripe.
    for y in (-0.895, 0.895):
        parts.append(box('stripe', (1.5, 0.012, 0.12), (0.42, y, z0 + 0.36), 'paint_accent', bevel=0))
    # Nose: hood, fenders, grille, lights, bumpers.
    parts.append(box('hood', (1.25, 1.62, 0.5), (1.8, 0, z0 + 0.27), 'paint_body', bevel=0.06, taper=(0.96, 0.92)))
    for y in (-0.93, 0.93):
        parts.append(box('flare_f', (1.25, 0.12, 0.16), (half, y, z0 + 0.5), 'paint_accent', bevel=0.04))
    parts.append(box('grille', (0.06, 1.2, 0.3), (2.43, 0, z0 + 0.28), 'dark', bevel=0.01))
    for y in (-0.62, 0.62):
        parts.append(box('headlight', (0.06, 0.26, 0.2), (2.44, y, z0 + 0.3), 'light_head', bevel=0.02))
        parts.append(box('taillight', (0.05, 0.16, 0.26), (-2.33, y * 1.25, z0 + 0.32), 'light_tail', bevel=0.02))
    parts.append(box('bumper_f', (0.18, 1.86, 0.2), (2.5, 0, FRAME_Z + 0.02), 'chrome', bevel=0.04))
    parts.append(box('bumper_r', (0.16, 1.86, 0.18), (-2.38, 0, FRAME_Z + 0.02), 'chrome', bevel=0.04))
    for y in (-0.98, 0.98):
        parts.append(box('mirror', (0.1, 0.16, 0.14), (1.0, y, z0 + 0.72), 'dark', bevel=0.02))
    join('body', parts, root)

    # Bolt-on options, each its own node so the game can show or hide it.
    bar = [box('lb', (0.12, 1.3, 0.1), (0.5, 0, z0 + 1.32), 'dark', bevel=0.02)]
    for i in range(5):
        bar.append(cyl('lamp', 0.09, 0.08, (0.57, -0.52 + i * 0.26, z0 + 1.32), 'light_head', axis='X', segments=14))
    join('opt_lightbar', bar, root)

    cage = []
    for x in (-0.55, -1.9):
        for y in (-0.7, 0.7):
            cage.append(cyl('leg', 0.045, 1.15, (x, y, z0 + 0.6), 'paint_frame', axis='Z', segments=10))
        cage.append(cyl('hoop', 0.045, 1.4, (x, 0, z0 + 1.17), 'paint_frame', axis='Y', segments=10))
    for y in (-0.7, 0.7):
        cage.append(cyl('runner', 0.045, 1.35, (-1.22, y, z0 + 1.17), 'paint_frame', axis='X', segments=10))
    join('opt_cage', cage, root)

    sn = [cyl('sn1', 0.06, 1.0, (1.12, 0.86, z0 + 0.95), 'dark', axis='Z', segments=10),
          box('sn2', (0.2, 0.14, 0.14), (1.12, 0.86, z0 + 1.48), 'dark', bevel=0.03),
          box('sn3', (0.3, 0.1, 0.1), (1.3, 0.86, z0 + 0.5), 'dark', bevel=0.02)]
    join('opt_snorkel', sn, root)

    bull = [cyl('b1', 0.05, 1.5, (2.64, 0, FRAME_Z + 0.42), 'paint_frame', axis='Y', segments=10),
            cyl('b2', 0.05, 1.5, (2.64, 0, FRAME_Z + 0.12), 'paint_frame', axis='Y', segments=10)]
    for y in (-0.5, 0.5):
        bull.append(cyl('b3', 0.05, 0.62, (2.64, y, FRAME_Z + 0.24), 'paint_frame', axis='Z', segments=10))
        bull.append(cyl('b4', 0.045, 0.2, (2.56, y, FRAME_Z + 0.05), 'paint_frame', axis='X', segments=10))
    join('opt_bullbar', bull, root)

    join('opt_scoop', [box('sc1', (0.6, 0.5, 0.16), (1.75, 0, z0 + 0.58), 'paint_body', bevel=0.04, taper=(0.85, 0.85)),
                       box('sc2', (0.04, 0.4, 0.09), (2.04, 0, z0 + 0.58), 'dark', bevel=0)], root)

    st = []
    for y in (-0.6, 0.6):
        st.append(cyl('stack', 0.07, 1.25, (-0.42, y, z0 + 0.95), 'chrome', axis='Z', segments=12))
        st.append(cyl('tip', 0.085, 0.16, (-0.42, y, z0 + 1.6), 'chrome', axis='Z', segments=12))
    join('opt_stacks', st, root)

    join('opt_skid', [box('skid', (1.3, 1.3, 0.05), (1.75, 0, FRAME_Z - 0.12), 'chrome', bevel=0.01)], root)

    bt = []
    for y in (-0.22, 0.22):
        bt.append(cyl('bottle', 0.13, 0.75, (-0.95, y, z0 + 0.24), 'bottle', axis='X', segments=14))
        bt.append(cyl('valve', 0.045, 0.14, (-0.52, y, z0 + 0.24), 'chrome', axis='X', segments=8))
    join('opt_bottles', bt, root)

    sp = [cyl('spare', WHEEL_R * 0.92, WHEEL_W * 0.9, (-1.75, 0, z0 + 0.3), 'rubber', axis='Z', segments=24),
          cyl('sprim', WHEEL_R * 0.5, WHEEL_W * 0.92, (-1.75, 0, z0 + 0.3), 'paint_wheel', axis='Z', segments=16)]
    join('opt_spare', sp, root)


def tire(name, lugs, lug_depth, lug_w):
    """A tyre at the origin with its axle along Y. Lugs are raised blocks staggered across the tread."""
    parts = [cyl('carcass', WHEEL_R - lug_depth, WHEEL_W, (0, 0, 0), 'rubber', segments=32, bevel=0.03)]
    for i in range(lugs):
        a = (i / lugs) * math.tau
        for side in (-1, 1):
            b = box('lug', (lug_w, WHEEL_W * 0.46, lug_depth * 2), (0, 0, 0), 'rubber', bevel=0.008)
            ang = a + (0.5 / lugs) * math.tau * (1 if side > 0 else 0)
            b.rotation_euler = (0, -ang, 0)
            b.location = (math.cos(ang) * (WHEEL_R - lug_depth), side * WHEEL_W * 0.25, math.sin(ang) * (WHEEL_R - lug_depth))
            parts.append(b)
    bpy.context.view_layer.update()
    return join(name, parts)


def build_wheels():
    tire('tire_0', 22, 0.035, 0.07)
    tire('tire_1', 16, 0.06, 0.11)
    tire('tire_2', 11, 0.09, 0.07)
    rim = [cyl('barrel', WHEEL_R * 0.6, WHEEL_W * 1.02, (0, 0, 0), 'paint_wheel', segments=24),
           cyl('face', WHEEL_R * 0.5, WHEEL_W * 0.86, (0, 0, 0), 'dark', segments=24),
           cyl('hub', WHEEL_R * 0.2, WHEEL_W * 1.08, (0, 0, 0), 'chrome', segments=12)]
    for i in range(6):
        a = (i / 6) * math.tau
        s = box('spoke', (WHEEL_R * 0.42, WHEEL_W * 1.04, 0.07), (0, 0, 0), 'paint_wheel', bevel=0.01)
        s.rotation_euler = (0, -a, 0)
        s.location = (math.cos(a) * WHEEL_R * 0.34, 0, math.sin(a) * WHEEL_R * 0.34)
        rim.append(s)
    bpy.context.view_layer.update()
    join('rim', rim)


def build_running_gear():
    half = WHEELBASE / 2
    for name, x in (('axle_f', half), ('axle_r', -half)):
        parts = [cyl('tube', 0.07, TRACK - WHEEL_W, (0, 0, 0), 'paint_frame', segments=12),
                 cyl('diff', 0.19, 0.3, (0, 0.1, 0), 'paint_frame', segments=14)]
        a = join(name, parts)
        a.location = (x, 0, WHEEL_R)
    for name, x, y in (('hub_fl', half, TRACK / 2), ('hub_fr', half, -TRACK / 2), ('hub_rl', -half, TRACK / 2), ('hub_rr', -half, -TRACK / 2)):
        empty(name, (x, y, WHEEL_R))
    # One shock: a body and a thinner rod, standing 1 m tall on its base.
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.07, radius2=0.07, depth=0.6)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.7))
    body = obj('shockbody', bm, 'shock', smooth=True)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.035, radius2=0.035, depth=0.5)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.25))
    rod = obj('shockrod', bm, 'chrome', smooth=True)
    join('shock', [body, rod])


def preview(tag):
    """Renders a quick three-quarter view with the options on, for checking the model by eye."""
    os.makedirs(PREVIEW, exist_ok=True)
    scene = bpy.context.scene
    # Stand the wheels up on the hubs so the picture shows a whole truck.
    extras = []
    for hub in ('hub_fl', 'hub_fr', 'hub_rl', 'hub_rr'):
        for part in ('tire_1', 'rim'):
            c = bpy.data.objects[part].copy()
            c.location = bpy.data.objects[hub].location
            scene.collection.objects.link(c)
            extras.append(c)
    for part in ('tire_0', 'tire_1', 'tire_2', 'rim', 'shock'):
        bpy.data.objects[part].hide_render = True
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 60
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(sun)
    ground = box('ground', (30, 30, 0.02), (0, 0, -0.01), 'paint_accent', bevel=0)
    world = bpy.data.worlds.new('w')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.55, 0.62, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    scene.world = world
    for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            pass
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 620
    for i, (pos, look) in enumerate((((7.5, -6.5, 4.2), (0, 0, 0.9)), ((-7, 5.5, 3.2), (0, 0, 0.9)), ((0.01, -0.01, 13), (0, 0, 0)))):
        cam.location = pos
        d = Vector(look) - Vector(pos)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        path = os.path.join(PREVIEW, f'{tag}_{i}.png')
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print('IMAGE: ' + path)
    for o in extras + [cam, sun, ground]:
        bpy.data.objects.remove(o, do_unlink=True)
    for part in ('tire_0', 'tire_1', 'tire_2', 'rim', 'shock'):
        bpy.data.objects[part].hide_render = False


# name: wheelbase, track width, wheel radius, wheel width
TRUCKS = {
    'stadium': (2.9, 1.78, 0.52, 0.42),
    'prerunner': (3.1, 1.9, 0.57, 0.44),
    'trophy': (3.35, 2.14, 0.64, 0.5),
}


def build(name, shot):
    global WHEELBASE, TRACK, WHEEL_R, WHEEL_W
    WHEELBASE, TRACK, WHEEL_R, WHEEL_W = TRUCKS[name]
    reset()
    materials()
    root = empty('body_root', (0, 0, 0))
    build_body(root)
    # Stretch the body to this truck's axles and sit it on its bigger wheels.
    root.scale = (WHEELBASE / 2.9, TRACK / 1.78, 1)
    root.location = (0, 0, WHEEL_R - 0.52)
    build_wheels()
    build_running_gear()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True)
    print('exported', path, os.path.getsize(path))
    if shot:
        preview(name)


if __name__ == '__main__':
    for i, truck in enumerate(TRUCKS):
        build(truck, i == len(TRUCKS) - 1)
