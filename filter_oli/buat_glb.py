"""Buat file GLB (untuk PowerPoint atau web) dari STL di model/.

python buat_glb.py      -> model/filter_oli.glb            utuh, berdiri
                           model/filter_oli_potongan.glb   seperempat dibuka, berdiri
                           model/filter_oli_urai.glb       terurai, mendatar
                           model/filter_oli_animasi.glb    menutup lalu membuka, mendatar
"""
import math
import os

import bpy

import render as r

NAMA = ["Gasket", "Pelat dasar berulir", "Katup anti balik",
        "Tutup elemen bawah", "Tabung tengah", "Kertas saring",
        "Tutup elemen atas", "Pegas", "Kaleng"]
FPS = 24
# detik: (posisi terurai 0..1); mulai dan selesai terurai agar bingkainya muat
WAKTU = [(0, 1), (1.5, 1), (4, 0), (5.5, 0), (8, 1), (8.5, 1)]

# PowerPoint memakai cahaya terang: logam cerah tampak putih dan hilang di slide
r.MATERIAL["baja"] = ((0.19, 0.20, 0.22), 0.55, 0.45)
r.MATERIAL["pegas"] = ((0.07, 0.075, 0.08), 0.55, 0.40)
r.MATERIAL["kertas"] = ((0.62, 0.36, 0.10), 0.0, 0.85)
TENGAH = 70    # mm, agar titik tengah saat terurai = saat tertutup


def buat(jenis, animasi=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = r.muat(jenis, False)
    induk = objs[0].parent
    induk.name = "Filter oli"
    induk.scale = (0.1, 0.1, 0.1)                # GLB memakai meter
    if jenis == "urai":
        induk.rotation_euler.y = math.pi / 2     # mendatar, pas untuk slide
    if jenis == "potongan":
        induk.rotation_euler.z = -math.pi / 4    # bukaan menghadap ke depan
    for o, nama in zip(objs, NAMA):
        o.name = o.data.name = nama
    sc = bpy.context.scene
    if animasi:
        sc.render.fps = FPS
        sc.frame_start, sc.frame_end = 0, int(WAKTU[-1][0] * FPS)
        for o in objs:
            z = o.location.z - TENGAH * r.SKALA
            for detik, buka in WAKTU:
                o.location.z = z * buka
                o.keyframe_insert("location", frame=detik * FPS)
        sc.frame_set(0)
    bpy.context.view_layer.update()
    akhiran = "_animasi" if animasi else "" if jenis == "utuh" else "_" + jenis
    path = os.path.join(r.MODEL, f"filter_oli{akhiran}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB",
                              export_animations=animasi,
                              export_animation_mode="SCENE",
                              export_anim_scene_split_object=False)
    print("GLB", os.path.basename(path), os.path.getsize(path) // 1024, "KB", flush=True)


if __name__ == "__main__":
    buat("utuh")
    buat("potongan")
    buat("urai")
    buat("urai", animasi=True)
