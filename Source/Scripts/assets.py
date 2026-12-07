"""Build original H3 meshes and surface maps. All dimensions are game metres."""

from collections import defaultdict
from io import BytesIO
from math import atan2, cos, pi, sin, sqrt
from pathlib import Path
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.environ.get("KSP_MU", str(Path(__file__).resolve().parents[3] / "io_object_mu")))
from mu import (Mu, MuColliderMesh, MuMaterial, MuMatTex, MuMesh, MuObject,
                MuRenderer, MuTagLayer, MuTexture, MuTransform)

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "GameData" / "H3LaunchVehicle" / "Assets"
R = 1.5625
CORE_H = 18.25
CORE_DRAW_H = 20.60
UPPER_H = 3.40
PROPULSION_H = .72
INTER_H = 2.92
SKIRT_H = 1.30
MOUNTS = {
    2: [(-.755, 0), (.755, 0)],
    3: [(round(.832 * cos(a), 5), round(.832 * sin(a), 5))
        for a in (pi / 2, pi * 7 / 6, pi * 11 / 6)],
}
FAIRINGS = {"S": (6.25, R, 2.65), "L": (9.85, R, 3.18), "W": (9.85, 1.625, 3.18)}
PAYLOAD_HEIGHTS = {
    "kiku": 1.9, "kirameki": 1.9, "ibuki": 3.8, "daichi": 3.8,
    "wide-cargo": 4.6, "duna-surveyor": 3.8, "wide-duna-surveyor": 4.6,
}
PALETTE = {
    "white": (221, 225, 225), "cream": (195, 190, 150), "gold": (183, 142, 77),
    "green": (155, 163, 106), "alloy": (149, 158, 162), "titanium": (112, 115, 113),
    "dark": (49, 56, 61), "bell": (91, 94, 93), "jacket": (104, 120, 122),
    "copper": (135, 101, 73), "black": (25, 30, 34), "brass": (180, 145, 85),
    "blue": (57, 91, 131), "solar": (32, 54, 95),
    "domefoil": (180, 161, 106), "padBlue": (27, 73, 132), "beaconRed": (167, 47, 42),
    "umbilical": (203, 102, 31), "concrete": (154, 151, 141),
}
CORE_SKINS = ("core-japan", "core-flag", "core-text", "core-plain")
FAIR_SKINS = ("standard", "flag", "blank", "tf1", "tf2", "eval", "htvx", "mmx")
EXHAUST_DOWN = (sqrt(.5), -sqrt(.5), 0, 0)
EXHAUST_DOWN_INVERSE = (sqrt(.5), sqrt(.5), 0, 0)


def unit(v):
    length = sqrt(sum(x * x for x in v))
    return tuple(x / length for x in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def transform(name, pos=(0, 0, 0), rotation=(1, 0, 0, 0)):
    obj = MuObject(name)
    obj.transform = MuTransform()
    obj.transform.name, obj.transform.localPosition = name, pos
    obj.transform.localRotation, obj.transform.localScale = rotation, (1, 1, 1)
    obj.tag_and_layer = MuTagLayer()
    obj.tag_and_layer.tag, obj.tag_and_layer.layer = "Untagged", 0
    return obj


def rotate_z_to(v):
    v = unit(v)
    if v[2] < -.999999:
        return (0, 1, 0, 0)
    w = sqrt((1 + v[2]) / 2)
    return (w, -v[1] / (2 * w), v[0] / (2 * w), 0)


def extend(target, mesh):
    count = len(target.verts)
    for prop in ("verts", "uvs", "normals", "tangents"):
        getattr(target, prop).extend(getattr(mesh, prop))
    if not target.submeshes:
        target.submeshes.append([])
    target.submeshes[0].extend(tuple(i + count for i in tri) for tri in mesh.submeshes[0])


def skin(profile, segments, arc=(0, 2 * pi), center=(0, 0), inner=False):
    """Revolve an ordered (height, radius) profile around the vertical axis."""
    m = MuMesh()
    bottom, top = min(z for z, _ in profile), max(z for z, _ in profile)
    for k, (z, r) in enumerate(profile):
        z0, r0 = profile[max(k - 1, 0)]
        z1, r1 = profile[min(k + 1, len(profile) - 1)]
        dz, dr = z1 - z0, r1 - r0
        if abs(dz) + abs(dr) < 1e-8:
            dz = 1
        if inner:
            dz, dr = -dz, -dr
        for j in range(segments + 1):
            u = j / segments
            a = arc[0] + (arc[1] - arc[0]) * u
            c, s = cos(a), sin(a)
            m.verts.append((center[0] + r * c, center[1] + r * s, z))
            m.uvs.append((u, (z - bottom) / max(top - bottom, 1e-7)))
            m.normals.append(unit((dz * c, dz * s, -dr)))
            m.tangents.append((-s, c, 0, -1 if inner else 1))
    m.submeshes = [[]]
    for k in range(len(profile) - 1):
        for j in range(segments):
            a = k * (segments + 1) + j
            b = a + segments + 1
            tris = ((a, a + 1, b), (a + 1, b + 1, b))
            m.submeshes[0].extend(tuple(reversed(t)) if inner else t for t in tris)
    return m


def tube(points, radius, sides=10):
    """Sweep a circular cross-section along a route in the prop bay."""
    m = MuMesh()
    for k, p in enumerate(points):
        prev, nxt = points[max(0, k - 1)], points[min(k + 1, len(points) - 1)]
        axis = unit(tuple(b - a for a, b in zip(prev, nxt)))
        ref = (1, 0, 0) if abs(axis[0]) < .9 else (0, 1, 0)
        i = unit(cross(ref, axis))
        j = cross(axis, i)
        for s in range(sides):
            a = s * 2 * pi / sides
            n = tuple(x * cos(a) + y * sin(a) for x, y in zip(i, j))
            m.verts.append(tuple(x + radius * y for x, y in zip(p, n)))
            m.normals.append(n)
            m.uvs.append((s / sides, k / max(1, len(points) - 1)))
    m.submeshes = [[]]
    for k in range(len(points) - 1):
        for s in range(sides):
            a, b = k * sides + s, k * sides + (s + 1) % sides
            m.submeshes[0].extend(((a, b, a + sides), (b, b + sides, a + sides)))
    return m


def box(point, size, angle=0):
    m = MuMesh()
    c, s = cos(angle), sin(angle)
    def rot(p):
        x, y, z = p
        return (x*c-y*s, x*s+y*c, z)
    axes = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    m.submeshes = [[]]
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for sign in (-1, 1):
            index = len(m.verts)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0, 0, 0]
                p[a], p[b], p[d] = sign*size[a]/2, u*size[b]/2, v*size[d]/2
                m.verts.append(tuple(x+y for x, y in zip(point, rot(p))))
                m.normals.append(rot(tuple(sign*x for x in axes[a])))
                m.tangents.append((*rot(axes[b]), sign))
                m.uvs.append(((u+1)/2, (v+1)/2))
            for tri in ((0, 1, 2), (0, 2, 3)):
                m.submeshes[0].append(tuple(index+i for i in (tri if sign > 0 else tri[::-1])))
    return m


