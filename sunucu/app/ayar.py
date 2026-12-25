"""Sunucu ayarları. Hepsi ortam değişkeninden gelir; geliştirmede güvenli varsayılanlar vardır."""
import os
import secrets
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
VERI = Path(os.getenv("VERI_KLASORU", KOK / "veri"))
VERI.mkdir(parents=True, exist_ok=True)

ORTAM = os.getenv("ORTAM", "gelistirme")
URETIM = ORTAM == "uretim"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(VERI / 'kaca_geldi.db').as_posix()}")
KOKENLER = [k.strip() for k in os.getenv("IZINLI_KOKENLER", "").split(",") if k.strip()]

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_KULLANICI = os.getenv("SMTP_KULLANICI", "")
SMTP_SIFRE = os.getenv("SMTP_SIFRE", "")
SMTP_GONDEREN = os.getenv("SMTP_GONDEREN", SMTP_KULLANICI)

ERISIM_DAKIKA = 15
OTURUM_GUN = 30
YONETICI_OTURUM_SAAT = 12
DENEME_GUN = 30
COP_GUN = 30
GOVDE_SINIRI = 1024 * 1024
DOSYA_SINIRI = 5 * 1024 * 1024

FIS_SINIRI = 10 * 1024 * 1024

# Fiş okuma: acik (yapay zekâ), ornek (yalnız geliştirme), kapali
FIS_OKUMA = os.getenv("FIS_OKUMA", "acik" if os.getenv("ANTHROPIC_API_KEY") else "kapali")
FIS_MODELI = os.getenv("FIS_MODELI", "claude-opus-5-6")
FIS_CABA = os.getenv("FIS_CABA", "medium")
FIS_GUNLUK_SINIR = int(os.getenv("FIS_GUNLUK_SINIR", "500"))  # bütün müşteriler için, gider kontrolü
_FIYATLAR = {"claude-opus-5-6": (4.0, 20.0), "claude-sonnet-5-6": (2.0, 10.0), "claude-haiku-5-5": (0.1, 0.5)}  # dolar / 1M token
FIS_FIYAT = _FIYATLAR.get(FIS_MODELI, (4.0, 20.0))
if FIS_OKUMA not in ("acik", "ornek", "kapali") or (URETIM and FIS_OKUMA == "ornek"):
    raise RuntimeError("FIS_OKUMA acik ya da kapali olmalı.")

# Yönetim uçları müşteriye açık sunucuda kapatılabilir: YONETIM_API=0
YONETIM_API = os.getenv("YONETIM_API", "1") == "1"
IKI_ADIM_ZORUNLU = os.getenv("IKI_ADIM_ZORUNLU", "1" if URETIM else "0") == "1"
PANEL = os.getenv("PANEL", "web")  # hangi derlenmiş arayüz sunulsun: web | yonetim


def _gizli() -> str:
    deger = os.getenv("GIZLI_ANAHTAR", "")
    if deger:
        if len(deger) < 32:
            raise RuntimeError("GIZLI_ANAHTAR en az 32 karakter olmalı.")
        return deger
    if URETIM:
        raise RuntimeError("Üretimde GIZLI_ANAHTAR zorunlu.")
    dosya = VERI / "gizli.anahtar"
    if not dosya.exists():
        dosya.write_text(secrets.token_urlsafe(48), encoding="utf-8")
    return dosya.read_text(encoding="utf-8").strip()


GIZLI_ANAHTAR = _gizli()
if URETIM and not SMTP_HOST:
    raise RuntimeError("Üretimde SMTP_HOST zorunlu: şifre sıfırlama e-postası gönderilemez.")
