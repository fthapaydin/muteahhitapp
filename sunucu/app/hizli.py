"""'5 ton demir 140 bin Ahmet Yapı'dan' gibi bir cümleyi forma çevirir. Yapay zekâ yok, kural var."""
import re
from datetime import date, timedelta

from .hesap import kucuk

_KATEGORI = [
    ("asansor", "asansör"), ("elektrik", "elektrik|kablo|priz|sigorta kutusu|aydınlatma"),
    ("tesisat", "tesisat|boru|kombi|petek|doğalgaz|kalorifer|musluk|klozet"),
    ("dograma", "kapı|pencere|pvc|doğrama|mutfak dolab|cam balkon|parke"),
    ("kaplama", "seramik|fayans|boya|alçı|granit|mermer|sıva|mantolama"),
    ("cati", "çatı|kiremit|yalıtım|izolasyon|membran"), ("demir", "demir|hasır|çelik|filiz"),
    ("beton", "beton|çimento|kum|çakıl|mıcır"), ("duvar", "tuğla|ytong|gazbeton|bims|briket"),
    ("hafriyat", "hafriyat|kazı|temel|dolgu"), ("makine", "vinç|kepçe|nakliye|kamyon|iskele|mazot|pompa"),
    ("vergi", "sgk|vergi|stopaj|kdv|sigorta"), ("arsa", "arsa|ruhsat|tapu|harç|proje çizim|belediye|iskan"),
    ("iscilik", "işçi|usta|yevmiye|kalıp|taşeron|amele|işçilik"),
]
_BIRIM = [
    ("ton", "ton"), ("kg", "kg|kilo"), ("m³", "m3|m³|metreküp|küp"), ("m²", "m2|m²|metrekare"),
    ("metre", "metre|mt"), ("adet", "adet|tane"), ("torba", "torba|çuval"), ("gün", "gün|yevmiye"),
    ("saat", "saat"), ("sefer", "sefer"),
]
_IYELIK = {"ton": "tonu", "kg": "kilosu", "m³": "metreküpü|küpü", "m²": "metrekaresi", "metre": "metresi",
           "adet": "tanesi|adedi", "torba": "torbası|çuvalı", "gün": "günü|günlüğü|yevmiyesi", "saat": "saati",
           "sefer": "seferi"}
_SAYI = r"(\d+(?:[.,]\d+)*)"
_CARPAN = {"bin": 1000, "milyon": 1_000_000, "": 1}


def sayi(s: str) -> float:
    """140.000 -> 140000 ; 1.250,50 -> 1250.5 ; 1,5 -> 1.5 ; 2.5 -> 2.5"""
    if "," in s:
        s = s.replace(".", "").replace(",", ".", 1).replace(",", "")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    return float(s)


def coz(metin: str) -> dict:
    ham = re.sub(r"(\d+) buçuk", r"\1,5", metin)
    k = kucuk(ham)
    kalan = k
    s: dict = {"kategori": None, "miktar": 0, "birim": "", "tutar_kurus": None, "firma": "", "aciklama": "", "tarih": date.today()}

    for ad, kaliplar in _KATEGORI:
        if re.search(rf"\b(?:{kaliplar})", k):
            s["kategori"] = ad
            break
    for kelime, gun in (("evvelsi gün", 2), ("önceki gün", 2), ("dün", 1), ("bugün", 0)):
        if re.search(rf"\b{kelime}\b", kalan):
            s["tarih"] = date.today() - timedelta(days=gun)
            kalan = re.sub(rf"\b{kelime}\b", " ", kalan)
            break

    birim_tl = None
    para = rf"{_SAYI}\s*(milyon|bin)?\s*(?:tl|lira|₺)?"
    for b, ek in _IYELIK.items():
        m = re.search(rf"\b(?:{ek})\s+{para}", kalan)
        if m:
            birim_tl = sayi(m[1]) * _CARPAN[m[2] or ""]
            s["birim"] = b
            kalan = kalan[:m.start()] + " " + kalan[m.end():]
            break
    for b, kalip in _BIRIM:
        m = re.search(rf"{_SAYI}\s*(?:{kalip})\b", kalan)
        if m:
            s["miktar"], s["birim"] = sayi(m[1]), b
            kalan = kalan[:m.start()] + " " + kalan[m.end():]
            break
    # "1 milyon 250 bin" gibi yan yana parçalar toplanır.
    toplam, son = 0.0, None
    for m in re.finditer(rf"{_SAYI}\s*(milyon|bin)?\s*(?:tl\b|lira\b|₺)?", kalan):
        if son is not None and kalan[son:m.start()].strip():
            if toplam >= 1000:
                break
            toplam = 0
        toplam += sayi(m[1]) * _CARPAN[m[2] or ""]
        son = m.end()
    if birim_tl and s["miktar"]:
        toplam = birim_tl * s["miktar"]
    if 0 < toplam <= 10 ** 11:
        s["tutar_kurus"] = round(toplam * 100)
    # Firma: büyük harfle başlayan kelimeler + 'dan/'den
    m = re.search(r"((?:[A-ZÇĞİÖŞÜ][\wçğıöşü.&]*\s?){1,4})['’](?:dan|den|tan|ten)\b", ham) \
        or re.search(r"((?:[A-ZÇĞİÖŞÜ][\wçğıöşü.]*\s)?Usta)['’]ya\b", ham)
    if m:
        s["firma"] = m[1].strip()
        kalan = kalan.replace(kucuk(m[0]), " ")
    # Geriye kalan kelimeler malzemenin adıdır: "çıtalı demir"
    kalan = re.sub(rf"{_SAYI}\s*(milyon|bin)?\b", " ", kalan)
    kalan = re.sub(r"\b(?:tl|lira|için|aldım|aldık|alındı|verdim|verdik|ödedim|ödedik|ve toplam|toplam|tanesi|peşin)\b|[₺,;:]|\.(?=\s|$)", " ", kalan)
    ad = " ".join(kalan.split())[:160]
    s["aciklama"] = ({"i": "İ", "ı": "I"}.get(ad[0], ad[0].upper()) + ad[1:]) if ad else ""
    return s
