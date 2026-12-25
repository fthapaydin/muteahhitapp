"""Para hep kuruş (tam sayı), miktar hep binde bir (tam sayı) tutulur: küsurat hatası olmaz."""
from datetime import date, datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Taban, simdi


class Kullanici(Taban):
    __tablename__ = "kullanicilar"
    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(80))
    eposta: Mapped[str] = mapped_column(String(254), unique=True)
    telefon: Mapped[str] = mapped_column(String(20), default="")
    firma: Mapped[str] = mapped_column(String(120), default="")
    sifre_hash: Mapped[str] = mapped_column(String(200))
    rol: Mapped[str] = mapped_column(String(12), default="kullanici")  # kullanici | yonetici
    durum: Mapped[str] = mapped_column(String(12), default="aktif")  # aktif | askida
    dogrulandi: Mapped[bool] = mapped_column(default=False)
    plan: Mapped[str] = mapped_column(String(12), default="ucretsiz")
    plan_bitis: Mapped[date | None]
    deneme: Mapped[bool] = mapped_column(default=False)
    totp_gizli: Mapped[str] = mapped_column(String(64), default="")
    totp_acik: Mapped[bool] = mapped_column(default=False)
    totp_son: Mapped[int] = mapped_column(BigInteger, default=0)
    kosul_onayi: Mapped[datetime | None]
    olusturma: Mapped[datetime] = mapped_column(default=simdi)
    son_giris: Mapped[datetime | None]


class Oturum(Taban):
    __tablename__ = "oturumlar"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    istemci: Mapped[str] = mapped_column(String(10))  # web | mobil | masaustu | yonetim
    cihaz: Mapped[str] = mapped_column(String(160), default="")
    ip: Mapped[str] = mapped_column(String(45), default="")
    anahtar_hash: Mapped[str] = mapped_column(String(64))
    onceki_hash: Mapped[str] = mapped_column(String(64), default="")
    olusturma: Mapped[datetime] = mapped_column(default=simdi)
    son_kullanim: Mapped[datetime] = mapped_column(default=simdi)
    bitis: Mapped[datetime]
    iptal: Mapped[bool] = mapped_column(default=False)


class Kod(Taban):
    """E-posta doğrulama ve şifre sıfırlama kodları (özetlenmiş)."""
    __tablename__ = "kodlar"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    amac: Mapped[str] = mapped_column(String(10))  # dogrula | sifirla
    kod_hash: Mapped[str] = mapped_column(String(64))
    bitis: Mapped[datetime]
    deneme: Mapped[int] = mapped_column(default=0)


class Proje(Taban):
    __tablename__ = "projeler"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    ad: Mapped[str] = mapped_column(String(100))
    adres: Mapped[str] = mapped_column(String(200), default="")
    tur: Mapped[str] = mapped_column(String(20), default="yap_sat")
    durum: Mapped[str] = mapped_column(String(10), default="devam")  # devam | bitti
    m2: Mapped[int] = mapped_column(default=0)
    butce_kurus: Mapped[int] = mapped_column(BigInteger, default=0)
    baslangic: Mapped[date | None]
    surum: Mapped[int] = mapped_column(default=1)
    olusturma: Mapped[datetime] = mapped_column(default=simdi)
    silindi: Mapped[datetime | None]


