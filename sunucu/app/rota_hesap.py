import secrets
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request, Response
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import ayar, eposta, guvenlik as g
from .db import db_al, simdi
from .modeller import Kod, Kullanici, Oturum
from .ortak import Hata, Kimlik, ip, kimlik, kullanici_json, yaz
from .rota_belge import hepsini_sil
from .semalar import (EpostaG, GirisG, KayitG, KodG, ProfilG, SifirlaG, SifreDegisG, SifreG, YenileG)

r = APIRouter(prefix="/api/hesap", tags=["hesap"])
Istemci = Literal["web", "mobil", "masaustu", "yonetim"]
CEREZLI = ("web", "yonetim")  # tarayıcıda yenileme anahtarı JavaScript'in okuyamadığı çerezde durur
COK_DENEME = "Çok fazla deneme yapıldı. Birkaç dakika sonra tekrar dene."


def _cerez_adi(istemci: str) -> str:
    return f"kg_{istemci}"


def _cerez_yaz(cevap: Response, o: Oturum, anahtar: str) -> None:
    cevap.set_cookie(_cerez_adi(o.istemci), anahtar, max_age=int((o.bitis - simdi()).total_seconds()),
                     path="/api/hesap", httponly=True, secure=ayar.URETIM, samesite="strict")


def _oturum_ac(db: Session, istek: Request, cevap: Response, k: Kullanici, istemci: str) -> dict:
    gizli = secrets.token_urlsafe(32)
    sure = timedelta(hours=ayar.YONETICI_OTURUM_SAAT) if istemci == "yonetim" else timedelta(days=ayar.OTURUM_GUN)
    o = Oturum(id=secrets.token_hex(16), kullanici_id=k.id, istemci=istemci, ip=ip(istek),
               cihaz=istek.headers.get("user-agent", "")[:160], anahtar_hash=g.ozet(gizli), bitis=simdi() + sure)
    k.son_giris = simdi()
    db.add(o)
    db.commit()
    return _cevap(cevap, k, o, f"{o.id}.{gizli}")


def _cevap(cevap: Response, k: Kullanici, o: Oturum, anahtar: str | None) -> dict:
    veri = {"erisim": g.erisim_uret(k.id, o.id), "sure": ayar.ERISIM_DAKIKA * 60, "kullanici": kullanici_json(k)}
    if anahtar:
        if o.istemci in CEREZLI:
            _cerez_yaz(cevap, o, anahtar)
        else:
            veri["yenileme"] = anahtar
    return veri


def _sifre_kontrol(sifre: str, adres: str, alan: str) -> None:
    sorun = g.sifre_sorunu(sifre, adres)
    if sorun:
        raise Hata(422, sorun, "zayif_sifre", {alan: sorun})


def _kod_uret(db: Session, k: Kullanici, amac: str) -> str:
    db.execute(delete(Kod).where(Kod.kullanici_id == k.id, Kod.amac == amac))
    kod = f"{secrets.randbelow(1_000_000):06d}"
    db.add(Kod(kullanici_id=k.id, amac=amac, kod_hash=g.ozet(f"{amac}:{k.id}:{kod}"),
               bitis=simdi() + timedelta(minutes=15)))
    return kod


def _kod_kullan(db: Session, k: Kullanici | None, amac: str, kod: str) -> bool:
    kayit = db.scalar(select(Kod).where(Kod.kullanici_id == k.id, Kod.amac == amac)) if k else None
    if not kayit or kayit.bitis < simdi() or kayit.deneme >= 5:
        return False
    if not g.esit(kayit.kod_hash, g.ozet(f"{amac}:{k.id}:{kod}")):
        kayit.deneme += 1
        db.commit()
        return False
    db.delete(kayit)
    return True


