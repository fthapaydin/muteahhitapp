"""Excel/CSV okuma ve Excel/PDF rapor üretme."""
import csv
import io
import re
import zipfile
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import sabitler as s
from .hesap import birim_fiyat, kucuk
from .hizli import coz, sayi
from .ortak import Hata

EN_COK_SATIR, EN_COK_SUTUN = 1000, 30
_BASLIK = {  # sütun başlığında aranan kelimeler; sıra önemli
    "vade": "vade|son ödeme", "tarih": "tarih|gün$", "odenen": "ödenen|verilen", "firma": "firma|tedarik|cari|kimden|satıcı|taşeron",
    "birim_fiyat": "birim fiyat|b\\.? ?fiyat", "miktar": "miktar|adet|metraj|kaç", "birim": "birim|ölçü",
    "tutar": "tutar|toplam|bedel|fiyat|ücret|para|harcama|gider|maliyet",
    "kategori": "kategori|tür|cins|grup", "aciklama": "açıklama|malzeme|iş|ürün|kalem|not|ne ",
}


def _hucreler(veri: bytes, ad: str) -> list[list]:
    if ad.lower().endswith((".xlsx", ".xlsm")):
        try:
            with zipfile.ZipFile(io.BytesIO(veri)) as z:
                if sum(i.file_size for i in z.infolist()) > 60 * 1024 * 1024:  # sıkıştırma bombası
                    raise Hata(413, "Dosya açılınca çok büyük oluyor.", "buyuk_dosya")
            kitap = load_workbook(io.BytesIO(veri), read_only=True, data_only=True)
            sayfa = kitap.worksheets[0]
            sayfa.reset_dimensions()
            satirlar = [list(x) for x in sayfa.iter_rows(max_row=EN_COK_SATIR + 50, max_col=EN_COK_SUTUN, values_only=True)]
            kitap.close()
            return satirlar
        except Hata:
            raise
        except Exception:
            raise Hata(422, "Excel dosyası okunamadı. Dosyayı açıp yeniden .xlsx olarak kaydet.", "okunamadi") from None
    if ad.lower().endswith((".csv", ".txt")):
        try:
            yazi = veri.decode("utf-8-sig")
        except UnicodeDecodeError:
            yazi = veri.decode("cp1254", "replace")
        ilk = yazi.split("\n", 1)[0]
        ayrac = max(";\t,", key=ilk.count)
        return [x[:EN_COK_SUTUN] for _, x in zip(range(EN_COK_SATIR + 50), csv.reader(io.StringIO(yazi), delimiter=ayrac))]
    raise Hata(422, "Yalnız .xlsx ve .csv dosyası yüklenebilir. Eski .xls dosyasını .xlsx olarak kaydet.", "tur")


def _tarih(v) -> date | None:
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    m = re.match(r"\s*(\d{1,2})[./\-](\d{1,2})[./\-](\d{4}|\d{2})\b", str(v or ""))
    try:
        if m:
            yil = int(m[3])
            return date(yil + 2000 if yil < 100 else yil, int(m[2]), int(m[1]))
        return date.fromisoformat(str(v or "")[:10])
    except ValueError:
        return None


def _para(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"\d+(?:[.,]\d+)*", str(v))
    if not m or "-" in str(v)[:m.start()]:
        return None
    return sayi(m[0])


def _birim(v) -> str:
    v = kucuk(str(v or "")).strip().rstrip(".")
    es = {"m3": "m³", "m2": "m²", "kilo": "kg", "tane": "adet", "ad": "adet", "mt": "metre", "m": "metre", "tn": "ton"}
    v = es.get(v, v)
    return v if v in s.BIRIMLER else ""


