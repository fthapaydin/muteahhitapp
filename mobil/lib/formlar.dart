import 'package:material_ui/material_ui.dart';

import 'api.dart';
import 'bicim.dart';
import 'parca.dart';
import 'tema.dart';
import 'uyg.dart';

/// Ödeme durumu: tam, kismi ya da yok. Harcama, gelir ve fiş formları ortak kullanır.
class OdemeHali {
  OdemeHali([J? k]) {
    if (k == null) return;
    vade = k['vade'] as String?;
    if (k['kalan_kurus'] == 0) return;
    hal = k['odenen_kurus'] == 0 ? 'yok' : 'kismi';
    if (hal == 'kismi') odenen.text = kutuPara(k['odenen_kurus'] as int);
  }
  String hal = 'tam';
  String? vade;
  final odenen = TextEditingController();
  int hesapla(int tutar) {
    if (hal == 'tam') return tutar;
    if (hal == 'yok') return 0;
    final o = paraOku(odenen.text);
    if (o == null) throw gecersiz('odenen_kurus', 'Verilen tutarı yaz.');
    if (o > tutar) throw gecersiz('odenen_kurus', 'Verilen, toplam tutardan fazla olamaz.');
    return o;
  }
}

class OdemeSecimi extends StatelessWidget {
  const OdemeSecimi(this.o, this.degisti, this.alan, {super.key, this.gelir = false});
  final OdemeHali o;
  final VoidCallback degisti;
  final Map<String, String> alan;
  final bool gelir;
  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 14, children: [
    Cipler(gelir ? 'Parasını aldın mı?' : 'Parasını verdin mi?',
        gelir ? const {'tam': 'Tamamını aldım', 'kismi': 'Bir kısmını', 'yok': 'Almadım'} : const {'tam': 'Tamamını verdim', 'kismi': 'Bir kısmını', 'yok': 'Vermedim'}, o.hal, (v) {
      o.hal = v;
      degisti();
    }),
    if (o.hal == 'kismi') ParaKutu(gelir ? 'Şimdiye kadar aldığın' : 'Şimdiye kadar verdiğin', o.odenen, hata: alan['odenen_kurus']),
    if (o.hal != 'tam')
      GunKutu(gelir ? 'Kalanı ne zaman alacaksın?' : 'Kalanı ne zaman vereceksin?', o.vade, (v) {
        o.vade = v;
        degisti();
      }, bosOlur: true, ileri: true, hata: alan['vade']),
  ]);
}

/// Daha önce yazılan firmaları öneren kutu.
class FirmaKutu extends StatelessWidget {
  const FirmaKutu(this.ad, this.d, {super.key, this.hata});
  final String ad;
  final TextEditingController d;
  final String? hata;
  @override
  Widget build(BuildContext context) {
    final l = [for (final f in Uyg.of(context).firmalar) f['firma'] as String];
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 8, children: [
      Kutu(ad, d, hata: hata),
      ListenableBuilder(listenable: d, builder: (_, _) {
        final a = kucuk(d.text.trim());
        final o = l.where((x) => kucuk(x) != a && (a.isEmpty || kucuk(x).contains(a))).take(3).toList();
        return o.isEmpty ? const SizedBox.shrink() : Wrap(spacing: 8, runSpacing: 6, children: [for (final x in o) ActionChip(label: Text(x), onPressed: () => d.text = x)]);
      }),
    ]);
  }
}

class HarcamaFormu extends StatefulWidget {
  const HarcamaFormu({super.key, this.projeId, this.kayit});
  final int? projeId;
  final J? kayit;
  @override
  State<HarcamaFormu> createState() => _HarcamaFormuState();
}

