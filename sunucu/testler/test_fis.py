import io
import json
from datetime import date, timedelta

import anthropic
import httpx2
import pytest
from PIL import Image

from app import ayar, fis, sabitler
from app.db import Oturumlar
from app.modeller import Belge
from app.rota_belge import _dosya, sahipsizleri_sil

from .conftest import SIFRE, harcama


def foto(renk="white", boy=(600, 900), exif=False, tur="JPEG"):
    g, b = Image.new("RGB", boy, renk), io.BytesIO()
    e = Image.Exif()
    if exif:
        e[0x010F] = "GIZLI-TELEFON"
    g.save(b, tur, exif=e)
    return b.getvalue()


def okunan(**k):
    return {"belge": "fatura", "firma": "Ahmet Demir Çelik", "belge_no": "ADC2026001", "tarih": "2026-12-20", "para_birimi": "TRY", "odeme": "havale",
            "iade": False, "toplam": 240000, "odenecek": 240000, "kdv_dahil": False, "kalemler": [
                {"ad": "İnşaat demiri 12 mm", "miktar": 5, "birim": "ton", "tutar": 150000, "kdv_orani": 20, "kategori": "demir"},
                {"ad": "Nakliye", "miktar": None, "birim": None, "tutar": 50000, "kdv_orani": 20, "kategori": "makine"}]} | k


@pytest.fixture()
def acik(monkeypatch):
    monkeypatch.setattr(ayar, "FIS_OKUMA", "acik")
    cevap = {"v": okunan(), "n": 0}

    def sahte(tur, veri):
        cevap["n"] += 1
        if isinstance(cevap["v"], Exception):
            raise cevap["v"]
        return cevap["v"], 3000, 400
    monkeypatch.setattr(fis, "yapay_zeka", sahte)
    return cevap


def yukle(k, veri=None, durum=201, ad="fis.jpg"):
    return k("POST", "/belgeler", durum, files={"dosya": (ad, veri or foto())}).json()


def test_fisten_harcamaya(hasan, insaat, acik):
    c = yukle(hasan, foto(exif=True))
    s = c["sonuc"]
    assert c["okundu"] and not c["tekrar"] and not s["uyarilar"]
    assert (s["firma"], s["tarih"], s["toplam_kurus"], s["odeme_turu"]) == ("Ahmet Demir Çelik", "2026-12-20", 240_000_00, "havale")
    assert [(x["aciklama"], x["kategori"], x["miktar"], x["birim"], x["tutar_kurus"]) for x in s["kalemler"]] == [
        ("İnşaat demiri 12 mm", "demir", 5, "ton", 180_000_00), ("Nakliye", "makine", 0, "", 60_000_00)]
    satirlar = [x | {"firma": s["firma"], "tarih": s["tarih"], "odenen_kurus": x["tutar_kurus"]} for x in s["kalemler"]]
    g = {"proje_id": insaat, "istemci_id": "fis-12345", "belge_id": c["id"], "satirlar": satirlar}
    assert hasan("POST", "/harcamalar/toplu", 201, json=g).json() == {"eklenen": 2}
    hasan("POST", "/harcamalar/toplu", 409, json=g)
    h = hasan("GET", "/harcamalar", 200).json()["satirlar"][0]
    assert h["belge_id"] == c["id"]
    # düzenleyince fiş bağı kopmaz
    d = {k: h[k] for k in ("proje_id", "kategori", "tutar_kurus", "tarih", "surum")}
    assert hasan("PUT", f"/harcamalar/{h['id']}", 200, json=d).json()["belge_id"] == c["id"]
    dosya = hasan("GET", f"/belgeler/{c['id']}", 200)
    assert dosya.headers["content-type"] == "image/jpeg" and b"GIZLI" not in dosya.content
    assert "inşaatına girilmiş" in yukle(hasan)["tekrar"]
    hasan("DELETE", f"/belgeler/{c['id']}", 409)


def test_baskasinin_fisi(hasan, yeni, acik):
    c, ali = yukle(hasan), yeni("ali@example.com")
    ali("GET", f"/belgeler/{c['id']}", 404)
    ali("DELETE", f"/belgeler/{c['id']}", 404)
    pid = ali("POST", "/projeler", 201, json={"ad": "Ev"}).json()["id"]
    ali("POST", "/harcamalar", 404, json=harcama(pid, belge_id=c["id"]))
    ali("POST", "/harcamalar/toplu", 404, json={"proje_id": pid, "istemci_id": "abcdefgh1", "belge_id": c["id"], "satirlar": [
        {"kategori": "demir", "tutar_kurus": 100, "tarih": "2026-12-20"}]})
    hasan("GET", "/belgeler/..%2f..%2fgizli", 404)


