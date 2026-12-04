"""Builds the dirt bike, the quad and the buggy, to the same part names as the trucks.

Run inside Blender (workbench MCP: blender_run). Shares its helpers with build_truck.py.
A two-wheeler has hub_f and hub_r and no axles or shock; the game handles both layouts.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Vector

import build_truck as K

box, cyl, join, empty = K.box, K.cyl, K.join, K.empty


def bar(a, b, radius, material, segments=10):
    """A round tube from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=d.length)
    o = K.obj('bar', bm, material, loc=(a + b) / 2)
    for p in o.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.5
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o


def ball(center, radius, material):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=radius)
    o = K.obj('ball', bm, material, loc=center)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def wheels(radius, width, lug):
    """Three tyre patterns and a rim at the origin, sized for this vehicle."""
    K.WHEEL_R, K.WHEEL_W = radius, width
    K.tire('tire_0', 20, 0.03 * lug, 0.06 * lug)
    K.tire('tire_1', 15, 0.05 * lug, 0.09 * lug)
    K.tire('tire_2', 10, 0.075 * lug, 0.06 * lug)
    rim = [cyl('barrel', radius * 0.62, width * 1.02, (0, 0, 0), 'paint_wheel', segments=20),
           cyl('face', radius * 0.5, width * 0.8, (0, 0, 0), 'dark', segments=20),
           cyl('hub', radius * 0.16, width * 1.3, (0, 0, 0), 'chrome', segments=10)]
    join('rim', rim)


def rider(root, hip, bars, peg_y, lean=0.0):
    """A seated rider: jersey in the body paint, helmet in the accent paint. Hands reach the bars at `bars`."""
    hx, hz = hip
    sh = (hx + 0.28 + lean, hz + 0.5)
    parts = [bar((hx, 0, hz), (sh[0], 0, sh[1]), 0.15, 'paint_body', 12),
             ball((sh[0] + 0.08, 0, sh[1] + 0.2), 0.15, 'paint_accent'),
             box('visor', (0.06, 0.2, 0.08), (sh[0] + 0.21, 0, sh[1] + 0.2), 'glass', bevel=0.02),
             box('peak', (0.16, 0.2, 0.03), (sh[0] + 0.2, 0, sh[1] + 0.3), 'paint_accent', bevel=0.01)]
    for y in (-1, 1):
        knee = (hx + 0.34, y * (peg_y + 0.02), hz - 0.08)
        parts.append(bar((hx, y * 0.1, hz), knee, 0.08, 'dark'))
        parts.append(bar(knee, (hx + 0.2, y * peg_y, hz - 0.5), 0.07, 'dark'))
        parts.append(box('boot', (0.24, 0.1, 0.1), (hx + 0.25, y * peg_y, hz - 0.54), 'dark', bevel=0.02))
        elbow = (sh[0] + 0.12, y * 0.3, sh[1] - 0.2)
        parts.append(bar((sh[0], y * 0.17, sh[1] - 0.04), elbow, 0.055, 'paint_body'))
        parts.append(bar(elbow, (bars[0], y * bars[1], bars[2]), 0.05, 'paint_body'))
    join('rider', parts, root)


