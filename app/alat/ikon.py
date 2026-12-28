"""Membuat semua ukuran ikon dari alat/logo.webp.   python alat/ikon.py

logo.webp berbentuk persegi dan terisi penuh. Yang terlihat sebagai ikon hanya dua pertiga bagian tengahnya.
"""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
LOGO = Image.open(APP / "alat/logo.webp").convert("RGB")


def potong(bagian: float, ukuran: int, sudut: float = 0) -> Image.Image:
    """Bagian tengah logo selebar `bagian` dari 108 satuan ikon Android, bila perlu dengan sudut membulat."""
    tepi = LOGO.width * (1 - bagian / 108) / 2
    gambar = LOGO.resize((ukuran, ukuran), Image.LANCZOS, box=(tepi, tepi, LOGO.width - tepi, LOGO.width - tepi))
    if sudut:
        topeng = Image.new("L", (ukuran * 4, ukuran * 4))
        ImageDraw.Draw(topeng).rounded_rectangle((0, 0, ukuran * 4 - 1, ukuran * 4 - 1), sudut * ukuran * 4, fill=255)
        gambar.putalpha(topeng.resize((ukuran, ukuran), Image.LANCZOS))
    return gambar


def webp(gambar: Image.Image, tujuan: Path, mutu: int) -> None:
    """Disimpan tanpa kompresi susut bila hasilnya lebih kecil, seperti pada gambar berwarna rata."""
    hasil = []
    for pilihan in ({"lossless": True}, {"quality": mutu}):
        isi = BytesIO()
        gambar.save(isi, "WEBP", method=6, **pilihan)
        hasil.append(isi.getvalue())
    tujuan.write_bytes(min(hasil, key=len))


# Android memotong sendiri bentuknya, jadi gambarnya penuh. Yang terlihat hanya 72 satuan di tengah.
webp(potong(108, 432), APP / "android/res/drawable-nodpi/ikon.webp", 88)
# Web: ikon biasa bersudut membulat, ikon "maskable" dipotong oleh HP, iPhone memerlukan PNG.
webp(potong(72, 192, 0.225), APP / "public/ikon-192.webp", 80)
webp(potong(72, 512, 0.225), APP / "public/ikon-512.webp", 76)
webp(potong(82, 512), APP / "public/ikon-penuh-512.webp", 76)
potong(72, 180).quantize(192, dither=Image.Dither.FLOYDSTEINBERG).save(APP / "public/ikon-180.png", optimize=True)
potong(72, 48, 0.2).save(APP / "public/ikon-48.png", optimize=True)
for berkas in [*sorted((APP / "public").glob("ikon-*")), APP / "android/res/drawable-nodpi/ikon.webp"]:
    print(f"{berkas.name:22} {berkas.stat().st_size / 1024:6.1f} KB")