class _HarcamaFormuState extends State<HarcamaFormu> with FormIsi {
  late final k = widget.kayit;
  final kimlik = yeniKimlik();
  late final Uyg u = Uyg.of(context, dinle: false);
  late String proje = '${k?['proje_id'] ?? widget.projeId ?? u.projeler.first['id']}';
  late String kat = k?['kategori'] as String? ?? '', birim = k?['birim'] as String? ?? '', odeme = k?['odeme_turu'] as String? ?? 'nakit';
  late String tarih = k?['tarih'] as String? ?? iso(bugun());
  late final miktar = TextEditingController(text: (k?['miktar'] as num? ?? 0) > 0 ? sayi(k!['miktar'] as num) : '');
  late final tutar = TextEditingController(text: kutuPara(k?['tutar_kurus'] as int?));
  late final firma = TextEditingController(text: k?['firma'] as String?), aciklama = TextEditingController(text: k?['aciklama'] as String?), notlar = TextEditingController(text: k?['notlar'] as String?);
  final hizli = TextEditingController(), birimFiyat = TextEditingController();
  late final oh = OdemeHali(k);
  bool birimden = false;
  List<J> gecmis = const [];
  String hizliHata = '';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => fiyatlar());
  }

  double? get _miktar => miktar.text.trim().isEmpty ? 0 : miktarOku(miktar.text);
  int? get _tutar {
    if (!birimden) return paraOku(tutar.text);
    final b = paraOku(birimFiyat.text), m = _miktar;
    return b == null || m == null || m == 0 ? null : (b * m).round();
  }

  Future<void> fiyatlar() async {
    if (kat.isEmpty || birim.isEmpty) return setState(() => gecmis = const []);
    try {
      final g = Uyg.liste(await u.api.al('/fiyat-gecmisi', {'kategori': kat, 'birim': birim}));
      if (mounted) setState(() => gecmis = [for (final x in g) if (x['id'] != k?['id']) x]);
    } on ApiHata {
      // Fiyat hatırlatması olmasa da kayıt yapılabilir.
    }
  }

  Future<void> coz() async {
    setState(() => hizliHata = '');
    try {
      final c = await u.api.ekle('/hizli-coz', {'metin': hizli.text}) as J;
      if (c['kategori'] == null && c['tutar_kurus'] == null) throw ApiHata(422, 'Bunu anlayamadım. Örnek: 5 ton demir 140 bin');
      if (!mounted) return;
      FocusScope.of(context).unfocus();
      setState(() {
        birimden = false;
        hata = '';
        alan = const {};
        kat = c['kategori'] as String? ?? kat;
        if (c['tutar_kurus'] != null) tutar.text = kutuPara(c['tutar_kurus'] as int);
        if ((c['miktar'] as num) > 0) miktar.text = sayi(c['miktar'] as num);
        if (c['birim'] != '') birim = c['birim'] as String;
        if (c['firma'] != '') firma.text = c['firma'] as String;
        if (c['aciklama'] != '') aciklama.text = c['aciklama'] as String;
        tarih = c['tarih'] as String;
      });
      await fiyatlar();
    } on ApiHata catch (h) {
      if (mounted) setState(() => hizliHata = h.mesaj);
    }
  }

  Future<void> kaydet() => calis(() async {
    final t = _tutar, m = _miktar;
    if (kat.isEmpty) throw gecersiz('kategori', 'Neye harcadığını seç.');
    if (m == null) throw gecersiz('miktar', 'Miktarı anlayamadım. Örnek: 2,5');
    if (m > 0 && birim.isEmpty) throw gecersiz('birim', 'Birimi seç: ton, m³, adet...');
    if (t == null || t == 0) throw gecersiz('tutar_kurus', 'Tutarı yaz.');
    final g = {
      'proje_id': int.parse(proje), 'kategori': kat, 'aciklama': aciklama.text, 'firma': firma.text, 'miktar': m, 'birim': m > 0 ? birim : '', 'tutar_kurus': t,
      'odenen_kurus': oh.hesapla(t), 'odeme_turu': odeme, 'tarih': tarih, 'vade': oh.hal == 'tam' ? null : oh.vade, 'notlar': notlar.text,
    };
    k == null ? await u.api.ekle('/harcamalar', {...g, 'istemci_id': kimlik}) : await u.api.yaz('/harcamalar/${k!['id']}', {...g, 'surum': k!['surum']});
    if (mounted) Navigator.pop(context, true);
    await u.degisti(k == null ? 'Harcama eklendi' : 'Harcama güncellendi');
  });

  @override
  Widget build(BuildContext context) {
    final t = _tutar, m = _miktar ?? 0, birimi = t != null && m > 0 ? (t / m).round() : null;
    final son = gecmis.firstOrNull, sonF = son?['birim_fiyat_kurus'] as int?;
    final fark = birimi != null && sonF != null && sonF > 0 ? (birimi - sonF) * 100 / sonF : 0.0;
    return FormSayfa(baslik: k == null ? 'Harcama ekle' : 'Harcamayı düzenle', dugme: k == null ? 'Harcamayı ekle' : 'Kaydet', yap: kaydet, bekle: bekle, hata: hata, cocuk: [
      if (k == null)
        Kart(ic: const EdgeInsets.all(14), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 10, children: [
          Kutu('Tek cümleyle yaz', hizli, uzun: 200, satir: 2, hata: hizliHata.isEmpty ? null : hizliHata, ipucu: "Örnek: 5 ton demir 140 bin Ahmet Yapı'dan"),
          ListenableBuilder(listenable: hizli, builder: (_, _) => OutlinedButton.icon(onPressed: hizli.text.trim().length < 2 ? null : coz, icon: const Icon(Icons.auto_fix_high), label: const Text('Aşağıyı doldur'))),
        ])),
      if (u.projeler.length > 1) Secici('Hangi inşaat?', proje, u.projeler, (v) => setState(() => proje = v), hata: alan['proje_id']),
      Secici('Neye harcadın?', kat, u.sec('kategoriler'), (v) {
        setState(() => kat = v);
        fiyatlar();
      }, hata: alan['kategori']),
      Row(crossAxisAlignment: CrossAxisAlignment.start, spacing: 12, children: [
        Expanded(child: Kutu('Miktar', miktar, uzun: 15, tur: sayiKlavye, hata: alan['miktar'], ipucu: 'Yoksa boş bırak', degisti: (_) => setState(() {}))),
        Expanded(child: Secici('Birim', birim, [for (final b in u.sabit['birimler'] as List) {'id': b, 'ad': b}], (v) {
          setState(() => birim = v);
          fiyatlar();
        }, bos: 'Yok', hata: alan['birim'])),
      ]),
      Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        birimden ? ParaKutu('Birim fiyatı${birim.isEmpty ? '' : ' (1 $birim)'}', birimFiyat, hata: alan['tutar_kurus'], degisti: () => setState(() {}))
            : ParaKutu('Toplam tutar', tutar, hata: alan['tutar_kurus'], degisti: () => setState(() {})),
        if (birimden && t != null) Text('Toplam ${tl(t)}', style: context.y.titleMedium) else if (!birimden && birimi != null) Text('Birimi ${tl(birimi)}', style: context.y.bodySmall),
        TextButton(onPressed: () => setState(() => birimden = !birimden), child: Text(birimden ? 'Toplam tutarı yazayım' : 'Birim fiyatından hesapla')),
      ]),
      if (sonF != null) Uyari('Son alışın: 1 $birim ${tl(sonF)}, ${gun(son!['tarih'] as String)}${son['firma'] == '' ? '' : ', ${son['firma']}'}.${fark.abs() < .1 ? '' : ' Şimdi %${sayi(double.parse(fark.abs().toStringAsFixed(1)))} ${fark > 0 ? 'pahalı' : 'ucuz'}.'}'),
      FirmaKutu('Kimden aldın?', firma, hata: alan['firma']),
      GunKutu('Tarih', tarih, (v) => setState(() => tarih = v!), hata: alan['tarih']),
      OdemeSecimi(oh, () => setState(() {}), alan),
      Secici('Nasıl ödendi?', odeme, u.sec('odeme_turleri'), (v) => setState(() => odeme = v)),
      Kutu('Açıklama', aciklama, uzun: 160, hata: alan['aciklama']),
      Kutu('Not', notlar, uzun: 500, satir: 4, hata: alan['notlar']),
    ]);
  }
}

