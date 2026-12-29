"""Model 3D filter oli tipe spin-on, dibuat dengan FreeCAD 26.3.

Jalankan dari GUI FreeCAD (Macro) atau:  freecadcmd buat_model.py
Semua ukuran dalam mm. Ukuran GENERIK, bukan salinan part number tertentu:
ubah nilai di P agar cocok dengan part yang diukur.
"""
import json
import math
import os

import FreeCAD as App
import Mesh
import MeshPart
import Part
from FreeCAD import Vector as V

P = dict(
    diameter=76.0,         # diameter luar kaleng
    tinggi=85.0,           # tinggi total dari muka gasket
    tebal_kaleng=0.8,
    radius_kubah=9.0,
    jumlah_alur=15,        # alur untuk kunci filter
    ulir_mayor=19.05,      # 3/4-16 UNF
    ulir_pitch=25.4 / 16,
    gasket_od=71.0,
    gasket_id=62.0,
    lubang_masuk=8,
    lubang_masuk_dia=6.0,
    lipatan_kertas=45,
)

try:
    DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    DIR = os.getcwd()
OUT = os.path.join(DIR, "model")
Z = V(0, 0, 1)
O = V(0, 0, 0)


def putar(titik):
    """Solid putar dari profil tertutup [(r, z), ...] mengelilingi sumbu Z."""
    w = Part.makePolygon([V(r, 0, z) for r, z in titik + titik[:1]])
    return Part.Face(w).revolve(O, Z, 360)


