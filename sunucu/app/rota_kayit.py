"""İnşaat, harcama ve gelir uçları. Her sorgu giriş yapan kişinin kendi kayıtlarıyla sınırlıdır."""
import re
from datetime import date, timedelta
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import ayar, guvenlik as g, hesap, hizli, sabitler, tablo
from .db import db_al, simdi
from .modeller import Denetim, Duyuru, Gelir, Harcama, PlanTalebi, Proje
from .rota_belge import belge_bul, sahipsizleri_sil
from .ortak import Hata, Kimlik, etkin_plan, kimlik, yaz
from .semalar import GelirG, HarcamaG, HizliG, OdemeG, PlanTalebiG, ProjeG, TopluG

r = APIRouter(prefix="/api", tags=["kayit"])


def yok() -> Hata:
    return Hata(404, "Bulunamadı. Silinmiş olabilir.", "yok")


def _proje(db: Session, kim: Kimlik, pid: int, silinmis: bool = False) -> Proje:
    p = db.get(Proje, pid)
    if not p or p.kullanici_id != kim.k.id or (p.silindi is not None) != silinmis:
        raise yok()
    return p


def _hareket(db: Session, kim: Kimlik, M, hid: int):
    h = db.get(M, hid)
    if not h or h.kullanici_id != kim.k.id or h.silindi:
        raise yok()
    _proje(db, kim, h.proje_id)
    return h


def _surum(kayit, gelen: int | None) -> None:
    if gelen is not None and gelen != kayit.surum:
        raise Hata(409, "Bu kayıt başka bir cihazda değişmiş. Sayfayı yenileyip tekrar dene.", "surum")
    kayit.surum += 1


def _proje_hakki(db: Session, kim: Kimlik) -> None:
    sinir = etkin_plan(kim.k)["proje"]
    if sinir is None:
        return
    n = db.scalar(select(func.count()).select_from(Proje).where(Proje.kullanici_id == kim.k.id, Proje.silindi.is_(None)))
    if n >= sinir:
        raise Hata(402, f"Planında {sinir} inşaat açılabiliyor. Daha fazlası için planını yükselt.", "plan")


def _json(h) -> dict:
    d = {"id": h.id, "proje_id": h.proje_id, "aciklama": h.aciklama, "firma": h.firma, "tutar_kurus": h.tutar_kurus,
         "odenen_kurus": h.odenen_kurus, "kalan_kurus": h.tutar_kurus - h.odenen_kurus, "tarih": h.tarih,
         "vade": h.vade, "notlar": h.notlar, "surum": h.surum}
    if isinstance(h, Harcama):
        d |= {"kategori": h.kategori, "miktar": h.miktar_binde / 1000, "birim": h.birim, "odeme_turu": h.odeme_turu, "belge_id": h.belge_id,
              "birim_fiyat_kurus": hesap.birim_fiyat(h.tutar_kurus, h.miktar_binde)}
    else:
        d["tur"] = h.tur
    return d


def _alanlar(v) -> dict:
    d = v.model_dump(exclude={"surum"})
    if "miktar" in d:
        d["miktar_binde"] = round(d.pop("miktar") * 1000)
        if not d["miktar_binde"]:
            d["birim"] = ""
    if d["odenen_kurus"] == d["tutar_kurus"]:
        d["vade"] = None  # borcu kalmayan kaydın vadesi olmaz
    return d


# --- Genel ---
@r.get("/sabitler")
def sabit():
    return sabitler.HEPSI