class GelirFormu extends StatefulWidget {
  const GelirFormu({super.key, this.projeId, this.kayit});
  final int? projeId;
  final J? kayit;
  @override
  State<GelirFormu> createState() => _GelirFormuState();
}

class _GelirFormuState extends State<GelirFormu> with FormIsi {
  late final k = widget.kayit;
  final kimlik = yeniKimlik();
  late final Uyg u = Uyg.of(context, dinle: false);
  late String proje = '${k?['proje_id'] ?? widget.projeId ?? u.projeler.first['id']}', tur = k?['tur'] as String? ?? 'daire', tarih = k?['tarih'] as String? ?? iso(bugun());
  late final tutar = TextEditingController(text: kutuPara(k?['tutar_kurus'] as int?)), firma = TextEditingController(text: k?['firma'] as String?);
  late final aciklama = TextEditingController(text: k?['aciklama'] as String?), notlar = TextEditingController(text: k?['notlar'] as String?);
  late final oh = OdemeHali(k);

  Future<void> kaydet() => calis(() async {
    final t = paraOku(tutar.text);
    if (t == null || t == 0) throw gecersiz('tutar_kurus', 'Tutarı yaz.');
    final g = {'proje_id': int.parse(proje), 'tur': tur, 'aciklama': aciklama.text, 'firma': firma.text, 'tutar_kurus': t, 'odenen_kurus': oh.hesapla(t), 'tarih': tarih, 'vade': oh.hal == 'tam' ? null : oh.vade, 'notlar': notlar.text};
    k == null ? await u.api.ekle('/gelirler', {...g, 'istemci_id': kimlik}) : await u.api.yaz('/gelirler/${k!['id']}', {...g, 'surum': k!['surum']});
    if (mounted) Navigator.pop(context, true);
    await u.degisti(k == null ? 'Gelir eklendi' : 'Gelir güncellendi');
  });