def silinder(r, z0, z1, x=0, y=0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def keliling(n, r, fase=0.0):
    for i in range(n):
        a = 2 * math.pi * i / n + fase
        yield r * math.cos(a), r * math.sin(a)


def kaleng():
    R, H, t = P["diameter"] / 2, P["tinggi"], P["tebal_kaleng"]
    f = P["radius_kubah"]

    def isi(off):
        r, h, k = R - off, H - off, f - off
        s = silinder(r, 2.5, h)
        tepi = [e for e in s.Edges if len(e.Vertexes) == 1
                and abs(e.CenterOfMass.z - h) < 1e-6]
        s = s.makeFillet(k, tepi)
        potong = []
        for x, y in keliling(P["jumlah_alur"], R + 3.2):
            c = silinder(5 + off, H - 20, H + 5, x, y)
            potong.append(c.fuse(Part.makeSphere(5 + off, V(x, y, H - 20))))
        return s.cut(potong)

    # lipatan (seam) di pangkal kaleng
    seam = silinder(R + 1.2, 2.5, 7.0)
    seam = seam.makeFillet(1.1, [e for e in seam.Edges if len(e.Vertexes) == 1
                                 and e.Curve.TypeId == "Part::GeomCircle"])
    return isi(0).fuse(seam).cut(isi(t)).removeSplitter()


def bos_berulir(rm, minor, p):
    """Bos tengah dengan ulir dalam UN 60 derajat, dibuat terpisah.

    Memotong ulir langsung pada pelat utuh bisa gagal tanpa pesan error di
    OpenCASCADE, maka ulir dipotong pada silinder polos dan hasilnya dicek.
    """
    bos = silinder(11.5, 3, 14).cut(silinder(minor, 2, 15))
    z0, lebih = 3 - 1.5 * p, 0.05
    helix = Part.makeHelix(p, 11 + 3 * p, minor)
    helix.translate(V(0, 0, z0))
    puncak = p / 16
    dasar = 7 * p / 16 + lebih * math.tan(math.pi / 6)
    r = minor - lebih
    prof = Part.makePolygon([V(r, 0, z0 - dasar), V(rm, 0, z0 - puncak),
                             V(rm, 0, z0 + puncak), V(r, 0, z0 + dasar),
                             V(r, 0, z0 - dasar)])
    hasil = bos.cut(Part.Wire(helix).makePipeShell([prof], True, True))
    # volume alur: luas trapesium x keliling di titik berat x jumlah lilitan
    t = rm - minor
    luas = t * (7 * p / 8 + p / 8) / 2
    rc = minor + t * (7 / 8 + 2 / 8) / (3 * (7 / 8 + 1 / 8))
    teori = luas * 2 * math.pi * rc * 11 / p
    nyata = bos.Volume - hasil.Volume
    if abs(nyata / teori - 1) > 0.05:
        raise RuntimeError(f"Ulir gagal: terpotong {nyata:.0f}, "
                           f"seharusnya {teori:.0f} mm3")
    print(f"Ulir OK: terpotong {nyata:.1f} mm3, teori {teori:.1f} mm3")
    return hasil


def pelat_dasar():
    R = P["diameter"] / 2 - P["tebal_kaleng"]
    rm = P["ulir_mayor"] / 2
    p = P["ulir_pitch"]
    minor = rm - 0.5413 * p                      # 5/8 H
    s = silinder(R, 3, 7).cut(silinder(11.5, 2, 8))
    s = s.cut([silinder(P["lubang_masuk_dia"] / 2, 2, 8, x, y)
               for x, y in keliling(P["lubang_masuk"], 18.5)])
    alur = silinder(P["gasket_od"] / 2, 2, 5).cut(
        silinder(P["gasket_id"] / 2, 1, 6))
    s = s.cut(alur).fuse(bos_berulir(rm, minor, p))
    c = rm + 0.4 - minor
    return s.cut(Part.makeCone(rm + 0.4, minor, c, V(0, 0, 3)))


def gasket():
    a, b = P["gasket_id"] / 2, P["gasket_od"] / 2
    s = silinder(b, 0, 5).cut(silinder(a, -1, 6))
    return s.makeFillet(0.8, [e for e in s.Edges if len(e.Vertexes) == 1
                              and e.Curve.TypeId == "Part::GeomCircle"
                              and abs(e.CenterOfMass.z) < 1e-6])


def katup_anti_balik():
    return putar([(11.7, 7.6), (12.9, 7.6), (12.9, 9.9), (17, 9.9), (27, 7.8),
                  (27, 7.0), (28, 7.0), (28, 8.6), (17.2, 11.4), (11.7, 11.4)])


def tutup(z, bawah):
    luar = silinder(32, z, z + 0.6)
    bibir = silinder(32, z, z + 4).cut(silinder(31.4, z - 1, z + 5))
    if bawah:
        return luar.cut(silinder(12.6, z - 1, z + 1)).fuse(bibir).removeSplitter()
    bibir.translate(V(0, 0, -3.4))
    return luar.fuse(bibir).removeSplitter()


def kertas(z0, z1):
    """Kertas saring berlipat: pita zig-zag setebal 0,4 mm."""
    n, ro, ri, t = P["lipatan_kertas"], 31.0, 14.0, 0.4
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n
        r = ro if i % 2 == 0 else ri
        pts.append((r * math.cos(a), r * math.sin(a)))

    def geser(d):
        out, m = [], len(pts)
        for i in range(m):
            garis = []
            for (ax, ay), (bx, by) in ((pts[i - 1], pts[i]),
                                       (pts[i], pts[(i + 1) % m])):
                L = math.hypot(bx - ax, by - ay)
                nx, ny = -(by - ay) / L, (bx - ax) / L     # ke arah dalam
                garis.append((nx, ny, nx * ax + ny * ay + d))
            (a1, b1, c1), (a2, b2, c2) = garis
            D = a1 * b2 - a2 * b1
            q = ((c1 * b2 - c2 * b1) / D, (a1 * c2 - a2 * c1) / D)
            # ujung lancip dipangkas agar tidak menembus tabung/tutup
            r = math.hypot(*q)
            batas = min(max(r, 12.7), 31.3)
            out.append(V(q[0] * batas / r, q[1] * batas / r, z0))
        return Part.Face(Part.makePolygon(out + out[:1]))

    h = V(0, 0, z1 - z0)
    return geser(-t / 2).extrude(h).cut(geser(t / 2).extrude(h))


def tabung_tengah(z0, z1):
    s = silinder(12.5, z0, z1).cut(silinder(11.9, z0 - 1, z1 + 1))
    bor = []
    for k in range(6):
        z = z0 + 6 + k * (z1 - z0 - 12) / 5
        for i in range(4):
            a = 90 * i + (45 if k % 2 else 0)
            c = Part.makeCylinder(2, 20, V(0, 0, z), V(1, 0, 0))
            c.rotate(O, Z, a)
            bor.append(c)
    return s.cut(bor)


def pegas(z0, z1):
    r, d = 10.0, 1.6
    h = z1 - z0 - d
    helix = Part.makeHelix(h / 3.5, h, r)
    helix.translate(V(0, 0, z0 + d / 2))
    prof = Part.Wire(Part.makeCircle(d / 2, V(r, 0, z0 + d / 2), V(0, 1, 0)))
    return Part.Wire(helix).makePipeShell([prof], True, True)


def ke_stl(shape, nama, sudut):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05,
                               AngularDeflection=sudut, Relative=False)
    m.write(os.path.join(OUT, nama))
    return m