def capped(bottom, top, radius, segments=32, center=(0, 0)):
    return skin([(bottom, 0), (bottom, radius), (top, radius), (top, 0)], segments, center=center)


class Model:
    def __init__(self, name):
        self.root = transform(name)
        self.groups = defaultdict(MuMesh)
        self.mu = Mu()
        self.mu.name, self.mu.obj = name, self.root
        self.mu.materials, self.mu.textures = [], []
        self.mat_indexes = {}

    def add(self, material, mesh, parent=None):
        extend(self.groups[(parent or self.root, material)], mesh)

    def ring(self, material, z, radius, depth=.05, center=(0, 0), inner=None):
        inner = radius - .075 if inner is None else inner
        p = [(z-depth/2, inner), (z-depth/2, radius), (z-depth*.26, radius+.011),
             (z+depth*.26, radius+.011), (z+depth/2, radius), (z+depth/2, inner)]
        self.add(material, skin(p, 64, center=center))

    def collider(self, mesh, parent=None, name="collision"):
        obj = transform(name)
        obj.collider = MuColliderMesh(True)
        obj.collider.isTrigger, obj.collider.convex = 0, 1
        obj.collider.mesh = mesh
        (parent or self.root).children.append(obj)

    def material(self, name):
        if name in self.mat_indexes:
            return self.mat_indexes[name]
        mat = MuMaterial()
        mat.name = name
        mat.shaderName = "KSP/Specular"
        mat.colorProperties["_Color"] = (1, 1, 1, 1)
        reflect = .28 if name in ("alloy", "titanium", "jacket", "bell") else .12
        mat.colorProperties["_SpecColor"] = (reflect, reflect, reflect, 1)
        mat.floatProperties3["_Shininess"] = .34 if reflect > .2 else .16
        tex = MuTexture()
        tex.name, tex.type = name + ".dds", 0
        link = MuMatTex()
        link.index, link.scale, link.offset = len(self.mu.textures), (1, 1), (0, 0)
        self.mu.textures.append(tex)
        mat.textureProperties["_MainTex"] = link
        if name in ("core-japan", "domefoil"):
            normal = MuTexture()
            normal.name, normal.type = ("core-normal.dds" if name == "core-japan" else "domefoil-normal.dds"), 1
            normal_link = MuMatTex()
            normal_link.index, normal_link.scale, normal_link.offset = len(self.mu.textures), (1, 1), (0, 0)
            self.mu.textures.append(normal)
            mat.textureProperties["_BumpMap"] = normal_link
            mat.shaderName = "KSP/Bumped Specular"
        self.mat_indexes[name] = len(self.mu.materials)
        self.mu.materials.append(mat)
        return self.mat_indexes[name]

    def save(self):
        for (parent, material), mesh in self.groups.items():
            obj = transform(material + "_mesh")
            obj.shared_mesh = mesh
            obj.renderer = MuRenderer()
            obj.renderer.materials = [self.material(material)]
            parent.children.append(obj)
        self.mu.write(str(ASSETS / (self.root.name + ".mu")))


def bolts(model, z, radius, amount, center=(0, 0), arc=(0, 2*pi), parent=None):
    for n in range(amount):
        a = arc[0] + (arc[1] - arc[0]) * (n + .5) / amount
        location = (center[0] + radius*cos(a), center[1] + radius*sin(a), z)
        model.add("alloy", box(location, (.017, .031, .031), a), parent)


def make_core():
    m = Model("core")
    b, t = -CORE_DRAW_H/2, CORE_DRAW_H/2
    m.add("core-japan", skin([(b, R-.018),(b+.06,R),(t-.06,R),(t,R-.018)], 112))
    for z in (b+.11, b+.70, -3.2, 3.35, 8.86, t-.16):
        m.ring("alloy", z, R+.004, .064)
        bolts(m, z, R+.022, 44)
    for k in range(72):
        a = 2*pi*(k+.5)/72
        m.add("green", box(((R+.006)*cos(a), (R+.006)*sin(a), 6.10),
                           (.035, .053, 5.36), a))
    for a in (-.70, .83, 2.56):
        c, s = cos(a), sin(a)
        m.add("cream", box(((R+.035)*c, (R+.035)*s, -.06), (.079, .102, 20.15), a))
        for z in np.arange(b+.6, t-.11, .83):
            m.add("alloy", box(((R+.069)*c, (R+.069)*s, z), (.043, .137, .085), a))
        for dz in (-.115, .115):
            m.add("cream", tube([((R+.025)*c+dz*s, (R+.025)*s-dz*c, b+.30),
                                 ((R+.025)*c+dz*s, (R+.025)*s-dz*c, t-.36)], .018))
    for a in (-pi*.25, pi*.25, pi*.75, pi*1.25, 0, pi):
        c, s = cos(a), sin(a)
        for z, width, length in ((b+.42,.28,.43), (b+4.4,.20,.53)):
            m.add("cream", box(((R+.025)*c, (R+.025)*s, z), (.063, width, length), a))
    m.add("alloy", capped(b, b+.02, R))
    m.add("alloy", capped(t-.02, t, R))
    m.collider(capped(b+.012,t-.012,R-.018,24))
    scale=CORE_H/CORE_DRAW_H
    meshes=list(m.groups.values())+[child.collider.mesh for child in m.root.children]
    for mesh in meshes:
        mesh.verts=[(x,y,z*scale) for x,y,z in mesh.verts]
        mesh.normals=[unit((x,y,z/scale)) for x,y,z in mesh.normals]
    m.save()