  @override
  Widget build(BuildContext context) => FormSayfa(baslik: k == null ? 'Gelir ekle' : 'Geliri düzenle', dugme: k == null ? 'Geliri ekle' : 'Kaydet', yap: kaydet, bekle: bekle, hata: hata, cocuk: [
    if (u.projeler.length > 1) Secici('Hangi inşaat?', proje, u.projeler, (v) => setState(() => proje = v)),
    Secici('Ne geliri?', tur, u.sec('gelir_turleri'), (v) => setState(() => tur = v), hata: alan['tur']),
    ParaKutu('Toplam tutar', tutar, hata: alan['tutar_kurus']),
    Kutu('Açıklama', aciklama, uzun: 160, hata: alan['aciklama'], ipucu: 'Örnek: 3 numaralı daire'),
    Kutu('Kimden?', firma, hata: alan['firma']),
    GunKutu('Tarih', tarih, (v) => setState(() => tarih = v!), hata: alan['tarih']),
    OdemeSecimi(oh, () => setState(() {}), alan, gelir: true),
    Kutu('Not', notlar, uzun: 500, satir: 4, hata: alan['notlar']),
  ]);
}

class OdemeFormu extends StatefulWidget {
  const OdemeFormu({super.key, required this.id, required this.kalan, required this.ad, this.gelir = false});
  final int id, kalan;
  final String ad;
  final bool gelir;
  @override
  State<OdemeFormu> createState() => _OdemeFormuState();
}

