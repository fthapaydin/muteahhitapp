"""Gelen verinin kontrolü: boşluk, görünmez karakter, uzunluk, sayı ve tarih sınırları."""
import re
import unicodedata
from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, model_validator

from . import sabitler as s

EN_COK_KURUS = 10 ** 13  # 100 milyar TL


def _temizle(v):
    if not isinstance(v, str):
        return v
    v = unicodedata.normalize("NFC", v)
    # Görünmez, yön değiştiren ve kontrol karakterleri atılır; satır sonu ve sekme boşluk sayılır.
    v = "".join(" " if c in "\t\r\n" else c for c in v)
    v = "".join(c for c in v if unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Cn"))
    return re.sub(r" {2,}", " ", v).strip()


def _notu_temizle(v):
    if not isinstance(v, str):
        return v
    satirlar = [_temizle(x) for x in v.replace("\r\n", "\n").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(satirlar)).strip()


def _secenek(izinli):
    izinli = frozenset(izinli)

    def f(v: str) -> str:
        if v not in izinli:
            raise ValueError("Listeden bir seçenek seç.")
        return v
    return f


def _tarih(v: date) -> date:
    if not date(2000, 1, 1) <= v <= date(2100, 12, 31):
        raise ValueError("Tarih 2000 ile 2100 arasında olmalı.")
    return v


def _telefon(v: str) -> str:
    v = re.sub(r"[\s()\-.]", "", v)
    if v and not re.fullmatch(r"\+?\d{10,15}", v):
        raise ValueError("Telefon numarası geçersiz.")
    return v


def metin(en_cok: int, en_az: int = 0):
    return Annotated[str, BeforeValidator(_temizle), Field(min_length=en_az, max_length=en_cok)]


Notlar = Annotated[str, BeforeValidator(_notu_temizle), Field(max_length=500)]
Eposta = Annotated[EmailStr, BeforeValidator(lambda v: v.strip().lower() if isinstance(v, str) else v), Field(max_length=254)]
Sifre = Annotated[str, Field(min_length=1, max_length=128)]
Tarih = Annotated[date, AfterValidator(_tarih)]
Telefon = Annotated[str, BeforeValidator(_temizle), AfterValidator(_telefon)]
Kurus = Annotated[int, Field(gt=0, le=EN_COK_KURUS, strict=True)]
KurusSifir = Annotated[int, Field(ge=0, le=EN_COK_KURUS, strict=True)]
Miktar = Annotated[float, Field(ge=0, le=1_000_000_000, allow_inf_nan=False)]
Kategori = Annotated[str, AfterValidator(_secenek(s.KATEGORI_AD))]
Birim = Annotated[str, AfterValidator(_secenek(["", *s.BIRIMLER]))]
GelirTuru = Annotated[str, AfterValidator(_secenek(s.GELIR_AD))]
OdemeTuru = Annotated[str, AfterValidator(_secenek(s.ODEME_AD))]
ProjeTuru = Annotated[str, AfterValidator(_secenek([t["id"] for t in s.PROJE_TURLERI]))]
IstemciId = Annotated[str, Field(pattern=r"^[A-Za-z0-9\-]{8,40}$")]
AltiHane = Annotated[str, BeforeValidator(_temizle), Field(pattern=r"^[0-9]{6}$")]


class Sema(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Hesap ---
class KayitG(Sema):
    ad: metin(80, 2)
    eposta: Eposta
    sifre: Sifre
    kosullar: Literal[True]


class GirisG(Sema):
    eposta: Eposta
    sifre: Sifre
    kod: AltiHane | None = None


class YenileG(Sema):
    yenileme: Annotated[str, Field(max_length=200)] | None = None


class ProfilG(Sema):
    ad: metin(80, 2) | None = None
    firma: metin(120) | None = None
    telefon: Telefon | None = None


class SifreDegisG(Sema):
    eski: Sifre
    yeni: Sifre


class EpostaG(Sema):
    eposta: Eposta


class SifirlaG(Sema):
    eposta: Eposta
    kod: AltiHane
    yeni: Sifre


class KodG(Sema):
    kod: AltiHane


class SifreG(Sema):
    sifre: Sifre


# --- Kayıtlar ---
class ProjeG(Sema):
    ad: metin(100, 2)
    adres: metin(200) = ""
    tur: ProjeTuru = "yap_sat"
    durum: Literal["devam", "bitti"] = "devam"
    m2: Annotated[int, Field(ge=0, le=10_000_000)] = 0
    butce_kurus: KurusSifir = 0
    baslangic: Tarih | None = None
    surum: int | None = None


class _Hareket(Sema):
    aciklama: metin(160) = ""
    firma: metin(120) = ""
    tutar_kurus: Kurus
    odenen_kurus: KurusSifir = 0
    tarih: Tarih
    vade: Tarih | None = None
    notlar: Notlar = ""

    @model_validator(mode="after")
    def _odenen(self):
        if self.odenen_kurus > self.tutar_kurus:
            raise ValueError("Ödenen, toplam tutardan fazla olamaz.")
        return self


class HarcamaSatir(_Hareket):
    kategori: Kategori
    miktar: Miktar = 0
    birim: Birim = ""
    odeme_turu: OdemeTuru = "nakit"


BelgeId = Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]


class HarcamaG(HarcamaSatir):
    proje_id: int
    belge_id: BelgeId | None = None
    istemci_id: IstemciId | None = None
    surum: int | None = None


class GelirG(_Hareket):
    proje_id: int
    tur: GelirTuru = "daire"
    istemci_id: IstemciId | None = None
    surum: int | None = None


class OdemeG(Sema):
    tutar_kurus: Kurus
    surum: int | None = None


class TopluG(Sema):
    proje_id: int
    belge_id: BelgeId | None = None
    satirlar: Annotated[list[HarcamaSatir], Field(min_length=1, max_length=1000)]
    istemci_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9\-]{8,30}$")]


