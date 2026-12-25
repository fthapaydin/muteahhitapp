"""Sunucuyla konuşur. Yenileme anahtarı Windows Kimlik Bilgileri Yöneticisi'nde durur, diske düz yazılmaz."""
import os
import platform
import threading
from urllib.parse import urlparse

import keyring
import requests
from keyring.errors import KeyringError

SERVIS = "KacaGeldi"
ADRES = os.getenv("KACA_GELDI_SUNUCU", "http://127.0.0.1:8000").rstrip("/")


class ApiHata(Exception):
    def __init__(self, durum: int, mesaj: str, kod: str = "", alanlar: dict | None = None):
        super().__init__(mesaj)
        self.durum, self.kod, self.alanlar = durum, kod, alanlar or {}


class Api:
    def __init__(self, adres: str = ADRES, oturum=None):
        u = urlparse(adres)
        if u.scheme != "https" and u.hostname not in ("127.0.0.1", "localhost"):
            raise ValueError("Sunucu adresi https ile başlamalı.")
        self.adres, self.http = adres, oturum or requests.Session()
        self.http.headers.update({"X-Istemci": "masaustu", "User-Agent": f"KacaGeldi/0.1 {platform.system()} {platform.release()}"})
        self.erisim, self.ben, self._kilit = None, None, threading.Lock()
        self._bellek = None  # kasa çalışmazsa yalnız bu açılış için

    # --- anahtar kasası ---
    def _oku(self):
        try:
            return self._bellek or keyring.get_password(SERVIS, self.adres)
        except KeyringError:
            return self._bellek

    def _yaz(self, anahtar: str | None):
        self._bellek = anahtar
        try:
            if anahtar:
                keyring.set_password(SERVIS, self.adres, anahtar)
            elif keyring.get_password(SERVIS, self.adres):
                keyring.delete_password(SERVIS, self.adres)
        except KeyringError:
            pass

    # --- istek ---
    def _ham(self, yontem, yol, **k):
        b = {"Authorization": f"Bearer {self.erisim}"} if self.erisim else {}
        try:
            return self.http.request(yontem, self.adres + "/api" + yol, headers=b, timeout=25, **k)
        except requests.RequestException:
            raise ApiHata(0, "Sunucuya ulaşılamadı. İnternetini kontrol et.", "baglanti") from None

    @staticmethod
    def _hata(c) -> ApiHata:
        try:
            v = c.json()
            return ApiHata(c.status_code, v["hata"], v.get("kod", ""), v.get("alanlar"))
        except (ValueError, KeyError, TypeError):
            return ApiHata(c.status_code, "Sunucu cevap vermedi. Birazdan tekrar dene.")

    def istek(self, yontem: str, yol: str, govde=None, ham=False, **k):
        if govde is not None:
            k["json"] = govde
        onceki = self.erisim
        c = self._ham(yontem, yol, **k)
        if c.status_code == 401 and onceki:
            with self._kilit:
                tamam = self.erisim != onceki or self._yenile()
            if tamam:
                c = self._ham(yontem, yol, **k)
        if not c.ok:
            raise self._hata(c)
        return c.content if ham else (c.json() if c.content else None)

    def _al(self, v: dict):
        self.erisim, self.ben = v["erisim"], v["kullanici"]
        if v.get("yenileme"):
            self._yaz(v["yenileme"])

    def _yenile(self) -> bool:
        anahtar = self._oku()
        if not anahtar:
            return False
        c = self._ham("POST", "/hesap/yenile", json={"yenileme": anahtar})
        if c.status_code == 401:
            self.erisim = None
            self._yaz(None)
            return False
        if not c.ok:
            raise self._hata(c)
        self._al(c.json())
        return True

    def ac(self) -> bool:
        """Kayıtlı oturum varsa sessizce açar."""
        with self._kilit:
            return self._yenile()

    def giris(self, eposta, sifre):
        self._al(self.istek("POST", "/hesap/giris", {"eposta": eposta, "sifre": sifre}))

    def kayit(self, ad, eposta, sifre, kosullar):
        self._al(self.istek("POST", "/hesap/kayit", {"ad": ad, "eposta": eposta, "sifre": sifre, "kosullar": kosullar}))

    def cikis(self):
        try:
            self.istek("POST", "/hesap/cikis")
        except ApiHata:
            pass
        self.erisim = self.ben = None
        self._yaz(None)
