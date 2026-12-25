import time
from datetime import timedelta

import pytest
from sqlalchemy import select, update

from app import ayar, guvenlik
from app.db import Oturumlar, simdi
from app.modeller import Denetim, Kullanici, Oturum
from yonetici_olustur import olustur

from .conftest import SIFRE, Istemci


def son_kod():
    return max((ayar.VERI / "eposta").glob("*.txt")).read_text(encoding="utf-8").split("kodun: ")[1][:6]


def test_kayit_ve_deneme(hasan):
    b = hasan("GET", "/hesap/ben", 200).json()
    assert b["plan"]["id"] == "usta" and b["plan"]["deneme"] and b["rol"] == "kullanici"
    with Oturumlar() as db:
        k = db.scalar(select(Kullanici))
        assert k.sifre_hash.startswith("$argon2id$") and k.kosul_onayi


@pytest.mark.parametrize("degis,alan", [
    ({"sifre": "kisa1"}, "sifre"), ({"sifre": "12345678"}, "sifre"), ({"sifre": "sadeceharf"}, "sifre"),
    ({"sifre": "yenikisi99"}, "sifre"), ({"eposta": "bozuk"}, "eposta"), ({"ad": " \u200b "}, "ad"),
    ({"kosullar": False}, "kosullar"), ({"rol": "yonetici"}, "rol"),
])
def test_kayit_kontrolleri(http, degis, alan):
    v = {"ad": "Yeni Kişi", "eposta": "yenikisi@example.com", "sifre": SIFRE, "kosullar": True} | degis
    c = Istemci(http)("POST", "/hesap/kayit", 422, json=v)
    assert alan in c.json()["alanlar"], c.text


def test_ayni_eposta_buyuk_harfle_de_alinmaz(hasan, http):
    v = {"ad": "Baska", "eposta": "HASAN@Example.com", "sifre": SIFRE, "kosullar": True}
    assert Istemci(http)("POST", "/hesap/kayit", 409, json=v).json()["kod"] == "eposta_var"


def test_hatali_giris_ayni_cevap_ve_kilit(hasan, http):
    i = Istemci(http)
    a = i("POST", "/hesap/giris", 401, json={"eposta": "hasan@example.com", "sifre": "yanlis-123"}).json()
    b = i("POST", "/hesap/giris", 401, json={"eposta": "yok@example.com", "sifre": "yanlis-123"}).json()
    assert a == b
    for _ in range(4):
        i("POST", "/hesap/giris", 401, json={"eposta": "hasan@example.com", "sifre": "yanlis-123"})
    i("POST", "/hesap/giris", 429, json={"eposta": "hasan@example.com", "sifre": SIFRE})


def test_oturumsuz_ve_bozuk_anahtar(hasan, http):
    Istemci(http)("GET", "/ozet", 401)
    i = Istemci(http)
    i.erisim = hasan.erisim[:-3] + "abc"
    i("GET", "/ozet", 401)


def test_cikis_erisimi_hemen_keser(hasan):
    hasan("POST", "/hesap/cikis", 204)
    hasan("GET", "/ozet", 401)
    hasan("POST", "/hesap/yenile", 401, json={"yenileme": hasan.yenileme})


def test_yenileme_doner_ve_calinan_anahtar_oturumu_kapatir(hasan):
    eski = hasan.yenileme
    yeni = hasan("POST", "/hesap/yenile", 200, json={"yenileme": eski}).json()["yenileme"]
    assert yeni != eski
    with Oturumlar() as db:  # hoşgörü süresini geçir
        db.execute(update(Oturum).values(son_kullanim=simdi() - timedelta(minutes=2)))
        db.commit()
    hasan("POST", "/hesap/yenile", 401, json={"yenileme": eski})
    hasan("POST", "/hesap/yenile", 401, json={"yenileme": yeni})
    with Oturumlar() as db:
        assert db.scalar(select(Denetim).where(Denetim.eylem == "oturum_supheli"))


