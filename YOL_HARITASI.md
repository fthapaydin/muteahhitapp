# Kaça Geldi: yol haritası

Sıra: **sunucu, mobil, web, masaüstü.** Öncelik mobil uygulamada (karar: 26.12.2026).

## Bitti (26.12.2026)
- Sunucu: kayıtlar, hesaplar, güvenlik, raporlar, fiş ve fatura okuma, plan başına aylık okuma hakkı.
- Mobil: bütün ekranlar, fiş çekme, galeriden ya da dosyadan yükleme. Bilgisayarda sunucuyla baştan sona denendi.
- Web: fiş yükleme dahil çalışıyor.

## Sırada
1. Yapay zekâ hesabını bağlayıp gerçek fişlerle denemek (şu ana kadar yalnız örnek sonuçla denendi).
2. Sunucuyu https adresiyle internete açıp mobil uygulamayı o adresle yeniden derlemek. Android deneme sürümü hatasız derlendi (26.12.2026) ama yalnız bu bilgisayardaki emülatörden sunucuya bağlanabiliyor.
   `flutter build apk --release --dart-define=SUNUCU=https://...`
3. Mobil uygulamayı gerçek telefonda denemek: kamera, galeri, dosya seçme, rapor paylaşma. Uygulama simgesi ve yayın imzası.
4. Yayına alma: sunucu kiralama, alan adı, e-posta gönderimi, yedekleme (`veri/belge` dahil), veritabanı geçiş aracı, koşullar ve gizlilik metninin avukata okutulması.

## En son: masaüstü (Python)
Yarıda bırakıldı, `masaustu/` klasöründe duruyor. Giriş, harcama ekleme, liste, firmalar ve çöp çalışıyor; 18 testi geçiyor.
Dönünce yapılacaklar:
- Genel sayfası pencereye sığmıyor, sağdan taşıyor.
- Fiş okuma ekranı yok.
- Kurulum dosyası (`.exe`) hazırlanmadı.
