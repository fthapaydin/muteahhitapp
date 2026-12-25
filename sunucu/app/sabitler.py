"""Bütün uygulamaların paylaştığı listeler. İstemciler bunu /api/sabitler ile alır."""

KATEGORILER = [
    {"id": "arsa", "ad": "Arsa ve ruhsat", "renk": "#7A8691"},
    {"id": "hafriyat", "ad": "Hafriyat ve temel", "renk": "#8A6B4F"},
    {"id": "demir", "ad": "Demir", "renk": "#2F4B66"},
    {"id": "beton", "ad": "Beton", "renk": "#9BA5AD"},
    {"id": "iscilik", "ad": "İşçilik", "renk": "#FF5A1F"},
    {"id": "duvar", "ad": "Tuğla ve duvar", "renk": "#C4492B"},
    {"id": "cati", "ad": "Çatı ve yalıtım", "renk": "#4C7A5E"},
    {"id": "elektrik", "ad": "Elektrik", "renk": "#F2B31B"},
    {"id": "tesisat", "ad": "Su ve ısıtma tesisatı", "renk": "#2E86C1"},
    {"id": "dograma", "ad": "Kapı, pencere, mutfak", "renk": "#A9744F"},
    {"id": "kaplama", "ad": "Seramik, alçı, boya", "renk": "#5FA8A0"},
    {"id": "asansor", "ad": "Asansör", "renk": "#6C5B9E"},
    {"id": "makine", "ad": "Makine ve nakliye", "renk": "#B58900"},
    {"id": "vergi", "ad": "SGK, vergi, sigorta", "renk": "#8E3B46"},
    {"id": "diger", "ad": "Diğer", "renk": "#59656F"},
]
BIRIMLER = ["ton", "kg", "m³", "m²", "metre", "adet", "torba", "gün", "saat", "sefer"]
PROJE_TURLERI = [
    {"id": "yap_sat", "ad": "Yap-sat"},
    {"id": "kat_karsiligi", "ad": "Kat karşılığı"},
    {"id": "taahhut", "ad": "Taahhüt işi"},
    {"id": "tadilat", "ad": "Tadilat"},
]
GELIR_TURLERI = [
    {"id": "daire", "ad": "Daire satışı"},
    {"id": "hakedis", "ad": "Hakediş"},
    {"id": "kira", "ad": "Kira"},
    {"id": "diger", "ad": "Diğer gelir"},
]
ODEME_TURLERI = [
    {"id": "nakit", "ad": "Nakit"},
    {"id": "havale", "ad": "Havale / EFT"},
    {"id": "kart", "ad": "Kart"},
    {"id": "cek", "ad": "Çek / senet"},
]
# proje: aynı anda tutulabilecek inşaat sayısı (None = sınırsız)
PLANLAR = [
    {"id": "ucretsiz", "ad": "Başlangıç", "ay_kurus": 0, "yil_kurus": 0, "proje": 1, "pdf": False, "fis": 5,
     "ozellikler": ["1 inşaat", "Ayda 5 fiş okuma", "Sınırsız harcama ve gelir", "Excel'den aktarma", "Excel'e indirme"]},
    {"id": "usta", "ad": "Usta", "ay_kurus": 29900, "yil_kurus": 299000, "proje": 5, "pdf": True, "fis": 50,
     "ozellikler": ["5 inşaat", "Ayda 50 fiş okuma", "PDF rapor", "Başlangıç'taki her şey"]},
    {"id": "firma", "ad": "Firma", "ay_kurus": 69900, "yil_kurus": 699000, "proje": None, "pdf": True, "fis": 150,
     "ozellikler": ["Sınırsız inşaat", "Ayda 150 fiş okuma", "Öncelikli destek", "Usta'daki her şey"]},
]
PLAN = {p["id"]: p for p in PLANLAR}
KATEGORI_AD = {k["id"]: k["ad"] for k in KATEGORILER}
GELIR_AD = {k["id"]: k["ad"] for k in GELIR_TURLERI}
ODEME_AD = {k["id"]: k["ad"] for k in ODEME_TURLERI}

HEPSI = {
    "kategoriler": KATEGORILER, "birimler": BIRIMLER, "proje_turleri": PROJE_TURLERI,
    "gelir_turleri": GELIR_TURLERI, "odeme_turleri": ODEME_TURLERI, "planlar": PLANLAR,
}
