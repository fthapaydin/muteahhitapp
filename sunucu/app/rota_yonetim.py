"""Yönetim paneli uçları. Müşterinin tutarları burada hiç gösterilmez, yalnız kayıt sayısı görünür."""
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from . import sabitler
from .db import db_al, simdi
from .modeller import Denetim, Duyuru, Gelir, Harcama, Kullanici, Oturum, PlanTalebi, Proje
from .ortak import Hata, Kimlik, etkin_plan, yaz, yonetici
from .rota_belge import ay_ozeti
from .semalar import DuyuruG, KullaniciYonetG, TalepG

r = APIRouter(prefix="/api/yonetim", tags=["yonetim"], dependencies=[Depends(yonetici)])


def _say(db: Session, *kosul) -> int:
    return db.scalar(select(func.count()).where(*kosul)) or 0


def _odeyen(bugun: date):
    return (Kullanici.plan != "ucretsiz", Kullanici.deneme.is_(False), or_(Kullanici.plan_bitis.is_(None), Kullanici.plan_bitis >= bugun))


@r.get("/ozet")
def ozet(db: Session = Depends(db_al)):
    n, bugun = simdi(), date.today()
    musteri = Kullanici.rol == "kullanici"
    gunler = dict(db.execute(select(func.date(Kullanici.olusturma), func.count()).where(
        musteri, Kullanici.olusturma >= n - timedelta(days=30)).group_by(func.date(Kullanici.olusturma))).all())
    gunler = {str(k): v for k, v in gunler.items()}
    planlar = dict(db.execute(select(Kullanici.plan, func.count()).where(musteri, *_odeyen(bugun)).group_by(Kullanici.plan)).all())
    return {
        "kullanici": _say(db, Kullanici.id > 0, musteri), "yeni_7": _say(db, musteri, Kullanici.olusturma >= n - timedelta(days=7)),
        "aktif_7": db.scalar(select(func.count(func.distinct(Oturum.kullanici_id))).join(Kullanici, Kullanici.id == Oturum.kullanici_id)
                             .where(musteri, Oturum.son_kullanim >= n - timedelta(days=7))) or 0,
        "deneme": _say(db, musteri, Kullanici.deneme.is_(True), Kullanici.plan_bitis >= bugun),
        "odeyen": sum(planlar.values()), "aylik_gelir_kurus": sum(sabitler.PLAN[p]["ay_kurus"] * a for p, a in planlar.items()),
        "askida": _say(db, Kullanici.durum == "askida"), "bekleyen_talep": _say(db, PlanTalebi.durum == "bekliyor"),
        "insaat": _say(db, Proje.silindi.is_(None)), "harcama": _say(db, Harcama.silindi.is_(None)),
        "hatali_giris_24": _say(db, Denetim.eylem == "giris_hatali", Denetim.zaman >= n - timedelta(hours=24)),
        "supheli_24": _say(db, Denetim.eylem == "oturum_supheli", Denetim.zaman >= n - timedelta(hours=24)),
        "fis": ay_ozeti(db),
        "kayit_gunluk": [{"gun": str(bugun - timedelta(days=i)), "adet": gunler.get(str(bugun - timedelta(days=i)), 0)} for i in range(29, -1, -1)],
    }


def _json(k: Kullanici, insaat: int = 0, kayit: int = 0) -> dict:
    p = etkin_plan(k)
    return {"id": k.id, "ad": k.ad, "eposta": k.eposta, "telefon": k.telefon, "firma": k.firma, "rol": k.rol, "durum": k.durum,
            "dogrulandi": k.dogrulandi, "plan": k.plan, "etkin_plan": p["id"], "plan_bitis": k.plan_bitis, "deneme": k.deneme,
            "olusturma": k.olusturma, "son_giris": k.son_giris, "insaat": insaat, "kayit": kayit}


@r.get("/kullanicilar")
def kullanicilar(ara: str = Query("", max_length=80), durum: Literal["aktif", "askida"] | None = None,
                 plan: Literal["ucretsiz", "usta", "firma"] | None = None, sayfa: int = Query(1, ge=1, le=10000),
                 db: Session = Depends(db_al)):
    q = select(Kullanici)
    if ara.strip():
        a = "%" + ara.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        q = q.where(or_(*[s.ilike(a, escape="\\") for s in (Kullanici.ad, Kullanici.eposta, Kullanici.firma, Kullanici.telefon)]))
    if durum:
        q = q.where(Kullanici.durum == durum)
    if plan:
        q = q.where(Kullanici.plan == plan)
    n = db.scalar(select(func.count()).select_from(q.subquery()))
    ks = list(db.scalars(q.order_by(Kullanici.id.desc()).limit(30).offset((sayfa - 1) * 30)))
    idler = [k.id for k in ks]

    def grup(M):
        return dict(db.execute(select(M.kullanici_id, func.count()).where(M.kullanici_id.in_(idler), M.silindi.is_(None)).group_by(M.kullanici_id)).all())
    p, h, ge = grup(Proje), grup(Harcama), grup(Gelir)
    return {"satirlar": [_json(k, p.get(k.id, 0), h.get(k.id, 0) + ge.get(k.id, 0)) for k in ks], "adet": n, "sayfa": sayfa, "sayfa_adet": 30}


def _musteri(db: Session, uid: int) -> Kullanici:
    k = db.get(Kullanici, uid)
    if not k:
        raise Hata(404, "Kullanıcı bulunamadı.", "yok")
    if k.rol == "yonetici":
        raise Hata(422, "Yönetici hesapları panelden değiştirilemez.", "yonetici")
    return k