def test_hak_biter_ama_fis_saklanir(hasan, acik, monkeypatch):
    monkeypatch.setitem(sabitler.PLAN["usta"], "fis", 1)
    assert yukle(hasan)["hak"]["kalan"] == 0
    c = yukle(hasan, foto("gray"))
    assert not c["okundu"] and c["plan"] and "hakkın bitti" in c["mesaj"] and acik["n"] == 1
    hasan("GET", f"/belgeler/{c['id']}", 200)


def test_bizden_kaynakli_hata_haktan_dusmez(hasan, acik):
    acik["v"] = fis.Okunamadi("Birazdan dene")
    c = yukle(hasan)
    assert (c["okundu"], c["mesaj"], c["hak"]["kalan"]) == (False, "Birazdan dene", 50)
    acik["v"] = okunan(belge="baska")
    c = yukle(hasan)
    assert "benzemiyor" in c["mesaj"] and c["hak"]["kalan"] == 49


def test_kapaliyken_elle_girilir(hasan, insaat):
    c = yukle(hasan)
    assert not c["okundu"] and "elle" in c["mesaj"] and c["hak"]["acik"] is False
    assert hasan("POST", "/harcamalar", 201, json=harcama(insaat, belge_id=c["id"])).json()["belge_id"] == c["id"]


@pytest.mark.parametrize("veri,durum", [(b"MZ\x90\x00" * 100, 422), (b"", 422), (b"%PDF-1.7 bozuk", 422), (b"GIF89a" + b"0" * 50, 422), (foto(boy=(50, 50)), 422), (b"\xff" * (10 * 1024 * 1024 + 1), 413)])
def test_kotu_dosya(hasan, veri, durum):
    hasan("POST", "/belgeler", durum, files={"dosya": ("fis.jpg", veri)})


def test_sahipsiz_ve_silinen_hesap(hasan, acik):
    c = yukle(hasan)
    with Oturumlar() as db:
        b = db.get(Belge, c["id"])
        yol = _dosya(b)
        b.olusturma -= timedelta(days=2)
        db.commit()
        assert yol.exists()
        sahipsizleri_sil(db)
        assert not yol.exists()
    d = yukle(hasan, foto("gray"))
    klasor = yol.parent
    assert (klasor / f"{d['id']}.jpg").exists()
    hasan("POST", "/hesap/sil", 204, json={"sifre": SIFRE})
    assert not klasor.exists()


# --- okunanın denetimi ---
def test_kurus_kaybolmaz():
    s = fis.duzenle(okunan(toplam=100, kdv_dahil=True, kalemler=[{"ad": "a", "tutar": 33.33}] * 3))
    assert sum(k["tutar_kurus"] for k in s["kalemler"]) == 100_00 and not s["uyarilar"]


def test_iskonto_ve_tutmayan_toplam():
    k = [{"ad": "Çimento", "tutar": 1000, "kdv_orani": 20}, {"ad": "İskonto", "tutar": -100, "kdv_orani": 20}]
    s = fis.duzenle(okunan(toplam=1080, kalemler=k))
    assert [x["tutar_kurus"] for x in s["kalemler"]] == [1080_00] and not s["uyarilar"]
    assert s["kalemler"][0]["kategori"] == "beton"  # kategori gelmediyse adından bulunur
    assert "tutmuyor" in fis.duzenle(okunan(toplam=5000, kalemler=k))["uyarilar"][0]


def test_eksik_ve_bozuk_alanlar():
    s = fis.duzenle(okunan(firma=None, tarih="2026-99-99", para_birimi="USD", odeme="altın", odenecek=200000, iade=True, kalemler=[
        {"ad": "x\u202e\x00" * 200, "tutar": 240000, "miktar": -3, "birim": "ton", "kategori": "<script>"}], kdv_dahil=True))
    assert s["tarih"] == date.today() and s["odeme_turu"] == "" and len(s["uyarilar"]) == 5
    k = s["kalemler"][0]
    assert k["kategori"] == "diger" and k["miktar"] == 0 and len(k["aciklama"]) == 160 and "\u202e" not in k["aciklama"]
    with pytest.raises(fis.Okunamadi):
        fis.duzenle(okunan(toplam=None, kalemler=[]))
    with pytest.raises(fis.Okunamadi):
        fis.duzenle(okunan(toplam=float("nan"), kalemler=[]))


