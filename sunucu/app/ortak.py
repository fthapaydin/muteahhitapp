"""Uçların ortak parçaları: hata, kimlik kontrolü, denetim kaydı."""
from dataclasses import dataclass
from datetime import date

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import ayar, guvenlik, sabitler
from .db import db_al, simdi
from .modeller import Denetim, Kullanici, Oturum


class Hata(Exception):
    def __init__(self, durum: int, mesaj: str, kod: str = "hata", alanlar: dict | None = None):
        self.durum, self.mesaj, self.kod, self.alanlar = durum, mesaj, kod, alanlar or {}


def ip(istek: Request) -> str:
    return istek.client.host if istek.client else ""


def yaz(db: Session, istek: Request, eylem: str, kullanici_id: int | None, ayrinti: str = "",
        yapan_id: int | None = None) -> None:
    db.add(Denetim(kullanici_id=kullanici_id, yapan_id=yapan_id or kullanici_id, eylem=eylem,
                   ayrinti=ayrinti[:300], ip=ip(istek)))


@dataclass
class Kimlik:
    k: Kullanici
    o: Oturum


_tasiyici = HTTPBearer(auto_error=False)


def kimlik(yetki: HTTPAuthorizationCredentials | None = Depends(_tasiyici), db: Session = Depends(db_al)) -> Kimlik:
    veri = guvenlik.erisim_coz(yetki.credentials) if yetki else None
    o = db.get(Oturum, veri["sid"]) if veri else None
    if not o or o.iptal or o.bitis < simdi() or str(o.kullanici_id) != veri["sub"]:
        raise Hata(401, "Oturumun kapandı. Yeniden giriş yap.", "oturum_yok")
    k = db.get(Kullanici, o.kullanici_id)
    if not k or k.durum != "aktif":
        raise Hata(403, "Hesabın askıya alınmış. Destek ile görüş.", "askida")
    return Kimlik(k, o)


def yonetici(kim: Kimlik = Depends(kimlik)) -> Kimlik:
    if kim.k.rol != "yonetici" or kim.o.istemci != "yonetim":
        raise Hata(404, "Bulunamadı.", "yok")
    if ayar.IKI_ADIM_ZORUNLU and not kim.k.totp_acik:
        raise Hata(403, "Önce iki adımlı doğrulamayı aç.", "iki_adim_gerekli")
    return kim


def etkin_plan(k: Kullanici) -> dict:
    if k.plan != "ucretsiz" and k.plan_bitis and k.plan_bitis < date.today():
        return sabitler.PLAN["ucretsiz"]
    return sabitler.PLAN.get(k.plan, sabitler.PLAN["ucretsiz"])


def kullanici_json(k: Kullanici) -> dict:
    p = etkin_plan(k)
    return {
        "id": k.id, "ad": k.ad, "eposta": k.eposta, "telefon": k.telefon, "firma": k.firma, "rol": k.rol,
        "dogrulandi": k.dogrulandi, "iki_adim": k.totp_acik,
        "plan": {"id": p["id"], "ad": p["ad"], "bitis": k.plan_bitis if p["id"] != "ucretsiz" else None,
                 "deneme": k.deneme and p["id"] != "ucretsiz", "proje": p["proje"], "pdf": p["pdf"]},
    }
