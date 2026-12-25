"""Çalışan sunucuya örnek hesapla girer, formu doldurur ve ekran görüntüsü alır: python -m testler.goruntu KLASOR"""
import importlib.util
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYTHON_KEYRING_BACKEND", "keyring.backends.null.Keyring")
from PySide6.QtWidgets import QApplication, QTabWidget

from kaca_geldi.__main__ import Ana, hazirla
from kaca_geldi.api import Api
from kaca_geldi.formlar import Giris, HarcamaFormu

klasor = Path(sys.argv[1])
klasor.mkdir(parents=True, exist_ok=True)
u = hazirla(["x"])


def bekle(sn=1.2):
    s = time.time() + sn
    while time.time() < s:
        QApplication.processEvents()
        time.sleep(.01)


def cek(w, ad):
    w.grab().save(str(klasor / f"{ad}.png"))


api = Api()
g = Giris(api)
g.show()
bekle(.3)
cek(g, "1-giris")
kaynak = (Path(__file__).parents[2] / "sunucu" / "ornek_veri.py").read_text(encoding="utf-8")
eposta, sifre = eval(next(x for x in kaynak.splitlines() if x.startswith("MUSTERI")).split("=", 1)[1])
g.eposta.setText(eposta)
g.sifre.setText("yanlis-sifre-1")
g.dene()
bekle(1)
assert "yanlış" in g.hata.text(), g.hata.text()
g.sifre.setText(sifre)
g.dene()
bekle(1)
assert api.ben
p = Ana(api, api.istek("GET", "/sabitler"))
p.show()
bekle()
cek(p, "2-genel")
no = next(x["id"] for x in p.projeler if x["ad"].startswith("Çam"))
p.git("insaat", no)
bekle()
cek(p, "3-insaat")
p.findChild(QTabWidget).setCurrentIndex(4)
bekle(.2)
cek(p, "4-satis")
f = HarcamaFormu(p, no)
f.show()
bekle(.4)
f.hizli.setText("dün 6 ton demir tonu 33 bin Ahmet Demir Çelik'ten")
f.coz()
bekle()
cek(f, "5-harcama")
once = p.ozet["toplam"]["gider_kurus"]
f.kaydet()
bekle(1.5)
assert not f.isVisible(), f.hata.text()
assert p.ozet["toplam"]["gider_kurus"] - once == 198_000_00
son = api.istek("GET", "/harcamalar", params={"proje_id": no, "ara": "Demir"})["satirlar"][0]
api.istek("DELETE", f"/harcamalar/{son['id']}")
p.git("firmalar")
bekle(.5)
cek(p, "6-firmalar")
p.git("cop")
bekle()
cek(p, "7-cop")
api.cikis()
print("tamam")