def make_mount(count):
    m = Model("mount"+str(count))
    b,t = -SKIRT_H/2,SKIRT_H/2
    m.add("alloy", skin([(b,R-.13),(b+.06,R-.07),(b+.19,R),(t-.13,R),(t,R-.01)],84))
    m.add("dark", capped(b,b+.07,R-.10))
    m.add("alloy", capped(t-.04,t,R-.018))
    for z in (b+.08,b+.24,t-.14):
        m.ring("titanium",z,R+.004 if z>b+.15 else R-.07,.043)
        bolts(m,z,R+.023 if z>b+.15 else R-.051,40)
    for i, (x,y) in enumerate(MOUNTS[count]):
        m.add("titanium", skin([(b-.065,.63),(b-.065,.684),(b+.025,.706),
                                (b+.12,.69)],48,center=(x,y)))
        for j in (-1,1):
            m.add("jacket",tube([(x+j*.24,y+.22,b+.07),(x+j*.4,y+.28,b+.22),
                                  (x+j*.32,y+.39,b+.46)],.048))
    for k in range(14):
        a = 2*pi*k/14
        m.add("titanium",box((R*cos(a),R*sin(a),b+.56),(.033,.20,.27),a))
    m.collider(capped(b+.02,t-.02,R-.03,24))
    m.save()


def make_engine(vac):
    m = Model("le5b3" if vac else "le9")
    length, radius = (2.12,1.04) if vac else (1.66,.657)
    pivot_z = -.205
    # KSP gimbal actuation uses the plane perpendicular to the pivot's
    # forward axis. Keep the pivot and thrust transform in the same frame.
    gimbal = transform("gimbalPivot", (0,0,pivot_z), EXHAUST_DOWN)
    m.root.children.append(gimbal)
    z = -length - pivot_z
    gimbal.children.append(transform("thrustTransform", (0,-z-.04,0)))
    if not vac:
        gimbal.children.extend([
            transform("thrustPoint",(0,-z-.18,0)),
            transform("thrustTransformYup",(0,-z-.04,0),EXHAUST_DOWN_INVERSE),
            transform("smokePoint",(0,-z+.04,0),EXHAUST_DOWN_INVERSE),
        ])
    hardware = transform("gimballedHardware", rotation=EXHAUST_DOWN_INVERSE)
    gimbal.children.append(hardware)
    m.add("alloy",capped(-.205,0,.445 if vac else .38))
    m.ring("titanium",-.028,.44 if vac else .38,.064)
    p = [(z,radius),(z+.026,radius+.008),(z+.10,radius*.98),
         (z+.32,radius*.89),(z+.58,radius*.74),(z+.82,radius*.54),
         (z+1.00,radius*.34),(z+1.12,radius*.28),(z+1.30,radius*.30)]
    m.add("bell",skin(p,96),hardware)
    m.add("black",skin([(h+.003,r-.024) for h,r in p],96,inner=True),hardware)
    for i,(h,r) in enumerate(p[:-1]):
        m.add("titanium",skin([(h-.02,r-.015),(h-.02,r+.012),(h+.013,r+.012),(h+.026,r-.007)],84),hardware)
    if not vac:
        for i in range(44):
            a = 2*pi*i/44
            section = [(r*cos(a),r*sin(a),h) for h,r in p[1:-1]]
            m.add("jacket",tube(section,.009,5),hardware)
    if vac:
        m.add("titanium",skin([(z+.014,radius-.028),(z-.013,radius-.028),
                               (z-.022,radius-.018),(z-.022,radius+.013),
                               (z-.012,radius+.022),(z+.026,radius+.017)],96),hardware)
        throat = transform("nozzleThroat")
        hardware.children.append(throat)
        bell_top = p[-1][0]
        m.add("titanium",skin([(bell_top-.07,.295),(bell_top-.03,.322),
                                (bell_top+.018,.332),(bell_top+.074,.281),
                                (-.41,.243),(-.28,.243)],72),throat)
        m.add("alloy",skin([(bell_top-.024,.286),(bell_top-.024,.339),
                             (bell_top+.012,.339),(bell_top+.026,.288)],72),throat)
        m.add("copper",skin([(-.394,.238),(-.387,.259),(-.312,.259),(-.301,.237)],60),throat)
        m.add("jacket",capped(-.43,-.29,.236,48),throat)
        # A continuous inward-facing throat ends at the recessed chamber face.
        # It overlaps the liner so the gap around the smaller chamber cannot show the tank.
        m.add("dark",skin([(bell_top-.07,.289),(bell_top+.035,.272),
                            (-.49,.174),(-.438,.107),(-.438,0)],72,inner=True),throat)
    m.add("jacket",capped(-.36,.018,.245 if vac else .22),hardware)
    for a in (.27,1.85,3.83,5.25):
        c,s = cos(a),sin(a)
        route=[(.26*c,.26*s,.06),(.44*c,.44*s,-.02),
               (.43*c,.43*s,-.28),(.31*c,.31*s,-.46)]
        if vac:
            route.extend(((.343*c,.343*s,-.548),(.317*c,.317*s,-.617),
                          (.292*c,.292*s,-.627)))
        else:
            route.append((.265*c,.265*s,-.55))
        m.add("jacket",tube(route,.040),hardware)
        m.add("alloy",tube([(.17*c,.17*s,.044),(.36*c,.36*s,-.08),
                             (.36*c,.36*s,-.22)],.023),hardware)
    for a in (1,4.14):
        c,s = cos(a),sin(a)
        m.add("titanium",capped(-.22,.04,.109,20,(c*.32,s*.32)),hardware)
        m.add("copper",capped(-.09,-.02,.124,20,(c*.32,s*.32)),hardware)
    m.collider(skin([(-length,0),(-length,radius-.015),(-length+.23,radius-.04),
                     (-.20,.38),(-.025,.365),(-.025,0)],20))
    m.save()


