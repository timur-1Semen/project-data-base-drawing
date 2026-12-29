# Filter oli spin-on

Model 3D contoh dari FreeCAD 26.3, dirender dengan Blender 5.2.6.

**Ukuran generik, bukan part number tertentu**: diameter 76 mm, tinggi 85 mm, ulir 3/4-16 UNF, gasket 71 × 62 mm. Jangan dipakai untuk produksi atau pencocokan part sebelum diganti dengan hasil pengukuran.

| File | Isi |
|---|---|
| `model/filter_oli.FCStd` | Model untuk dibuka di FreeCAD, 9 komponen |
| `model/filter_oli.glb` | Model berwarna untuk dilihat dan diputar, atau dipasang di web |
| `model/filter_oli_urai.glb` | Terurai mendatar, untuk slide |
| `model/filter_oli_potongan.glb` | Seperempat dibuka, bagian dalam terlihat |
| `model/filter_oli_animasi.glb` | Animasi 8,5 detik: menutup lalu membuka lagi |
| `model/filter_oli.step` | Format pertukaran untuk CAD lain |
| `model/*.stl`, `model/potongan/*.stl` | Mesh untuk render |
| `model/info.json` | Parameter dan hasil pemeriksaan geometri |
| `buat_model.py` | Pembuat model; ubah ukuran di `P`, lalu jalankan lagi |
| `render.py` | Render Blender: produk, bawah, potongan, urai |
| `buat_glb.py` | Pembuat keempat file GLB |
| `media/filter_oli_terurai.mp4`, `.gif` | Animasi terurai untuk PowerPoint |
| `buat_video.py` | Render frame animasi terurai untuk MP4 dan GIF |
| `render_colab.ipynb` | Menjalankan `render.py` di Google Colab |

Komponen di FCStd adalah solid jadi tanpa riwayat fitur. Untuk mengubah ukuran, ubah `buat_model.py`. Ukuran bagian dalam (elemen, katup, tabung) masih tertulis langsung di fungsinya, jadi perubahan diameter atau tinggi yang besar perlu penyesuaian di sana juga.
