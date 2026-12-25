import json
from datetime import date, timedelta

import pytest

from kaca_geldi import bicim as b
from kaca_geldi.api import Api, ApiHata


@pytest.mark.parametrize("yazi,kurus", [
    ("140.000", 14_000_000), ("140000,5", 14_000_050), ("140.000,50 TL", 14_000_050), ("140 bin", 14_000_000), ("1,5 milyon", 150_000_000),
    ("12.50", 1250), ("1.250", 125_000), ("0,01", 1), ("", None), ("abc", None), ("-5", None), ("1,234", None), ("1.23.4", None), ("9" * 20, None),
])
def test_para(yazi, kurus):
    assert b.para_oku(yazi) == kurus


def test_yazim():
    assert [b.tl(14_000_050), b.tl(-5000), b.tl(0), b.kisa_tl(1_089_200_000), b.kisa_tl(46_500_000)] == ["140.000,50 TL", "−50 TL", "0 TL", "10,89 mn TL", "465 bin TL"]
    assert [b.sayi(1250.5), b.sayi(6.0), b.miktar_oku("2,5"), b.miktar_oku("2,5555")] == ["1.250,5", "6", 2.5, None]
    d = date.today()
    assert [b.vade((d + timedelta(days=x)).isoformat()) for x in (0, 1, 8, -3)] == ["Bugün", "Yarın", "8 gün kaldı", "3 gün geçti"]


class Cevap:
    def __init__(self, kod, v):
        self.status_code, self.ok, self.content, self.v = kod, kod < 400, json.dumps(v).encode(), v

    def json(self):
        return self.v


class SahteHttp:
    def __init__(self, cevaplar):
        self.headers, self.cevaplar, self.giden = {}, cevaplar, []

    def request(self, yontem, adres, **k):
        self.giden.append((yontem, adres.split("/api")[1], k["headers"].get("Authorization")))
        return self.cevaplar.pop(0)


@pytest.fixture(autouse=True)
def kasa(monkeypatch):
    d = {}
    monkeypatch.setattr("keyring.get_password", lambda s, a: d.get(a))
    monkeypatch.setattr("keyring.set_password", lambda s, a, p: d.__setitem__(a, p))
    monkeypatch.setattr("keyring.delete_password", lambda s, a: d.pop(a))
    return d


OTURUM = {"erisim": "yeni", "yenileme": "a.b", "kullanici": {"ad": "Ali"}}


def test_suresi_dolan_oturum_yenilenir(kasa):
    h = SahteHttp([Cevap(401, {"hata": "x"}), Cevap(200, OTURUM), Cevap(200, [1])])
    a = Api("http://localhost:1", h)
    a.erisim, kasa[a.adres] = "eski", "ilk"
    assert a.istek("GET", "/ozet") == [1]
    assert [x[1:] for x in h.giden] == [("/ozet", "Bearer eski"), ("/hesap/yenile", "Bearer eski"), ("/ozet", "Bearer yeni")]
    assert kasa[a.adres] == "a.b"


def test_kapanan_oturum_anahtari_siler(kasa):
    a = Api("http://localhost:1", SahteHttp([Cevap(401, {"hata": "Bitti"}), Cevap(401, {"hata": "Bitti"})]))
    a.erisim, kasa[a.adres] = "eski", "ilk"
    with pytest.raises(ApiHata) as h:
        a.istek("GET", "/ozet")
    assert h.value.durum == 401 and not kasa and a.erisim is None


def test_sifresiz_baglanti_reddedilir():
    with pytest.raises(ValueError):
        Api("http://kacageldi.example")