class HizliG(Sema):
    metin: metin(200, 2)


class PlanTalebiG(Sema):
    plan: Literal["usta", "firma"]
    donem: Literal["ay", "yil"]


# --- Yönetim ---
class KullaniciYonetG(Sema):
    durum: Literal["aktif", "askida"] | None = None
    plan: Literal["ucretsiz", "usta", "firma"] | None = None
    plan_bitis: Tarih | None = None


class TalepG(Sema):
    durum: Literal["onaylandi", "reddedildi"]
    notu: metin(300) = ""


class DuyuruG(Sema):
    baslik: metin(100, 3)
    metin: Annotated[str, BeforeValidator(_notu_temizle), Field(min_length=3, max_length=1000)]
    yayinda: bool = True


_ALAN = {
    "string_too_short": "Çok kısa.", "missing": "Bu alan zorunlu.", "extra_forbidden": "Bilinmeyen alan.",
    "greater_than": "Sıfırdan büyük olmalı.", "greater_than_equal": "Eksi olamaz.", "less_than_equal": "Çok büyük.",
    "int_parsing": "Sayı olmalı.", "int_type": "Sayı olmalı.", "float_parsing": "Sayı olmalı.",
    "float_type": "Sayı olmalı.", "finite_number": "Sayı olmalı.", "too_short": "Boş olamaz.",
    "too_long": "En fazla 1000 satır gönderilebilir.", "literal_error": "Listeden bir seçenek seç.",
    "string_pattern_mismatch": "Biçimi hatalı.", "string_type": "Yazı olmalı.",
}


def hata_ceviri(hatalar) -> dict[str, str]:
    sonuc = {}
    for h in hatalar:
        yol = [str(p) for p in h["loc"] if p not in ("body", "query", "path")]
        alan = ".".join(yol) or "genel"
        tip = h["type"]
        if alan == "kosullar":
            m = "Devam etmek için koşulları kabul etmelisin."
        elif alan == "eposta":
            m = "E-posta adresi geçersiz."
        elif alan.endswith("kod") and tip == "string_pattern_mismatch":
            m = "Kod 6 rakamdan oluşur."
        elif tip == "string_too_long":
            m = f"En fazla {h['ctx']['max_length']} karakter yazılabilir."
        elif tip == "value_error":
            m = str(h["ctx"]["error"]) if "ctx" in h else "Geçersiz."
        elif tip.startswith("date"):
            m = "Tarih geçersiz."
        else:
            m = _ALAN.get(tip, "Geçersiz değer.")
        sonuc.setdefault(alan, m)
    return sonuc
