"""Giriş penceresi ve ekleme/düzenleme formları."""
import uuid
from datetime import date

from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QCompleter, QDateEdit, QDialog, QFileDialog, QFormLayout,
                               QHBoxLayout, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QTableWidgetItem, QVBoxLayout, QWidget)

from . import bicim as b
from .parca import KIRMIZI, YESIL, Tablo, calis, dugme, etiket, satir


def kutu(deger="", uzunluk=120, ornek="", gizli=False) -> QLineEdit:
    k = QLineEdit(deger)
    k.setMaxLength(uzunluk)
    k.setPlaceholderText(ornek)
    if gizli:
        k.setEchoMode(QLineEdit.EchoMode.Password)
    return k


def liste(secenekler, secili="", bos="") -> QComboBox:
    """secenekler: [(id, ad)]"""
    c = QComboBox()
    c.setMaxVisibleItems(16)
    if bos:
        c.addItem(bos, "")
    for i, ad in secenekler:
        c.addItem(ad, i)
    c.setCurrentIndex(max(c.findData(secili), 0))
    return c


def tarih(deger: str | None = None) -> QDateEdit:
    t = QDateEdit(QDate.fromString(deger, Qt.DateFormat.ISODate) if deger else QDate.currentDate())
    t.setCalendarPopup(True)
    t.setDisplayFormat("d MMMM yyyy")
    return t


def iso(t: QDateEdit) -> str:
    return t.date().toString(Qt.DateFormat.ISODate)


def kutu_para(kurus) -> str:
    return b.tl(kurus).removesuffix(" TL") if kurus else ""


class Pencere(QDialog):
    """Ortak form: alanlar, hata satırı, Vazgeç ve asıl düğme. Kayıt arka planda gider."""

    def __init__(self, ana, baslik: str, dugme_yazisi: str, genislik=560):
        super().__init__(ana)
        self.uyg = ana
        self.setWindowTitle(baslik)
        self.setMinimumWidth(genislik)
        self.govde = QVBoxLayout(self)
        self.govde.setContentsMargins(24, 20, 24, 20)
        self.govde.setSpacing(12)
        self.govde.addWidget(etiket(baslik, "h2"))
        self.form = QFormLayout()
        self.form.setSpacing(11)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.govde.addLayout(self.form)
        self.hata = etiket("", "hata")
        self.hata.hide()
        self.govde.addWidget(self.hata)
        self.tamam = dugme(dugme_yazisi, self.kaydet, "ana")
        self.tamam.setDefault(True)
        vazgec = dugme("Vazgeç", self.reject)
        vazgec.setAutoDefault(False)
        alt = QHBoxLayout()
        alt.addStretch()
        alt.addWidget(vazgec)
        alt.addWidget(self.tamam)
        self.govde.addLayout(alt)

    def sorun(self, mesaj: str, w: QWidget | None = None):
        self.hata.setText(mesaj)
        self.hata.setVisible(bool(mesaj))
        if w:
            w.setFocus()
        return None

    def gonder(self, f, oldu):
        self.sorun("")
        self.tamam.setEnabled(False)

        def hata(h):
            self.tamam.setEnabled(True)
            self.sorun(next(iter(h.alanlar.values()), "") if h.kod == "gecersiz" else str(h)) if h.alanlar else self.sorun(str(h))
        calis(self, f, oldu, hata)

    def kaydet(self):
        raise NotImplementedError