def oku(veri: bytes, ad: str) -> dict:
    """Başlık satırını kendisi bulur; her satırı harcama formuna çevirir. Hiçbir şey kaydetmez."""
    satirlar = _hucreler(veri, ad)
    en_iyi, bas = {}, -1
    for i, satir in enumerate(satirlar[:15]):
        esleme: dict[str, int] = {}
        for j, h in enumerate(satir):
            if not isinstance(h, str) or len(h) > 40:
                continue
            for alan, kalip in _BASLIK.items():
                if alan not in esleme and re.search(kalip, kucuk(h.strip()) + " "):
                    esleme[alan] = j
                    break
        if len(esleme) > len(en_iyi):
            en_iyi, bas = esleme, i
    if "tutar" not in en_iyi and not {"miktar", "birim_fiyat"} <= en_iyi.keys():
        raise Hata(422, "Tutar sütununu bulamadım. İlk satırda Tarih, Açıklama, Tutar gibi başlıklar olmalı.", "baslik_yok")
    sonuc, atlanan, son_tarih = [], [], None
    for no, satir in enumerate(satirlar[bas + 1:], bas + 2):
        def al(alan):
            j = en_iyi.get(alan)
            return satir[j] if j is not None and j < len(satir) else None
        if all(h in (None, "") for h in satir):
            continue
        yazi = " ".join(str(al(a) or "") for a in ("kategori", "aciklama")).strip()
        if re.match(r"(genel |ara )?toplam", kucuk(yazi or str(next((h for h in satir if h not in (None, "")), "")))):
            continue
        miktar, bf, tutar = _para(al("miktar")) or 0, _para(al("birim_fiyat")), _para(al("tutar"))
        if tutar is None and bf and miktar:
            tutar = bf * miktar
        if not tutar or not 0 < tutar <= 10 ** 11:
            atlanan.append({"satir": no, "neden": "Tutar yok ya da geçersiz"})
            continue
        if len(sonuc) >= EN_COK_SATIR:
            atlanan.append({"satir": no, "neden": "Bir seferde en fazla 1000 satır"})
            break
        t = _tarih(al("tarih")) or son_tarih
        son_tarih = t
        kurus = round(tutar * 100)
        odenen = _para(al("odenen"))
        ipucu = coz(yazi) if yazi else {}
        kat = next((i for i, a in s.KATEGORI_AD.items() if kucuk(a) == kucuk(str(al("kategori") or "").strip())), None)
        sonuc.append({
            "satir": no, "tarih": t or date.today(), "tarih_tahmin": t is None,
            "kategori": kat or ipucu.get("kategori") or "diger", "aciklama": yazi[:160],
            "firma": str(al("firma") or "").strip()[:120], "miktar": round(miktar, 3) if 0 <= miktar <= 10 ** 9 else 0,
            "birim": _birim(al("birim")), "tutar_kurus": kurus,
            "odenen_kurus": kurus if odenen is None else min(kurus, max(0, round(odenen * 100))),
            "vade": _tarih(al("vade")),
        })
    if not sonuc:
        raise Hata(422, "Dosyada tutarı olan satır bulamadım.", "bos")
    basliklar = {a: str(satirlar[bas][j]) for a, j in en_iyi.items()}
    return {"satirlar": sonuc, "atlanan": atlanan[:50], "atlanan_sayisi": len(atlanan), "basliklar": basliklar}


