"""Kaça Geldi masaüstü uygulaması: python -m kaca_geldi"""
import os
import sys

from PySide6.QtCore import QLocale, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QDialog, QGridLayout, QHBoxLayout, QMainWindow, QMenu, QScrollArea, QSizePolicy, QTabWidget, QVBoxLayout, QWidget)

from . import bicim as b
from .api import Api
from .formlar import AktarFormu, GelirFormu, Giris, HarcamaFormu, OdemeFormu, ProjeFormu, dosya_kaydet, dosya_sec, emin_mi, kutu, liste
from .parca import KIRMIZI, STIL, YESIL, Kesit, Tablo, bilgi, calis, dugme, etiket, kart, satir, simge, yazi_tipi


class Ana(QMainWindow):
    def __init__(self, api: Api, sabitler: dict):
        super().__init__()
        self.api, self.s = api, sabitler
        self.kat = {k["id"]: k for k in sabitler["kategoriler"]}
        self.projeler, self.firmalar, self.ozet = [], [], None
        self.yer = ("genel", None)
        self.cikildi = False
        self.setWindowTitle("Kaça Geldi")
        self.setWindowIcon(simge())
        self.resize(1240, 800)
        self.setMinimumSize(940, 600)
        kok = QWidget()
        kok.setObjectName("zemin")
        y = QHBoxLayout(kok)
        y.setContentsMargins(0, 0, 0, 0)
        y.setSpacing(0)
        self.yan = QWidget()
        self.yan.setObjectName("yan")
        self.yan.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.yan.setFixedWidth(230)
        self.yan_y = QVBoxLayout(self.yan)
        self.yan_y.setContentsMargins(12, 16, 12, 16)
        self.yan_y.setSpacing(2)
        self.alan = QScrollArea()
        self.alan.setWidgetResizable(True)
        y.addWidget(self.yan)
        y.addWidget(self.alan, 1)
        self.setCentralWidget(kok)
        for tus, f in (("Ctrl+N", self.harcama_ekle), ("Ctrl+G", self.gelir_ekle), ("F5", self.yukle)):
            QShortcut(QKeySequence(tus), self, activated=f)
        self.sayfa([etiket("Yükleniyor...", "soluk")])
        self.yukle()

    # --- veri ---
    def is_yap(self, f, oldu):
        calis(self, f, oldu, self.hata)

    def hata(self, h):
        if h.durum == 401:
            return self.oturum_bitti()
        if h.kod == "plan":
            self.statusBar().showMessage(f"{h} Planını web sitesinden değiştirebilirsin.", 9000)
        else:
            self.statusBar().showMessage(str(h), 7000)
        if self.ozet is None:
            self.sayfa([etiket(str(h), "h2"), satir(dugme("Tekrar dene", self.yukle, "ana"))])

    def yukle(self):
        def getir():
            return self.api.istek("GET", "/ozet"), self.api.istek("GET", "/firmalar")

        def geldi(v):
            self.ozet, f = v
            self.projeler = self.ozet["projeler"]
            self.firma_liste = f
            self.firmalar = [x["firma"] for x in f if x["firma"]]
            self.menu()
            self.git(*self.yer)
        self.is_yap(getir, geldi)

    def degisti(self, mesaj, pid=None):
        self.statusBar().showMessage(mesaj, 5000)
        if pid:
            self.yer = ("insaat", pid)
        self.yukle()

    # --- çerçeve ---
    def menu(self):
        while self.yan_y.count():
            if w := self.yan_y.takeAt(0).widget():
                w.deleteLater()
        self.yan_y.addWidget(etiket("Kaça Geldi", "logo"))

        def ekle(yazi, *yer):
            d = dugme(self.fontMetrics().elidedText(yazi, Qt.TextElideMode.ElideRight, 170).replace("&", "&&"), lambda: self.git(*yer))
            d.setCheckable(True)
            d.setProperty("yer", list(yer))
            d.setToolTip(yazi.replace("<", "&lt;"))
            self.yan_y.addWidget(d)
        ekle("Genel", "genel", None)
        for p in self.projeler:
            ekle(p["ad"], "insaat", p["id"])
        ekle("Firmalar", "firmalar", None)
        ekle("Çöp", "cop", None)
        self.yan_y.addStretch()
        ben = etiket(self.api.ben["ad"])
        ben.setStyleSheet("color: #C9D2DA; padding-left: 14px")
        self.yan_y.addWidget(ben)
        self.yan_y.addWidget(dugme("Çıkış yap", self.cikis))

    def sayfa(self, icerik, esnek=None):
        w = QWidget()
        w.setObjectName("zemin")
        y = QVBoxLayout(w)
        y.setContentsMargins(32, 26, 32, 26)
        y.setSpacing(18)
        for i in icerik:
            y.addWidget(i, 1 if i is esnek else 0) if isinstance(i, QWidget) else y.addLayout(i)
        if not esnek:
            y.addStretch()
        self.alan.setWidget(w)

    def git(self, ad, no=None):
        if ad == "insaat" and no not in [p["id"] for p in self.projeler]:
            ad, no = "genel", None
        self.yer = (ad, no)
        for i in range(self.yan_y.count()):
            if (w := self.yan_y.itemAt(i).widget()) and w.property("yer"):
                w.setChecked(tuple(w.property("yer")) == self.yer)
        getattr(self, "s_" + ad)(*([no] if no else []))

    def cikis(self):
        if emin_mi(self, "Çıkış yap", "Bu bilgisayardaki oturumun kapansın mı?", "Çıkış yap"):
            self.is_yap(self.api.cikis, lambda _: self.oturum_bitti())

    def oturum_bitti(self):
        if not self.cikildi:
            self.cikildi = True
            self.close()

    # --- eylemler ---
    def harcama_ekle(self):
        self.form_ac(HarcamaFormu)

    def gelir_ekle(self):
        self.form_ac(GelirFormu)

    def form_ac(self, sinif):
        if not self.projeler:
            return ProjeFormu(self).exec()
        return sinif(self, self.yer[1]).exec()

    def sil(self, yol, ne):
        if emin_mi(self, "Çöpe at", f"{ne} çöpe atılsın mı?\n30 gün içinde geri alabilirsin.", "Çöpe at"):
            self.is_yap(lambda: self.api.istek("DELETE", yol), lambda _: self.degisti("Çöpe atıldı"))

    def rapor(self, p, uzanti):
        yol = dosya_kaydet(self, p["ad"], uzanti)
        if not yol:
            return

        def indir():
            veri = self.api.istek("GET", f"/projeler/{p['id']}/rapor.{uzanti}", ham=True)
            with open(yol, "wb") as f:
                f.write(veri)

        def bitti(_):
            self.statusBar().showMessage("Rapor kaydedildi", 5000)
            QDesktopServices.openUrl(QUrl.fromLocalFile(yol))
        self.is_yap(indir, bitti)

    def aktar(self, pid):
        yol = dosya_sec(self)
        if not yol:
            return
        if os.path.getsize(yol) > 5 * 1024 * 1024:
            self.statusBar().showMessage("Dosya 5 MB'tan büyük olamaz.", 6000)
            return

        def oku():
            with open(yol, "rb") as f:
                return self.api.istek("POST", "/ice-aktar", files={"dosya": (os.path.basename(yol), f.read())})
        self.is_yap(oku, lambda v: AktarFormu(self, pid, v).exec())

    # --- sayfalar ---
    def s_genel(self):
        t = self.ozet["toplam"]
        ust = satir(etiket(f"Merhaba {self.api.ben['ad'].split()[0]}", "h1"))
        ust.addWidget(dugme("İnşaat ekle", lambda: ProjeFormu(self).exec()))
        if not self.projeler:
            return self.sayfa([ust, kart(etiket("İlk inşaatını ekle", "h2"), etiket("Adını yaz yeter. Sonra harcamalarını tek tek girer ya da Excel'den aktarırsın.", "soluk"))])
        ust.addWidget(dugme("Harcama ekle", self.harcama_ekle, "ana"))
        ozet = satir(bilgi("Toplam harcadığın", b.tl(t["gider_kurus"]), buyuk=True), bilgi("Vereceğin", b.tl(t["borc_kurus"]), KIRMIZI if t["borc_kurus"] else ""),
                     bilgi("Alacağın", b.tl(t["alacak_kurus"])), bilgi("Şu ana kadarki kâr", b.tl(t["kar_kurus"]), YESIL if t["kar_kurus"] >= 0 else KIRMIZI))
        ozet.setSpacing(38)
        izgara = QGridLayout()
        izgara.setSpacing(16)
        for i, p in enumerate(self.projeler):
            oran = f"Bütçenin %{round(p['gider_kurus'] / p['butce_kurus'] * 100)} kadarı" if p["butce_kurus"] else ""
            ic = [satir(etiket(p["ad"], "h2")), satir(bilgi("Harcanan", b.kisa_tl(p["gider_kurus"])), bilgi("Borç", b.kisa_tl(p["borc_kurus"]), KIRMIZI if p["borc_kurus"] else ""),
                                                     bilgi("1 m²", b.tl(p["m2_kurus"])) if p["m2_kurus"] is not None else bilgi("", ""))]
            ic[1].setSpacing(26)
            sag = QVBoxLayout()
            for x in ic + [satir(etiket(oran, "soluk"))]:
                sag.addLayout(x)
            sag.addStretch()
            sag.addLayout(satir(dugme("Aç", lambda pid=p["id"]: self.git("insaat", pid))))
            k = kart(self.kesit(p, 118), sag, yatay=True)
            k.layout().setSpacing(20)
            k.layout().setStretch(1, 1)
            izgara.addWidget(k, i // 2, i % 2)
        izgara.setColumnStretch(0, 1)
        izgara.setColumnStretch(1, 1)
        parca = [ust, kart(ozet), izgara]
        if y := self.ozet["yaklasan"]:
            tb = Tablo(["Ne zaman", "Kim", "Ne için", "İnşaat", "Tutar"], sag=(4,), esnek=2)
            tb.doldur(y, lambda x: [(b.vade(x["vade"]), KIRMIZI if x["gecikti"] else None), x["firma"] or "Firma yazılmamış", x["aciklama"] or (self.kat[x["tur"]]["ad"] if x["yon"] == "borc" else "Alacak"), x["proje"],
                                    ((b.tl(x["kalan_kurus"])) if x["yon"] == "borc" else ("+" + b.tl(x["kalan_kurus"]), YESIL))])
            tb.setFixedHeight(min(len(y), 8) * 38 + 46)
            tb.doubleClicked.connect(lambda _: self.ode(tb.secili()))
            parca.append(kart(etiket("Verecekler ve alacaklar", "h2"), tb, satir(dugme("Seçileni öde ya da tahsil et", lambda: self.ode(tb.secili())))))
        self.sayfa(parca)

    def ode(self, x):
        if not x:
            return self.statusBar().showMessage("Önce listeden bir satır seç.", 4000)
        borc = x.get("yon", "borc") == "borc"
        return OdemeFormu(self, f"/harcamalar/{x['id']}/odeme" if borc else f"/gelirler/{x['id']}/tahsilat", x["firma"] or ("Ödeme" if borc else "Tahsilat"), x["kalan_kurus"]).exec()

    def s_insaat(self, pid):
        self.is_yap(lambda: self.api.istek("GET", f"/projeler/{pid}"), lambda p: self.insaat_ciz(p) if self.yer == ("insaat", pid) else None)

    def insaat_ciz(self, p):
        pid = p["id"]
        ust = satir(etiket(p["ad"], "h1"))
        daha = dugme("Daha fazla", lambda: None)
        m = QMenu(daha)
        for yazi, f in (("Excel'den aktar", lambda: self.aktar(pid)), ("Excel raporu", lambda: self.rapor(p, "xlsx")), ("PDF rapor", lambda: self.rapor(p, "pdf")),
                        ("İnşaatı düzenle", lambda: ProjeFormu(self, p).exec()), ("İnşaatı çöpe at", lambda: self.sil(f"/projeler/{pid}", p["ad"]))):
            m.addAction(yazi, f)
        daha.setMenu(m)
        for w in (daha, dugme("Gelir ekle", self.gelir_ekle), dugme("Harcama ekle", self.harcama_ekle, "ana")):
            ust.addWidget(w)
        fark = p["butce_kurus"] - p["gider_kurus"]
        cumle = "geldi." + (f" 1 metrekaresi {b.tl(p['m2_kurus'])}." if p["m2_kurus"] is not None else "")
        if p["butce_kurus"]:
            cumle += f" Bütçenden {b.tl(fark)} kaldı." if fark >= 0 else f" Bütçeyi {b.tl(-fark)} aştın."
        dort = satir(bilgi("Ödediğin", b.tl(p["odenen_kurus"])), bilgi("Borcun", b.tl(p["borc_kurus"]), KIRMIZI if p["borc_kurus"] else ""), bilgi("Gelir", b.tl(p["gelir_kurus"])),
                     bilgi("Kâr", b.tl(p["kar_kurus"]), YESIL if p["kar_kurus"] >= 0 else KIRMIZI))
        dort.setSpacing(30)
        sag = QVBoxLayout()
        sag.setSpacing(6)
        sag.addStretch()
        for w in (etiket("Bu inşaat sana şimdiye kadar", "soluk"), etiket(b.tl(p["gider_kurus"]), "buyuk"), etiket(cumle, "soluk")):
            sag.addWidget(w)
        sag.addSpacing(10)
        sag.addLayout(dort)
        sag.addStretch()
        hero = kart(self.kesit(p, 170), sag, yatay=True)
        hero.layout().setSpacing(34)
        hero.layout().setStretch(1, 1)
        hero.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        sekme = QTabWidget()
        sekme.addTab(self.hareketler(pid, True), "Harcamalar")
        sekme.addTab(self.hareketler(pid, False), "Gelirler")
        t = Tablo(["Kategori", "Kayıt", "Pay", "Tutar"], sag=(1, 2, 3), esnek=0)
        t.doldur(p["dagilim"], lambda d: [self.kat[d["kategori"]]["ad"], str(d["adet"]), "%" + b.sayi(round(d["tutar_kurus"] / max(p["gider_kurus"], 1) * 1000) / 10), b.tl(d["tutar_kurus"])])
        sekme.addTab(t, "Para nereye gitti?")
        sekme.addTab(self.firma_tablosu(p["firmalar"]), "Firmalar")
        sekme.addTab(self.satis(p), "Kaça satmalıyım?")
        alt = kart(sekme)
        alt.setMinimumHeight(420)
        self.sayfa([ust, hero, alt], alt)

    def hareketler(self, pid, gider):
        w = QWidget()
        y = QVBoxLayout(w)
        y.setContentsMargins(0, 12, 0, 0)
        ara = kutu("", 80, "Ara")
        durum = liste([("borclu", "Kalanı olanlar"), ("odendi", "Tamamı ödenenler")], "", "Hepsi")
        t = Tablo(["Tarih", "Ne alındı", "Firma", "Miktar", "Tutar", "Kalan"] if gider else ["Tarih", "Ne satıldı", "Kimden", "Tutar", "Kalan"], sag=(3, 4, 5) if gider else (3, 4))
        turler = {x["id"]: x["ad"] for x in self.s["gelir_turleri"]}
        yol, alt = ("harcamalar" if gider else "gelirler"), etiket("", "soluk")
        d = {"sayfa": 1, "no": 0}

        def ciz(x):
            kalan = (b.tl(x["kalan_kurus"]), KIRMIZI if gider else None) if x["kalan_kurus"] else ""
            if gider:
                kat = self.kat[x["kategori"]]["ad"]
                ad = x["aciklama"] if x["aciklama"] and x["aciklama"] != kat else ""
                return [b.gun(x["tarih"]), f"{ad} ({kat})" if ad else kat, x["firma"], f"{b.sayi(x['miktar'])} {x['birim']}" if x["miktar"] else "", b.tl(x["tutar_kurus"]), kalan]
            return [b.gun(x["tarih"]), x["aciklama"] or turler[x["tur"]], x["firma"], b.tl(x["tutar_kurus"]), kalan]

        def getir(sayfa=1):
            d["no"] += 1
            no, d["sayfa"] = d["no"], sayfa
            q = {"proje_id": pid, "sayfa": sayfa, "ara": ara.text().strip() or None, "durum": durum.currentData() or None}

            def geldi(v):
                if no != d["no"]:
                    return
                son = max(-(-v["adet"] // v["sayfa_adet"]), 1)
                t.doldur(v["satirlar"], ciz)
                alt.setText(f"{v['adet']} kayıt, toplam {b.tl(v['tutar_kurus'])}" + (f". Sayfa {v['sayfa']} / {son}" if son > 1 else "") if v["adet"] else "Kayıt yok.")
                geri.setVisible(son > 1)
                ileri.setVisible(son > 1)
                geri.setEnabled(sayfa > 1)
                ileri.setEnabled(sayfa < son)
            calis(w, lambda: self.api.istek("GET", f"/{yol}", params=q), geldi, self.hata)

        def secili(f):
            x = t.secili()
            f(x) if x else self.statusBar().showMessage("Önce listeden bir satır seç.", 4000)
        duzenle = lambda x: (HarcamaFormu if gider else GelirFormu)(self, pid, x).exec()
        geri, ileri = dugme("Önceki", lambda: getir(d["sayfa"] - 1)), dugme("Sonraki", lambda: getir(d["sayfa"] + 1))
        ode = lambda x: self.ode(x | {"yon": "borc" if gider else "alacak"}) if x["kalan_kurus"] else self.statusBar().showMessage("Bunun kalanı yok.", 4000)
        y.addLayout(satir(ara, durum, dugme("Düzenle", lambda: secili(duzenle)), dugme("Öde" if gider else "Tahsil et", lambda: secili(ode)),
                          dugme("Çöpe at", lambda: secili(lambda x: self.sil(f"/{yol}/{x['id']}", x["aciklama"] or "Bu kayıt")))))
        y.addWidget(t, 1)
        y.addLayout(satir(alt, geri, ileri))
        ara.textChanged.connect(lambda *_: getir())
        durum.currentIndexChanged.connect(lambda *_: getir())
        t.doubleClicked.connect(lambda _: secili(duzenle))
        getir()
        return w

    def kesit(self, p, en):
        return Kesit([(self.kat[d["kategori"]]["ad"], self.kat[d["kategori"]]["renk"], d["tutar_kurus"]) for d in p["dagilim"]], p["butce_kurus"], en)

    def firma_tablosu(self, l):
        t = Tablo(["Firma", "Kayıt", "Son alış", "Toplam", "Ödenen", "Borcun"], sag=(1, 3, 4, 5), esnek=0)
        t.doldur(l, lambda f: [f["firma"] or "Firma yazılmamış", str(f["adet"]), b.gun(f["son"]), b.tl(f["tutar_kurus"]), b.tl(f["odenen_kurus"]), (b.tl(f["borc_kurus"]), KIRMIZI) if f["borc_kurus"] else ""])
        return t

    def satis(self, p):
        w = QWidget()
        y = QVBoxLayout(w)
        y.setContentsMargins(0, 16, 0, 0)
        alan, kar, daire = kutu(str(p["m2"] or ""), 9), kutu("30", 4), kutu("100", 6)
        sonuc = etiket("", "orta")

        def hesap(*_):
            a, k, d = (b.miktar_oku(x.text()) for x in (alan, kar, daire))
            if not a or k is None or not d:
                return sonuc.setText("Alanı, kârı ve daireyi yaz.")
            m = round(p["gider_kurus"] * (100 + k) / 100 / a)
            return sonuc.setText(f"Metrekaresini en az {b.tl(round(m, -2))}, {b.sayi(d)} m² daireyi {b.tl(round(m * d, -2))} satmalısın.")
        for ad, k in (("Satacağın toplam alan (m²)", alan), ("İstediğin kâr (%)", kar), ("Daire (m²)", daire)):
            k.setMaximumWidth(220)
            k.textChanged.connect(hesap)
            y.addWidget(etiket(ad))
            y.addWidget(k)
        y.addSpacing(8)
        y.addWidget(sonuc)
        y.addWidget(etiket("Şimdiye kadarki harcamaya göre. İnşaat ilerledikçe değişir. Vergi dahil değil.", "soluk"))
        y.addStretch()
        hesap()
        return w

    def s_firmalar(self):
        k = kart(self.firma_tablosu(self.firma_liste) if self.firma_liste else etiket("Harcama girerken firma yazdıkça burada toplanır.", "soluk"))
        self.sayfa([etiket("Firmalar", "h1"), k], k)

    def s_cop(self):
        def geldi(l):
            if self.yer[0] != "cop":
                return
            t = Tablo(["Ne", "Tür", "Silindi", "Tutar"], sag=(3,), esnek=0)
            t.doldur(l, lambda x: [x["ad"], {"insaat": "İnşaat", "harcama": "Harcama", "gelir": "Gelir"}[x["tur"]], b.gun(x["silindi"]), b.tl(x["tutar_kurus"]) if x.get("tutar_kurus") else ""])

            def geri():
                if x := t.secili():
                    self.is_yap(lambda: self.api.istek("POST", f"/cop/{x['tur']}/{x['id']}/geri-al"), lambda _: self.degisti("Geri alındı"))
                else:
                    self.statusBar().showMessage("Önce listeden bir satır seç.", 4000)
            k = kart(t, satir(dugme("Seçileni geri al", geri))) if l else kart(etiket("Çöp boş.", "soluk"))
            self.sayfa([etiket("Çöp", "h1"), etiket("30 gün sonra kendiliğinden silinir.", "soluk"), k], k if l else None)
        self.is_yap(lambda: self.api.istek("GET", "/cop"), geldi)


def hazirla(argv=None) -> QApplication:
    u = QApplication(argv or sys.argv)
    QLocale.setDefault(QLocale(QLocale.Language.Turkish, QLocale.Country.Turkey))
    u.setStyle("Fusion")
    u.setApplicationName("Kaça Geldi")
    yazi_tipi()
    u.setFont(QFont("Barlow", 11))
    u.setStyleSheet(STIL)
    u.setWindowIcon(simge())
    return u


def main():
    u = hazirla()
    u.setQuitOnLastWindowClosed(False)
    api = Api()
    while True:
        try:
            acik = api.ac()
        except Exception as h:
            if not emin_mi(None, "Bağlantı yok", str(h), "Tekrar dene"):
                return 0
            continue
        if not acik and Giris(api).exec() != QDialog.DialogCode.Accepted:
            return 0
        try:
            s = api.istek("GET", "/sabitler")
        except Exception as h:
            if not emin_mi(None, "Bağlantı yok", str(h), "Tekrar dene"):
                return 0
            continue
        p = Ana(api, s)
        p.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        p.destroyed.connect(u.quit)
        p.show()
        u.exec()
        if api.erisim:  # pencere kapatıldı; çıkış yapıldıysa yeniden giriş ekranı açılır
            return 0


if __name__ == "__main__":
    sys.exit(main())