class Giris(QDialog):
    def __init__(self, api, ana=None):
        super().__init__(ana)
        self.api, self.yeni = api, False
        self.setWindowTitle("Kaça Geldi")
        self.setFixedWidth(420)
        y = QVBoxLayout(self)
        y.setContentsMargins(34, 30, 34, 30)
        y.setSpacing(10)
        y.addWidget(etiket("Bu inşaat sana kaça geldi?", "h1"))
        self.baslik = etiket("Giriş yap", "h2")
        self.ad, self.eposta, self.sifre = kutu(uzunluk=80), kutu(uzunluk=254), kutu(uzunluk=128, gizli=True)
        self.ad_e, self.ipucu = etiket("Adın soyadın"), etiket("En az 8 karakter, harf ve rakam", "soluk")
        self.onay = QCheckBox("Kullanım koşullarını ve gizlilik metnini\nokudum, kabul ediyorum")
        y.addWidget(self.baslik)
        for w in (self.ad_e, self.ad, etiket("E-posta"), self.eposta, etiket("Şifre"), self.sifre, self.ipucu, self.onay):
            y.addWidget(w)
        self.hata = etiket("", "hata")
        self.hata.hide()
        self.git = dugme("Giriş yap", self.dene, "ana")
        self.git.setDefault(True)
        self.degis = dugme("Hesabın yok mu? Hesap aç", lambda: self.kip(not self.yeni))
        self.degis.setAutoDefault(False)
        for w in (self.hata, self.git, self.degis, etiket("Şifreni unuttuysan web sitesinden yenileyebilirsin.", "soluk")):
            y.addWidget(w)
        self.kip(False)

    def kip(self, yeni):
        self.yeni = yeni
        for w in (self.ad, self.ad_e, self.ipucu, self.onay):
            w.setVisible(yeni)
        self.baslik.setText("Hesap aç" if yeni else "Giriş yap")
        self.git.setText(self.baslik.text())
        self.degis.setText("Hesabın var mı? Giriş yap" if yeni else "Hesabın yok mu? Hesap aç")
        self.hata.hide()
        self.adjustSize()
        (self.ad if yeni else self.eposta).setFocus()

    def _sorun(self, m):
        self.hata.setText(m)
        self.hata.show()
        self.adjustSize()

    def dene(self):
        ad, e, s = self.ad.text().strip(), self.eposta.text().strip(), self.sifre.text()
        if "@" not in e or not s or (self.yeni and len(ad) < 2):
            return self._sorun("Bütün kutuları doldur.")
        if self.yeni and not self.onay.isChecked():
            return self._sorun("Devam etmek için koşulları kabul et.")
        self.git.setEnabled(False)

        def olmadi(h):
            self.git.setEnabled(True)
            self._sorun(next(iter(h.alanlar.values())) if h.alanlar else str(h))
        calis(self, (lambda: self.api.kayit(ad, e, s, True)) if self.yeni else (lambda: self.api.giris(e, s)), lambda _: self.accept(), olmadi)


class ProjeFormu(Pencere):
    def __init__(self, ana, kayit=None):
        super().__init__(ana, "İnşaatı düzenle" if kayit else "İnşaat ekle", "Kaydet" if kayit else "İnşaatı ekle")
        k = self.kayit = kayit or {}
        self.ad = kutu(k.get("ad", ""), 100, "Çamlık Apartmanı")
        self.tur = liste([(x["id"], x["ad"]) for x in ana.s["proje_turleri"]], k.get("tur", "yap_sat"))
        self.m2 = kutu(str(k["m2"]) if k.get("m2") else "", 12, "Metrekare maliyeti için")
        self.butce = kutu(kutu_para(k.get("butce_kurus")), 20, "Boş bırakabilirsin. Örnek: 12 milyon")
        self.adres = kutu(k.get("adres", ""), 200)
        for a, w in (("İnşaatın adı", self.ad), ("Türü", self.tur), ("Toplam alan (m²)", self.m2), ("Bütçen", self.butce), ("Adres", self.adres)):
            self.form.addRow(a, w)
        self.bitti = QCheckBox("Bu inşaat bitti")
        self.bitti.setChecked(k.get("durum") == "bitti")
        if kayit:
            self.form.addRow("", self.bitti)

    def kaydet(self):
        m2 = b.miktar_oku(self.m2.text()) if self.m2.text().strip() else 0
        butce = b.para_oku(self.butce.text()) if self.butce.text().strip() else 0
        if len(self.ad.text().strip()) < 2:
            return self.sorun("İnşaatın adını yaz.", self.ad)
        if m2 is None:
            return self.sorun("Metrekareyi rakamla yaz.", self.m2)
        if butce is None:
            return self.sorun("Bütçeyi anlayamadım. Örnek: 12 milyon", self.butce)
        g = dict(ad=self.ad.text(), tur=self.tur.currentData(), m2=round(m2), butce_kurus=butce, adres=self.adres.text(),
                 durum="bitti" if self.bitti.isChecked() else "devam", baslangic=self.kayit.get("baslangic"))
        if self.kayit:
            self.gonder(lambda: self.uyg.api.istek("PUT", f"/projeler/{self.kayit['id']}", g | {"surum": self.kayit["surum"]}), lambda _: self.bitir("İnşaat güncellendi"))
        else:
            self.gonder(lambda: self.uyg.api.istek("POST", "/projeler", g), lambda p: self.bitir("İnşaat eklendi", p["id"]))

    def bitir(self, mesaj, pid=None):
        self.accept()
        self.uyg.degisti(mesaj, pid)