class _OdemeFormuState extends State<OdemeFormu> with FormIsi {
  late final t = TextEditingController(text: kutuPara(widget.kalan));
  @override
  Widget build(BuildContext context) => FormSayfa(baslik: widget.gelir ? 'Para aldım' : 'Ödeme yaptım', dugme: 'Kaydet', bekle: bekle, hata: hata, yap: () => calis(() async {
    final k = paraOku(t.text);
    if (k == null || k == 0) throw gecersiz('tutar_kurus', 'Tutarı yaz.');
    final u = Uyg.of(context, dinle: false);
    await u.api.ekle(widget.gelir ? '/gelirler/${widget.id}/tahsilat' : '/harcamalar/${widget.id}/odeme', {'tutar_kurus': k});
    if (context.mounted) Navigator.pop(context, true);
    await u.degisti('Ödeme işlendi');
  }), cocuk: [
    Text(widget.ad, style: context.y.titleLarge),
    Text('Kalan: ${tl(widget.kalan)}'),
    ParaKutu('Tutar', t, hata: alan['tutar_kurus'], odak: true),
  ]);
}

class ProjeFormu extends StatefulWidget {
  const ProjeFormu({super.key, this.kayit});
  final J? kayit;
  @override
  State<ProjeFormu> createState() => _ProjeFormuState();
}

class _ProjeFormuState extends State<ProjeFormu> with FormIsi {
  late final k = widget.kayit;
  late final ad = TextEditingController(text: k?['ad'] as String?), adres = TextEditingController(text: k?['adres'] as String?);
  late final m2 = TextEditingController(text: (k?['m2'] ?? 0) == 0 ? '' : '${k!['m2']}'), butce = TextEditingController(text: kutuPara(k?['butce_kurus'] as int?));
  late String tur = k?['tur'] as String? ?? 'yap_sat';
  late String? bas = k?['baslangic'] as String?;
  late bool bitti = k?['durum'] == 'bitti';

  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context, dinle: false);
    return FormSayfa(baslik: k == null ? 'İnşaat ekle' : 'İnşaatı düzenle', dugme: k == null ? 'İnşaatı ekle' : 'Kaydet', bekle: bekle, hata: hata, yap: () => calis(() async {
      final a = m2.text.isEmpty ? 0.0 : miktarOku(m2.text), b = butce.text.isEmpty ? 0 : paraOku(butce.text);
      if (ad.text.trim().length < 2) throw gecersiz('ad', 'İnşaatın adını yaz.');
      if (a == null) throw gecersiz('m2', 'Metrekareyi rakamla yaz.');
      if (b == null) throw gecersiz('butce_kurus', 'Bütçeyi anlayamadım. Örnek: 12 milyon');
      final g = {'ad': ad.text, 'adres': adres.text, 'tur': tur, 'durum': bitti ? 'bitti' : 'devam', 'm2': a.round(), 'butce_kurus': b, 'baslangic': bas};
      k == null ? await u.api.ekle('/projeler', g) : await u.api.yaz('/projeler/${k!['id']}', {...g, 'surum': k!['surum']});
      if (context.mounted) Navigator.pop(context, true);
      await u.degisti(k == null ? 'İnşaat eklendi' : 'İnşaat güncellendi');
    }), cocuk: [
      Kutu('İnşaatın adı', ad, uzun: 100, hata: alan['ad'], ipucu: 'Örnek: Çamlık Apartmanı'),
      Secici('Türü', tur, u.sec('proje_turleri'), (v) => setState(() => tur = v)),
      ParaKutu('Bütçen', butce, hata: alan['butce_kurus'], ipucu: 'Kaça bitirmeyi düşünüyorsun? Boş bırakabilirsin.'),
      Kutu('Toplam inşaat alanı (m²)', m2, uzun: 12, tur: sayiKlavye, hata: alan['m2'], ipucu: 'Metrekare maliyeti için'),
      Kutu('Adres', adres, uzun: 200, hata: alan['adres']),
      GunKutu('Başlangıç', bas, (v) => setState(() => bas = v), bosOlur: true, ileri: true),
      if (k != null) SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Bu inşaat bitti'), value: bitti, onChanged: (v) => setState(() => bitti = v)),
    ]);
  }
}
