import base64
import hashlib
import hmac
import secrets
import struct
import threading
import time
from collections import deque
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from . import ayar

_ph = PasswordHasher()
_BOS_HASH = _ph.hash(secrets.token_urlsafe(16))
_YAYGIN = {
    "12345678", "123456789", "1234567890", "password1", "sifre123", "sifre1234", "parola123", "qwerty123",
    "asdf1234", "abc12345", "abcd1234", "1q2w3e4r", "istanbul34", "galatasaray1905", "fenerbahce1907",
    "besiktas1903", "trabzon61", "ankara06", "insaat123", "muteahhit1", "admin123", "admin1234", "turkiye1923",
}


def sifre_hash(sifre: str) -> str:
    return _ph.hash(sifre)


def sifre_dogru(ozet: str | None, sifre: str) -> bool:
    """Kullanıcı yoksa da aynı süre harcanır; böylece süreden e-posta kayıtlı mı anlaşılmaz."""
    try:
        return _ph.verify(ozet or _BOS_HASH, sifre) and ozet is not None
    except (VerificationError, InvalidHashError):
        return False


def sifre_sorunu(sifre: str, eposta: str = "") -> str | None:
    if len(sifre) < 8:
        return "Şifre en az 8 karakter olmalı."
    if not any(c.isalpha() for c in sifre) or not any(c.isdigit() for c in sifre):
        return "Şifrede en az bir harf ve bir rakam olmalı."
    kucuk = sifre.lower()
    if kucuk in _YAYGIN or len(set(kucuk)) < 4:
        return "Bu şifre çok kolay tahmin edilir. Başka bir şifre seç."
    yerel = eposta.split("@")[0].lower()
    if len(yerel) >= 4 and yerel in kucuk:
        return "Şifrede e-posta adresin geçmesin."
    return None


def ozet(deger: str) -> str:
    return hmac.new(ayar.GIZLI_ANAHTAR.encode(), deger.encode(), hashlib.sha256).hexdigest()


def esit(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())


def erisim_uret(kullanici_id: int, oturum_id: str) -> str:
    simdi = datetime.now(UTC)
    return jwt.encode(
        {"sub": str(kullanici_id), "sid": oturum_id, "iss": "kaca-geldi", "iat": simdi,
         "exp": simdi + timedelta(minutes=ayar.ERISIM_DAKIKA)},
        ayar.GIZLI_ANAHTAR, algorithm="HS256")


def erisim_coz(anahtar: str) -> dict | None:
    try:
        return jwt.decode(anahtar, ayar.GIZLI_ANAHTAR, algorithms=["HS256"], issuer="kaca-geldi",
                          options={"require": ["exp", "sub", "sid", "iss"]})
    except jwt.PyJWTError:
        return None


# --- İki adımlı doğrulama (RFC 6238) ---
def totp_gizli_uret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def totp_kod(gizli: str, sayac: int) -> str:
    h = hmac.new(base64.b32decode(gizli), struct.pack(">Q", sayac), hashlib.sha1).digest()
    k = h[-1] & 15
    return f"{(struct.unpack('>I', h[k:k + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def totp_dogrula(gizli: str, kod: str, son: int) -> int | None:
    """Doğruysa kullanılan sayacı döndürür. Aynı kod ikinci kez geçmez."""
    su_an = int(time.time()) // 30
    for s in (su_an - 1, su_an, su_an + 1):
        if s > son and esit(totp_kod(gizli, s), kod):
            return s
    return None


class Sinirlayici:
    """Kayan pencereli deneme sınırı. Tek süreç içindir; çok süreçte Redis'e taşınmalı."""

    def __init__(self):
        self._k: dict[str, deque] = {}
        self._kilit = threading.Lock()

    def _temiz(self, anahtar: str, sure: int) -> deque:
        d = self._k.setdefault(anahtar, deque())
        sinir = time.monotonic() - sure
        while d and d[0] < sinir:
            d.popleft()
        return d

    def dolu(self, anahtar: str, adet: int, sure: int) -> bool:
        with self._kilit:
            return len(self._temiz(anahtar, sure)) >= adet

    def ekle(self, anahtar: str, sure: int = 3600) -> None:
        with self._kilit:
            if len(self._k) > 20_000:  # bellek dolmasın
                son = time.monotonic() - 3600
                self._k = {a: d for a, d in self._k.items() if d and d[-1] > son}
            self._temiz(anahtar, sure).append(time.monotonic())

    def izin(self, anahtar: str, adet: int, sure: int) -> bool:
        with self._kilit:
            d = self._temiz(anahtar, sure)
            if len(d) >= adet:
                return False
            d.append(time.monotonic())
            return True

    def sil(self, anahtar: str) -> None:
        with self._kilit:
            self._k.pop(anahtar, None)

    def sifirla(self) -> None:
        with self._kilit:
            self._k.clear()


sinir = Sinirlayici()
