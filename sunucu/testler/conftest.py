import os
import tempfile

os.environ["VERI_KLASORU"] = tempfile.mkdtemp()
os.environ.pop("DATABASE_URL", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import guvenlik  # noqa: E402
from app.db import Taban, motor  # noqa: E402
from app.main import app  # noqa: E402

SIFRE = "tugla-Duvar-42"


class Istemci:
    def __init__(self, http, tur="mobil"):
        self.http, self.tur, self.erisim, self.yenileme, self.ben = http, tur, None, None, None

    def __call__(self, yontem, yol, durum=None, **k):
        b = {"X-Istemci": self.tur} | ({"Authorization": f"Bearer {self.erisim}"} if self.erisim else {})
        c = self.http.request(yontem, "/api" + yol, headers=b, **k)
        if durum:
            assert c.status_code == durum, c.text
        return c

    def al(self, c):
        self.erisim, self.yenileme, self.ben = c["erisim"], c.get("yenileme"), c["kullanici"]
        return self

    def kayit(self, eposta, ad="Hasan Usta"):
        return self.al(self("POST", "/hesap/kayit", 201, json={"ad": ad, "eposta": eposta, "sifre": SIFRE, "kosullar": True}).json())

    def giris(self, eposta, sifre=SIFRE, **k):
        return self.al(self("POST", "/hesap/giris", 200, json={"eposta": eposta, "sifre": sifre, **k}).json())


@pytest.fixture()
def http():
    Taban.metadata.drop_all(motor)
    guvenlik.sinir.sifirla()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def yeni(http):
    return lambda eposta="hasan@example.com", tur="mobil": Istemci(http, tur).kayit(eposta)


@pytest.fixture()
def hasan(yeni):
    return yeni()


@pytest.fixture()
def insaat(hasan):
    return hasan("POST", "/projeler", 201, json={"ad": "Çamlık Apartmanı", "m2": 1000, "butce_kurus": 5_000_000_00}).json()["id"]


def harcama(pid, **k):
    return {"proje_id": pid, "kategori": "demir", "tutar_kurus": 140_000_00, "tarih": "2026-12-20"} | k