@r.post("/kayit", status_code=201)
def kayit(v: KayitG, istek: Request, cevap: Response, arka: BackgroundTasks,
          x_istemci: Istemci = Header(), db: Session = Depends(db_al)):
    if x_istemci == "yonetim":
        raise Hata(404, "Bulunamadı.", "yok")
    if not g.sinir.izin(f"kayit:{ip(istek)}", 10, 3600):
        raise Hata(429, COK_DENEME, "cok_deneme")
    _sifre_kontrol(v.sifre, v.eposta, "sifre")
    k = Kullanici(ad=v.ad, eposta=v.eposta, sifre_hash=g.sifre_hash(v.sifre), kosul_onayi=simdi(),
                  plan="usta", deneme=True, plan_bitis=date.today() + timedelta(days=ayar.DENEME_GUN))
    db.add(k)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        m = "Bu e-posta ile bir hesap var. Giriş yap ya da şifreni sıfırla."
        raise Hata(409, m, "eposta_var", {"eposta": m}) from None
    kod = _kod_uret(db, k, "dogrula")
    yaz(db, istek, "kayit", k.id, x_istemci)
    sonuc = _oturum_ac(db, istek, cevap, k, x_istemci)
    arka.add_task(eposta.gonder, k.eposta, "Kaça Geldi: e-posta doğrulama kodun",
                  f"Merhaba {k.ad},\n\nDoğrulama kodun: {kod}\nKod 15 dakika geçerlidir.")
    return sonuc


@r.post("/giris")
def giris(v: GirisG, istek: Request, cevap: Response, x_istemci: Istemci = Header(), db: Session = Depends(db_al)):
    adres = f"giris-ip:{ip(istek)}"
    hesap = f"giris-hesap:{x_istemci == 'yonetim'}:{v.eposta}"
    if not g.sinir.izin(adres, 30, 600) or g.sinir.dolu(hesap, 5, 600):
        raise Hata(429, COK_DENEME, "cok_deneme")
    k = db.scalar(select(Kullanici).where(Kullanici.eposta == v.eposta))
    dogru = g.sifre_dogru(k.sifre_hash if k else None, v.sifre)
    if not dogru or (x_istemci == "yonetim" and k.rol != "yonetici"):
        g.sinir.ekle(hesap, 600)
        yaz(db, istek, "giris_hatali", k.id if k else None, x_istemci)
        db.commit()
        raise Hata(401, "E-posta ya da şifre yanlış.", "yanlis_giris")
    if k.durum != "aktif":
        raise Hata(403, "Hesabın askıya alınmış. Destek ile görüş.", "askida")
    if k.totp_acik:
        if not v.kod:
            raise Hata(401, "Doğrulama uygulamandaki 6 haneli kodu yaz.", "kod_gerekli")
        sayac = g.totp_dogrula(k.totp_gizli, v.kod, k.totp_son)
        if sayac is None:
            g.sinir.ekle(hesap, 600)
            yaz(db, istek, "giris_hatali", k.id, "iki adım kodu")
            db.commit()
            raise Hata(401, "Kod yanlış ya da süresi dolmuş.", "kod_yanlis")
        k.totp_son = sayac
    g.sinir.sil(hesap)
    yaz(db, istek, "giris", k.id, x_istemci)
    return _oturum_ac(db, istek, cevap, k, x_istemci)


@r.post("/yenile")
def yenile(v: YenileG, istek: Request, cevap: Response, x_istemci: Istemci = Header(), db: Session = Depends(db_al)):
    # X-Istemci başlığı başka siteden gönderilemez; SameSite=Strict ile birlikte CSRF'yi keser.
    cerezli = x_istemci in CEREZLI
    anahtar = (istek.cookies.get(_cerez_adi(x_istemci)) if cerezli else v.yenileme) or ""
    kimligi, _, gizli = anahtar.partition(".")
    o = db.get(Oturum, kimligi) if gizli else None
    red = Hata(401, "Oturumun kapandı. Yeniden giriş yap.", "oturum_yok")
    if not o or o.iptal or o.bitis < simdi() or o.istemci != x_istemci:
        raise red
    k = db.get(Kullanici, o.kullanici_id)
    if not k or k.durum != "aktif":
        raise red
    oz = g.ozet(gizli)
    guncel = g.esit(oz, o.anahtar_hash)
    if not guncel:
        # Aynı anda iki sekme ya da kopan bağlantı: kısa süre hoş görülür. Sonrası çalınmış sayılır.
        if not (g.esit(oz, o.onceki_hash) and simdi() - o.son_kullanim <= timedelta(seconds=30)):
            o.iptal = True
            yaz(db, istek, "oturum_supheli", k.id, "eski anahtar kullanıldı")
            db.commit()
            raise red
        if cerezli:
            return _cevap(cevap, k, o, None)
    yeni = secrets.token_urlsafe(32)
    # Koşullu güncelleme: aynı anda gelen iki istekten yalnız biri anahtarı değiştirir.
    degisti = db.execute(update(Oturum).where(Oturum.id == o.id, Oturum.anahtar_hash == o.anahtar_hash).values(
        anahtar_hash=g.ozet(yeni), onceki_hash=oz, son_kullanim=simdi(), ip=ip(istek))).rowcount
    db.commit()
    return _cevap(cevap, k, o, f"{o.id}.{yeni}" if degisti else None)


