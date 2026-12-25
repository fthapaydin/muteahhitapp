import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from . import ayar, rota_belge, rota_hesap, rota_kayit, rota_yonetim
from .db import Oturumlar, Taban, motor
from .ortak import Hata
from .semalar import hata_ceviri

log = logging.getLogger("kaca_geldi")


@asynccontextmanager
async def yasam(_: FastAPI):
    Taban.metadata.create_all(motor)
    with Oturumlar() as db:
        rota_kayit.cop_bosalt(db)
    yield


app = FastAPI(title="Kaça Geldi", version="0.1.0", lifespan=yasam,
              docs_url=None if ayar.URETIM else "/api/belge", redoc_url=None,
              openapi_url=None if ayar.URETIM else "/api/openapi.json")


def _hata(durum: int, mesaj: str, kod: str, alanlar: dict | None = None) -> JSONResponse:
    return JSONResponse({"hata": mesaj, "kod": kod, "alanlar": alanlar or {}}, durum)


@app.exception_handler(Hata)
async def _h1(_: Request, h: Hata):
    return _hata(h.durum, h.mesaj, h.kod, h.alanlar)


@app.exception_handler(RequestValidationError)
async def _h2(_: Request, h: RequestValidationError):
    alanlar = hata_ceviri(h.errors())
    return _hata(422, next(iter(alanlar.values()), "Bilgileri kontrol et."), "gecersiz", alanlar)


@app.exception_handler(HTTPException)
async def _h3(_: Request, h: HTTPException):
    return _hata(h.status_code, {404: "Bulunamadı.", 405: "Bu işlem yapılamaz."}.get(h.status_code, "İstek kabul edilmedi."), "http")


@app.exception_handler(Exception)
async def _h4(_: Request, h: Exception):
    log.error("Beklenmeyen hata", exc_info=h)  # ayrıntı yalnız sunucu günlüğünde
    return _hata(500, "Bir şeyler ters gitti. Birazdan tekrar dene.", "sunucu")


class Koruma:
    """Gövde boyu sınırı ve güvenlik başlıkları."""
    BASLIK = [
        (b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"), (b"referrer-policy", b"no-referrer"),
        (b"permissions-policy", b"camera=(), geolocation=(), microphone=()"),
    ]
    CSP = (b"content-security-policy", b"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
                                       b"object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        yol = scope["path"]
        sinir = {"/api/ice-aktar": ayar.DOSYA_SINIRI + 64 * 1024, "/api/belgeler": ayar.FIS_SINIRI + 64 * 1024}.get(yol, ayar.GOVDE_SINIRI)
        boy = dict(scope["headers"]).get(b"content-length", b"0")
        if not boy.isdigit() or int(boy) > sinir:
            return await _hata(413, "Gönderilen veri çok büyük.", "buyuk")(scope, receive, send)
        okunan = 0

        async def al():
            nonlocal okunan
            m = await receive()
            okunan += len(m.get("body", b""))
            if okunan > sinir:
                raise Hata(413, "Gönderilen veri çok büyük.", "buyuk")
            return m

        async def gonder(m):
            if m["type"] == "http.response.start":
                ek = list(self.BASLIK)
                if yol.startswith("/api/") and yol != "/api/belge":
                    ek += [(b"cache-control", b"no-store"), self.CSP]
                elif yol != "/api/belge":
                    ek.append(self.CSP)
                if ayar.URETIM:
                    ek.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains"))
                m = {**m, "headers": [*m["headers"], *ek]}
            await send(m)
        await self.app(scope, al, gonder)


app.add_middleware(Koruma)
if ayar.KOKENLER:
    app.add_middleware(CORSMiddleware, allow_origins=ayar.KOKENLER, allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type", "X-Istemci"])

app.include_router(rota_hesap.r)
app.include_router(rota_kayit.r)
app.include_router(rota_belge.r)
if ayar.YONETIM_API:
    app.include_router(rota_yonetim.r)


@app.get("/api/saglik")
def saglik():
    return {"durum": "iyi"}


_dist = ayar.KOK.parent / "web" / ("dist-yonetim" if ayar.PANEL == "yonetim" else "dist")
if (_dist / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{yol:path}", include_in_schema=False)
    def arayuz(yol: str):
        if yol.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(_dist / "index.html")
