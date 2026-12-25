"""Fiş ve fatura uçları. Belge yalnız sahibine açılır; dosya veritabanında değil, veri klasöründe durur."""
import hashlib
import secrets
import shutil
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import ayar, fis, guvenlik as g
from .db import db_al, simdi
from .modeller import Belge, Harcama, Proje
from .ortak import Hata, Kimlik, etkin_plan, kimlik, yaz

r = APIRouter(prefix="/api/belgeler", tags=["belge"])


def _dosya(b: Belge):
    return ayar.VERI / "belge" / str(b.kullanici_id) / f"{b.id}.{b.tur}"


def belge_bul(db: Session, kim: Kimlik, bid: str) -> Belge:
    b = db.get(Belge, bid) if fis.temiz_kimlik(bid) else None
    if not b or b.kullanici_id != kim.k.id:
        raise Hata(404, "Fiş bulunamadı.", "yok")
    return b


def _ay_basi() -> datetime:
    n = simdi()
    return n.replace(day=1, hour=0, minute=0, second=0)


def _kullanilan(db: Session, *kosul) -> int:
    return db.scalar(select(func.count()).select_from(Belge).where(Belge.sayilir.is_(True), *kosul)) or 0


def hak(db: Session, kim: Kimlik) -> dict:
    n, sinir = _kullanilan(db, Belge.kullanici_id == kim.k.id, Belge.olusturma >= _ay_basi()), etkin_plan(kim.k)["fis"]
    return {"sinir": sinir, "kalan": max(sinir - n, 0), "acik": ayar.FIS_OKUMA != "kapali"}


def _tekrar(db: Session, kim: Kimlik, b: Belge, s: dict | None) -> str:
    """Aynı fiş daha önce girilmiş mi? Aynı dosya ya da aynı firma, tarih ve toplam."""
    q = select(Harcama, Proje.ad).join(Proje, Proje.id == Harcama.proje_id).where(
        Harcama.kullanici_id == kim.k.id, Harcama.silindi.is_(None), Proje.silindi.is_(None))
    x = db.execute(q.join(Belge, Belge.id == Harcama.belge_id).where(Belge.ozet == b.ozet, Belge.id != b.id).limit(1)).first()
    if not x and s and s["firma"]:
        if s["belge_no"]:
            x = db.execute(q.join(Belge, Belge.id == Harcama.belge_id).where(
                Belge.belge_no == s["belge_no"], Belge.firma == s["firma"], Belge.id != b.id).limit(1)).first()
        x = x or db.execute(q.where(Harcama.firma == s["firma"], Harcama.tarih == s["tarih"], Harcama.tutar_kurus == s["toplam_kurus"]).limit(1)).first()
    return f"Bu fiş daha önce {x[1]} inşaatına girilmiş olabilir." if x else ""