def test_web_cerezi_js_gormez(http):
    i = Istemci(http, "web").kayit("web@example.com")
    assert i.yenileme is None
    http.cookies.clear()
    c = i("POST", "/hesap/giris", 200, json={"eposta": "web@example.com", "sifre": SIFRE})
    cerez = c.headers["set-cookie"].lower()
    assert "httponly" in cerez and "samesite=strict" in cerez and "path=/api/hesap" in cerez
    assert "yenileme" not in c.json()
    eski = http.cookies["kg_web"]
    i("POST", "/hesap/yenile", 200, json={})
    assert http.cookies["kg_web"] != eski
    # ikinci sekme eski çerezle aynı anda gelirse oturum düşmez
    http.cookies.clear()
    http.cookies.set("kg_web", eski, path="/api/hesap")
    i("POST", "/hesap/yenile", 200, json={})


def test_sifre_degisince_diger_cihazlar_duser(hasan, http):
    tablet = Istemci(http).giris("hasan@example.com")
    hasan("POST", "/hesap/sifre", 422, json={"eski": "yanlis-111", "yeni": "Yepyeni-kapi-7"})
    hasan("POST", "/hesap/sifre", 204, json={"eski": SIFRE, "yeni": "Yepyeni-kapi-7"})
    tablet("GET", "/ozet", 401)
    hasan("GET", "/ozet", 200)


def test_sifre_sifirlama(hasan, http):
    i = Istemci(http)
    a = i("POST", "/hesap/sifre-unuttum", 202, json={"eposta": "hasan@example.com"}).json()
    kod = son_kod()
    assert a == i("POST", "/hesap/sifre-unuttum", 202, json={"eposta": "yok@example.com"}).json()
    yanlis = "000000" if kod != "000000" else "111111"
    v = {"eposta": "hasan@example.com", "kod": yanlis, "yeni": "Yepyeni-kapi-7"}
    for _ in range(4):
        i("POST", "/hesap/sifre-sifirla", 422, json=v)
    i("POST", "/hesap/sifre-sifirla", 204, json=v | {"kod": kod})
    i("POST", "/hesap/sifre-sifirla", 422, json=v | {"kod": kod})  # ikinci kez geçmez
    hasan("GET", "/ozet", 401)
    i.giris("hasan@example.com", "Yepyeni-kapi-7")


def test_sifirlama_kodu_bes_yanlista_yanar(hasan, http):
    i = Istemci(http)
    i("POST", "/hesap/sifre-unuttum", 202, json={"eposta": "hasan@example.com"})
    kod = son_kod()
    yanlis = "000000" if kod != "000000" else "111111"
    v = {"eposta": "hasan@example.com", "yeni": "Yepyeni-kapi-7"}
    for _ in range(5):
        i("POST", "/hesap/sifre-sifirla", 422, json=v | {"kod": yanlis})
    i("POST", "/hesap/sifre-sifirla", 422, json=v | {"kod": kod})


def test_eposta_dogrulama(hasan):
    assert hasan("POST", "/hesap/dogrula", 200, json={"kod": son_kod()}).json()["dogrulandi"]


def test_oturum_listesi_ve_kapatma(hasan, http, yeni):
    tablet = Istemci(http).giris("hasan@example.com")
    liste = hasan("GET", "/hesap/oturumlar", 200).json()
    diger = next(o["id"] for o in liste if not o["bu"])
    yeni("baska@example.com")("DELETE", f"/hesap/oturumlar/{diger}", 404)
    hasan("DELETE", f"/hesap/oturumlar/{diger}", 204)
    tablet("GET", "/ozet", 401)


def test_hesap_silme_her_seyi_siler(hasan, insaat):
    hasan("POST", "/hesap/sil", 422, json={"sifre": "yanlis-111"})
    hasan("POST", "/hesap/sil", 204, json={"sifre": SIFRE})
    from app.modeller import Proje
    with Oturumlar() as db:
        assert not db.scalar(select(Kullanici)) and not db.scalar(select(Proje))


# --- Yönetim ---
YON = "patron@example.com"
YON_SIFRE = "Vinc-kulesi-2026"


@pytest.fixture()
def yonetici(http):
    assert olustur(YON, "Patron", YON_SIFRE) == ""
    return Istemci(http, "yonetim").giris(YON, YON_SIFRE)