class HareketFormu(Pencere):
    """Harcama ve gelir formunun ortak kısmı."""
    yol, ad, oh_yazi, kisi = "", "", ("", "", ""), ""

    def __init__(self, ana, pid=None, kayit=None):
        super().__init__(ana, f"{self.ad}{'yı' if self.ad == 'Harcama' else 'i'} düzenle" if kayit else f"{self.ad} ekle", "Kaydet" if kayit else f"{self.ad} ekle", 620)
        k = self.kayit = kayit or {}
        self.kimlik = str(uuid.uuid4())
        self.proje = liste([(p["id"], p["ad"]) for p in ana.projeler], k.get("proje_id", pid))
        if len(ana.projeler) > 1:
            self.form.addRow("Hangi inşaat?", self.proje)
        self.ust(k)
        self.tutar = kutu(kutu_para(k.get("tutar_kurus")), 20, "140 bin ya da 140.000")
        self.tutar_e = etiket("", "soluk")
        self.form.addRow("Toplam tutar", self.tutar)
        self.form.addRow("", self.tutar_e)
        self.tutar.textChanged.connect(self.hesapla)
        self.firma = kutu(k.get("firma", ""), 120)
        t = QCompleter(sorted(ana.firmalar), self)
        t.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        t.setFilterMode(Qt.MatchFlag.MatchContains)
        self.firma.setCompleter(t)
        self.form.addRow(self.kisi, self.firma)
        self.tarih = tarih(k.get("tarih"))
        self.form.addRow("Tarih", self.tarih)
        # ödeme durumu
        self.hal = QButtonGroup(self)
        dg = []
        for i, y in enumerate(self.oh_yazi):
            d = QPushButton(y)
            d.setCheckable(True)
            d.setAutoDefault(False)
            d.setStyleSheet("QPushButton:checked { background: #16202B; color: white; }")
            self.hal.addButton(d, i)
            dg.append(d)
        self.form.addRow("Parası", satir(*dg))
        self.odenen = kutu(kutu_para(k.get("odenen_kurus")), 20, "Şimdiye kadar verilen")
        self.vade_var = QCheckBox("Kalanın günü belli")
        self.vade = tarih(k.get("vade"))
        self.vade_var.setChecked(bool(k.get("vade")))
        self.kalan = QWidget()
        kl = QHBoxLayout(self.kalan)
        kl.setContentsMargins(0, 0, 0, 0)
        for w in (self.odenen, self.vade_var, self.vade):
            kl.addWidget(w)
        self.form.addRow("", self.kalan)
        self.hal.idToggled.connect(lambda *_: self.hal_degisti())
        self.vade_var.toggled.connect(self.hal_degisti)
        self.hal.button(0 if not k or not k["kalan_kurus"] else 1 if k["odenen_kurus"] else 2).setChecked(True)
        self.alt(k)
        self.aciklama = kutu(k.get("aciklama", ""), 160)
        self.notlar = QPlainTextEdit(k.get("notlar", ""))
        self.notlar.setFixedHeight(58)
        self.notlar.setTabChangesFocus(True)
        self.form.addRow("Açıklama", self.aciklama)
        self.form.addRow("Not", self.notlar)
        self.hesapla()

    def ust(self, k): ...
    def alt(self, k): ...
    def ek(self) -> dict | None: return {}

    def hal_degisti(self, *_):
        i = self.hal.checkedId()
        self.kalan.setVisible(i > 0)
        self.odenen.setVisible(i == 1)
        self.vade.setVisible(self.vade_var.isChecked())

    def hesapla(self, *_):
        t = b.para_oku(self.tutar.text())
        self.tutar_e.setText("" if not self.tutar.text() else f"= {b.tl(t)}" if t is not None else "Anlayamadım. Örnek: 140 bin")

    def kaydet(self):
        tutar = b.para_oku(self.tutar.text())
        if not tutar:
            return self.sorun("Tutarı yaz.", self.tutar)
        i = self.hal.checkedId()
        odenen = tutar if i == 0 else 0 if i == 2 else b.para_oku(self.odenen.text())
        if odenen is None:
            return self.sorun("Verilen tutarı yaz.", self.odenen)
        if odenen > tutar:
            return self.sorun("Verilen tutar toplamdan büyük olamaz.", self.odenen)
        ek = self.ek()
        if ek is None:
            return None
        g = dict(proje_id=self.proje.currentData(), tutar_kurus=tutar, odenen_kurus=odenen, firma=self.firma.text(), aciklama=self.aciklama.text(),
                 tarih=iso(self.tarih), vade=iso(self.vade) if i and self.vade_var.isChecked() else None, notlar=self.notlar.toPlainText()[:500]) | ek
        api, k = self.uyg.api, self.kayit
        self.gonder(lambda: api.istek("PUT", f"/{self.yol}/{k['id']}", g | {"surum": k["surum"]}) if k else api.istek("POST", f"/{self.yol}", g | {"istemci_id": self.kimlik}),
                    lambda _: (self.accept(), self.uyg.degisti(f"{self.ad} {'güncellendi' if k else 'eklendi'}")))