def make_upper(detailed=False):
    m=Model("upperOpen" if detailed else "upper")
    length = UPPER_H - PROPULSION_H if detailed else UPPER_H
    b,t=-length/2,length/2
    m.add("gold",skin([(b,R-.055),(b+.10,R),(t-.08,R),(t,R-.024)],88))
    m.add("cream",skin([(b+.29,R+.004),(b+1.21,R+.004)],88))
    for z in (b+.09,b+.29,b+1.19,t-.08):
        m.ring("alloy",z,R+.008,.075)
        bolts(m,z,R+.024,42)
    for a in (.4,1.65,3.6,4.82):
        c,s=cos(a),sin(a)
        m.add("cream",box(((R+.025)*c,(R+.025)*s,.0),(.066,.095,length-.21),a))
        m.add("titanium",box(((R+.058)*c,(R+.058)*s,.96),(.085,.18,.42),a))
    if not detailed:
        m.add("alloy",capped(b,b+.06,R))
    m.add("alloy",capped(t-.06,t,R))
    m.collider(capped(b+.01,t-.01,R-.016,24))
    m.save()


def make_propulsion_structure():
    m = Model("propulsion")
    b, t = -PROPULSION_H / 2, PROPULSION_H / 2
    m.add("alloy", skin([(b+.08,.40),(b,.43),(b,.60),(b+.06,.63),
                         (b+.20,.55),(b+.20,.39)],72))
    m.add("titanium", capped(b,b+.08,.43))
    m.ring("titanium", t-.02, R-.13, .075, inner=1.25)
    m.add("domefoil",skin([(b+.15,.00),(b+.16,.32),(b+.20,.64),
                         (b+.29,.93),(b+.41,1.17),(t,1.37)],72))
    m.ring("cream", t-.08, 1.39, .041, inner=1.36)
    bolts(m, t-.043, 1.393, 40)
    for k in range(8):
        a = (k+.5)*pi/4
        c, s = cos(a), sin(a)
        for side in (-1, 1):
            m.add("titanium",tube([(.58*c,.58*s,b+.065),
                                   (1.35*c-side*.09*s,1.35*s+side*.09*c,t-.04)],.037,7))
        m.add("alloy",box((1.32*c,1.32*s,t-.067),(.19,.16,.10),a))
        m.add("jacket",box((.57*c,.57*s,b+.065),(.14,.14,.12),a))
    for k, a in enumerate((.92,2.25,4.14,5.08)):
        c, s = cos(a), sin(a)
        m.add("cream" if k < 2 else "titanium", tube([
            (1.22*c,1.22*s,t-.02),(1.05*c,1.05*s,t-.20),
            (.77*c,.77*s,b+.10),(.45*c,.45*s,b+.065),(.31*c,.31*s,b+.018)],
            .063 if k < 2 else .027,10))
        m.add("copper",tube([(.75*c,.75*s,b+.15),(.66*c,.66*s,b+.12)],.085 if k < 2 else .041,10))
    for side in (-1,1):
        m.add("domefoil",skin([(b+.17,0),(b+.20,.12),(b+.30,.19),
                               (t-.09,.19),(t-.03,.10),(t-.02,0)],32,center=(.91*side,.36*side)))
        m.add("titanium",box((1.20*side,0,t-.11),(.37,.37,.11)))
        m.add("dark",box((1.17*side,0,t-.19),(.20,.20,.18)))
        m.add("jacket",tube([(.91*side,.36*side,t-.075),(1.11*side,.27*side,t-.17),
                              (1.18*side,.12*side,t-.17),(1.15*side,0,b+.43)],.024))
        for axis in ((0,-1,0),(0,1,0),(0,0,-1),(0,0,1)):
            position=(side*(1.17 + (.10 if axis[1] else 0)),.23*axis[1],t-.19+.18*axis[2])
            nozzle = transform("nozzle",position,rotate_z_to(axis))
            m.root.children.append(nozzle)
            nozzle.children.append(transform("h3GasJet",rotation=EXHAUST_DOWN_INVERSE))
            m.add("bell",skin([(-.13,.031),(-.073,.033),(-.02,.054),(0,.061)],20),nozzle)
            m.add("black",skin([(-.047,.027),(0,.050)],20,inner=True),nozzle)
            m.add("alloy",skin([(-.015,.057),(.002,.059),(0,.051)],20),nozzle)
        m.add("dark",tube([(1.34*side,-.39,t-.045),(1.23*side,-.39,t-.12),
                           (1.07*side,-.42,b+.13),(.52*side,-.18,b+.10)],.014,7))
    m.collider(capped(b+.005,b+.10,.411,20),name="thrustCollar")
    m.save()


def make_interstage(detailed=False):
    m=Model("interstageTall" if detailed else "interstage")
    b=-INTER_H/2
    t=INTER_H/2+(PROPULSION_H-.018 if detailed else 0)
    p=[(b,R-.01),(b+.055,R),(t-.055,R),(t,R-.012)]
    m.add("green",skin(p,100))
    m.add("dark",skin([(z,r-.09) for z,r in p],72,inner=True))
    for k in range(76):
        a=2*pi*k/76
        z=(t+b)/2+.02 if detailed else .02
        m.add("green",box(((R+.007)*cos(a),(R+.007)*sin(a),z),(.032,.039,t-b-.22),a))
    for z in (b+.09,b+.23,t-.12):
        m.ring("alloy",z,R+.012,.082)
        bolts(m,z,R+.032,44)
    for k in range(16):
        a=2*pi*k/16
        m.collider(box((1.535*cos(a),1.535*sin(a),(t+b)/2),(.056,.593,t-b-.034),a) if detailed else
                   box((1.521*cos(a),1.521*sin(a),0),(.074,.593,INTER_H-.034),a),
                   name=f"wallCollider{k:02}")
    m.save()