def test_musteri_yonetime_giremez(hasan, http, yonetici):
    hasan("GET", "/yonetim/ozet", 404)
    Istemci(http, "yonetim")("POST", "/hesap/giris", 401, json={"eposta": "hasan@example.com", "sifre": SIFRE})
    # yönetici hesabı müşteri uygulamasından girse de yönetim uçları açılmaz
    Istemci(http, "mobil").giris(YON, YON_SIFRE)("GET", "/yonetim/ozet", 404)


def test_yonetici_isleri(hasan, insaat, yonetici):
    o = yonetici("GET", "/yonetim/ozet", 200).json()
    assert o["kullanici"] == 1 and o["deneme"] == 1 and o["odeyen"] == 0 and len(o["kayit_gunluk"]) == 30
    k = yonetici("GET", "/yonetim/kullanicilar?ara=hasan", 200).json()["satirlar"][0]
    assert k["insaat"] == 1 and not any("kurus" in a for a in k)
    hasan("POST", "/plan-talebi", 201, json={"plan": "firma", "donem": "yil"})
    t = yonetici("GET", "/yonetim/talepler", 200).json()[0]
    yonetici("PATCH", f"/yonetim/talepler/{t['id']}", 204, json={"durum": "onaylandi"})
    p = hasan("GET", "/hesap/ben", 200).json()["plan"]
    assert p["id"] == "firma" and not p["deneme"]
    assert yonetici("GET", "/yonetim/ozet", 200).json()["aylik_gelir_kurus"] == 69900
    yonetici("PATCH", f"/yonetim/kullanicilar/{k['id']}", 200, json={"durum": "askida"})
    hasan("GET", "/ozet", 401)
    assert yonetici("GET", "/yonetim/kayitlar?eylem=yonetim_askida", 200).json()["satirlar"][0]["yonetici"]


def test_yonetici_kendini_askiya_alamaz(yonetici):
    yonetici("PATCH", f"/yonetim/kullanicilar/{yonetici.ben['id']}", 422, json={"durum": "askida"})


def test_duyuru(hasan, yonetici):
    d = yonetici("POST", "/yonetim/duyurular", 201, json={"baslik": "Bakım var", "metin": "Gece 02.00"}).json()["id"]
    assert hasan("GET", "/duyurular", 200).json()[0]["baslik"] == "Bakım var"
    yonetici("PUT", f"/yonetim/duyurular/{d}", 204, json={"baslik": "Bakım var", "metin": "Gece 02.00", "yayinda": False})
    assert hasan("GET", "/duyurular", 200).json() == []


def test_iki_adim(yonetici, http, monkeypatch):
    gizli = yonetici("POST", "/hesap/iki-adim/baslat", 200).json()["gizli"]
    kod = lambda fark=0: guvenlik.totp_kod(gizli, int(time.time()) // 30 + fark)  # noqa: E731
    ilk = kod()
    yonetici("POST", "/hesap/iki-adim/ac", 200, json={"kod": ilk})
    i = Istemci(http, "yonetim")
    v = {"eposta": YON, "sifre": YON_SIFRE}
    assert i("POST", "/hesap/giris", 401, json=v).json()["kod"] == "kod_gerekli"
    i("POST", "/hesap/giris", 401, json=v | {"kod": ilk})  # aynı kod ikinci kez geçmez
    i("POST", "/hesap/giris", 200, json=v | {"kod": kod(1)})


def test_iki_adim_zorunluysa_panel_kapali(yonetici, monkeypatch):
    monkeypatch.setattr(ayar, "IKI_ADIM_ZORUNLU", True)
    assert yonetici("GET", "/yonetim/ozet", 403).json()["kod"] == "iki_adim_gerekli"


def test_totp_standart_ornek():
    import base64
    assert guvenlik.totp_kod(base64.b32encode(b"12345678901234567890").decode(), 59 // 30) == "287082"


def test_buyuk_govde_ve_basliklar(http):
    assert http.post("/api/hesap/giris", content=b"x" * (ayar.GOVDE_SINIRI + 1)).status_code == 413

    def parcali():
        for _ in range(20):
            yield b"x" * 100_000
    assert http.post("/api/hesap/giris", content=parcali(), headers={"X-Istemci": "web"}).status_code in (400, 413)
    b = http.get("/api/saglik").headers
    assert b["x-content-type-options"] == "nosniff" and b["cache-control"] == "no-store" and "content-security-policy" in b
