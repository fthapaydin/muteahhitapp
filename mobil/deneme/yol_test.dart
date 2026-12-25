// Gerçek sunucuyla baştan sona deneme. Önce sunucu_dene.bat açık olmalı.
//   flutter test deneme --update-goldens     (ekran görüntüleri deneme/goruntu içine yazılır)
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaca_geldi/api.dart';
import 'package:kaca_geldi/fis.dart';
import 'package:kaca_geldi/main.dart';
import 'package:kaca_geldi/tema.dart';
import 'package:kaca_geldi/uyg.dart';
import 'package:material_ui/material_ui.dart';

class Bellek implements Kasa {
  final m = <String, String>{};
  @override
  Future<String?> oku(String ad) async => m[ad];
  @override
  Future<void> yaz(String ad, String? d) async => d == null ? m.remove(ad) : m[ad] = d;
}

void main() {
  testWidgets('girişten fişe', (t) async {
    HttpOverrides.global = null;
    t.view.physicalSize = const Size(1080, 2280);
    t.view.devicePixelRatio = 2.75;
    addTearDown(t.view.reset);
    final veri = (await t.runAsync(() async {
      for (final (aile, yollar) in [('Barlow', ['Barlow-Regular', 'Barlow-SemiBold']), ('BarlowCondensed', ['BarlowCondensed-SemiBold'])]) {
        final y = FontLoader(aile);
        for (final f in yollar) {
          y.addFont(File('assets/font/$f.ttf').readAsBytes().then((b) => ByteData.sublistView(b)));
        }
        await y.load();
      }
      await (FontLoader('MaterialIcons')..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
      final k = ui.PictureRecorder(), c = ui.Canvas(k)..drawColor(const Color(0xFFFDFDF8), BlendMode.src);
      for (var i = 0; i < 14; i++) {
        c.drawRect(Rect.fromLTWH(60, 60 + i * 60, i.isEven ? 420 : 260, 16), Paint()..color = const Color(0xFF333333));
      }
      return (await (await k.endRecording().toImage(600, 900)).toByteData(format: ui.ImageByteFormat.png))!.buffer.asUint8List();
    }))!;
    final m = RegExp(r'MUSTERI = \("(.+?)", "(.+?)"\)').firstMatch(File('../sunucu/ornek_veri.py').readAsStringSync())!;
    Future<void> bekle(Finder f) async {
      for (var i = 0; i < 100 && f.evaluate().isEmpty; i++) {
        await t.runAsync(() => Future.delayed(const Duration(milliseconds: 60)));
        await t.pump(const Duration(milliseconds: 100));
      }
      for (var i = 0; i < 6; i++) {
        await t.runAsync(() => Future.delayed(const Duration(milliseconds: 20)));
        await t.pump(const Duration(milliseconds: 100));
      }
      expect(f, findsWidgets);
    }

    Future<void> cek(String ad) => expectLater(find.byType(KacaGeldi), matchesGoldenFile('goruntu/$ad.png'));
    Future<void> bas(Finder f) async {
      await t.ensureVisible(f.first);
      await t.pump(const Duration(milliseconds: 300));
      await t.tap(f.first);
      await t.pump(const Duration(milliseconds: 400));
    }

    Finder kutu(String ad) => find.widgetWithText(TextField, ad);
    final u = Uyg(Api('http://localhost:8000', Bellek()));
    await t.pumpWidget(KacaGeldi(u));
    await t.runAsync(u.basla);
    await bekle(find.text('Şifremi unuttum'));
    await cek('1_giris');
    await t.enterText(kutu('E-posta'), m[1]!);
    await t.enterText(kutu('Şifre'), 'yanlis-sifre-1');
    await bas(find.widgetWithText(FilledButton, 'Giriş yap'));
    await bekle(find.byType(Uyari));
    await t.enterText(kutu('Şifre'), m[2]!);
    await bas(find.widgetWithText(FilledButton, 'Giriş yap'));
    await bekle(find.text('Şimdiye kadar harcadığın'));
    await cek('2_genel');

    await bas(find.text('Harcama ekle'));
    await bekle(find.text('Fiş ya da fatura çek'));
    await cek('3_ekle');
    await bas(find.text('Elle yaz'));
    await bekle(find.text('Neye harcadın?'));
    await bas(find.text('Harcamayı ekle'));
    await bekle(find.text('Neye harcadığını seç.'));
    await t.enterText(kutu('Tek cümleyle yaz'), "5 ton demir 180 bin Ahmet Yapı'dan");
    await t.pump();
    await bas(find.text('Aşağıyı doldur'));
    await bekle(find.textContaining('Son alışın'));
    await cek('4_harcama');
    await bas(find.text('Harcamayı ekle'));
    await bekle(find.text('Harcama eklendi'));

    u.gezgin.currentState!.push(MaterialPageRoute(builder: (_) => FisSayfasi(veri: veri, ad: 'fis.png')));
    await bekle(find.text('Okunanı kontrol et'));
    expect(find.text('Çimento 50 kg'), findsOneWidget);
    await cek('5_fis');
    await bas(find.text('Hepsini tek harcama olarak yaz'));
    await bekle(find.textContaining('Kategori:'));
    await bas(find.text('Hepsini tek harcama olarak yaz'));
    await bas(find.text('Bir kısmını'));
    await bekle(kutu('Şimdiye kadar verdiğin'));
    await t.enterText(kutu('Şimdiye kadar verdiğin'), '15 bin');
    await bas(find.text('21.600 TL harcamayı ekle'));
    await bekle(find.text('Fişteki 2 harcama eklendi'));

    await bas(find.text(u.projeler.first['ad'] as String));
    await bekle(find.text('Para nereye gitti?'));
    await cek('6_insaat');
    await bas(find.widgetWithText(Tab, 'Harcamalar'));
    await bekle(find.text('PVC boru 100 mm'));
    await cek('7_harcamalar');
    await bas(find.text('PVC boru 100 mm'));
    await bekle(find.text('Fişi gör'));
    await cek('8_kayit');
    await bas(find.text('Fişi gör'));
    await bekle(find.byType(FisResmi));
    u.gezgin.currentState!.popUntil((r) => r.isFirst);
    await t.pump(const Duration(milliseconds: 600));
    await bas(find.text('Ödemeler'));
    await bekle(find.byIcon(Icons.north_east));
    await cek('9_odemeler');
    await bas(find.text('Hesabım'));
    await bekle(find.textContaining('fiş okuma hakkın'));
    await cek('10_hesap');
    await bas(find.text('Çöp kutusu'));
    await bekle(find.textContaining('Çöp kutusu'));
    u.gezgin.currentState!.popUntil((r) => r.isFirst);
    await t.pump(const Duration(milliseconds: 600));
    await bas(find.text('Çıkış yap'));
    await bekle(find.text('Şifremi unuttum'));
    u.api.kapat();
  });
}
