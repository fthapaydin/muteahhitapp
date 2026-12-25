"""İlk yöneticiyi açar:  .venv\\Scripts\\python yonetici_olustur.py eposta@adres.com "Ad Soyad"
Şifre ekranda görünmeden sorulur; komut satırına yazılmaz."""
import getpass
import sys

from sqlalchemy import select

from app import guvenlik
from app.db import Oturumlar, Taban, motor
from app.modeller import Denetim, Kullanici


def olustur(eposta: str, ad: str, sifre: str) -> str:
    Taban.metadata.create_all(motor)
    eposta = eposta.strip().lower()
    if sorun := guvenlik.sifre_sorunu(sifre, eposta) or (len(sifre) < 12 and "Yönetici şifresi en az 12 karakter olmalı."):
        return sorun
    with Oturumlar() as db:
        if db.scalar(select(Kullanici).where(Kullanici.eposta == eposta)):
            return "Bu e-posta zaten kayıtlı. Yönetici için ayrı bir adres kullan."
        k = Kullanici(ad=ad, eposta=eposta, sifre_hash=guvenlik.sifre_hash(sifre), rol="yonetici", dogrulandi=True)
        db.add(k)
        db.flush()
        db.add(Denetim(kullanici_id=k.id, yapan_id=k.id, eylem="yonetici_olusturuldu"))
        db.commit()
    return ""


if __name__ == "__main__":
    if len(sys.argv) != 3 or "@" not in sys.argv[1]:
        sys.exit(__doc__)
    s1 = getpass.getpass("Şifre (en az 12 karakter): ")
    if s1 != getpass.getpass("Şifre tekrar: "):
        sys.exit("Şifreler aynı değil.")
    sys.exit(olustur(sys.argv[1], sys.argv[2], s1) or print("Yönetici açıldı."))
