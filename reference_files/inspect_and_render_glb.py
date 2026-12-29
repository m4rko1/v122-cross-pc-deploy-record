import bpy
import sys
import json
import math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
glb_path = argv[0]
out_dir = argv[1]
stats_path = argv[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb_path)

mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
verts = sum(len(o.data.vertices) for o in mesh_objs)
polys = sum(len(o.data.polygons) for o in mesh_objs)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh_objs)
mats = [m for m in bpy.data.materials]
imgs = []
for im in bpy.data.images:
    if im.name not in ("Render Result", "Viewer Node"):
        imgs.append({"name": im.name, "size": list(im.size), "packed": bool(im.packed_file)})

# world bounding box
mins = Vector((1e9, 1e9, 1e9))
maxs = Vector((-1e9, -1e9, -1e9))
for o in mesh_objs:
    for corner in o.bound_box:
        wc = o.matrix_world @ Vector(corner)
        mins.x = min(mins.x, wc.x); mins.y = min(mins.y, wc.y); mins.z = min(mins.z, wc.z)
        maxs.x = max(maxs.x, wc.x); maxs.y = max(maxs.y, wc.y); maxs.z = max(maxs.z, wc.z)

center = (mins + maxs) * 0.5
dims = maxs - mins
radius = max(dims) * 0.65 if max(dims) > 0 else 2.0

# Lighting: world white + sun/key + fill
world = bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    bg.inputs[1].default_value = 0.8

def add_area(name, loc, energy, size):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    direction = center - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob

s = max(dims) if max(dims) > 0 else 2.0
add_area("Key", center + Vector((1.2*s, -1.5*s, 1.5*s)), 4.0 * s * s * 10, 2*s)
add_area("Fill", center + Vector((-1.5*s, -0.8*s, 0.6*s)), 2.0 * s * s * 10, 2*s)
add_area("Rim", center + Vector((0.0, 1.6*s, 1.2*s)), 3.0 * s * s * 10, 2*s)

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"

views = [
    ("front", Vector((0.0, -1.0, 0.12))),
    ("three_quarter", Vector((0.75, -1.0, 0.25))),
    ("side", Vector((1.0, 0.0, 0.12))),
    ("back", Vector((0.0, 1.0, 0.12))),
]
rendered = []
dist = radius * 2.6
for name, d in views:
    d = d.normalized()
    cam.location = center + d * dist
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_file = f"{out_dir}/miora_3d_render_{name}.png"
    scene.render.filepath = out_file
    bpy.ops.render.render(write_still=True)
    rendered.append(out_file)

stats = {
    "glbPath": glb_path,
    "meshObjects": len(mesh_objs),
    "objects": len(bpy.context.scene.objects),
    "vertices": verts,
    "polygons": polys,
    "triangles": tris,
    "materials": len(mats),
    "images": imgs,
    "bboxMin": list(mins),
    "bboxMax": list(maxs),
    "dimensions": list(dims),
    "rendered": rendered,
}
with open(stats_path, "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)
print("INSPECT_STATS_OK", json.dumps({k: stats[k] for k in ("meshObjects","vertices","triangles","materials")}))
