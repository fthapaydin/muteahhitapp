import 'package:material_ui/material_ui.dart';

import 'api.dart';
import 'parca.dart';
import 'tema.dart';
import 'uyg.dart';

class Giris extends StatefulWidget {
  const Giris({super.key});
  @override
  State<Giris> createState() => _GirisState();
}

class _GirisState extends State<Giris> with FormIsi {
  String kip = 'giris', mesaj = '';
  bool kosul = false;
  final ad = TextEditingController(), eposta = TextEditingController(), sifre = TextEditingController(), kod = TextEditingController();

  void gec(String k, [String m = '']) => setState(() {
    kip = k;
    mesaj = m;
    hata = '';
    alan = const {};
    sifre.clear();
  });

  Future<void> yap() => calis(() async {
    final u = Uyg.of(context, dinle: false), e = eposta.text.trim();
    switch (kip) {
      case 'giris':
        await u.girdi(await u.api.oturumAc('/hesap/giris', {'eposta': e, 'sifre': sifre.text}));
      case 'kayit':
        if (!kosul) throw ApiHata(422, 'Devam etmek için koşulları kabul etmelisin.');
        await u.girdi(await u.api.oturumAc('/hesap/kayit', {'ad': ad.text, 'eposta': e, 'sifre': sifre.text, 'kosullar': true}));
      case 'unuttum':
        final c = await u.api.ekle('/hesap/sifre-unuttum', {'eposta': e}) as J;
        if (mounted) gec('sifirla', c['mesaj'] as String);
      default:
        await u.api.ekle('/hesap/sifre-sifirla', {'eposta': e, 'kod': kod.text.trim(), 'yeni': sifre.text});
        if (mounted) gec('giris', 'Şifren değişti. Yeni şifrenle giriş yap.');
    }
  });

  @override
  Widget build(BuildContext context) {
    final yeni = kip == 'kayit' || kip == 'sifirla';
    return Scaffold(body: SafeArea(child: Center(child: SingleChildScrollView(padding: const EdgeInsets.all(20), child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 440),
      child: AutofillGroup(child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 16, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.end, spacing: 16, children: [
          const Kesit(en: 84, butce: 100, katlar: [('Arsa', Color(0xFF7A8691), 16), ('Demir', Color(0xFF5B7F9F), 20), ('Beton', Color(0xFF9BA5AD), 16), ('İşçilik', turuncu, 26), ('Boya', Color(0xFF5FA8A0), 12)]),
          Expanded(child: Text('Bu inşaat sana kaça geldi?', style: context.y.headlineMedium)),
        ]),
        Text(switch (kip) { 'giris' => 'Giriş yap', 'kayit' => 'Hesap aç', 'unuttum' => 'Şifreni sıfırla', _ => 'Yeni şifre belirle' }, style: context.y.titleLarge),
        if (mesaj.isNotEmpty) Uyari(mesaj),
        if (kip == 'kayit') Kutu('Adın soyadın', ad, uzun: 80, hata: alan['ad'], otomatik: const [AutofillHints.name]),
        if (kip != 'sifirla') Kutu('E-posta', eposta, uzun: 254, tur: TextInputType.emailAddress, hata: alan['eposta'], otomatik: const [AutofillHints.email]),
        if (kip == 'sifirla') Kutu('E-postana gelen 6 haneli kod', kod, uzun: 6, tur: TextInputType.number, hata: alan['kod'], otomatik: const [AutofillHints.oneTimeCode]),
        if (kip != 'unuttum') Kutu(kip == 'sifirla' ? 'Yeni şifre' : 'Şifre', sifre, uzun: 128, gizli: true, hata: alan['sifre'] ?? alan['yeni'], ipucu: yeni ? 'En az 8 karakter, harf ve rakam' : null, otomatik: [yeni ? AutofillHints.newPassword : AutofillHints.password]),
        if (kip == 'kayit') CheckboxListTile(contentPadding: EdgeInsets.zero, controlAffinity: ListTileControlAffinity.leading, value: kosul, onChanged: (v) => setState(() => kosul = v!), title: const Text('Kullanım koşullarını ve gizlilik metnini okudum, kabul ediyorum.')),
        if (hata.isNotEmpty) Uyari(hata, kotu: true),
        FilledButton(onPressed: bekle ? null : yap, child: Text(bekle ? 'Bekle...' : switch (kip) { 'giris' => 'Giriş yap', 'kayit' => '30 gün ücretsiz başla', 'unuttum' => 'Kod gönder', _ => 'Şifreyi değiştir' })),
        if (kip == 'giris') ...[
          OutlinedButton(onPressed: () => gec('kayit'), child: const Text('Hesap aç')),
          TextButton(onPressed: () => gec('unuttum'), child: const Text('Şifremi unuttum')),
        ] else
          TextButton(onPressed: () => gec('giris'), child: const Text('Girişe dön')),
      ])),
    )))));
  }
}