def build_bike():
    K.reset()
    K.materials()
    R, W, half = 0.34, 0.12, 0.74
    root = empty('body_root', (0, 0, 0))
    head = (0.48, 0, 1.02)
    seat = (-0.25, 0, 0.84)
    f = [bar(head, seat, 0.035, 'paint_frame'),
         bar(head, (0.2, 0, 0.36), 0.035, 'paint_frame'),
         bar((0.2, 0, 0.36), (-0.12, 0, 0.36), 0.035, 'paint_frame'),
         bar((-0.12, 0, 0.36), seat, 0.035, 'paint_frame'),
         bar(seat, (-0.62, 0, 0.9), 0.03, 'paint_frame')]
    for y in (-0.06, 0.06):
        f.append(bar((-0.08, y, 0.42), (-half, y, R), 0.035, 'paint_frame'))
        f.append(bar((head[0] + 0.02, y * 1.4, head[2] + 0.06), (half, y * 1.4, R), 0.032, 'chrome'))
    f.append(bar((-0.3, 0, 0.44), (-0.22, 0, 0.8), 0.045, 'shock'))
    join('frame', f, root)

    b = [box('engine', (0.34, 0.2, 0.3), (0.04, 0, 0.5), 'dark', bevel=0.04),
         cyl('case', 0.11, 0.24, (-0.02, 0, 0.42), 'chrome', segments=14),
         box('tank', (0.44, 0.26, 0.2), (0.2, 0, 0.9), 'paint_body', bevel=0.06, taper=(0.8, 0.8)),
         box('seat', (0.6, 0.2, 0.08), (-0.26, 0, 0.92), 'dark', bevel=0.03),
         box('fender_r', (0.46, 0.16, 0.05), (-0.62, 0, 0.9), 'paint_body', bevel=0.02),
         box('fender_f', (0.5, 0.15, 0.045), (0.74, 0, 0.74), 'paint_body', bevel=0.02),
         box('plate', (0.04, 0.24, 0.26), (0.6, 0, 1.08), 'paint_accent', bevel=0.02),
         bar((0.46, -0.36, 1.16), (0.46, 0.36, 1.16), 0.022, 'dark'),
         bar((0.12, -0.12, 0.44), (-0.5, -0.15, 0.66), 0.04, 'chrome'),
         bar((-0.5, -0.15, 0.66), (-0.72, -0.15, 0.72), 0.055, 'chrome')]
    for y in (-0.15, 0.15):
        b.append(box('shroud', (0.34, 0.03, 0.22), (0.28, y, 0.8), 'paint_accent', bevel=0.02))
        b.append(box('sidepanel', (0.3, 0.03, 0.16), (-0.36, y * 0.8, 0.82), 'paint_accent', bevel=0.02))
    join('body', b, root)
    rider(root, (-0.2, 0.98), (0.46, 0.33, 1.16), 0.16, 0.02)
    wheels(R, W, 0.5)
    empty('hub_f', (half, 0, R))
    empty('hub_r', (-half, 0, R))
    return 'bike'


def build_quad():
    K.reset()
    K.materials()
    K.WHEELBASE, K.TRACK = 1.26, 1.04
    R, W = 0.29, 0.25
    half = K.WHEELBASE / 2
    root = empty('body_root', (0, 0, 0))
    f = [box('chassis', (1.3, 0.34, 0.12), (0, 0, 0.36), 'paint_frame', bevel=0.02),
         bar((0.5, 0, 0.42), (0.36, 0, 0.9), 0.035, 'paint_frame'),
         bar((0.68, -0.4, 0.42), (0.68, 0.4, 0.42), 0.035, 'paint_frame'),
         bar((0.76, -0.34, 0.5), (0.76, 0.34, 0.5), 0.03, 'paint_frame'),
         bar((-0.72, -0.3, 0.56), (-0.72, 0.3, 0.56), 0.03, 'paint_frame')]
    join('frame', f, root)
    b = [box('engine', (0.42, 0.3, 0.3), (-0.05, 0, 0.52), 'dark', bevel=0.04),
         box('tank', (0.5, 0.32, 0.2), (0.14, 0, 0.78), 'paint_body', bevel=0.07, taper=(0.75, 0.8)),
         box('nose', (0.36, 0.5, 0.12), (0.6, 0, 0.66), 'paint_body', bevel=0.05, taper=(0.7, 0.8)),
         box('seat', (0.62, 0.26, 0.1), (-0.3, 0, 0.8), 'dark', bevel=0.04),
         box('rack', (0.3, 0.5, 0.04), (-0.62, 0, 0.74), 'paint_frame', bevel=0.01),
         bar((0.34, -0.36, 1.0), (0.34, 0.36, 1.0), 0.022, 'dark'),
         bar((-0.1, -0.2, 0.44), (-0.7, -0.24, 0.5), 0.045, 'chrome')]
    for y in (-1, 1):
        b.append(box('fender_f', (0.56, 0.3, 0.05), (half, y * 0.45, 0.64), 'paint_body', bevel=0.02))
        b.append(box('fender_r', (0.6, 0.34, 0.05), (-half, y * 0.45, 0.66), 'paint_body', bevel=0.02))
        b.append(box('guard', (0.5, 0.04, 0.14), (half, y * 0.3, 0.58), 'paint_accent', bevel=0.02))
        b.append(box('lamp', (0.05, 0.12, 0.08), (0.79, y * 0.14, 0.66), 'light_head', bevel=0.02))
    join('body', b, root)
    rider(root, (-0.24, 0.86), (0.34, 0.33, 1.0), 0.24)
    join('opt_bullbar', [bar((0.86, -0.3, 0.6), (0.86, 0.3, 0.6), 0.03, 'paint_frame'),
                         bar((0.86, -0.3, 0.4), (0.86, 0.3, 0.4), 0.03, 'paint_frame'),
                         bar((0.86, -0.3, 0.4), (0.86, -0.3, 0.6), 0.03, 'paint_frame'),
                         bar((0.86, 0.3, 0.4), (0.86, 0.3, 0.6), 0.03, 'paint_frame')], root)
    join('opt_bottles', [cyl('bottle', 0.07, 0.36, (-0.62, 0, 0.83), 'bottle', axis='Y', segments=12)], root)
    wheels(R, W, 0.6)
    K.build_running_gear()
    return 'quad'


