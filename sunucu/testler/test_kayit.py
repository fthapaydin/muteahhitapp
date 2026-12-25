import io
from datetime import date, timedelta

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import update

from app import hizli
from app.db import Oturumlar, simdi
from app.modeller import Harcama, Kullanici

from .conftest import harcama


def test_kaca_geldi(hasan, insaat):
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, miktar=5, birim="ton", odenen_kurus=100_000_00, vade="2027-01-15", firma="Ahmet Demir"))
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, kategori="beton", tutar_kurus=60_000_00, odenen_kurus=60_000_00))
    hasan("POST", "/gelirler", 201, json={"proje_id": insaat, "tutar_kurus": 300_000_00, "odenen_kurus": 50_000_00, "tarih": "2026-12-21"})
    p = hasan("GET", f"/projeler/{insaat}", 200).json()
    assert (p["gider_kurus"], p["borc_kurus"], p["kar_kurus"], p["kasa_kurus"], p["m2_kurus"]) == (
        200_000_00, 40_000_00, 100_000_00, -110_000_00, 200_00)
    assert [d["kategori"] for d in p["dagilim"]] == ["demir", "beton"]
    assert p["aylik"] == [{"ay": "2026-12", "gider_kurus": 200_000_00, "gelir_kurus": 300_000_00}]
    o = hasan("GET", "/ozet", 200).json()
    assert o["projeler"][0]["dagilim"] == p["dagilim"]
    assert o["toplam"]["gider_kurus"] == 200_000_00 and o["yaklasan"][0]["kalan_kurus"] == 40_000_00


def test_odeme_borcu_kapatir(hasan, insaat):
    h = hasan("POST", "/harcamalar", 201, json=harcama(insaat, vade="2027-01-15")).json()
    hasan("POST", f"/harcamalar/{h['id']}/odeme", 422, json={"tutar_kurus": 140_000_01})
    h = hasan("POST", f"/harcamalar/{h['id']}/odeme", 200, json={"tutar_kurus": 40_000_00}).json()
    assert h["kalan_kurus"] == 100_000_00
    h = hasan("POST", f"/harcamalar/{h['id']}/odeme", 200, json={"tutar_kurus": 100_000_00}).json()
    assert h["kalan_kurus"] == 0 and h["vade"] is None


@pytest.mark.parametrize("degis,alan", [
    ({"tutar_kurus": 0}, "tutar_kurus"), ({"tutar_kurus": -5}, "tutar_kurus"), ({"tutar_kurus": 1.5}, "tutar_kurus"),
    ({"tutar_kurus": 10 ** 14}, "tutar_kurus"), ({"kategori": "yok"}, "kategori"), ({"birim": "litre"}, "birim"),
    ({"tarih": "1990-01-01"}, "tarih"), ({"tarih": "31.12.2026"}, "tarih"), ({"miktar": -1}, "miktar"),
    ({"aciklama": "x" * 161}, "aciklama"), ({"odenen_kurus": 999_999_999_00}, "genel"), ({"kullanici_id": 1}, "kullanici_id"),
])
def test_harcama_kontrolleri(hasan, insaat, degis, alan):
    assert alan in hasan("POST", "/harcamalar", 422, json=harcama(insaat, **degis)).json()["alanlar"]


def test_yazi_temizlenir(hasan, insaat):
    h = hasan("POST", "/harcamalar", 201, json=harcama(insaat, firma="  Ahmet\u202e \x00  Yapı\n", notlar="bir\r\n\n\n\niki")).json()
    assert h["firma"] == "Ahmet Yapı" and h["notlar"] == "bir\n\niki"


def test_baskasinin_kaydi_gorunmez(hasan, insaat, yeni):
    h = hasan("POST", "/harcamalar", 201, json=harcama(insaat)).json()["id"]
    g = hasan("POST", "/gelirler", 201, json={"proje_id": insaat, "tutar_kurus": 5, "tarih": "2026-12-21"}).json()["id"]
    b = yeni("baska@example.com")
    kendi = b("POST", "/projeler", 201, json={"ad": "Kendi"}).json()["id"]
    for y, u, v in [("GET", f"/projeler/{insaat}", None), ("PUT", f"/projeler/{insaat}", {"ad": "Ele geçti"}),
                    ("DELETE", f"/projeler/{insaat}", None), ("GET", f"/projeler/{insaat}/rapor.xlsx", None),
                    ("POST", "/harcamalar", harcama(insaat)), ("PUT", f"/harcamalar/{h}", harcama(kendi)),
                    ("DELETE", f"/harcamalar/{h}", None), ("POST", f"/harcamalar/{h}/odeme", {"tutar_kurus": 1}),
                    ("PUT", f"/gelirler/{g}", {"proje_id": kendi, "tutar_kurus": 5, "tarih": "2026-12-21"}),
                    ("POST", "/harcamalar/toplu", {"proje_id": insaat, "istemci_id": "abcdefgh", "satirlar": [{"kategori": "demir", "tutar_kurus": 1, "tarih": "2026-12-21"}]}),
                    ("POST", f"/cop/harcama/{h}/geri-al", None)]:
        b(y, u, 404, json=v)
    assert b("GET", f"/harcamalar?proje_id={insaat}", 200).json()["adet"] == 0
    assert b("GET", "/fiyat-gecmisi?kategori=demir&birim=ton", 200).json() == []
    # kendi kaydını başkasının inşaatına da taşıyamaz
    kh = b("POST", "/harcamalar", 201, json=harcama(kendi)).json()["id"]
    b("PUT", f"/harcamalar/{kh}", 404, json=harcama(insaat))


