"""İnşaatın kaça geldiğini, ne kaldığını, ne kazandırdığını hesaplar."""
from datetime import date

from sqlalchemy import String, case, cast, func, select
from sqlalchemy.orm import Session

from .modeller import Gelir, Harcama, Proje


def yuvarla(pay: int, payda: int) -> int:
    """Tam sayı bölme, yarımı yukarı."""
    return (2 * pay + payda) // (2 * payda) if payda else 0


def birim_fiyat(tutar_kurus: int, miktar_binde: int) -> int | None:
    return yuvarla(tutar_kurus * 1000, miktar_binde) if miktar_binde else None


def _toplamlar(db: Session, M, idler: list[int]) -> dict[int, tuple[int, int, int]]:
    q = select(M.proje_id, func.sum(M.tutar_kurus), func.sum(M.odenen_kurus), func.count()).where(
        M.proje_id.in_(idler), M.silindi.is_(None)).group_by(M.proje_id)
    return {p: (int(t or 0), int(o or 0), n) for p, t, o, n in db.execute(q)}


def proje_jsonlari(db: Session, projeler: list[Proje]) -> list[dict]:
    idler = [p.id for p in projeler]
    gider, gelir = _toplamlar(db, Harcama, idler), _toplamlar(db, Gelir, idler)
    sonuc = []
    for p in projeler:
        g, go, gn = gider.get(p.id, (0, 0, 0))
        k, ko, _ = gelir.get(p.id, (0, 0, 0))
        sonuc.append({
            "id": p.id, "ad": p.ad, "adres": p.adres, "tur": p.tur, "durum": p.durum, "m2": p.m2,
            "butce_kurus": p.butce_kurus, "baslangic": p.baslangic, "surum": p.surum,
            "gider_kurus": g, "odenen_kurus": go, "borc_kurus": g - go,
            "gelir_kurus": k, "tahsil_kurus": ko, "alacak_kurus": k - ko,
            "kar_kurus": k - g, "kasa_kurus": ko - go,
            "m2_kurus": yuvarla(g, p.m2) if p.m2 else None, "harcama_sayisi": gn,
        })
    return sonuc


def dagilimlar(db: Session, idler: list[int]) -> dict[int, list[dict]]:
    """Her inşaatın kategori dağılımı, büyükten küçüğe. Tek sorgu."""
    t = func.sum(Harcama.tutar_kurus)
    q = select(Harcama.proje_id, Harcama.kategori, t, func.count()).where(
        Harcama.proje_id.in_(idler), Harcama.silindi.is_(None)).group_by(Harcama.proje_id, Harcama.kategori).order_by(t.desc())
    s: dict[int, list[dict]] = {i: [] for i in idler}
    for p, k, v, n in db.execute(q):
        s[p].append({"kategori": k, "tutar_kurus": int(v), "adet": n})
    return s


def kategori_dagilimi(db: Session, proje_id: int) -> list[dict]:
    return dagilimlar(db, [proje_id])[proje_id]


def aylik(db: Session, proje_id: int) -> list[dict]:
    aylar: dict[str, list[int]] = {}
    for i, M in enumerate((Harcama, Gelir)):
        ay = func.substr(cast(M.tarih, String), 1, 7)
        for a, t in db.execute(select(ay, func.sum(M.tutar_kurus)).where(
                M.proje_id == proje_id, M.silindi.is_(None)).group_by(ay)):
            aylar.setdefault(a, [0, 0])[i] = int(t)
    return [{"ay": a, "gider_kurus": v[0], "gelir_kurus": v[1]} for a, v in sorted(aylar.items())][-18:]


def firmalar(db: Session, kullanici_id: int, proje_id: int | None) -> list[dict]:
    """Aynı firma büyük/küçük harf farkıyla iki kez görünmesin diye Türkçe kurala göre birleştirilir."""
    q = select(Harcama.firma, func.sum(Harcama.tutar_kurus), func.sum(Harcama.odenen_kurus), func.count(),
               func.max(Harcama.tarih)).join(Proje, Proje.id == Harcama.proje_id).where(
        Harcama.kullanici_id == kullanici_id, Harcama.silindi.is_(None), Proje.silindi.is_(None),
        Harcama.firma != "").group_by(Harcama.firma)
    if proje_id:
        q = q.where(Harcama.proje_id == proje_id)
    birlesik: dict[str, dict] = {}
    for ad, t, o, n, son in db.execute(q):
        f = birlesik.setdefault(kucuk(ad), {"firma": ad, "tutar_kurus": 0, "odenen_kurus": 0, "adet": 0, "son": son})
        f["tutar_kurus"] += int(t)
        f["odenen_kurus"] += int(o)
        f["adet"] += n
        f["son"] = max(f["son"], son)
    for f in birlesik.values():
        f["borc_kurus"] = f["tutar_kurus"] - f["odenen_kurus"]
    return sorted(birlesik.values(), key=lambda f: (-f["borc_kurus"], -f["tutar_kurus"]))


def yaklasanlar(db: Session, kullanici_id: int, adet: int = 20) -> list[dict]:
    """Ödenmemiş borçlar ve alınmamış paralar, günü en yakın olan önce. Vadesizler sonda."""
    sonuc = []
    for yon, M in (("borc", Harcama), ("alacak", Gelir)):
        q = select(M, Proje.ad).join(Proje, Proje.id == M.proje_id).where(
            M.kullanici_id == kullanici_id, M.silindi.is_(None), Proje.silindi.is_(None),
            M.odenen_kurus < M.tutar_kurus).order_by(case((M.vade.is_(None), 1), else_=0), M.vade, M.tarih).limit(adet)
        for h, proje_ad in db.execute(q):
            sonuc.append({"yon": yon, "id": h.id, "proje_id": h.proje_id, "proje": proje_ad, "firma": h.firma,
                          "aciklama": h.aciklama, "tur": h.kategori if yon == "borc" else h.tur, "vade": h.vade,
                          "kalan_kurus": h.tutar_kurus - h.odenen_kurus,
                          "gecikti": bool(h.vade and h.vade < date.today())})
    sonuc.sort(key=lambda x: (x["vade"] is None, x["vade"] or date.max))
    return sonuc[:adet]


def kucuk(yazi: str) -> str:
    return yazi.replace("I", "ı").replace("İ", "i").lower()