class HarcamaFormu(HareketFormu):
    yol, ad, oh_yazi, kisi = "harcamalar", "Harcama", ("Tamamını verdim", "Bir kısmını", "Vermedim"), "Kimden aldın?"

    def ust(self, k):
        s = self.uyg.s
        if not k:
            self.hizli = kutu("", 200, "5 ton demir 140 bin Ahmet Yapı'dan")
            d = dugme("Doldur", self.coz)
            d.setAutoDefault(False)
            self.hizli.returnPressed.connect(self.coz)
            self.form.addRow("Tek cümleyle yaz", satir(self.hizli, d, bosluk=False))
        self.kategori = liste([(x["id"], x["ad"]) for x in s["kategoriler"]], k.get("kategori", ""), "Seç")
        self.form.addRow("Neye harcadın?", self.kategori)
        self.miktar = kutu(b.sayi(k["miktar"]) if k.get("miktar") else "", 15, "Yoksa boş bırak")
        self.birim = liste([(x, x) for x in s["birimler"]], k.get("birim", ""), "Yok")
        self.form.addRow("Miktar", satir(self.miktar, self.birim, bosluk=False))
        self.gecmis, self.hafiza = [], etiket("", "bilgi")
        self.form.addRow("", self.hafiza)
        self.miktar.textChanged.connect(lambda *_: self.hesapla())
        self.kategori.currentIndexChanged.connect(self.fiyat_sor)
        self.birim.currentIndexChanged.connect(self.fiyat_sor)
        QTimer.singleShot(0, self.fiyat_sor)

    def alt(self, k):
        self.odeme = liste([(x["id"], x["ad"]) for x in self.uyg.s["odeme_turleri"]], k.get("odeme_turu", "nakit"))
        self.form.addRow("Nasıl ödendi?", self.odeme)

    def keyPressEvent(self, e):
        # Cümle kutusunda Enter formu kaydetmez, doldurur.
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not self.kayit and self.hizli.hasFocus():
            return
        super().keyPressEvent(e)

    def coz(self):
        m = self.hizli.text().strip()
        if len(m) < 2:
            return
        calis(self, lambda: self.uyg.api.istek("POST", "/hizli-coz", {"metin": m}), self.coz_doldur, lambda h: self.sorun(str(h)))

    def coz_doldur(self, c):
        if not c["kategori"] and not c["tutar_kurus"]:
            return self.sorun("Bunu anlayamadım. Örnek: 5 ton demir 140 bin", self.hizli)
        self.sorun("")
        if c["kategori"]:
            self.kategori.setCurrentIndex(self.kategori.findData(c["kategori"]))
        if c["miktar"]:
            self.miktar.setText(b.sayi(c["miktar"]))
            self.birim.setCurrentIndex(max(self.birim.findData(c["birim"]), 0))
        if c["tutar_kurus"]:
            self.tutar.setText(kutu_para(c["tutar_kurus"]))
        if c["firma"]:
            self.firma.setText(c["firma"])
        if c["aciklama"]:
            self.aciklama.setText(c["aciklama"])
        self.tarih.setDate(QDate.fromString(c["tarih"], Qt.DateFormat.ISODate))
        self.tutar.setFocus()
        return None

    def fiyat_sor(self, *_):
        kat, bir = self.kategori.currentData(), self.birim.currentData()
        self.gecmis = []
        self.hesapla()
        if not kat or not bir:
            return

        def geldi(l):
            if (kat, bir) == (self.kategori.currentData(), self.birim.currentData()):
                self.gecmis = [x for x in l if x["id"] != self.kayit.get("id")]
                self.hesapla()
        calis(self, lambda: self.uyg.api.istek("GET", "/fiyat-gecmisi", params={"kategori": kat, "birim": bir}), geldi, lambda _: None)

    def hesapla(self, *_):
        if not hasattr(self, "tutar_e"):
            return
        super().hesapla()
        t, m, bir = b.para_oku(self.tutar.text()), b.miktar_oku(self.miktar.text()), self.birim.currentData()
        fiyat = round(t / m) if t and m else None
        if fiyat and bir:
            self.tutar_e.setText(f"= {b.tl(t)}, 1 {bir} {b.tl(fiyat)}")
        self.hafiza.setVisible(bool(self.gecmis))
        if self.gecmis:
            g = self.gecmis[0]
            y = f"Son alışın: 1 {bir} {b.tl(g['birim_fiyat_kurus'])}, {b.gun(g['tarih'])}" + (f", {g['firma']}" if g["firma"] else "") + "."
            f = round((fiyat - g["birim_fiyat_kurus"]) / g["birim_fiyat_kurus"] * 1000) / 10 if fiyat and g["birim_fiyat_kurus"] else 0
            if f:
                y += f" Şimdi %{b.sayi(abs(f))} {'pahalı' if f > 0 else 'ucuz'}."
            self.hafiza.setText(y)
            self.hafiza.setStyleSheet(f"color: {KIRMIZI if f > 0 else YESIL}" if f else "")

    def ek(self):
        m = b.miktar_oku(self.miktar.text()) if self.miktar.text().strip() else 0
        if not self.kategori.currentData():
            return self.sorun("Neye harcadığını seç.", self.kategori)
        if m is None:
            return self.sorun("Miktarı anlayamadım. Örnek: 2,5", self.miktar)
        if m and not self.birim.currentData():
            return self.sorun("Birimi seç: ton, m³, adet...", self.birim)
        return dict(kategori=self.kategori.currentData(), miktar=m, birim=self.birim.currentData() if m else "", odeme_turu=self.odeme.currentData())