class Belge(Taban):
    """Yüklenen fiş ya da fatura. Dosyası veri klasöründedir."""
    __tablename__ = "belgeler"
    __table_args__ = (Index("ix_belge_kullanici_zaman", "kullanici_id", "olusturma"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"))
    tur: Mapped[str] = mapped_column(String(4))  # jpg | pdf | xml
    boyut: Mapped[int]
    ozet: Mapped[str] = mapped_column(String(64), index=True)
    okundu: Mapped[bool] = mapped_column(default=False)
    sayilir: Mapped[bool] = mapped_column(default=False)  # aylık haktan düştü mü
    firma: Mapped[str] = mapped_column(String(120), default="")
    belge_no: Mapped[str] = mapped_column(String(40), default="")
    girdi_token: Mapped[int] = mapped_column(default=0)
    cikti_token: Mapped[int] = mapped_column(default=0)
    dosya_silindi: Mapped[bool] = mapped_column(default=False)
    olusturma: Mapped[datetime] = mapped_column(default=simdi)


class Harcama(Taban):
    __tablename__ = "harcamalar"
    __table_args__ = (
        UniqueConstraint("kullanici_id", "istemci_id"),
        CheckConstraint("tutar_kurus > 0"),
        CheckConstraint("odenen_kurus >= 0 AND odenen_kurus <= tutar_kurus"),
        Index("ix_harcama_proje_tarih", "proje_id", "tarih"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    proje_id: Mapped[int] = mapped_column(ForeignKey("projeler.id", ondelete="CASCADE"))
    istemci_id: Mapped[str | None] = mapped_column(String(40))
    kategori: Mapped[str] = mapped_column(String(20))
    aciklama: Mapped[str] = mapped_column(String(160), default="")
    firma: Mapped[str] = mapped_column(String(120), default="")
    miktar_binde: Mapped[int] = mapped_column(BigInteger, default=0)
    birim: Mapped[str] = mapped_column(String(10), default="")
    belge_id: Mapped[str | None] = mapped_column(ForeignKey("belgeler.id", ondelete="SET NULL"), index=True)
    tutar_kurus: Mapped[int] = mapped_column(BigInteger)
    odenen_kurus: Mapped[int] = mapped_column(BigInteger, default=0)
    odeme_turu: Mapped[str] = mapped_column(String(10), default="nakit")
    tarih: Mapped[date]
    vade: Mapped[date | None]
    notlar: Mapped[str] = mapped_column(String(500), default="")
    surum: Mapped[int] = mapped_column(default=1)
    olusturma: Mapped[datetime] = mapped_column(default=simdi)
    silindi: Mapped[datetime | None]


class Gelir(Taban):
    __tablename__ = "gelirler"
    __table_args__ = (
        UniqueConstraint("kullanici_id", "istemci_id"),
        CheckConstraint("tutar_kurus > 0"),
        CheckConstraint("odenen_kurus >= 0 AND odenen_kurus <= tutar_kurus"),
        Index("ix_gelir_proje_tarih", "proje_id", "tarih"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    proje_id: Mapped[int] = mapped_column(ForeignKey("projeler.id", ondelete="CASCADE"))
    istemci_id: Mapped[str | None] = mapped_column(String(40))
    tur: Mapped[str] = mapped_column(String(20), default="daire")
    aciklama: Mapped[str] = mapped_column(String(160), default="")
    firma: Mapped[str] = mapped_column(String(120), default="")  # alıcı
    tutar_kurus: Mapped[int] = mapped_column(BigInteger)
    odenen_kurus: Mapped[int] = mapped_column(BigInteger, default=0)  # tahsil edilen
    tarih: Mapped[date]
    vade: Mapped[date | None]
    notlar: Mapped[str] = mapped_column(String(500), default="")
    surum: Mapped[int] = mapped_column(default=1)
    olusturma: Mapped[datetime] = mapped_column(default=simdi)
    silindi: Mapped[datetime | None]


class Denetim(Taban):
    """Kim, ne zaman, ne yaptı. Şifre ve tutar yazılmaz."""
    __tablename__ = "denetim"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int | None] = mapped_column(index=True)
    yapan_id: Mapped[int | None]
    eylem: Mapped[str] = mapped_column(String(40), index=True)
    ayrinti: Mapped[str] = mapped_column(String(300), default="")
    ip: Mapped[str] = mapped_column(String(45), default="")
    zaman: Mapped[datetime] = mapped_column(default=simdi, index=True)


class PlanTalebi(Taban):
    __tablename__ = "plan_talepleri"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    plan: Mapped[str] = mapped_column(String(12))
    donem: Mapped[str] = mapped_column(String(6))  # ay | yil
    durum: Mapped[str] = mapped_column(String(10), default="bekliyor")  # bekliyor | onaylandi | reddedildi
    notu: Mapped[str] = mapped_column(String(300), default="")
    zaman: Mapped[datetime] = mapped_column(default=simdi)


class Duyuru(Taban):
    __tablename__ = "duyurular"
    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str] = mapped_column(String(100))
    metin: Mapped[str] = mapped_column(Text)
    yayinda: Mapped[bool] = mapped_column(default=True)
    zaman: Mapped[datetime] = mapped_column(default=simdi)