def test_ayni_istek_iki_kez_yazilmaz(hasan, insaat):
    v = harcama(insaat, istemci_id="telefon-0001")
    assert hasan("POST", "/harcamalar", 201, json=v).json()["id"] == hasan("POST", "/harcamalar", 201, json=v).json()["id"]


def test_surum_catismasi(hasan, insaat):
    h = hasan("POST", "/harcamalar", 201, json=harcama(insaat)).json()
    hasan("PUT", f"/harcamalar/{h['id']}", 200, json=harcama(insaat, surum=1, aciklama="telefon"))
    assert hasan("PUT", f"/harcamalar/{h['id']}", 409, json=harcama(insaat, surum=1, aciklama="masaüstü")).json()["kod"] == "surum"


def test_liste_filtre_ve_arama(hasan, insaat):
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, firma="İnci Işık Şti", odenen_kurus=140_000_00))
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, kategori="beton", aciklama="%50 peşin"))
    al = lambda q: hasan("GET", f"/harcamalar?{q}", 200).json()["adet"]  # noqa: E731
    assert al("") == 2 and al("kategori=beton") == 1 and al("durum=borclu") == 1 and al("ara=inci") == 1
    assert al("ara=%25") == 1 and al("bas=2026-12-21") == 0 and al("bit=2026-12-20") == 2


def test_cop_kutusu(hasan, insaat):
    h = hasan("POST", "/harcamalar", 201, json=harcama(insaat, aciklama="yanlışlıkla")).json()["id"]
    hasan("DELETE", f"/harcamalar/{h}", 204)
    assert hasan("GET", f"/projeler/{insaat}", 200).json()["gider_kurus"] == 0
    assert hasan("GET", "/cop", 200).json()[0]["ad"] == "yanlışlıkla"
    hasan("POST", f"/cop/harcama/{h}/geri-al", 204)
    hasan("DELETE", f"/projeler/{insaat}", 204)
    assert hasan("GET", "/harcamalar", 200).json()["adet"] == 0
    hasan("POST", f"/cop/insaat/{insaat}/geri-al", 204)
    assert hasan("GET", f"/projeler/{insaat}", 200).json()["gider_kurus"] == 140_000_00


def test_cop_30_gun_sonra_bosalir(hasan, insaat):
    from app.rota_kayit import cop_bosalt
    for gun in (31, 5):
        h = hasan("POST", "/harcamalar", 201, json=harcama(insaat)).json()["id"]
        with Oturumlar() as db:
            db.execute(update(Harcama).where(Harcama.id == h).values(silindi=simdi() - timedelta(days=gun)))
            db.commit()
            cop_bosalt(db)
    assert len(hasan("GET", "/cop", 200).json()) == 1


def test_plan_bitince_sinir(hasan, insaat):
    with Oturumlar() as db:
        db.execute(update(Kullanici).values(plan_bitis=date.today() - timedelta(days=1)))
        db.commit()
    assert hasan("POST", "/projeler", 402, json={"ad": "İkinci"}).json()["kod"] == "plan"
    hasan("GET", f"/projeler/{insaat}/rapor.pdf", 402)
    hasan("GET", f"/projeler/{insaat}/rapor.xlsx", 200)  # kendi verisi her planda indirilebilir
    hasan("POST", "/harcamalar", 201, json=harcama(insaat))
    # silip geri alarak sınır aşılamaz
    hasan("DELETE", f"/projeler/{insaat}", 204)
    hasan("POST", "/projeler", 201, json={"ad": "İkinci"})
    hasan("POST", f"/cop/insaat/{insaat}/geri-al", 402)


def test_fiyat_hafizasi_ve_firmalar(hasan, insaat):
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, miktar=5, birim="ton", firma="AHMET IŞIK", tarih="2026-11-01"))
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, miktar=2.5, birim="ton", tutar_kurus=75_000_00, firma="Ahmet Işık"))
    f = hasan("GET", "/fiyat-gecmisi?kategori=demir&birim=ton", 200).json()
    assert [x["birim_fiyat_kurus"] for x in f] == [30_000_00, 28_000_00]
    firmalar = hasan("GET", "/firmalar", 200).json()
    assert len(firmalar) == 1 and firmalar[0]["borc_kurus"] == 215_000_00