@r.get("/hak")
def hak_al(kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    return hak(db, kim)


@r.post("", status_code=201)
def yukle(istek: Request, dosya: UploadFile = File(), kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    """Belgeyi saklar ve okur. Okunamasa da saklanır: okundu=False ve nedeni döner."""
    if not g.sinir.izin(f"fis:{kim.k.id}", 15, 600):
        raise Hata(429, "Çok fazla fiş yüklendi. Birazdan tekrar dene.", "cok_deneme")
    ham = dosya.file.read(ayar.FIS_SINIRI + 1)
    if len(ham) > ayar.FIS_SINIRI:
        raise Hata(413, "Dosya en fazla 10 MB olabilir.", "buyuk_dosya")
    tur, veri = fis.hazirla(ham)
    ucretli = tur != "xml" and ayar.FIS_OKUMA == "acik"
    b = Belge(id=secrets.token_hex(16), kullanici_id=kim.k.id, tur=tur, boyut=len(veri), ozet=hashlib.sha256(ham).hexdigest(), sayilir=ucretli)
    # Hak önce ayrılır, sonra okunur: aynı anda gelen istekler sınırı aşamaz.
    db.add(b)
    db.commit()
    s, mesaj, plan = None, "", False
    if ucretli and _kullanilan(db, Belge.kullanici_id == kim.k.id, Belge.olusturma >= _ay_basi()) > etkin_plan(kim.k)["fis"]:
        b.sayilir, plan = False, True
        mesaj = f"Bu ayki {etkin_plan(kim.k)['fis']} fiş okuma hakkın bitti. Fişin saklandı, bilgileri elle yazabilirsin."
    elif ucretli and _kullanilan(db, Belge.olusturma >= simdi() - timedelta(days=1)) > ayar.FIS_GUNLUK_SINIR:
        b.sayilir = False
        mesaj = "Fiş okuma şu an yoğun. Fişin saklandı, bilgileri elle yazabilirsin."
    yol = _dosya(b)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(veri)
    db.commit()  # okuma sürerken veritabanı bağlantısı boşta kalsın
    if not mesaj:
        try:
            s, b.girdi_token, b.cikti_token = fis.oku(tur, veri)
            b.firma, b.belge_no = s["firma"], s["belge_no"]
        except fis.Okunamadi as h:
            mesaj, b.sayilir, b.girdi_token, b.cikti_token = str(h), ucretli and h.sayilir, h.girdi, h.cikti
        except Exception:
            b.sayilir = False
            db.commit()
            raise
    b.okundu = s is not None
    yaz(db, istek, "fis_okundu" if s else "fis_okunamadi", kim.k.id, tur)
    db.commit()
    return {"id": b.id, "tur": tur, "okundu": b.okundu, "mesaj": mesaj, "plan": plan, "tekrar": _tekrar(db, kim, b, s), "sonuc": s, "hak": hak(db, kim)}


@r.get("/{bid}")
def indir(bid: str, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    b = belge_bul(db, kim, bid)
    yol = _dosya(b)
    if not yol.exists():
        raise Hata(404, "Fiş dosyası bulunamadı.", "yok")
    yer = "attachment" if b.tur == "xml" else "inline"
    return Response(yol.read_bytes(), media_type=fis.MIME[b.tur], headers={"Content-Disposition": f'{yer}; filename="fis.{b.tur}"'})


@r.delete("/{bid}", status_code=204)
def vazgec(bid: str, kim: Kimlik = Depends(kimlik), db: Session = Depends(db_al)):
    """Kaydedilmeden vazgeçilen fişin dosyası silinir. Okuma hakkı geri gelmez."""
    b = belge_bul(db, kim, bid)
    if db.scalar(select(func.count()).select_from(Harcama).where(Harcama.belge_id == bid)):
        raise Hata(409, "Bu fiş bir harcamaya bağlı.", "bagli")
    _dosya(b).unlink(missing_ok=True)
    b.dosya_silindi = True
    db.commit()


def sahipsizleri_sil(db: Session) -> None:
    """Hiçbir harcamaya bağlı olmayan fişlerin dosyası 1 gün sonra, kaydı ay hesabı bitince silinir."""
    bos = ~select(Harcama.id).where(Harcama.belge_id == Belge.id).exists()
    for b in db.scalars(select(Belge).where(bos, Belge.dosya_silindi.is_(False), Belge.olusturma < simdi() - timedelta(days=1))):
        _dosya(b).unlink(missing_ok=True)
        b.dosya_silindi = True
    db.flush()
    db.execute(delete(Belge).where(bos, Belge.dosya_silindi.is_(True), Belge.olusturma < simdi() - timedelta(days=62)))
    db.commit()


def hepsini_sil(kullanici_id: int) -> None:
    shutil.rmtree(ayar.VERI / "belge" / str(int(kullanici_id)), ignore_errors=True)


def ay_ozeti(db: Session) -> dict:
    n, a, c = db.execute(select(func.count(), func.sum(Belge.girdi_token), func.sum(Belge.cikti_token)).where(Belge.olusturma >= _ay_basi())).one()
    a, c = int(a or 0), int(c or 0)
    f = ayar.FIS_FIYAT
    return {"adet": n, "dolar": round((a * f[0] + c * f[1]) / 1_000_000, 2), "model": ayar.FIS_MODELI, "durum": ayar.FIS_OKUMA, "gun": str(date.today())}