def _guvenli(v):
    """Hücre = + - @ ile başlarsa Excel formül sanır; başına kesme işareti konur."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def excel(proje: dict, harcamalar: list, gelirler: list, dagilim: list) -> bytes:
    k = Workbook()
    kalin, dolgu = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="16202B")

    def yaz(sayfa, baslik, satirlar, paralar, genislik):
        sayfa.append(baslik)
        for h in sayfa[1]:
            h.font, h.fill, h.alignment = kalin, dolgu, Alignment(vertical="center")
        for x in satirlar:
            sayfa.append([_guvenli(v) for v in x])
        for i, g in enumerate(genislik, 1):
            sayfa.column_dimensions[get_column_letter(i)].width = g
            if i in paralar:
                for h in sayfa[get_column_letter(i)][1:]:
                    h.number_format = '#,##0.00 "TL"'
            elif satirlar and isinstance(satirlar[0][i - 1], date):
                for h in sayfa[get_column_letter(i)][1:]:
                    h.number_format = "dd.mm.yyyy"
        sayfa.freeze_panes = "A2"

    o = k.active
    o.title = "Özet"
    ozet = [("Toplam harcama", "gider_kurus"), ("Ödenen", "odenen_kurus"), ("Kalan borç", "borc_kurus"),
            ("Toplam gelir", "gelir_kurus"), ("Tahsil edilen", "tahsil_kurus"), ("Kalan alacak", "alacak_kurus"),
            ("Kâr / zarar", "kar_kurus")]
    satir = [(a, proje[b] / 100) for a, b in ozet]
    if proje["m2_kurus"]:
        satir.append(("Metrekare maliyeti", proje["m2_kurus"] / 100))
    satir += [(s.KATEGORI_AD.get(d["kategori"], d["kategori"]), d["tutar_kurus"] / 100) for d in dagilim]
    yaz(o, [_guvenli(proje["ad"]), "Tutar"], satir, {2}, [34, 22])
    yaz(k.create_sheet("Harcamalar"),
        ["Tarih", "Kategori", "Açıklama", "Firma", "Miktar", "Birim", "Birim fiyat", "Tutar", "Ödenen", "Kalan", "Ödeme", "Vade", "Not"],
        [(h.tarih, s.KATEGORI_AD.get(h.kategori, h.kategori), h.aciklama, h.firma, h.miktar_binde / 1000 or None, h.birim,
          (birim_fiyat(h.tutar_kurus, h.miktar_binde) or 0) / 100 or None, h.tutar_kurus / 100, h.odenen_kurus / 100,
          (h.tutar_kurus - h.odenen_kurus) / 100, s.ODEME_AD.get(h.odeme_turu, ""), h.vade, h.notlar) for h in harcamalar],
        {7, 8, 9, 10}, [12, 22, 30, 24, 10, 8, 16, 18, 18, 18, 14, 12, 30])
    yaz(k.create_sheet("Gelirler"), ["Tarih", "Tür", "Açıklama", "Alıcı", "Tutar", "Tahsil edilen", "Kalan", "Vade", "Not"],
        [(g.tarih, s.GELIR_AD.get(g.tur, g.tur), g.aciklama, g.firma, g.tutar_kurus / 100, g.odenen_kurus / 100,
          (g.tutar_kurus - g.odenen_kurus) / 100, g.vade, g.notlar) for g in gelirler],
        {5, 6, 7}, [12, 18, 30, 24, 18, 18, 18, 12, 30])
    cikti = io.BytesIO()
    k.save(cikti)
    return cikti.getvalue()


def tl(kurus: int) -> str:
    tam, k = divmod(abs(kurus), 100)
    y = f"{tam:,}".replace(",", ".") + (f",{k:02d}" if k else "")
    return ("-" if kurus < 0 else "") + y + " TL"


def pdf(proje: dict, sahibi: str, harcamalar: list, dagilim: list) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    klasor = Path(__file__).parent / "font"
    if "Barlow" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Barlow", klasor / "Barlow-Regular.ttf"))
        pdfmetrics.registerFont(TTFont("Barlow-K", klasor / "Barlow-SemiBold.ttf"))
    murekkep, turuncu, cizgi = colors.HexColor("#16202B"), colors.HexColor("#FF5A1F"), colors.HexColor("#D5DADF")
    normal = ParagraphStyle("n", fontName="Barlow", fontSize=8.5, leading=11, textColor=murekkep)
    sag = ParagraphStyle("s", parent=normal, alignment=2)
    kalin = ParagraphStyle("k", parent=normal, fontName="Barlow-K")
    bas = ParagraphStyle("b", parent=kalin, fontSize=20, leading=25)
    ara = ParagraphStyle("a", parent=kalin, fontSize=12, leading=16, spaceBefore=12, spaceAfter=5)
    P = lambda t, st=normal: Paragraph(escape(str(t)), st)  # noqa: E731

    def tablo(satirlar, gen, baslikli=True):
        t = Table(satirlar, colWidths=[g * mm for g in gen], repeatRows=1 if baslikli else 0)
        bicim = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .4, cizgi),
                 ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
        if baslikli:
            bicim.append(("LINEBELOW", (0, 0), (-1, 0), 1.2, turuncu))
        t.setStyle(TableStyle(bicim))
        return t

    ozet = [("Toplam harcama", proje["gider_kurus"]), ("Ödenen", proje["odenen_kurus"]), ("Kalan borç", proje["borc_kurus"]),
            ("Toplam gelir", proje["gelir_kurus"]), ("Kâr / zarar", proje["kar_kurus"])]
    if proje["m2_kurus"]:
        ozet.append(("Metrekare maliyeti", proje["m2_kurus"]))
    toplam = proje["gider_kurus"] or 1
    akis = [P(proje["ad"], bas), P(" · ".join(x for x in (proje["adres"], sahibi, f"{date.today():%d.%m.%Y}") if x)),
            Spacer(1, 6 * mm), tablo([[P(a), P(tl(v), sag)] for a, v in ozet], [60, 50], False),
            P("Para nereye gitti?", ara),
            tablo([[P("Kategori", kalin), P("Pay", sag), P("Tutar", sag)]] +
                  [[P(s.KATEGORI_AD.get(d["kategori"], "")), P(f"%{d['tutar_kurus'] * 100 / toplam:.1f}".replace(".", ","), sag),
                    P(tl(d["tutar_kurus"]), sag)] for d in dagilim], [80, 25, 45]),
            P("Harcamalar", ara),
            tablo([[P(x, kalin) for x in ("Tarih", "Kategori", "Açıklama", "Firma")] + [P("Tutar", sag), P("Kalan", sag)]] +
                  [[P(f"{h.tarih:%d.%m.%Y}"), P(s.KATEGORI_AD.get(h.kategori, "")), P(h.aciklama), P(h.firma),
                    P(tl(h.tutar_kurus), sag), P(tl(h.tutar_kurus - h.odenen_kurus), sag)] for h in harcamalar],
                  [19, 32, 42, 35, 29, 27])]

    def alt(tuval, belge):
        tuval.setFont("Barlow", 7.5)
        tuval.setFillColor(colors.HexColor("#59656F"))
        tuval.drawString(13 * mm, 9 * mm, "Kaça Geldi ile hazırlandı. Resmî belge değildir.")
        tuval.drawRightString(197 * mm, 9 * mm, f"Sayfa {belge.page}")
    cikti = io.BytesIO()
    SimpleDocTemplate(cikti, pagesize=A4, leftMargin=13 * mm, rightMargin=13 * mm, topMargin=14 * mm,
                      bottomMargin=17 * mm, title=proje["ad"], author="Kaça Geldi").build(akis, onFirstPage=alt, onLaterPages=alt)
    return cikti.getvalue()
