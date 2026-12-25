"""Denemek için örnek hesaplar ve inşaatlar kurar. Yalnız geliştirme ortamında çalışır.
    .venv\\Scripts\\python ornek_veri.py
Bu şifreler herkesin görebildiği deneme şifreleridir, gerçek sunucuda kullanılmaz."""
import sys
from datetime import date, timedelta

from sqlalchemy import select

from app import ayar, guvenlik
from app.db import Oturumlar, Taban, motor, simdi
from app.modeller import Gelir, Harcama, Kullanici, Proje

MUSTERI = ("ornek@example.com", "Ornek-insaat-34")
YONETICI = ("yonetim@example.com", "Ornek-yonetim-34")
B = date.today()


def h(kat, acik, firma, tutar, gun, miktar=0.0, birim="", odenen=None, vade=None, tur="havale"):
    return dict(kategori=kat, aciklama=acik, firma=firma, tutar_kurus=tutar * 100, odenen_kurus=(tutar if odenen is None else odenen) * 100,
                tarih=B - timedelta(days=gun), miktar_binde=round(miktar * 1000), birim=birim,
                vade=B + timedelta(days=vade) if vade is not None else None, odeme_turu=tur)


CAMLIK = [
    h("arsa", "Ruhsat ve proje çizimi", "Yıldız Mimarlık", 685_000, 210), h("arsa", "Belediye harçları", "", 412_000, 205),
    h("hafriyat", "Temel kazısı", "Kaya Hafriyat", 540_000, 190, 60, "sefer"),
    h("demir", "Temel demiri", "Ahmet Demir Çelik", 812_000, 175, 28, "ton"), h("beton", "C30 temel betonu", "Kuzey Beton", 756_000, 170, 270, "m³"),
    h("iscilik", "Kalıp ve demir ustası", "Hüseyin Usta", 940_000, 150), h("demir", "Kat demiri", "Ahmet Demir Çelik", 1_240_000, 120, 41.5, "ton", 900_000, 12, "cek"),
    h("beton", "C30 kat betonu", "Kuzey Beton", 1_386_000, 110, 480, "m³", 1_000_000, -3), h("duvar", "Gazbeton", "Bims Yapı", 468_000, 80, 390, "m³"),
    h("cati", "Çatı ve su yalıtımı", "Egemen Çatı", 395_000, 55), h("elektrik", "Kablo ve pano", "Işık Elektrik", 372_000, 48, odenen=200_000, vade=25),
    h("tesisat", "Su tesisatı", "Yılmaz Tesisat", 418_000, 45), h("asansor", "Asansör peşinatı", "Şahin Asansör", 1_150_000, 30, odenen=450_000, vade=60),
    h("iscilik", "Sıva ustası", "Hüseyin Usta", 610_000, 20, odenen=400_000), h("makine", "Vinç kirası", "", 144_000, 15, 12, "gün", tur="nakit"),
    h("vergi", "SGK primleri", "", 238_000, 10), h("kaplama", "Seramik", "Doğu Seramik", 326_000, 4, 820, "m²", 100_000, 1),
]
DERE = [h("arsa", "Ruhsat", "Yıldız Mimarlık", 290_000, 40), h("hafriyat", "Kazı ve dolgu", "Kaya Hafriyat", 265_000, 25, 31, "sefer"),
        h("demir", "Temel demiri", "Ahmet Demir Çelik", 465_000, 6, 15, "ton", 0, 20, "cek")]


def kur():
    Taban.metadata.create_all(motor)
    with Oturumlar() as db:
        for (eposta, sifre), ad, rol in ((MUSTERI, "Mehmet Örnek", "kullanici"), (YONETICI, "Örnek Yönetici", "yonetici")):
            if db.scalar(select(Kullanici).where(Kullanici.eposta == eposta)):
                sys.exit("Örnek hesaplar zaten var.")
            db.add(Kullanici(ad=ad, eposta=eposta, sifre_hash=guvenlik.sifre_hash(sifre), rol=rol, dogrulandi=True, kosul_onayi=simdi(),
                             firma="Örnek Yapı" if rol == "kullanici" else "", deneme=rol == "kullanici",
                             plan="usta" if rol == "kullanici" else "ucretsiz", plan_bitis=B + timedelta(days=30) if rol == "kullanici" else None))
        db.flush()
        k = db.scalar(select(Kullanici.id).where(Kullanici.eposta == MUSTERI[0]))
        for ad, adres, m2, butce, liste in (("Çamlık Apartmanı", "Bahçe Mah. Çamlık Sok. No 7", 1450, 14_500_000, CAMLIK), ("Dere Evleri", "", 620, 7_000_000, DERE)):
            p = Proje(kullanici_id=k, ad=ad, adres=adres, m2=m2, butce_kurus=butce * 100, baslangic=B - timedelta(days=210))
            db.add(p)
            db.flush()
            db.add_all(Harcama(kullanici_id=k, proje_id=p.id, **x) for x in liste)
            if ad.startswith("Çam"):
                db.add_all([Gelir(kullanici_id=k, proje_id=p.id, aciklama="2 numaralı daire", firma="Selma Aydın", tutar_kurus=6_400_000_00, odenen_kurus=6_400_000_00, tarih=B - timedelta(days=60)),
                            Gelir(kullanici_id=k, proje_id=p.id, aciklama="5 numaralı daire", firma="Kemal Aksoy", tutar_kurus=6_900_000_00, odenen_kurus=2_500_000_00, tarih=B - timedelta(days=18), vade=B + timedelta(days=8))])
        db.commit()
    print("Örnek veri hazır. Giriş bilgileri bu dosyanın başında.")


if __name__ == "__main__":
    if ayar.URETIM:
        sys.exit("Üretimde örnek veri kurulmaz.")
    kur()