@r.patch("/kullanicilar/{uid}")
def kullanici_degistir(uid: int, v: KullaniciYonetG, istek: Request, kim: Kimlik = Depends(yonetici), db: Session = Depends(db_al)):
    k = _musteri(db, uid)
    d = v.model_dump(exclude_unset=True)
    if d.get("durum") and d["durum"] != k.durum:
        k.durum = d["durum"]
        if k.durum == "askida":
            db.execute(update(Oturum).where(Oturum.kullanici_id == uid).values(iptal=True))
        yaz(db, istek, f"yonetim_{k.durum}", uid, yapan_id=kim.k.id)
    if d.get("plan"):
        k.plan, k.deneme = d["plan"], False
        k.plan_bitis = None if k.plan == "ucretsiz" else d.get("plan_bitis")
        yaz(db, istek, "yonetim_plan", uid, f"{k.plan} / {k.plan_bitis or 'süresiz'}", kim.k.id)
    db.commit()
    return _json(k)


@r.post("/kullanicilar/{uid}/oturumlari-kapat", status_code=204)
def oturum_kapat(uid: int, istek: Request, kim: Kimlik = Depends(yonetici), db: Session = Depends(db_al)):
    _musteri(db, uid)
    db.execute(update(Oturum).where(Oturum.kullanici_id == uid).values(iptal=True))
    yaz(db, istek, "yonetim_oturum_kapatti", uid, yapan_id=kim.k.id)
    db.commit()


@r.get("/kayitlar")
def kayitlar(eylem: str = Query("", max_length=40), kullanici_id: int | None = None, sayfa: int = Query(1, ge=1, le=10000),
             db: Session = Depends(db_al)):
    q = select(Denetim, Kullanici.eposta).outerjoin(Kullanici, Kullanici.id == Denetim.kullanici_id)
    if eylem:
        q = q.where(Denetim.eylem == eylem)
    if kullanici_id:
        q = q.where(Denetim.kullanici_id == kullanici_id)
    n = db.scalar(select(func.count()).select_from(q.subquery()))
    return {"satirlar": [{"id": d.id, "eposta": e, "kullanici_id": d.kullanici_id, "eylem": d.eylem, "ayrinti": d.ayrinti,
                          "ip": d.ip, "zaman": d.zaman, "yonetici": d.yapan_id != d.kullanici_id}
                         for d, e in db.execute(q.order_by(Denetim.id.desc()).limit(50).offset((sayfa - 1) * 50))],
            "adet": n, "sayfa": sayfa, "sayfa_adet": 50}


@r.get("/talepler")
def talepler(db: Session = Depends(db_al)):
    q = select(PlanTalebi, Kullanici).join(Kullanici, Kullanici.id == PlanTalebi.kullanici_id)
    return [{"id": t.id, "plan": t.plan, "donem": t.donem, "durum": t.durum, "notu": t.notu, "zaman": t.zaman,
             "ad": k.ad, "eposta": k.eposta, "telefon": k.telefon, "kullanici_id": k.id}
            for t, k in db.execute(q.order_by((PlanTalebi.durum == "bekliyor").desc(), PlanTalebi.id.desc()).limit(200))]


@r.patch("/talepler/{tid}", status_code=204)
def talep_karar(tid: int, v: TalepG, istek: Request, kim: Kimlik = Depends(yonetici), db: Session = Depends(db_al)):
    t = db.get(PlanTalebi, tid)
    if not t or t.durum != "bekliyor":
        raise Hata(404, "Bekleyen talep bulunamadı.", "yok")
    t.durum, t.notu = v.durum, v.notu
    if v.durum == "onaylandi":
        k = _musteri(db, t.kullanici_id)
        bugun = date.today()
        # Ödeyen müşteri erken yenilerse kalan günleri yanmaz.
        bas = k.plan_bitis if k.plan == t.plan and not k.deneme and k.plan_bitis and k.plan_bitis > bugun else bugun
        k.plan, k.deneme, k.plan_bitis = t.plan, False, bas + timedelta(days=365 if t.donem == "yil" else 30)
    yaz(db, istek, f"yonetim_talep_{v.durum}", t.kullanici_id, f"{t.plan} / {t.donem}", kim.k.id)
    db.commit()


@r.get("/duyurular")
def duyurular(db: Session = Depends(db_al)):
    return [{"id": d.id, "baslik": d.baslik, "metin": d.metin, "yayinda": d.yayinda, "zaman": d.zaman}
            for d in db.scalars(select(Duyuru).order_by(Duyuru.id.desc()).limit(100))]


@r.post("/duyurular", status_code=201)
def duyuru_ekle(v: DuyuruG, istek: Request, kim: Kimlik = Depends(yonetici), db: Session = Depends(db_al)):
    d = Duyuru(**v.model_dump())
    db.add(d)
    yaz(db, istek, "yonetim_duyuru", None, v.baslik, kim.k.id)
    db.commit()
    return {"id": d.id}


@r.put("/duyurular/{did}", status_code=204)
def duyuru_degistir(did: int, v: DuyuruG, db: Session = Depends(db_al)):
    d = db.get(Duyuru, did)
    if not d:
        raise Hata(404, "Duyuru bulunamadı.", "yok")
    d.baslik, d.metin, d.yayinda = v.baslik, v.metin, v.yayinda
    db.commit()