def make_ring_part(name, thickness, top_radius, lower_radius):
    m=Model(name)
    b,t=-thickness/2,thickness/2
    top_ring=min(.065, thickness/4)
    m.add("alloy",skin([(b,0),(b,lower_radius-.02),(b+top_ring,lower_radius),
                         (t-top_ring,top_radius),(t,top_radius-.02),(t,0)],76))
    m.ring("alloy",b+top_ring/2,lower_radius-.004,top_ring*.67)
    m.ring("alloy",t-top_ring/2,top_radius-.004,top_ring*.67)
    bolts(m,t-top_ring/2,top_radius+.014,32)
    if name=="avionics":
        for n in range(6):
            a=n*pi/3
            m.add("titanium",box(((R-.018)*cos(a),(R-.018)*sin(a),0),(.068,.27,.15),a))
    m.collider(skin([(b,0),(b,lower_radius-.035),(t,top_radius-.035),(t,0)],24))
    m.save()


def make_booster():
    m=Model("srb3")
    b=-3.97
    p=[(b,.53),(b+.12,.67),(b+.48,.735),(b+.58,.75),(1.96,.75),
       (2.07,.75),(2.34,.73),(2.67,.66),(2.99,.53),(3.28,.37),
       (3.53,.21),(3.68,.083),(3.72,.001)]
    m.add("booster",skin(p,84))
    for z,r in ((b+.60,.754),(-2.71,.752),(1.965,.754),(2.07,.754)):
        m.ring("white",z,r,.055)
    m.add("titanium",skin([(b-.485,.45),(b-.471,.48),(b-.29,.46),
                           (b-.08,.37),(b+.18,.31)],64))
    m.add("black",skin([(b-.48,.411),(b-.28,.36),(b-.08,.28),(b+.17,.20)],64,inner=True))
    m.ring("bell",b-.43,.474,.087)
    m.ring("alloy",b+.20,.64,.055)
    for z in (-2.67,1.42):
        m.add("alloy",box((-.741,0,z),(.14,.36,.25)))
        m.add("dark",box((-.8,0,z),(.08,.16,.12)))
    m.root.children.append(transform("thrustTransform",(0,0,b-.472),EXHAUST_DOWN))
    m.collider(skin([(b-.47,0),(b-.47,.43),*p[1::2],(3.71,0)],24))
    m.save()


def make_radial():
    m=Model("radial")
    m.root.children.append(transform("anchor",(-.075,0,0)))
    for z in (-1.88,2.2):
        m.add("titanium",box((.035,0,z),(.257,.31,.29)))
        m.add("alloy",box((-.076,0,z),(.095,.41,.42)))
        for y in (-.13,.13):
            m.add("jacket",tube([(-.11,y,z-.19),(.17,y*.57,z-.09),(.18,y*.55,z+.12)],.038))
        m.collider(box((.025,0,z),(.183,.305,.25)),name=f"saddle{z:+g}")
    m.add("alloy",tube([(-.04,0,-1.85),(-.07,0,.1),(-.04,0,2.23)],.029))
    m.save()


def fair_profile(length,r,ogive):
    straight=length-ogive
    profile=[(.13,R),(.18,R),(.39,r),(.63,r),(straight,r)]
    for a in range(1,26):
        v=a/25
        profile.append((straight+ogive*v,max(.001,r*sqrt(max(0,1-v*v))*(1-.18*v))))
    return profile


def make_fairing(code):
    l,r,o=FAIRINGS[code]
    m=Model("fairing"+code.lower())
    m.add("white",skin([(-.14,R-.018),(-.08,R),(.13,R),(.15,R-.018)],80))
    m.add("alloy",capped(-.14,-.095,R-.05))
    m.add("alloy",capped(.09,.145,R-.025))
    m.ring("alloy",.035,R+.007,.058)
    bolts(m,.035,R+.027,40)
    m.collider(capped(-.136,.14,R-.019,28),name="baseCollider")
    shell=transform("h3Shell")
    m.root.children.append(shell)
    p=fair_profile(l,r,o)
    arc=(-pi/2,pi/2)
    m.add("fair-"+code.lower()+"-standard",skin(p,80,arc),shell)
    m.add("cream",skin([(z,max(.001,a-.028)) for z,a in p],72,arc,inner=True),shell)
    for sign in (-1,1):
        seam=[(0,sign*(a-.011),z) for z,a in p[:-1]]
        m.add("white",tube(seam,.013,6),shell)
    for z,rr in ((.22,R),(l-o*.79,r*.968)):
        m.add("white",skin([(z-.013,rr-.016),(z,rr+.009),(z+.012,rr-.019)],64,arc),shell)
    # Divide the half-shell into narrow convex panels, leaving the payload cavity empty.
    simplified=p[:5]+p[8::4]+[p[-1]]
    for i in range(12):
        a,b=[arc[0]+j*pi/12 for j in (i,i+1)]
        collision=skin(simplified,2,(a,b))
        extend(collision,skin([(z,max(.001,rr-.050)) for z,rr in simplified],2,(a,b),inner=True))
        m.collider(collision,shell,name=f"shellCollider{i:02}")
    m.save()


def payload_dish(model, center, z, radius):
    profile = [(z + radius * .27 * (i / 10) ** 2, radius * i / 10)
               for i in range(11)]
    model.add("alloy", skin(profile, 40, center=center, inner=True))
    model.add("white", skin([(y - .045, r) for y, r in profile], 40, center=center))
    model.ring("alloy", profile[-1][0] - .015, radius, .055, center, radius - .027)
    model.add("brass", capped(z, z + radius * .4, .037, 12, center))
    for angle in (0, 2 * pi / 3, 4 * pi / 3):
        x, y = center
        model.add("titanium", tube([(x + radius * .79 * cos(angle),
                                    y + radius * .79 * sin(angle), z + radius * .17),
                                   (x, y, z + radius * .36)], .012, 6))