XML = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:a="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:c="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
<c:ID>KZY2026000000042</c:ID><c:IssueDate>2026-12-18</c:IssueDate><c:InvoiceTypeCode>TEVKIFAT</c:InvoiceTypeCode><c:DocumentCurrencyCode>TRY</c:DocumentCurrencyCode>
<a:AccountingSupplierParty><a:Party><a:PartyName><c:Name>Kuzey Beton A.Ş.</c:Name></a:PartyName></a:Party></a:AccountingSupplierParty>
<a:AccountingCustomerParty><a:Party><a:PartyName><c:Name>Örnek Yapı</c:Name></a:PartyName></a:Party></a:AccountingCustomerParty>
<a:LegalMonetaryTotal><c:TaxInclusiveAmount currencyID="TRY">120000.00</c:TaxInclusiveAmount><c:PayableAmount currencyID="TRY">110000.00</c:PayableAmount></a:LegalMonetaryTotal>
<a:InvoiceLine><c:ID>1</c:ID><c:InvoicedQuantity unitCode="MTQ">40</c:InvoicedQuantity><c:LineExtensionAmount currencyID="TRY">100000.00</c:LineExtensionAmount>
<a:TaxTotal><c:TaxAmount currencyID="TRY">20000.00</c:TaxAmount></a:TaxTotal><a:Item><c:Name>C30 hazır beton</c:Name></a:Item></a:InvoiceLine></Invoice>"""


def test_e_fatura_yapay_zekasiz_okunur(hasan):
    c = yukle(hasan, XML.encode(), ad="fatura.xml")
    s = c["sonuc"]
    assert (c["okundu"], s["firma"], s["tarih"], s["belge_no"], s["toplam_kurus"]) == (True, "Kuzey Beton A.Ş.", "2026-12-18", "KZY2026000000042", 120_000_00)
    assert s["kalemler"] == [{"aciklama": "C30 hazır beton", "kategori": "beton", "miktar": 40, "birim": "m³", "tutar_kurus": 120_000_00}]
    assert "110.000 TL" in s["uyarilar"][0] and c["hak"]["kalan"] == 50


def test_zararli_xml(hasan):
    bomba = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x SYSTEM "file:///c:/windows/win.ini">]><Invoice>&x;</Invoice>'
    assert yukle(hasan, bomba, ad="a.xml")["mesaj"] == "XML dosyası açılamadı."


# --- Claude çağrısı: gerçek kütüphane, sahte ağ ---
def _ag(monkeypatch, cevapla):
    istek = {}

    def f(r):
        istek["govde"], istek["baslik"] = json.loads(r.content), r.headers
        return cevapla(r)
    monkeypatch.setattr(fis, "_istemci", anthropic.Anthropic(api_key="test", max_retries=0, http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(f))))
    return istek


def _mesaj(dur="end_turn", metin='{"belge":"fis"}'):
    return httpx2.Response(200, json={"id": "m", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "stop_reason": dur, "stop_sequence": None,
                                      "content": [{"type": "text", "text": metin}], "usage": {"input_tokens": 10, "output_tokens": 5}})


def test_claude_istegi(monkeypatch):
    i = _ag(monkeypatch, lambda r: _mesaj())
    assert fis.yapay_zeka("jpg", b"abc") == ({"belge": "fis"}, 10, 5)
    g = i["govde"]
    assert g["model"] == ayar.FIS_MODELI and g["output_config"]["format"]["schema"] == fis.SEMA and g["fallbacks"] == "default"
    assert g["messages"][0]["content"][0]["source"] == {"type": "base64", "media_type": "image/jpeg", "data": "YWJj"}


@pytest.mark.parametrize("cevap", [lambda r: _mesaj("refusal"), lambda r: _mesaj("schema_enforcement_failed", ""), lambda r: _mesaj(metin="{yarım"),
                                   lambda r: httpx2.Response(401, json={"type": "error", "error": {"type": "authentication_error", "message": "x"}}),
                                   lambda r: httpx2.Response(429, json={}), lambda r: httpx2.Response(500, json={})])
def test_claude_hatalari(monkeypatch, cevap):
    _ag(monkeypatch, cevap)
    with pytest.raises(fis.Okunamadi) as h:
        fis.yapay_zeka("pdf", b"x")
    assert not h.value.sayilir and "elle" in str(h.value)


def test_yonetim_fis_ozeti(hasan, acik):
    from app.rota_belge import ay_ozeti
    yukle(hasan)
    with Oturumlar() as db:
        o = ay_ozeti(db)
    assert o["adet"] == 1 and o["dolar"] == pytest.approx(0.02)