def main():
    atas = P["tinggi"] - P["tebal_kaleng"]
    zt = P["tinggi"] - 17.0
    bagian = [
        ("01_gasket", "Gasket karet", gasket(), (0.03, 0.03, 0.03)),
        ("02_pelat_dasar", "Pelat dasar berulir", pelat_dasar(), (0.7, 0.7, 0.72)),
        ("03_katup_anti_balik", "Katup anti balik", katup_anti_balik(), (0.75, 0.2, 0.08)),
        ("04_tutup_bawah", "Tutup elemen bawah", tutup(11.4, True), (0.7, 0.7, 0.72)),
        ("05_tabung_tengah", "Tabung tengah", tabung_tengah(12.0, zt), (0.7, 0.7, 0.72)),
        ("06_kertas_saring", "Kertas saring", kertas(12.0, zt), (0.9, 0.72, 0.35)),
        ("07_tutup_atas", "Tutup elemen atas", tutup(zt, False), (0.7, 0.7, 0.72)),
        ("08_pegas", "Pegas", pegas(zt + 0.6, atas), (0.5, 0.5, 0.52)),
        ("09_kaleng", "Kaleng", kaleng(), (0.05, 0.16, 0.42)),
    ]
    os.makedirs(os.path.join(OUT, "potongan"), exist_ok=True)
    # seperempat bagian depan dibuang untuk gambar potongan
    kuadran = Part.makeBox(60, 60, 120, V(0, -60, -10))
    doc = App.newDocument("filter_oli")
    grup = doc.addObject("App::Part", "Filter_Oli")
    objs, info = [], []
    for nama, label, s, warna in bagian:
        if s.ShapeType == "Compound" and len(s.Solids) == 1:
            s = s.Solids[0]
        o = doc.addObject("Part::Feature", "P" + nama)
        o.Label, o.Shape = label, s
        if o.ViewObject:
            o.ViewObject.ShapeColor = warna
        grup.addObject(o)
        objs.append(o)
        m = ke_stl(s, nama + ".stl", 0.3 if nama == "08_pegas" else 0.12)
        if nama not in ("05_tabung_tengah", "08_pegas"):
            ke_stl(s.cut(kuadran), os.path.join("potongan", nama + ".stl"), 0.12)
        b = s.BoundBox
        info.append(dict(file=nama + ".stl", nama=label, valid=s.isValid(),
                         solid=len(s.Solids), mesh_tertutup=m.isSolid(),
                         segitiga=m.CountFacets, volume_mm3=round(s.Volume, 1),
                         z=[round(b.ZMin, 2), round(b.ZMax, 2)],
                         diameter=round(max(b.XLength, b.YLength), 2)))
    doc.recompute()
    doc.saveAs(os.path.join(OUT, "filter_oli.FCStd"))
    Part.export(objs, os.path.join(OUT, "filter_oli.step"))
    tabrakan = []
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            v = a.Shape.common(b.Shape).Volume
            if v > 0.01:
                tabrakan.append([a.Label, b.Label, round(v, 2)])
    with open(os.path.join(OUT, "info.json"), "w") as f:
        json.dump(dict(freecad=".".join(App.Version()[:3]), parameter=P,
                       bagian=info, tabrakan=tabrakan), f, indent=1)
    for x in info:
        print(x)
    print("TABRAKAN:", tabrakan)


main()