def stowed_solar(model, x, z, width, height):
    model.add("dark", box((x, 0, z), (.105, width, height)))
    front = x + (.058 if x > 0 else -.058)
    for col in (-1, 1):
        for row in range(6):
            model.add("solar", box((front, col * width / 4, z + (row - 2.5) * height / 6),
                                   (.017, width * .45, height * .146)))
    model.add("alloy", box((x, 0, z - height / 2), (.14, width, .065)))


def make_payload(name):
    m = Model(name)
    bottom = -PAYLOAD_HEIGHTS[name] / 2
    m.add("alloy", capped(bottom, bottom + .12, .55, 24))
    m.ring("titanium", bottom + .07, .55, .045)

    if name == "kiku":
        m.add("gold", capped(-.82, .32, .75, 6))
        m.add("cream", capped(.32, .43, .73, 6))
        m.add("dark", capped(-.84, -.70, .76, 6))
        m.add("white", capped(.43, .57, .36, 6, (-.14, 0)))
        m.add("brass", capped(.56, .92, .025, 12, (-.32, .15)))
        m.add("dark", capped(.90, .95, .042, 12, (-.32, .15)))
        stowed_solar(m, .69, -.13, .57, .96)
        m.collider(capped(bottom, .57, .73, 6))
    elif name == "kirameki":
        m.add("dark", box((0, 0, -.40), (1.39, 1.23, .86)))
        m.add("alloy", box((0, 0, .03), (1.46, 1.27, .16)))
        m.add("gold", box((0, -.63, -.38), (1.20, .09, .66)))
        m.add("titanium", capped(.09, .52, .23, 16))
        payload_dish(m, (0, 0), .54, .91)
        for side in (-1, 1):
            stowed_solar(m, side * .81, -.28, .96, 1.12)
        m.collider(box((0, 0, -.43), (1.46, 1.27, 1.04)))
        m.collider(capped(.50, .79, .9, 20), name="dishCollider")
    elif name == "ibuki":
        m.add("white", box((0, 0, -.88), (1.46, 1.29, 1.75)))
        m.add("blue", box((0, -.658, -.87), (1.32, .045, .92)))
        axis = (-.19, .09)
        m.add("titanium", capped(-.12, .21, .71, 16, axis))
        m.add("black", skin([(.12, .66), (1.78, .68), (1.85, .62),
                             (1.76, .53), (.72, .53)], 48, center=axis))
        m.add("blue", capped(.73, .755, .534, 48, axis))
        for z in (.23, 1.22, 1.71):
            m.ring("titanium", z, .691, .051, axis)
        stowed_solar(m, .83, -.51, .90, 2.42)
        m.collider(box((0, 0, -.91), (1.46, 1.29, 1.96)))
        m.collider(capped(.04, 1.82, .66, 20, axis), name="telescopeCollider")
    elif name == "daichi":
        m.add("gold", box((0, 0, -.64), (1.62, 1.46, 2.23)))
        m.add("titanium", box((0, 0, .47), (1.69, 1.52, .13)))
        m.add("white", box((-.08, -.04, .85), (1.48, 1.22, .62)))
        m.add("dark", box((.20, -.77, -.18), (1.36, .12, 2.65)))
        for row in range(10):
            z = -1.32 + row * .25
            m.add("copper", box((.20, -.845, z), (1.21, .061, .197)))
            m.add("brass", box((.20, -.88, z - .063), (1.18, .012, .030)))
        for x in (-.48, .88):
            m.add("alloy", box((x, -.80, -.18), (.062, .20, 2.65)))
        payload_dish(m, (-.30, .16), 1.29, .43)
        m.collider(box((0, 0, -.63), (1.68, 1.51, 2.4)))
        m.collider(box((-.08, -.04, .87), (1.46, 1.20, .65)), name="radarDeckCollider")
    elif name == "wide-cargo":
        profile = [(bottom, .55), (-1.88, 1.25), (-1.62, 1.38), (.94, 1.38),
                   (1.36, 1.21), (1.72, .85), (1.86, .73), (1.86, 0)]
        m.add("white", skin(profile, 64))
        for z in (-1.59, -.86, -.08, .73):
            m.ring("alloy", z, 1.383, .053)
        for side in (-1, 1):
            m.add("blue", box((0, side * 1.357, -.32), (.49, .070, 1.76)))
            m.add("cream", box((side * 1.346, 0, -.41), (.083, .44, 1.60)))
        m.add("dark", capped(1.86, 1.95, .71, 40))
        m.add("alloy", capped(1.93, 2.04, .62, 40))
        m.ring("titanium", 2.03, .59, .08, inner=.44)
        m.add("white", box((0, 0, 2.09), (.56, .17, .14)))
        m.collider(skin(profile, 20))
    elif name == "duna-surveyor":
        # Octagonal service module, with the instrument deck and antenna mount
        # sharing the same load path through the insulated bus.
        m.add("titanium", skin([(-1.80, 0), (-1.80, .55), (-1.67, .81),
                               (-1.56, .91), (-1.48, .91)], 8))
        m.add("gold", capped(-1.57, .61, .91, 8))
        m.add("white", skin([(.50, .91), (.64, .93), (.77, .84), (.82, .72), (.82, 0)], 8))
        for z in (-1.57, .51):
            m.add("alloy", skin([(z - .035, .89), (z - .024, .936),
                                (z + .024, .936), (z + .035, .89)], 8))
        for index in (1, 2, 5, 6):
            angle = (index + .5) * pi / 4
            x, y = cos(angle), sin(angle)
            for z in (-1.43, .40):
                m.add("titanium", box((.85*x, .85*y, z), (.045, .48, .14), angle))
        for side in (-1, 1):
            for z in (-1.27, .32):
                m.add("alloy", box((side*.91, 0, z), (.19, .39, .13)))
            stowed_solar(m, side*.98, -.47, .73, 1.63)
        m.add("cream", box((0, -.862, -.71), (.76, .11, 1.29)))
        for row in range(8):
            m.add("titanium", box((0, -.925, -1.24 + row*.151), (.65, .025, .049)))
        m.add("dark", box((.23, .62, .68), (.62, .50, .42)))
        m.add("titanium", capped(.87, 1.00, .19, 28, (.23, .62)))
        m.add("blue", capped(.98, 1.025, .145, 28, (.23, .62)))
        m.add("dark", capped(.79, .93, .38, 16, (-.10, -.10)))
        m.add("titanium", skin([(.91, .27), (1.01, .23), (1.20, .14),
                               (1.28, .14)], 28, center=(-.10, -.10)))
        for angle in (0, 2*pi/3, 4*pi/3):
            x, y = cos(angle), sin(angle)
            m.add("alloy", tube([(-.10+.42*x, -.10+.42*y, 1.29),
                                 (-.10+.20*x, -.10+.20*y, 1.04)], .025, 8))
        payload_dish(m, (-.10, -.10), 1.27, .77)
        m.collider(capped(bottom, .82, .92, 8))
        m.collider(capped(1.25, 1.50, .77, 20, (-.10, -.10)), name="dishCollider")
    else:  # wide Duna surveyor
        m.add("cream", capped(-2.15, .81, 1.14, 10))
        for z in (-1.97, -.85, .72):
            m.ring("titanium", z, 1.15, .055)
        m.add("gold", box((.20, 0, 1.21), (1.57, 1.43, .86)))
        m.add("blue", box((.20, 0, 1.69), (1.45, 1.32, .15)))
        for side in (-1, 1):
            x = side * 1.29
            m.add("alloy", box((x, 0, -.40), (.14, 1.05, 2.86)))
            for row in range(11):
                m.add("dark", box((x + side * .079, 0, -1.63 + row * .247),
                                  (.025, .94, .061)))
        m.add("titanium", tube([(-.69, 0, .83), (-.93, 0, 1.55), (-.93, 0, 2.06)], .053))
        payload_dish(m, (-.66, 0), 2.10, .45)
        m.collider(capped(bottom, .81, 1.13, 16))
        m.collider(box((.2, 0, 1.24), (1.56, 1.41, 1.01)), name="avionicsCollider")
    m.save()