@pytest.mark.parametrize("yazi,beklenen", [
    ("5 ton demir 140 bin Ahmet Yapı'dan", ("demir", 5, "ton", 140_000_00, "Ahmet Yapı")),
    ("240 m3 beton tanesi yok 504.000 tl", ("beton", 240, "m³", 504_000_00, "")),
    ("5 ton demir tonu 28 bin", ("demir", 5, "ton", 140_000_00, "")),
    ("asansör 1,5 milyon", ("asansor", 0, "", 1_500_000_00, "")),
    ("1 milyon 250 bin arsa", ("arsa", 0, "", 1_250_000_00, "")),
    ("2 buçuk milyon işçilik", ("iscilik", 0, "", 2_500_000_00, "")),
    ("3 usta yevmiye 7500", ("iscilik", 0, "", 7_500_00, "")),
    ("elektrik kablosu 12.500,50 lira", ("elektrik", 0, "", 12_500_50, "")),
    ("merhaba", (None, 0, "", None, "")),
])
def test_hizli_yazma(yazi, beklenen):
    s = hizli.coz(yazi)
    assert (s["kategori"], s["miktar"], s["birim"], s["tutar_kurus"], s["firma"]) == beklenen


@pytest.mark.parametrize("yazi,ad,firma", [
    ("dün 6 ton demir tonu 33 bin Ahmet Demir Çelik'ten", "Demir", "Ahmet Demir Çelik"),
    ("5 ton çıtalı demir 140 bin Ahmet Yapı'dan", "Çıtalı demir", "Ahmet Yapı"),
    ("ışık borusu 1 milyon 250 bin tl verdim", "Işık borusu", ""), ("Hüseyin Usta'ya 50 bin", "", "Hüseyin Usta"),
])
def test_hizli_aciklama(yazi, ad, firma):
    s = hizli.coz(yazi)
    assert (s["aciklama"], s["firma"]) == (ad, firma)


def test_hizli_dun():
    assert hizli.coz("dün 5 torba çimento 1000")["tarih"] == date.today() - timedelta(days=1)


def _xlsx(satirlar):
    k = Workbook()
    for s in satirlar:
        k.active.append(s)
    b = io.BytesIO()
    k.save(b)
    return b.getvalue()


def test_excelden_aktar(hasan, insaat):
    veri = _xlsx([["ÇAMLIK APARTMANI GİDERLERİ"], [], ["Tarih", "Malzeme", "Firma", "Miktar", "Birim", "Birim Fiyat", "Tutar", "Ödenen"],
                  [date(2026, 11, 3), "Demir 12'lik", "Ahmet Yapı", 5, "Ton", 28000, 140000, 100000],
                  [None, "C30 beton", "Kuzey Beton", "10", "m3", "2.100,50", None, None],
                  ["05.11.2026", "Kalıp ustası", "", None, None, None, "45.000 TL", None],
                  [None, "tutarsız", "", None, None, None, None, None], [None, "TOPLAM", None, None, None, None, 206005, None]])
    c = hasan("POST", "/ice-aktar", 200, files={"dosya": ("defter.xlsx", veri)}).json()
    s = c["satirlar"]
    assert [(x["kategori"], x["tutar_kurus"], x["odenen_kurus"], x["birim"], x["tarih"]) for x in s] == [
        ("demir", 140_000_00, 100_000_00, "ton", "2026-11-03"), ("beton", 21_005_00, 21_005_00, "m³", "2026-11-03"),
        ("iscilik", 45_000_00, 45_000_00, "", "2026-11-05")]
    assert c["atlanan_sayisi"] == 1
    gonder = {"proje_id": insaat, "istemci_id": "dosya-0001",
              "satirlar": [{k: v for k, v in x.items() if k not in ("satir", "tarih_tahmin")} for x in s]}
    assert hasan("POST", "/harcamalar/toplu", 201, json=gonder).json()["eklenen"] == 3
    hasan("POST", "/harcamalar/toplu", 409, json=gonder)
    assert hasan("GET", f"/projeler/{insaat}", 200).json()["gider_kurus"] == 206_005_00


def test_csv_ve_kotu_dosyalar(hasan):
    c = hasan("POST", "/ice-aktar", 200, files={"dosya": ("a.csv", "Tarih;İş;Tutar\n1.12.2026;Boya;1.500,75\n".encode("cp1254"))}).json()
    assert c["satirlar"][0]["tutar_kurus"] == 1500_75 and c["satirlar"][0]["kategori"] == "kaplama"
    for ad, v, d in [("a.xls", b"x", 422), ("a.xlsx", b"zip degil", 422), ("a.csv", b"a;b\n1;2", 422), ("a.csv", b"x" * (5 * 1024 * 1024 + 10), 413)]:
        hasan("POST", "/ice-aktar", d, files={"dosya": (ad, v)})


def test_raporlar(hasan, insaat):
    hasan("POST", "/harcamalar", 201, json=harcama(insaat, aciklama="=HYPERLINK(\"http://kotu\")", firma="<b>Işık & Şti</b>"))
    c = hasan("GET", f"/projeler/{insaat}/rapor.xlsx", 200)
    k = load_workbook(io.BytesIO(c.content))
    assert k["Harcamalar"]["C2"].value.startswith("'=") and k["Harcamalar"]["H2"].value == 140000
    p = hasan("GET", f"/projeler/{insaat}/rapor.pdf", 200)
    assert p.content[:5] == b"%PDF-" and "%C3%87aml%C4%B1k" in p.headers["content-disposition"]
