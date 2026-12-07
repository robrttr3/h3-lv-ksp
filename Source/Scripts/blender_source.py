"""Rebuild editable Blender scenes from the shipped model hierarchy and maps."""

import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "Source" / "Models"
ASSETS = ROOT / "GameData" / "H3LaunchVehicle" / "Assets"
TEXTURES = ROOT / "Source" / "Textures"
MU = ROOT.parent / "io_object_mu"
sys.path.insert(0, os.environ.get("KSP_MU", str(MU)))
from mu import Mu


def build_material(source, textures):
    name = source.name
    old = bpy.data.materials.get(name)
    if old:
        return old
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .54
    if name in {"alloy","bell","titanium","jacket","copper"}:
        bsdf.inputs["Metallic"].default_value = .5
    if name in {"green","gold","core-japan"}:
        bsdf.inputs["Roughness"].default_value = .73
    link = source.textureProperties.get("_MainTex")
    if link:
        tex = nodes.new("ShaderNodeTexImage")
        filename = str(TEXTURES / (Path(textures[link.index].name).stem + ".png"))
        tex.image = bpy.data.images.load(filename, check_existing=True)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bump = source.textureProperties.get("_BumpMap")
    if bump:
        tex = nodes.new("ShaderNodeTexImage")
        filename = str(TEXTURES / (Path(textures[bump.index].name).stem + ".png"))
        tex.image = bpy.data.images.load(filename, check_existing=True)
        tex.image.colorspace_settings.name = "Non-Color"
        normal = nodes.new("ShaderNodeNormalMap")
        mat.node_tree.links.new(tex.outputs["Color"], normal.inputs["Color"])
        mat.node_tree.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def new_object(node, root, collection, materials):
    collision = getattr(node, "collider", None)
    shared = getattr(node, "shared_mesh", None)
    source = collision.mesh if collision else shared
    data = None
    if source:
        faces = [t for sub in source.submeshes for t in sub]
        data = bpy.data.meshes.new(node.transform.name)
        data.from_pydata(source.verts, [], faces)
        data.update()
        if source.uvs:
            uv = data.uv_layers.new(name="UVMap")
            for loop in data.loops:
                uv.data[loop.index].uv = source.uvs[loop.vertex_index]
        if shared:
            for mat in node.renderer.materials:
                data.materials.append(materials[mat])
            if source.normals:
                for poly in data.polygons:
                    poly.use_smooth = True
                data.normals_split_custom_set_from_vertices(source.normals)
    obj = bpy.data.objects.new(node.transform.name, data)
    collection.objects.link(obj)
    obj.parent = root
    obj.location = node.transform.localPosition
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = node.transform.localRotation
    obj.scale = node.transform.localScale
    if collision:
        obj.display_type = "WIRE"
        obj.hide_render = True
        obj.hide_set(True)
        obj["ksp_collider"] = "convex mesh"
    if not source:
        obj.empty_display_size = .08
    for child in node.children:
        new_object(child, obj, collection, materials)
    return obj


def main():
    MODELS.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name = "H3 Parts Library"
    ground = {"ml5","mast","mastBare","hoseUpper","hoseLower","lightning","serviceYard","trench"}
    compact_index = ground_index = 0
    for path in sorted(ASSETS.glob("*.mu")):
        source = Mu().read(str(path))
        materials = [build_material(mat, source.textures) for mat in source.materials]
        collection = bpy.data.collections.new(path.stem)
        bpy.context.scene.collection.children.link(collection)
        root = new_object(source.obj, None, collection, materials)
        if path.stem in ground:
            root.location = (25 + ground_index % 3 * 20, ground_index // 3 * 22, 0)
            ground_index += 1
        else:
            root.location = ((compact_index % 5 - 2) * 5, (compact_index // 5 - 1) * 6, 0)
            compact_index += 1
        root["asset"] = path.name
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_distance = 35
                area.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(MODELS / "H3 Parts Library.blend"), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(MODELS / "H3 Parts Library.blend"), compress=True)


if __name__ == "__main__":
    main()
