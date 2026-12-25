"""E-posta gönderir. SMTP ayarı yoksa (geliştirme) mektubu veri/eposta klasörüne yazar."""
import logging
import smtplib
import ssl
import time
from email.message import EmailMessage

from . import ayar

log = logging.getLogger("kaca_geldi.eposta")


def gonder(alici: str, konu: str, metin: str) -> None:
    if not ayar.SMTP_HOST:
        klasor = ayar.VERI / "eposta"
        klasor.mkdir(exist_ok=True)
        (klasor / f"{time.time_ns()}.txt").write_text(f"Kime: {alici}\nKonu: {konu}\n\n{metin}\n", encoding="utf-8")
        return
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = ayar.SMTP_GONDEREN, alici, konu
    m.set_content(metin)
    try:
        with smtplib.SMTP(ayar.SMTP_HOST, ayar.SMTP_PORT, timeout=15) as s:
            s.starttls(context=ssl.create_default_context())
            if ayar.SMTP_KULLANICI:
                s.login(ayar.SMTP_KULLANICI, ayar.SMTP_SIFRE)
            s.send_message(m)
    except (OSError, smtplib.SMTPException):
        log.exception("E-posta gönderilemedi")
