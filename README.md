# Kaça Geldi

Müteahhidin inşaat gider defteri: ne aldı, kimden aldı, ne kadar verdi, kime borcu kaldı, ne kazandı.
Fiş ya da fatura yüklenince ne alındığını, kimden alındığını ve tutarı kendisi yazar; kullanıcı onaylayınca kaydeder.

| Klasör | Ne |
|---|---|
| `sunucu/` | FastAPI sunucusu. Bütün uygulamalar buna bağlanır. |
| `mobil/` | Flutter uygulaması (Android, iOS) |
| `web/` | React sitesi ve yönetim paneli (`web/yonetim`) |
| `masaustu/` | Python masaüstü uygulaması. Yarım, en son sırada. |

Yapılacaklar: [YOL_HARITASI.md](YOL_HARITASI.md)

## Bilgisayarda açmak

Sunucu (Windows, Python 3.12+):

```
cd sunucu
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python ornek_veri.py
cd ..
sunucu_dene.bat
```

Örnek hesaplar `sunucu/ornek_veri.py` dosyasının başındadır. Yalnız denemek içindir, gerçek sunucuda çalışmaz.

Site: `cd web`, `npm install`, `npm run dev`. Yönetim paneli: `npm run dev:yonetim`.

Mobil (Android emülatörü sunucuyu `10.0.2.2:8000` adresinde bulur):

```
cd mobil
flutter run
flutter build apk --release --dart-define=SUNUCU=https://api.ornek.com
```

## Fiş okuma

- e-Fatura XML dosyası sunucuda okunur, ücretsizdir.
- Fotoğraf ve PDF'yi Claude okur. Giriş: `ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`
- `FIS_OKUMA`: `acik`, `kapali` ya da `ornek` (geliştirme; gerçekten okumaz, örnek sonuç verir). `ANTHROPIC_API_KEY` varsa kendiliğinden `acik` olur, `ant` ile girildiyse `FIS_OKUMA=acik` yazılmalıdır.
- `FIS_MODELI` modeli, `FIS_GUNLUK_SINIR` bütün müşterilerin günlük toplam okuma sınırını belirler.

## Testler

```
cd sunucu  &&  .venv\Scripts\python -m pytest
cd web     &&  npm test
cd mobil   &&  flutter test
cd mobil   &&  flutter test deneme --update-goldens    (sunucu açıkken, baştan sona)
```