def font(size,bold=False):
    path=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/("arialbd.ttf" if bold else "arial.ttf")
    if path.exists():
        return ImageFont.truetype(str(path),size)
    return ImageFont.load_default(size=size)


def game_texture(path,image,format="DXT5"):
    """Write a vertically flipped BC3 texture with explicit DDS mip levels."""
    data=BytesIO()
    current=image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    current.save(data,format="DDS",pixel_format=format)
    payload=bytearray(data.getvalue())
    levels=1
    while max(current.size)>1:
        width,height=current.size
        current=current.resize((max(1,width//2),max(1,height//2)),Image.Resampling.BOX)
        mip=BytesIO()
        current.save(mip,format="DDS",pixel_format=format)
        payload.extend(mip.getvalue()[128:])
        levels+=1
    struct.pack_into("<I",payload,8,struct.unpack_from("<I",payload,8)[0] | 0x20000)
    struct.pack_into("<I",payload,28,levels)
    struct.pack_into("<I",payload,108,struct.unpack_from("<I",payload,108)[0] | 0x400008)
    path.write_bytes(payload)


def dds(name,image,format="DXT5"):
    game_texture(ASSETS/(name+".dds"),image,format)
    textures=ROOT/"Source"/"Textures"
    textures.mkdir(parents=True,exist_ok=True)
    image.save(textures/(name+".png"),optimize=True)


def field(colors, w, h, seed, amount, spec=110):
    rng=np.random.default_rng(seed)
    noise=rng.normal(0,amount,(h,w)).astype(np.float32)
    broad=Image.fromarray(np.uint8(rng.uniform(0,255,(11,16)))).resize((w,h),Image.Resampling.BICUBIC)
    noise+=(np.array(broad).astype(np.float32)-127)*.027
    rows=np.asarray(colors,dtype=np.float32)
    rows=rows.reshape(1,1,3) if rows.ndim==1 else rows[:,None,:]
    rgb=np.uint8(np.clip(rows+noise[:,:,None],0,255))
    im=Image.fromarray(rgb)
    im.putalpha(spec)
    return im


def flag(d,x,y,w,spec):
    h=round(w*2/3)
    d.rectangle((x,y,x+w,y+h),fill=(239,240,231,spec))
    r=h*.30
    d.ellipse((x+w/2-r,y+h/2-r,x+w/2+r,y+h/2+r),fill=(167,23,48,spec))


def build_textures():
    for i,(name,col) in enumerate(PALETTE.items()):
        metallic=name in ("alloy","titanium","jacket","bell")
        dds(name,field(col,128,128,i,2.2 if metallic else 1.4,158 if metallic else 80))
    build_extension_textures()
    w,h=2048,4096
    core_rows=[]
    for v in range(h):
        z=CORE_DRAW_H*(.5-v/(h-1))
        col=PALETTE["gold"]
        if z>8.88 or -3.22>z>-3.73:
            col=(180,165,113)
        elif 3.35<z<8.88:
            col=(153,161,103)
        elif -3.22<z<3.35:
            col=(177,144,82)
        core_rows.append(col)
    core=field(core_rows,w,h,523,2.9,71)
    d=ImageDraw.Draw(core)
    for x in range(0,w,w//12):
        d.line((x,0,x,h),fill=(132,111,72,71),width=2)
        d.line((x+3,0,x+3,h),fill=(199,172,111,71),width=2)
    for z in (-8.95,-7.12,-4.55,-2.16,.22,2.58,4.96,7.10,9.98):
        y=round((.5-z/CORE_H)*(h-1))
        d.line((0,y,w,y),fill=(145,127,83,71),width=2)
        d.line((0,y+3,w,y+3),fill=(193,164,101,71),width=1)
    for i,name in enumerate(CORE_SKINS):
        im=core.copy()
        d=ImageDraw.Draw(im)
        center=w//2+67
        if i in (0,1):
            flag(d,center-47,2346,94,71)
        if i in (0,2):
            for j,c in enumerate("JAPAN"):
                d.text((center,2508+139*j),c,font=font(105,True),anchor="mm",fill=(24,26,25,71))
        dds(name,im)
    # DXT5nm packs the two tangent axes into alpha and green.
    height=np.array(core.convert("L"),dtype=np.float32)
    dv,du=np.gradient(height)
    normal=np.zeros((h,w,4),dtype=np.uint8)
    normal[:,:,0]=255
    normal[:,:,1]=np.uint8(np.clip(128+dv*.65,0,255))
    normal[:,:,2]=255
    normal[:,:,3]=np.uint8(np.clip(128-du*.65,0,255))
    dds("core-normal",Image.fromarray(normal))
    b=field((215,218,216),1024,2048,412,2.0,98)
    bd=ImageDraw.Draw(b)
    for y in (463,1150,1777,1910):
        bd.line((0,y,1024,y),fill=(168,174,172,98),width=2)
    for x in (318,802):
        bd.rounded_rectangle((x,1360,x+62,1450),radius=8,outline=(105,111,110,98),width=3)
        for v in (1370,1440):
            for u in (x+10,x+52):
                bd.ellipse((u-2,v-2,u+2,v+2),fill=(93,99,97,98))
    dds("booster",b)
    build_fairing_textures()


def build_fairing_textures():
    for code in FAIRINGS:
        w,h=1024,3072 if code!="S" else 2048
        layer=field((226,230,229),w,h,693,1.35,95)
        d=ImageDraw.Draw(layer)
        for x in (6,w-7):
            d.line((x,0,x,h),fill=(143,150,151,95),width=3)
            for y in range(int(.34*h),h,int(.044*h)):
                d.ellipse((x-2,y-2,x+2,y+2),fill=(119,130,131,95))
        for f in (.30,.54,.73,.975):
            y=int(f*h)
            d.line((0,y,w,y),fill=(174,182,183,95),width=2)
        for x in (178,492,840):
            y=round(h*.222)
            d.ellipse((x-12,y-8,x+12,y+8),fill=(47,53,60,95),outline=(139,147,150,95),width=3)
        for x,f in ((210,.68),(350,.76),(275,.85),(790,.78)):
            y=round(h*f)
            d.ellipse((x-26,y-25,x+26,y+25),outline=(95,107,111,95),width=3)
            d.line((x-10,y,x+10,y),fill=(145,156,158,95),width=2)
        for variant in FAIR_SKINS:
            im=layer.copy()
            d=ImageDraw.Draw(im)
            if variant not in ("blank","flag"):
                k=int(h*.424)
                d.text((568,k),"JAXA",font=font(104,True),anchor="mm",fill=(20,55,106,95),
                       stroke_width=0)
                d.line([(473,k+49),(529,k-42),(514,k+27),(601,k-16)],fill=(23,67,133,95),width=7)
                d.text((618,k+125),"H3",font=font(104,True),anchor="mm",fill=(31,36,43,95))
                d.rounded_rectangle((732,k+61,754,k+176),radius=2,fill=(48,58,68,95))
            if variant=="flag":
                flag(d,392,int(h*.435),240,95)
            if variant in ("tf1","tf2","eval","htvx","mmx"):
                label,sub,color={
                    "tf1":("TF1","TEST FLIGHT",(159,43,41,95)),
                    "tf2":("TF2","TEST FLIGHT",(24,75,129,95)),
                    "eval":("F6","EVALUATION",(42,74,114,95)),
                    "htvx":("HTV-X","CARGO",(30,83,136,95)),
                    "mmx":("MMX","MARTIAN MOONS",(133,48,53,95)),
                }[variant]
                y=int(h*.446)
                d.rounded_rectangle((101,y-79,428,y+126),radius=16,fill=color)
                d.line((124,y+38,405,y+38),fill=(234,235,229,95),width=4)
                d.text((265,y-12),label,font=font(76,True),anchor="mm",fill=(247,247,241,95))
                d.text((265,y+82),sub,font=font(24,True),anchor="mm",fill=(247,247,241,95))
            dds("fair-"+code.lower()+"-"+variant,im)


def build_assets():
    ASSETS.mkdir(parents=True,exist_ok=True)
    build_textures()
    make_core()
    make_mount(2)
    make_mount(3)
    make_engine(False)
    make_engine(True)
    make_upper()
    make_upper(detailed=True)
    make_propulsion_structure()
    make_interstage()
    make_interstage(detailed=True)
    make_ring_part("avionics",.40,R,R)
    make_ring_part("adapter125",.58,.625,1.23)
    make_ring_part("adapter187",.58,.9375,1.23)
    make_ring_part("payloadsep",.17,.617,.617)
    make_booster()
    make_radial()
    for code in FAIRINGS:
        make_fairing(code)
    for name in PAYLOAD_HEIGHTS:
        make_payload(name)
    from ground import make_ground_assets
    make_ground_assets()


def build_extension_textures():
    for seed, name in enumerate(("domefoil","padBlue","beaconRed","umbilical","concrete"), 820):
        dds(name,field(PALETTE[name],128,128,seed,2.8,130 if name=="domefoil" else 80))
    y,x=np.mgrid[0:256,0:256]
    wrinkles=.5*np.sin(x*.29 + .48*np.sin(y*.14))+.5*np.sin(y*.38+np.sin(x*.17))
    normal=np.zeros((256,256,4),dtype=np.uint8)
    gy,gx=np.gradient(wrinkles)
    normal[:,:,0]=np.clip(128-gx*42,0,255)
    normal[:,:,1]=np.clip(128-gy*42,0,255)
    normal[:,:,2:]=(254,255)
    dds("domefoil-normal",Image.fromarray(normal))
    plaque=field((220,224,220),512,256,842,1.1,85)
    art=ImageDraw.Draw(plaque)
    art.text((259,103),"JAXA",font=font(123,True),anchor="mm",fill=(28,61,118,100))
    art.line([(71,207),(245,52),(207,169),(417,25)],fill=(36,82,154,100),width=10)
    art.text((256,214),"MOVABLE LAUNCHER 5",font=font(27,True),anchor="mm",fill=(40,53,67,100))
    dds("ml5mark",plaque)


if __name__=="__main__":
    build_assets()
