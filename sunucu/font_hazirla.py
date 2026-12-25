"""Barlow yazı tipini (OFL) npm paketinden alıp PDF, masaüstü ve telefon için TTF yapar. Bir kez çalıştırmak yeter."""
import shutil
import sys
import tempfile
from pathlib import Path

from fontTools.merge import Merger
from fontTools.ttLib import TTFont

KOK = Path(__file__).resolve().parent.parent
HEDEFLER = [KOK / "sunucu/app/font", KOK / "masaustu/kaca_geldi/font", KOK / "mobil/assets/font"]
ISLER = [("barlow", "Barlow", 400, "Regular"), ("barlow", "Barlow", 600, "SemiBold"), ("barlow-condensed", "BarlowCondensed", 600, "SemiBold")]

for paket, ad, kalinlik, stil in ISLER:
    gecici = Path(tempfile.mkdtemp())
    parcalar = []
    for alt in ("latin", "latin-ext"):
        f = TTFont(KOK / f"web/node_modules/@fontsource/{paket}/files/{paket}-{alt}-{kalinlik}-normal.woff2")
        f.flavor = None
        for t in ("GSUB", "GPOS", "GDEF", "kern", "DSIG"):
            if t in f:
                del f[t]
        f.save(gecici / f"{alt}.ttf")
        parcalar.append(str(gecici / f"{alt}.ttf"))
    font = Merger().merge(parcalar)
    aile = "Barlow Condensed" if "Cond" in ad else "Barlow"
    for no, deger in ((1, aile if stil == "Regular" else f"{aile} {stil}"), (2, "Regular"), (4, f"{aile} {stil}"), (6, f"{ad}-{stil}"), (16, aile), (17, stil)):
        font["name"].setName(deger, no, 3, 1, 0x409)
    harfler = font.getBestCmap()
    eksik = [h for h in "çÇğĞıİöÖşŞüÜâ₺0123456789−·²³%" if ord(h) not in harfler]
    if [h for h in eksik if h not in "₺²³−"]:
        sys.exit(f"{ad} {stil}: eksik harf {eksik}")
    print(ad, stil, "eksik:", eksik)
    for h in HEDEFLER:
        h.mkdir(parents=True, exist_ok=True)
        font.save(h / f"{ad}-{stil}.ttf")
for h in HEDEFLER:
    shutil.copy(KOK / "web/node_modules/@fontsource/barlow/LICENSE", h / "LISANS-OFL.txt")