def build_buggy():
    K.reset()
    K.materials()
    K.WHEELBASE, K.TRACK = 2.5, 1.72
    R, W = 0.43, 0.32
    half = K.WHEELBASE / 2
    root = empty('body_root', (0, 0, 0))
    z = 0.42
    T = 0.04
    f = [box('floor', (2.3, 0.9, 0.05), (0, 0, z), 'dark', bevel=0.01)]
    for y in (-0.5, 0.5):
        f += [bar((-1.2, y, z), (1.45, y * 0.7, z), T, 'paint_frame'),
              bar((0.75, y, z), (0.5, y * 0.9, z + 0.95), T, 'paint_frame'),
              bar((0.5, y * 0.9, z + 0.95), (-0.35, y * 0.9, z + 0.95), T, 'paint_frame'),
              bar((-0.35, y * 0.9, z + 0.95), (-0.35, y, z), T, 'paint_frame'),
              bar((-0.35, y * 0.9, z + 0.95), (-1.2, y * 0.7, z + 0.3), T, 'paint_frame'),
              bar((-1.2, y, z), (-1.2, y * 0.7, z + 0.3), T, 'paint_frame'),
              bar((0.75, y, z), (1.45, y * 0.7, z + 0.12), T, 'paint_frame')]
    f += [bar((0.5, -0.45, z + 0.95), (0.5, 0.45, z + 0.95), T, 'paint_frame'),
          bar((-0.35, -0.45, z + 0.95), (-0.35, 0.45, z + 0.95), T, 'paint_frame'),
          bar((-1.2, -0.35, z + 0.3), (-1.2, 0.35, z + 0.3), T, 'paint_frame'),
          bar((-0.35, -0.45, z + 0.95), (-1.2, 0.35, z + 0.3), T * 0.8, 'paint_frame')]
    join('frame', f, root)
    b = [box('nose', (1.0, 0.8, 0.26), (1.05, 0, z + 0.2), 'paint_body', bevel=0.07, taper=(0.7, 0.6)),
         box('cowl', (0.5, 0.86, 0.18), (0.55, 0, z + 0.3), 'paint_body', bevel=0.05, taper=(0.8, 0.9)),
         box('roof', (0.86, 0.84, 0.04), (0.07, 0, z + 1.0), 'paint_body', bevel=0.015),
         box('seat', (0.44, 0.42, 0.12), (-0.1, 0, z + 0.12), 'dark', bevel=0.04),
         box('seatback', (0.12, 0.42, 0.62), (-0.3, 0, z + 0.4), 'dark', bevel=0.04),
         bar((-0.14, 0, z + 0.2), (-0.1, 0, z + 0.66), 0.15, 'paint_body', 12),
         ball((-0.06, 0, z + 0.84), 0.15, 'paint_accent'),
         box('visor', (0.06, 0.2, 0.08), (0.07, 0, z + 0.84), 'glass', bevel=0.02),
         bar((0.28, 0, z + 0.5), (0.4, 0, z + 0.4), 0.02, 'dark'),
         cyl('wheel', 0.14, 0.03, (0.27, 0, z + 0.51), 'dark', axis='X', segments=14),
         box('engine', (0.5, 0.5, 0.36), (-0.82, 0, z + 0.22), 'dark', bevel=0.04),
         cyl('fan', 0.17, 0.08, (-1.1, 0, z + 0.26), 'chrome', axis='X', segments=14),
         bar((-0.7, -0.3, z + 0.14), (-1.3, -0.3, z + 0.3), 0.05, 'chrome'),
         bar((-0.7, 0.3, z + 0.14), (-1.3, 0.3, z + 0.3), 0.05, 'chrome')]
    for y in (-0.52, 0.52):
        b.append(box('pod', (1.0, 0.1, 0.3), (0.2, y, z + 0.2), 'paint_body', bevel=0.04))
        b.append(box('stripe', (0.9, 0.012, 0.08), (0.2, y * 1.1, z + 0.22), 'paint_accent', bevel=0))
        b.append(box('lamp', (0.05, 0.12, 0.1), (1.5, y * 0.4, z + 0.2), 'light_head', bevel=0.02))
    join('body', b, root)
    lb = [bar((0.5, -0.4, z + 1.08), (0.5, 0.4, z + 1.08), 0.03, 'dark')]
    for i in range(4):
        lb.append(cyl('lamp', 0.075, 0.07, (0.55, -0.3 + i * 0.2, z + 1.08), 'light_head', axis='X', segments=12))
    join('opt_lightbar', lb, root)
    join('opt_bullbar', [bar((1.62, -0.36, z + 0.3), (1.62, 0.36, z + 0.3), 0.04, 'paint_frame'),
                         bar((1.62, -0.36, z + 0.05), (1.62, 0.36, z + 0.05), 0.04, 'paint_frame'),
                         bar((1.62, -0.2, z + 0.05), (1.62, -0.2, z + 0.3), 0.04, 'paint_frame'),
                         bar((1.62, 0.2, z + 0.05), (1.62, 0.2, z + 0.3), 0.04, 'paint_frame')], root)
    join('opt_stacks', [bar((-1.3, -0.3, z + 0.3), (-1.36, -0.3, z + 0.8), 0.06, 'chrome'),
                        bar((-1.3, 0.3, z + 0.3), (-1.36, 0.3, z + 0.8), 0.06, 'chrome')], root)
    join('opt_bottles', [cyl('bottle', 0.1, 0.5, (-0.5, 0.26, z + 0.36), 'bottle', axis='Z', segments=12),
                         cyl('bottle', 0.1, 0.5, (-0.5, -0.26, z + 0.36), 'bottle', axis='Z', segments=12)], root)
    join('opt_skid', [box('skid', (0.8, 0.7, 0.04), (1.1, 0, z - 0.06), 'chrome', bevel=0.01)], root)
    join('opt_spare', [cyl('spare', R * 0.9, W * 0.8, (-0.85, 0, z + 0.52), 'rubber', axis='Z', segments=20)], root)
    wheels(R, W, 0.8)
    K.build_running_gear()
    return 'buggy'