@r.get("/ozet")
def ozet(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    projeler = list(db.scalars(select(Proje).where(Proje.kullanici_id == kim.k.id, Proje.silindi.is_(None))
                               .order_by(Proje.durum.desc(), Proje.id.desc())))
    dag = hesap.dagilimlar(db, [p.id for p in projeler])
    pj = [p | {"dagilim": dag[p["id"]]} for p in hesap.proje_jsonlari(db, projeler)]
    alanlar = ("gider_kurus", "odenen_kurus", "borc_kurus", "gelir_kurus", "tahsil_kurus", "alacak_kurus", "kar_kurus", "kasa_kurus")
    return {"toplam": {a: sum(p[a] for p in pj) for a in alanlar}, "projeler": pj,
            "yaklasan": hesap.yaklasanlar(db, kim.k.id)}


@r.get("/duyurular")
def duyurular(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return [{"id": d.id, "baslik": d.baslik, "metin": d.metin, "zaman": d.zaman} for d in db.scalars(
        select(Duyuru).where(Duyuru.yayinda.is_(True)).order_by(Duyuru.id.desc()).limit(3))]


@r.get("/gecmis")
def gecmis(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return [{"id": d.id, "eylem": d.eylem, "ayrinti": d.ayrinti, "ip": d.ip, "zaman": d.zaman} for d in db.scalars(
        select(Denetim).where(Denetim.kullanici_id == kim.k.id).order_by(Denetim.id.desc()).limit(100))]


# --- İnşaatlar ---
@r.post("/projeler", status_code=201)
def proje_ekle(v: ProjeG, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    _proje_hakki(db, kim)
    p = Proje(kullanici_id=kim.k.id, **v.model_dump(exclude={"surum"}))
    db.add(p)
    yaz(db, istek, "insaat_eklendi", kim.k.id, v.ad)
    db.commit()
    return hesap.proje_jsonlari(db, [p])[0]


@r.get("/projeler/{pid}")
def proje_al(pid: int, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    p = _proje(db, kim, pid)
    return hesap.proje_jsonlari(db, [p])[0] | {
        "dagilim": hesap.kategori_dagilimi(db, pid), "aylik": hesap.aylik(db, pid),
        "firmalar": hesap.firmalar(db, kim.k.id, pid)[:50]}


@r.put("/projeler/{pid}")
def proje_degistir(pid: int, v: ProjeG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    p = _proje(db, kim, pid)
    _surum(p, v.surum)
    for a, d in v.model_dump(exclude={"surum"}).items():
        setattr(p, a, d)
    db.commit()
    return hesap.proje_jsonlari(db, [p])[0]


@r.delete("/projeler/{pid}", status_code=204)
def proje_sil(pid: int, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    p = _proje(db, kim, pid)
    p.silindi = simdi()
    yaz(db, istek, "insaat_silindi", kim.k.id, p.ad)
    db.commit()


# --- Harcama ve gelir: aynı kurallar ---
def _liste(db, kim, M, tur_alani, proje_id, tur, ara, durum, bas, bit, sayfa, adet):
    q = select(M).join(Proje, Proje.id == M.proje_id).where(
        M.kullanici_id == kim.k.id, M.silindi.is_(None), Proje.silindi.is_(None))
    if proje_id:
        q = q.where(M.proje_id == proje_id)
    if tur:
        q = q.where(tur_alani == tur)
    if durum == "borclu":
        q = q.where(M.odenen_kurus < M.tutar_kurus)
    elif durum == "odendi":
        q = q.where(M.odenen_kurus == M.tutar_kurus)
    if bas:
        q = q.where(M.tarih >= bas)
    if bit:
        q = q.where(M.tarih <= bit)
    if ara:
        kac = re.sub(r"([\\%_])", r"\\\1", ara.strip())
        # SQLite büyük/küçük harfi yalnız İngilizce harflerde eşler; Türkçe için iki yazılış da aranır.
        bicimler = {kac, hesap.kucuk(kac), kac.replace("i", "İ").replace("ı", "I").upper(), kac[:1].replace("i", "İ").upper() + kac[1:]}
        q = q.where(or_(*[s.ilike(f"%{b}%", escape="\\") for b in bicimler for s in (M.aciklama, M.firma, M.notlar)]))
    alt = q.subquery()
    n, t, o = db.execute(select(func.count(), func.sum(alt.c.tutar_kurus), func.sum(alt.c.odenen_kurus))).one()
    satirlar = db.scalars(q.order_by(M.tarih.desc(), M.id.desc()).limit(adet).offset((sayfa - 1) * adet))
    return {"satirlar": [_json(h) for h in satirlar], "adet": n, "sayfa": sayfa, "sayfa_adet": adet,
            "tutar_kurus": int(t or 0), "odenen_kurus": int(o or 0)}


Durum = Literal["borclu", "odendi"]


@r.get("/harcamalar")
def harcama_liste(proje_id: int | None = None, kategori: str | None = Query(None, max_length=20),
                  ara: str = Query("", max_length=60), durum: Durum | None = None, bas: date | None = None,
                  bit: date | None = None, sayfa: int = Query(1, ge=1, le=10000), adet: int = Query(50, ge=1, le=200),
                  kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _liste(db, kim, Harcama, Harcama.kategori, proje_id, kategori, ara, durum, bas, bit, sayfa, adet)


@r.get("/gelirler")
def gelir_liste(proje_id: int | None = None, tur: str | None = Query(None, max_length=20),
                ara: str = Query("", max_length=60), durum: Durum | None = None, bas: date | None = None,
                bit: date | None = None, sayfa: int = Query(1, ge=1, le=10000), adet: int = Query(50, ge=1, le=200),
                kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _liste(db, kim, Gelir, Gelir.tur, proje_id, tur, ara, durum, bas, bit, sayfa, adet)


def _ekle(db: Session, kim: Kimlik, M, v):
    _proje(db, kim, v.proje_id)

    def onceki():
        return db.scalar(select(M).where(M.kullanici_id == kim.k.id, M.istemci_id == v.istemci_id)) if v.istemci_id else None
    # İnternet kesilip aynı kayıt tekrar gönderilirse ikinci kez yazılmaz.
    if var := onceki():
        return _json(var)
    if getattr(v, "belge_id", None):
        belge_bul(db, kim, v.belge_id)
    h = M(kullanici_id=kim.k.id, **_alanlar(v))
    db.add(h)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if var := onceki():
            return _json(var)
        raise
    return _json(h)


def _degistir(db: Session, kim: Kimlik, M, hid: int, v):
    h = _hareket(db, kim, M, hid)
    _proje(db, kim, v.proje_id)
    _surum(h, v.surum)
    for a, d in _alanlar(v).items():
        if a not in ("istemci_id", "belge_id"):
            setattr(h, a, d)
    db.commit()
    return _json(h)


def _sil(db: Session, istek: Request, kim: Kimlik, M, hid: int):
    h = _hareket(db, kim, M, hid)
    h.silindi = simdi()
    yaz(db, istek, "harcama_silindi" if M is Harcama else "gelir_silindi", kim.k.id, h.aciklama or h.firma)
    db.commit()


def _ode(db: Session, kim: Kimlik, M, hid: int, v: OdemeG):
    h = _hareket(db, kim, M, hid)
    if v.tutar_kurus > h.tutar_kurus - h.odenen_kurus:
        m = f"Kalan tutar {tablo.tl(h.tutar_kurus - h.odenen_kurus)}. Bundan fazlası yazılamaz."
        raise Hata(422, m, "fazla", {"tutar_kurus": m})
    _surum(h, v.surum)
    h.odenen_kurus += v.tutar_kurus
    if h.odenen_kurus == h.tutar_kurus:
        h.vade = None
    db.commit()
    return _json(h)


@r.post("/harcamalar", status_code=201)
def harcama_ekle(v: HarcamaG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _ekle(db, kim, Harcama, v)


@r.post("/harcamalar/toplu", status_code=201)
def harcama_toplu(v: TopluG, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    _proje(db, kim, v.proje_id)
    if v.belge_id:
        belge_bul(db, kim, v.belge_id)
    db.add_all([Harcama(kullanici_id=kim.k.id, proje_id=v.proje_id, belge_id=v.belge_id, istemci_id=f"{v.istemci_id}-{i}", **_alanlar(s))
                for i, s in enumerate(v.satirlar)])
    yaz(db, istek, "fis_eklendi" if v.belge_id else "excel_aktarildi", kim.k.id, f"{len(v.satirlar)} satır")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Hata(409, "Bu fiş zaten kaydedilmiş." if v.belge_id else "Bu dosya zaten aktarılmış.", "tekrar") from None
    return {"eklenen": len(v.satirlar)}


@r.put("/harcamalar/{hid}")
def harcama_degistir(hid: int, v: HarcamaG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _degistir(db, kim, Harcama, hid, v)


@r.delete("/harcamalar/{hid}", status_code=204)
def harcama_sil(hid: int, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    _sil(db, istek, kim, Harcama, hid)


@r.post("/harcamalar/{hid}/odeme")
def harcama_ode(hid: int, v: OdemeG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _ode(db, kim, Harcama, hid, v)


@r.post("/gelirler", status_code=201)
def gelir_ekle(v: GelirG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _ekle(db, kim, Gelir, v)


@r.put("/gelirler/{hid}")
def gelir_degistir(hid: int, v: GelirG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _degistir(db, kim, Gelir, hid, v)


@r.delete("/gelirler/{hid}", status_code=204)
def gelir_sil(hid: int, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    _sil(db, istek, kim, Gelir, hid)


@r.post("/gelirler/{hid}/tahsilat")
def gelir_tahsil(hid: int, v: OdemeG, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return _ode(db, kim, Gelir, hid, v)


# --- Yardımcılar ---
@r.get("/firmalar")
def firma_liste(proje_id: int | None = None, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return hesap.firmalar(db, kim.k.id, proje_id)


@r.get("/fiyat-gecmisi")
def fiyat_gecmisi(kategori: str = Query(max_length=20), birim: str = Query(max_length=10),
                  kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    """Aynı malzemeyi daha önce kaça aldın? Son 10 alış, yeniden eskiye."""
    q = select(Harcama, Proje.ad).join(Proje, Proje.id == Harcama.proje_id).where(
        Harcama.kullanici_id == kim.k.id, Harcama.kategori == kategori, Harcama.birim == birim, Harcama.miktar_binde > 0,
        Harcama.silindi.is_(None), Proje.silindi.is_(None)).order_by(Harcama.tarih.desc(), Harcama.id.desc()).limit(10)
    return [{"id": h.id, "tarih": h.tarih, "firma": h.firma, "proje": ad, "miktar": h.miktar_binde / 1000,
             "birim_fiyat_kurus": hesap.birim_fiyat(h.tutar_kurus, h.miktar_binde)} for h, ad in db.execute(q)]


@r.post("/hizli-coz")
def hizli_coz(v: HizliG, kim: Kimlik = Depends(kimlik)):
    return hizli.coz(v.metin)


@r.post("/ice-aktar")
async def ice_aktar(dosya: UploadFile = File(), kim: Kimlik = Depends(kimlik)):
    from starlette.concurrency import run_in_threadpool
    if not g.sinir.izin(f"aktar:{kim.k.id}", 20, 600):
        raise Hata(429, "Çok fazla dosya yüklendi. Birazdan tekrar dene.", "cok_deneme")
    veri = await dosya.read(ayar.DOSYA_SINIRI + 1)
    if len(veri) > ayar.DOSYA_SINIRI:
        raise Hata(413, "Dosya en fazla 5 MB olabilir.", "buyuk_dosya")
    return await run_in_threadpool(tablo.oku, veri, dosya.filename or "")


@r.get("/projeler/{pid}/rapor.{tur}")
def rapor(pid: int, tur: Literal["xlsx", "pdf"], kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    p = _proje(db, kim, pid)
    if tur == "pdf" and not etkin_plan(kim.k)["pdf"]:
        raise Hata(402, "PDF rapor Usta ve Firma planlarında var. Excel raporunu ücretsiz indirebilirsin.", "plan")
    if not g.sinir.izin(f"rapor:{kim.k.id}", 30, 600):
        raise Hata(429, "Çok fazla rapor istendi. Birazdan tekrar dene.", "cok_deneme")
    pj, dag = hesap.proje_jsonlari(db, [p])[0], hesap.kategori_dagilimi(db, pid)

    def hepsi(M):
        return list(db.scalars(select(M).where(M.proje_id == pid, M.silindi.is_(None)).order_by(M.tarih, M.id)))
    if tur == "xlsx":
        veri, mime = tablo.excel(pj, hepsi(Harcama), hepsi(Gelir), dag), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        veri, mime = tablo.pdf(pj, kim.k.firma or kim.k.ad, hepsi(Harcama), dag), "application/pdf"
    ad = quote(re.sub(r'[\\/:*?"<>|]', " ", p.ad).strip() + f" - rapor.{tur}")
    return Response(veri, media_type=mime, headers={"Content-Disposition": f"attachment; filename=\"rapor.{tur}\"; filename*=UTF-8''{ad}"})


# --- Çöp kutusu ---
_COP = {"insaat": Proje, "harcama": Harcama, "gelir": Gelir}


def cop_bosalt(db: Session) -> None:
    sinir = simdi() - timedelta(days=ayar.COP_GUN)
    for M in (Harcama, Gelir, Proje):
        db.execute(delete(M).where(M.silindi < sinir))
    db.commit()
    sahipsizleri_sil(db)


@r.get("/cop")
def cop(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    sonuc = []
    for tur, M in _COP.items():
        q = select(M).where(M.kullanici_id == kim.k.id, M.silindi.is_not(None))
        if M is not Proje:  # inşaatı da silinmişse inşaatla birlikte geri gelir
            q = q.join(Proje, Proje.id == M.proje_id).where(Proje.silindi.is_(None))
        for x in db.scalars(q.order_by(M.silindi.desc()).limit(200)):
            ad = x.ad if tur == "insaat" else (x.aciklama or x.firma or sabitler.KATEGORI_AD.get(getattr(x, "kategori", ""), "Gelir"))
            sonuc.append({"tur": tur, "id": x.id, "ad": ad, "tutar_kurus": getattr(x, "tutar_kurus", None), "silindi": x.silindi})
    return sorted(sonuc, key=lambda x: x["silindi"], reverse=True)


@r.post("/cop/{tur}/{kid}/geri-al", status_code=204)
def geri_al(tur: Literal["insaat", "harcama", "gelir"], kid: int, istek: Request, kim: Kimlik = Depends(kimlik),
            db: Session = Depends(db_al)):
    x = db.get(_COP[tur], kid)
    if not x or x.kullanici_id != kim.k.id or not x.silindi:
        raise yok()
    if tur == "insaat":
        _proje_hakki(db, kim)
    else:
        _proje(db, kim, x.proje_id)
    x.silindi = None
    yaz(db, istek, f"{tur}_geri_alindi", kim.k.id)
    db.commit()


# --- Plan ---
@r.get("/plan-talebi")
def talep_al(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    t = db.scalar(select(PlanTalebi).where(PlanTalebi.kullanici_id == kim.k.id).order_by(PlanTalebi.id.desc()).limit(1))
    return {"plan": t.plan, "donem": t.donem, "durum": t.durum, "notu": t.notu, "zaman": t.zaman} if t else None


@r.post("/plan-talebi", status_code=201)
def talep_et(v: PlanTalebiG, istek: Request, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    db.execute(delete(PlanTalebi).where(PlanTalebi.kullanici_id == kim.k.id, PlanTalebi.durum == "bekliyor"))
    db.add(PlanTalebi(kullanici_id=kim.k.id, plan=v.plan, donem=v.donem))
    yaz(db, istek, "plan_istendi", kim.k.id, f"{v.plan} / {v.donem}")
    db.commit()
    return {"mesaj": "Talebin bize ulaştı. Ödeme bilgisini e-posta ile göndereceğiz."}