class GelirFormu(HareketFormu):
    yol, ad, oh_yazi, kisi = "gelirler", "Gelir", ("Tamamını aldım", "Bir kısmını", "Almadım"), "Kimden?"

    def ust(self, k):
        self.tur = liste([(x["id"], x["ad"]) for x in self.uyg.s["gelir_turleri"]], k.get("tur", "daire"))
        self.form.addRow("Ne geliri?", self.tur)

    def ek(self):
        return {"tur": self.tur.currentData()}


class OdemeFormu(Pencere):
    def __init__(self, ana, yol, baslik, kalan):
        super().__init__(ana, baslik, "Ödemeyi işle", 380)
        self.yol = yol
        self.tutar = kutu(kutu_para(kalan), 20)
        self.form.addRow("Kalan", etiket(b.tl(kalan)))
        self.form.addRow("Tutar", self.tutar)

    def kaydet(self):
        t = b.para_oku(self.tutar.text())
        if not t:
            return self.sorun("Tutarı yaz.", self.tutar)
        self.gonder(lambda: self.uyg.api.istek("POST", self.yol, {"tutar_kurus": t}), lambda _: (self.accept(), self.uyg.degisti("Ödeme işlendi")))


class AktarFormu(Pencere):
    def __init__(self, ana, pid, veri):
        self.satirlar = veri["satirlar"]
        super().__init__(ana, "Excel'den aktar", f"{len(self.satirlar)} harcamayı ekle", 900)
        self.pid, self.kimlik = pid, uuid.uuid4().hex[:24]
        y = "Kategoriler tahmindir, yanlış olanı düzelt."
        if n := veri["atlanan_sayisi"]:
            y += f" {n} satır alınmadı: " + ", ".join(f"{a['satir']}. satır ({a['neden'].lower()})" for a in veri["atlanan"][:5]) + "."
        self.govde.insertWidget(1, etiket(y, "bilgi"))
        self.t = Tablo(["Tarih", "Kategori", "Açıklama", "Firma", "Tutar", "Kalan"], sag=(4, 5), esnek=2)
        self.t.setMinimumHeight(360)
        self.t.doldur(self.satirlar, lambda x: [b.gun(x["tarih"]) + (" (tahmin)" if x["tarih_tahmin"] else ""), "", x["aciklama"], x["firma"], b.tl(x["tutar_kurus"]),
                                                b.tl(x["tutar_kurus"] - x["odenen_kurus"]) if x["tutar_kurus"] > x["odenen_kurus"] else ""])
        kats = [(k["id"], k["ad"]) for k in ana.s["kategoriler"]]
        for i, x in enumerate(self.satirlar):
            h: QTableWidgetItem = self.t.item(i, 0)
            h.setFlags(h.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            h.setCheckState(Qt.CheckState.Checked)
            c = liste(kats, x["kategori"])
            c.setStyleSheet("padding: 3px 8px")
            self.t.setCellWidget(i, 1, c)
        self.t.setColumnWidth(1, 200)
        self.t.itemChanged.connect(lambda *_: self.tamam.setText(f"{len(self.secili())} harcamayı ekle"))
        self.govde.insertWidget(2, self.t)

    def secili(self):
        return [x | {"kategori": self.t.cellWidget(i, 1).currentData()} for i, x in enumerate(self.satirlar) if self.t.item(i, 0).checkState() == Qt.CheckState.Checked]

    def kaydet(self):
        s = [{k: v for k, v in x.items() if k not in ("satir", "tarih_tahmin")} for x in self.secili()]
        if not s:
            return self.sorun("En az bir satır seç.")
        self.gonder(lambda: self.uyg.api.istek("POST", "/harcamalar/toplu", {"proje_id": self.pid, "istemci_id": self.kimlik, "satirlar": s}),
                    lambda c: (self.accept(), self.uyg.degisti(f"{c['eklenen']} harcama eklendi")))


def emin_mi(ana, baslik, metin, dugme_yazisi) -> bool:
    k = QMessageBox(QMessageBox.Icon.Question, baslik, metin, parent=ana)
    k.setTextFormat(Qt.TextFormat.PlainText)
    evet = k.addButton(dugme_yazisi, QMessageBox.ButtonRole.AcceptRole)
    k.setDefaultButton(k.addButton("Vazgeç", QMessageBox.ButtonRole.RejectRole))
    k.exec()
    return k.clickedButton() is evet


def dosya_sec(ana):
    return QFileDialog.getOpenFileName(ana, "Tabloyu seç", "", "Excel ve CSV (*.xlsx *.csv)")[0]


def dosya_kaydet(ana, ad, uzanti):
    temiz = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in ad).strip(". ") or "Rapor"
    return QFileDialog.getSaveFileName(ana, "Raporu kaydet", f"{temiz} {date.today().isoformat()}.{uzanti}", f"*.{uzanti}")[0]
