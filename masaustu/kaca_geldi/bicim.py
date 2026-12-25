"""Para ve miktar yazısı. Web'deki ortak/bicim.ts ile aynı kurallar."""
import re
from datetime import date

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def tl(kurus: int) -> str:
    tam, k = divmod(abs(kurus), 100)
    return ("−" if kurus < 0 else "") + f"{tam:,}".replace(",", ".") + (f",{k:02d}" if k else "") + " TL"


def kisa_tl(kurus: int) -> str:
    l = abs(kurus) / 100
    if l < 100_000:
        return tl(kurus)
    y = f"{l / 1e6:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " mn TL" if l >= 1e6 else f"{round(l / 1000)} bin TL"
    return ("−" if kurus < 0 else "") + y


def _parcala(yazi: str, hane: int) -> int | None:
    s = re.sub(r"[\s\u00a0₺]|tl|lira", "", yazi.lower())
    if m := re.fullmatch(r"([0-9]+)(?:[.,]([0-9]{1,3}))?(bin|milyon)", s):
        k = m[2] or ""
        return int(m[1] + k) * (1000 if m[3] == "bin" else 1_000_000) * 10 ** hane // 10 ** len(k)
    m = re.fullmatch(r"([0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,([0-9]+))?", s) or re.fullmatch(r"([0-9]+)\.([0-9]{1,2})", s)
    if not m or len(m[2] or "") > hane:
        return None
    return int(m[1].replace(".", "")) * 10 ** hane + int((m[2] or "").ljust(hane, "0") or 0)


def para_oku(yazi: str) -> int | None:
    v = _parcala(yazi, 2)
    return None if v is None or v > 10 ** 13 else v


def miktar_oku(yazi: str) -> float | None:
    v = _parcala(yazi, 3)
    return None if v is None or v > 10 ** 12 else v / 1000


def sayi(n: float) -> str:
    y = f"{n:,.3f}".rstrip("0").rstrip(".")
    return y.replace(",", "_").replace(".", ",").replace("_", ".")


def gun(t: str | None) -> str:
    if not t:
        return ""
    d = date.fromisoformat(t[:10])
    return f"{d.day} {AYLAR[d.month - 1]}" + ("" if d.year == date.today().year else f" {d.year}")


def vade(t: str | None) -> str:
    if not t:
        return "Günü yok"
    f = (date.fromisoformat(t) - date.today()).days
    return {0: "Bugün", 1: "Yarın"}.get(f) or (f"{-f} gün geçti" if f < 0 else f"{f} gün kaldı" if f < 30 else gun(t))
