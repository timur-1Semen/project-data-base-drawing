"""Render filter oli dengan Blender Cycles (modul bpy), tanpa layar.

python render.py [--hasil hasil] [--ukuran 1600] [--sampel 256] [--gambar produk ...]
GPU (OptiX, lalu CUDA) dipakai otomatis bila ada; jika tidak, memakai CPU.
"""
import argparse
import math
import os
import time

import bpy
from mathutils import Vector

DIR = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(DIR, "model")
SKALA = 0.01                                    # 100 mm = 1 unit Blender

#        warna (linear)         metal  kasar
MATERIAL = {
    "karet":  ((0.018, 0.018, 0.02), 0.0, 0.55),
    "baja":   ((0.62, 0.63, 0.66),   1.0, 0.32),
    "pegas":  ((0.35, 0.36, 0.38),   1.0, 0.28),
    "silikon": ((0.50, 0.07, 0.025), 0.0, 0.45),
    "kertas": ((0.80, 0.55, 0.22),   0.0, 0.85),
    "cat":    ((0.012, 0.055, 0.22), 0.0, 0.28),
}
#  file                  material   geser z (mm) pada gambar urai
BAGIAN = [
    ("01_gasket", "karet", -62),
    ("02_pelat_dasar", "baja", -42),
    ("03_katup_anti_balik", "silikon", -22),
    ("04_tutup_bawah", "baja", -6),
    ("05_tabung_tengah", "baja", 14),
    ("06_kertas_saring", "kertas", 82),
    ("07_tutup_atas", "baja", 100),
    ("08_pegas", "pegas", 112),
    ("09_kaleng", "cat", 202),
]
#  nama: (arah kamera, balik model, jenis, rasio lebar/tinggi)
GAMBAR = {
    "produk":   ((1, -1.6, 0.75), False, "utuh", 1.0),
    "bawah":    ((0.9, -1.4, 1.35), True, "utuh", 1.0),
    "potongan": ((1, -1, 0.55), False, "potongan", 1.0),
    "urai":     ((1, -1.6, 0.55), False, "urai", 0.5),
}


def pilih_perangkat():
    pref = bpy.context.preferences.addons["cycles"].preferences
    for jenis in ("OPTIX", "CUDA"):
        try:
            pref.compute_device_type = jenis
        except TypeError:
            continue
        pref.get_devices()
        gpu = [d for d in pref.devices if d.type == jenis]
        if gpu:
            for d in pref.devices:
                d.use = d.type == jenis
            return jenis, ", ".join(d.name for d in gpu)
    return "CPU", "tidak ada GPU"


def material(nama):
    warna, metal, kasar = MATERIAL[nama]
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*warna, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = kasar
    if nama == "cat":
        b.inputs["Coat Weight"].default_value = 0.5
        b.inputs["Coat Roughness"].default_value = 0.08
    return m


def muat(jenis, balik):
    induk = bpy.data.objects.new("filter", None)
    bpy.context.scene.collection.objects.link(induk)
    mats = {k: material(k) for k in MATERIAL}
    objs = []
    for nama, mat, geser in BAGIAN:
        path = os.path.join(MODEL, "potongan", nama + ".stl")
        if jenis != "potongan" or not os.path.exists(path):
            path = os.path.join(MODEL, nama + ".stl")
        bpy.ops.wm.stl_import(filepath=path, global_scale=SKALA)
        o = bpy.context.object
        o.data.materials.clear()
        o.data.materials.append(mats[mat])
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(28))
        if jenis == "urai":
            o.location.z = geser * SKALA
        o.parent = induk
        objs.append(o)
    if balik:
        induk.rotation_euler.x = math.pi
    bpy.context.view_layer.update()
    return objs


def lampu(nama, arah, jarak, ukuran, daya, pusat):
    d = bpy.data.lights.new(nama, "AREA")
    d.shape, d.size, d.size_y, d.energy = "RECTANGLE", *ukuran, daya
    o = bpy.data.objects.new(nama, d)
    bpy.context.scene.collection.objects.link(o)
    v = Vector(arah).normalized()
    o.location = pusat + v * jarak
    o.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()


def render(nama, a):
    arah, balik, jenis, rasio = GAMBAR[nama]
    perangkat, gpu = a.perangkat
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if perangkat != "CPU":
        pilih_perangkat()                       # preferensi ikut ter-reset
    sc = bpy.context.scene
    objs = muat(jenis, balik)
    titik = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector(min(p[i] for p in titik) for i in range(3))
    hi = Vector(max(p[i] for p in titik) for i in range(3))
    pusat = (lo + hi) / 2
    besar = max(1.0, (hi - lo).z / 1.6)

    # lantai yang hanya menangkap bayangan; latar putih
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, lo.z - 0.0005))
    bpy.context.object.is_shadow_catcher = True
    w = bpy.data.worlds.new("dunia")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.9, 0.95, 1, 1)
    bg.inputs[1].default_value = 0.45
    k = besar ** 2
    lampu("utama", (-1.2, -1.2, 1.5), 3 * besar, (1.6 * besar, 1.6 * besar), 75 * k, pusat)
    lampu("isi", (1.8, -0.7, 0.6), 3 * besar, (0.8 * besar, 2.4 * besar), 45 * k, pusat)
    lampu("tepi", (0.4, 1.6, 1.2), 3 * besar, (2 * besar, 1 * besar), 60 * k, pusat)

    c = bpy.data.cameras.new("kamera")
    c.lens = 85
    kam = bpy.data.objects.new("kamera", c)
    sc.collection.objects.link(kam)
    sc.camera = kam
    v = Vector(arah).normalized()
    kam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.resolution_y = a.ukuran
    r.resolution_x = int(a.ukuran * rasio)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lokasi, _ = kam.camera_fit_coords(dg, [x for p in titik for x in p])
    kam.location = pusat + (lokasi - pusat) * 1.12

    r.engine = "CYCLES"
    r.film_transparent = True
    sc.cycles.device = "CPU" if perangkat == "CPU" else "GPU"
    sc.cycles.samples = a.sampel
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_use_gpu = perangkat != "CPU"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.filepath = os.path.join(os.path.abspath(a.hasil), nama + ".png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"HASIL {nama}: {time.time() - t:.1f} detik | {perangkat} | "
          f"{r.resolution_x}x{r.resolution_y} | {a.sampel} sampel", flush=True)


if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("--hasil", default=os.path.join(DIR, "hasil"))
    q.add_argument("--ukuran", type=int, default=1600)
    q.add_argument("--sampel", type=int, default=256)
    q.add_argument("--gambar", nargs="+", choices=GAMBAR, default=list(GAMBAR))
    args = q.parse_args()
    os.makedirs(args.hasil, exist_ok=True)
    args.perangkat = pilih_perangkat()
    print("PERANGKAT:", *args.perangkat, flush=True)
    for g in args.gambar:
        render(g, args)