@r.post("/cikis", status_code=204)
def cikis(istek: Request, cevap: Response, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    kim.o.iptal = True
    yaz(db, istek, "cikis", kim.k.id, kim.o.istemci)
    db.commit()
    cevap.delete_cookie(_cerez_adi(kim.o.istemci), path="/api/hesap")


@r.get("/ben")
def ben(kim: Kimlik = Depends(kimlik)):
    return kullanici_json(kim.k)


@r.patch("/ben")
def ben_degistir(v: ProfilG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    for alan, deger in v.model_dump(exclude_none=True).items():
        setattr(kim.k, alan, deger)
    db.commit()
    return kullanici_json(kim.k)


def _digerlerini_kapat(db: Session, k_id: int, haric: str | None = None) -> int:
    q = update(Oturum).where(Oturum.kullanici_id == k_id, Oturum.iptal.is_(False))
    if haric:
        q = q.where(Oturum.id != haric)
    return db.execute(q.values(iptal=True)).rowcount


def _sifre_sor(kim: Kimlik, sifre: str, alan: str) -> None:
    anahtar = f"sifre-sor:{kim.k.id}"
    if g.sinir.dolu(anahtar, 5, 600):
        raise Hata(429, COK_DENEME, "cok_deneme")
    if not g.sifre_dogru(kim.k.sifre_hash, sifre):
        g.sinir.ekle(anahtar, 600)
        raise Hata(422, "Şifren yanlış.", "yanlis_sifre", {alan: "Şifren yanlış."})


@r.post("/sifre", status_code=204)
def sifre_degistir(v: SifreDegisG, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    _sifre_sor(kim, v.eski, "eski")
    _sifre_kontrol(v.yeni, kim.k.eposta, "yeni")
    kim.k.sifre_hash = g.sifre_hash(v.yeni)
    _digerlerini_kapat(db, kim.k.id, kim.o.id)
    yaz(db, istek, "sifre_degisti", kim.k.id)
    db.commit()


@r.post("/sifre-unuttum", status_code=202)
def sifre_unuttum(v: EpostaG, istek: Request, arka: BackgroundTasks, db: Session = Depends(db_al)):
    if not g.sinir.izin(f"unuttum:{ip(istek)}", 10, 3600) or not g.sinir.izin(f"unuttum:{v.eposta}", 3, 900):
        raise Hata(429, COK_DENEME, "cok_deneme")
    k = db.scalar(select(Kullanici).where(Kullanici.eposta == v.eposta))
    if k and k.durum == "aktif":
        kod = _kod_uret(db, k, "sifirla")
        yaz(db, istek, "sifre_sifirlama_istendi", k.id)
        db.commit()
        arka.add_task(eposta.gonder, k.eposta, "Kaça Geldi: şifre sıfırlama kodun",
                      f"Merhaba {k.ad},\n\nŞifre sıfırlama kodun: {kod}\nKod 15 dakika geçerlidir.\n"
                      "Bunu sen istemediysen bu mektubu dikkate alma.")
    return {"mesaj": "Bu adreste bir hesap varsa sıfırlama kodu gönderdik."}


@r.post("/sifre-sifirla", status_code=204)
def sifre_sifirla(v: SifirlaG, istek: Request, db: Session = Depends(db_al)):
    if not g.sinir.izin(f"sifirla:{ip(istek)}", 20, 3600):
        raise Hata(429, COK_DENEME, "cok_deneme")
    _sifre_kontrol(v.yeni, v.eposta, "yeni")
    k = db.scalar(select(Kullanici).where(Kullanici.eposta == v.eposta))
    if not _kod_kullan(db, k, "sifirla", v.kod):
        raise Hata(422, "Kod yanlış ya da süresi dolmuş.", "kod_yanlis", {"kod": "Kod yanlış ya da süresi dolmuş."})
    k.sifre_hash, k.dogrulandi = g.sifre_hash(v.yeni), True
    _digerlerini_kapat(db, k.id)
    g.sinir.sil(f"giris-hesap:False:{k.eposta}")
    yaz(db, istek, "sifre_sifirlandi", k.id)
    db.commit()


@r.post("/dogrulama-gonder", status_code=202)
def dogrulama_gonder(arka: BackgroundTasks, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    if not g.sinir.izin(f"dogrula:{kim.k.id}", 3, 900):
        raise Hata(429, COK_DENEME, "cok_deneme")
    if not kim.k.dogrulandi:
        kod = _kod_uret(db, kim.k, "dogrula")
        db.commit()
        arka.add_task(eposta.gonder, kim.k.eposta, "Kaça Geldi: e-posta doğrulama kodun",
                      f"Merhaba {kim.k.ad},\n\nDoğrulama kodun: {kod}\nKod 15 dakika geçerlidir.")
    return {"mesaj": "Kod gönderildi."}


@r.post("/dogrula")
def dogrula(v: KodG, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    if not kim.k.dogrulandi:
        if not _kod_kullan(db, kim.k, "dogrula", v.kod):
            raise Hata(422, "Kod yanlış ya da süresi dolmuş.", "kod_yanlis", {"kod": "Kod yanlış ya da süresi dolmuş."})
        kim.k.dogrulandi = True
        yaz(db, istek, "eposta_dogrulandi", kim.k.id)
        db.commit()
    return kullanici_json(kim.k)


@r.get("/oturumlar")
def oturumlar(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    q = select(Oturum).where(Oturum.kullanici_id == kim.k.id, Oturum.iptal.is_(False), Oturum.bitis > simdi())
    return [{"id": o.id, "istemci": o.istemci, "cihaz": o.cihaz, "ip": o.ip, "olusturma": o.olusturma,
             "son_kullanim": o.son_kullanim, "bu": o.id == kim.o.id}
            for o in db.scalars(q.order_by(Oturum.son_kullanim.desc()))]


@r.delete("/oturumlar/{oturum_id}", status_code=204)
def oturum_kapat(oturum_id: str, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    o = db.get(Oturum, oturum_id)
    if not o or o.kullanici_id != kim.k.id:
        raise Hata(404, "Bulunamadı.", "yok")
    o.iptal = True
    yaz(db, istek, "oturum_kapatildi", kim.k.id)
    db.commit()


@r.post("/sil", status_code=204)
def hesap_sil(v: SifreG, istek: Request, cevap: Response, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    if kim.k.rol == "yonetici":
        raise Hata(422, "Yönetici hesabı buradan silinemez.", "yonetici")
    _sifre_sor(kim, v.sifre, "sifre")
    yaz(db, istek, "hesap_silindi", kim.k.id)
    db.delete(kim.k)
    db.commit()
    hepsini_sil(kim.k.id)
    cevap.delete_cookie(_cerez_adi(kim.o.istemci), path="/api/hesap")


@r.post("/iki-adim/baslat")
def iki_adim_baslat(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    if kim.k.totp_acik:
        raise Hata(409, "İki adımlı doğrulama zaten açık.", "acik")
    kim.k.totp_gizli = g.totp_gizli_uret()
    db.commit()
    return {"gizli": kim.k.totp_gizli,
            "adres": f"otpauth://totp/KacaGeldi:{kim.k.eposta}?secret={kim.k.totp_gizli}&issuer=KacaGeldi"}


@r.post("/iki-adim/ac")
def iki_adim_ac(v: KodG, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    if not g.sinir.izin(f"iki-adim:{kim.k.id}", 10, 600):
        raise Hata(429, COK_DENEME, "cok_deneme")
    if kim.k.totp_acik or not kim.k.totp_gizli:
        raise Hata(409, "Önce kurulumu başlat.", "baslatilmadi")
    sayac = g.totp_dogrula(kim.k.totp_gizli, v.kod, 0)
    if sayac is None:
        raise Hata(422, "Kod yanlış.", "kod_yanlis", {"kod": "Kod yanlış."})
    kim.k.totp_acik, kim.k.totp_son = True, sayac
    _digerlerini_kapat(db, kim.k.id, kim.o.id)
    yaz(db, istek, "iki_adim_acildi", kim.k.id)
    db.commit()
    return kullanici_json(kim.k)