def shoot(name):
    """One three-quarter picture with the wheels stood on their hubs."""
    os.makedirs(K.PREVIEW, exist_ok=True)
    scene = bpy.context.scene
    extras = []
    for hub in [o for o in bpy.data.objects if o.name.startswith('hub_')]:
        for part in ('tire_1', 'rim'):
            c = bpy.data.objects[part].copy()
            c.location = hub.location
            scene.collection.objects.link(c)
            extras.append(c)
    hidden = [o for o in bpy.data.objects if o.name in ('tire_0', 'tire_1', 'tire_2', 'rim', 'shock')]
    for o in hidden:
        o.hide_render = True
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 60
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(sun)
    ground = box('ground', (30, 30, 0.02), (0, 0, -0.01), 'paint_accent', bevel=0)
    reach = max(2.6, max(abs(o.location.x) for o in bpy.data.objects if o.name.startswith('hub_')) * 3.4)
    cam.location = (reach, -reach * 0.9, reach * 0.62)
    d = Vector((0, 0, 0.55)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 900
    scene.render.resolution_y = 560
    path = os.path.join(K.PREVIEW, name + '.png')
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('IMAGE: ' + path)
    for o in extras + [cam, sun, ground]:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in hidden:
        o.hide_render = False


for make in (build_bike, build_quad, build_buggy):
    name = make()
    os.makedirs(K.OUT, exist_ok=True)
    path = os.path.join(K.OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True)
    print('exported', name, os.path.getsize(path))
    shoot(name)
