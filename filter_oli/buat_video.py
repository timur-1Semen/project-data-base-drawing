"""Render frame video filter oli membuka (terurai), untuk MP4/GIF presentasi.

python buat_video.py [--hasil frame] [--lebar 1280] [--sampel 16] [--bagian 0/1]
Frame 000 = tertutup, frame terakhir = terurai penuh. --bagian i/n membagi
frame ke n proses. GPU dipakai otomatis bila ada.
"""
import argparse
import math
import os
import time

import bpy
from mathutils import Vector

import render as r

GERAK = 60          # jumlah langkah dari tertutup ke terurai (2,5 detik, 24 fps)
TENGAH = 70         # mm, sama seperti buat_glb.py


def main():
    q = argparse.ArgumentParser()
    q.add_argument("--hasil", default="frame")
    q.add_argument("--lebar", type=int, default=1280)
    q.add_argument("--sampel", type=int, default=16)
    q.add_argument("--bagian", default="0/1")
    q.add_argument("--hanya", type=int, nargs="*")
    q.add_argument("--thread", type=int, default=0)
    a = q.parse_args()
    i, n = map(int, a.bagian.split("/"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    perangkat, _ = r.pilih_perangkat()
    sc = bpy.context.scene
    objs = r.muat("urai", False)
    objs[0].parent.rotation_euler.y = math.pi / 2
    buka = [o.location.z - TENGAH * r.SKALA for o in objs]

    w = bpy.data.worlds.new("dunia")
    sc.world = w
    w.use_nodes = True
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.9, 0.95, 1, 1)
    bg.inputs[1].default_value = 0.6
    pusat = Vector((0.425, 0, 0))
    r.lampu("utama", (-0.8, -1.2, 1.5), 5, (4, 2.5), 330, pusat)
    r.lampu("isi", (1.4, -1.0, 0.3), 5, (2, 3), 130, pusat)
    r.lampu("tepi", (0.2, 1.5, 1.2), 5, (4, 1.5), 200, pusat)

    c = bpy.data.cameras.new("kamera")
    c.lens = 85
    kam = bpy.data.objects.new("kamera", c)
    sc.collection.objects.link(kam)
    sc.camera = kam
    v = Vector((-0.55, -1, 0.42)).normalized()
    kam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    rd = sc.render
    rd.resolution_x, rd.resolution_y = a.lebar, a.lebar * 9 // 16

    def pose(t):
        for o, z in zip(objs, buka):
            o.location.z = z * t
        bpy.context.view_layer.update()

    def pas(t, longgar):
        pose(t)
        x = [k for o in objs for p in o.data.vertices for k in o.matrix_world @ p.co]
        dg = bpy.context.evaluated_depsgraph_get()
        lokasi, _ = kam.camera_fit_coords(dg, x)
        return lokasi + v * (lokasi - pusat).length * longgar

    dekat, jauh = pas(0, 0.5), pas(1, 0.06)

    rd.engine = "CYCLES"
    rd.film_transparent = True
    rd.use_persistent_data = True
    if a.thread:
        rd.threads_mode, rd.threads = "FIXED", a.thread
    cy = sc.cycles
    cy.device = "CPU" if perangkat == "CPU" else "GPU"
    cy.samples = a.sampel
    cy.max_bounces = 5
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_use_gpu = perangkat != "CPU"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    rd.image_settings.file_format = "PNG"
    rd.image_settings.color_mode = "RGBA"
    os.makedirs(a.hasil, exist_ok=True)
    for f in a.hanya if a.hanya is not None else range(i, GERAK + 1, n):
        path = os.path.join(os.path.abspath(a.hasil), f"{f:03d}.png")
        if os.path.exists(path):
            continue
        s = f / GERAK
        t = s * s * (3 - 2 * s)
        pose(t)
        kam.location = dekat.lerp(jauh, t)
        rd.filepath = path
        mulai = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f} {time.time() - mulai:.1f} detik | {perangkat}", flush=True)


main()
