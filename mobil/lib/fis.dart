import 'dart:io';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';

import 'api.dart';
import 'bicim.dart';
import 'formlar.dart';
import 'parca.dart';
import 'tema.dart';
import 'uyg.dart';

/// Fişi çektirir ya da seçtirir, sonra okunanı gösteren sayfayı açar. kaynak: kamera, galeri, dosya
Future<void> fisEkle(BuildContext context, String kaynak, {int? projeId}) async {
  final u = Uyg.of(context, dinle: false);
  if (await u.api.kasa.oku('fis_onay') == null) {
    if (!context.mounted) return;
    final tamam = await onayla(context, 'Fişi yapay zekâ okur',
        'Fotoğraf ya da PDF, okunması için yurt dışındaki bir yapay zekâ hizmetine gönderilir. Üzerinde görünmesini istemediğin bilgi varsa kapat ya da harcamayı elle yaz.', 'Anladım, devam et');
    if (!tamam) return;
    await u.api.kasa.yaz('fis_onay', '1');
  }
  Uint8List? veri;
  var ad = 'fis.jpg';
  try {
    if (kaynak == 'dosya') {
      final f = await FilePicker.pickFile(type: FileType.custom, allowedExtensions: const ['pdf', 'xml', 'jpg', 'jpeg', 'png', 'webp']);
      if (f == null) return;
      ad = f.name;
      veri = await f.readAsBytes();
    } else {
      final f = await ImagePicker().pickImage(source: kaynak == 'kamera' ? ImageSource.camera : ImageSource.gallery, maxWidth: 2200, maxHeight: 2200, imageQuality: 88, requestFullMetadata: false);
      if (f == null) return;
      veri = await f.readAsBytes();
    }
  } on Exception {
    u.soyle(kaynak == 'kamera' ? 'Kamera açılamadı. Telefon ayarlarından izin ver ya da galeriden seç.' : 'Dosya açılamadı.');
    return;
  }
  if (context.mounted) await git(context, FisSayfasi(veri: veri, ad: ad, projeId: projeId));
}

/// Android, kamera açıkken uygulamayı kapatırsa çekilen fotoğraf burada geri alınır.
Future<void> kayipFis(BuildContext context) async {
  if (!Platform.isAndroid) return;
  try {
    final f = (await ImagePicker().retrieveLostData()).file;
    if (f == null) return;
    final v = await f.readAsBytes();
    if (context.mounted) await git(context, FisSayfasi(veri: v, ad: 'fis.jpg'));
  } on Exception {
    // Geri alınacak fotoğraf yok.
  }
}

class _Kalem {
  _Kalem(J k) : kategori = k['kategori'] as String, aciklama = k['aciklama'] as String, birim = k['birim'] as String, miktar = (k['miktar'] as num).toDouble(), tutar = k['tutar_kurus'] as int;
  String kategori, aciklama, birim;
  double miktar;
  int tutar;
  bool al = true;
}

class FisSayfasi extends StatefulWidget {
  const FisSayfasi({super.key, required this.veri, required this.ad, this.projeId});
  final Uint8List veri;
  final String ad;
  final int? projeId;
  @override
  State<FisSayfasi> createState() => _FisSayfasiState();
}

class _FisSayfasiState extends State<FisSayfasi> with FormIsi {
  late final Uyg u = Uyg.of(context, dinle: false);
  final kimlik = yeniKimlik(), firma = TextEditingController(), oh = OdemeHali();
  late String proje = '${widget.projeId ?? u.projeler.first['id']}';
  String tarih = iso(bugun()), odeme = 'nakit', yukHata = '';
  String? belge;
  bool okundu = false, birlestir = false, kaydedildi = false;
  List<String> uyarilar = const [];
  List<_Kalem> kalemler = [];

  @override
  void initState() {
    super.initState();
    yukle();
  }

  Future<void> yukle() async {
    setState(() => yukHata = '');
    try {
      final c = await u.api.yukle('/belgeler', widget.veri, widget.ad) as J;
      if (!mounted) {
        _birak(c['id'] as String);
        return;
      }
      final s = c['sonuc'] as J?;
      setState(() {
        belge = c['id'] as String;
        okundu = s != null;
        uyarilar = [if (c['mesaj'] != '') c['mesaj'] as String, if (c['tekrar'] != '') c['tekrar'] as String, for (final x in s?['uyarilar'] as List? ?? const []) '$x'];
        if (s != null) {
          firma.text = s['firma'] as String;
          tarih = s['tarih'] as String;
          if (s['odeme_turu'] != '') odeme = s['odeme_turu'] as String;
          kalemler = [for (final k in Uyg.liste(s['kalemler'])) _Kalem(k)];
        }
      });
    } on ApiHata catch (h) {
      if (mounted) setState(() => yukHata = h.mesaj);
    }
  }

  void _birak(String id) => u.api.sil('/belgeler/$id').catchError((_) {});

  @override
  void dispose() {
    if (belge != null && !kaydedildi) _birak(belge!);
    super.dispose();
  }

  List<_Kalem> get secili => [for (final k in kalemler) if (k.al) k];
  int get toplam => secili.fold(0, (a, k) => a + k.tutar);

  /// Bütün kalemleri tek harcamada toplar; kategori en çok para giden kalemden gelir.
  List<_Kalem> get _yazilacak {
    final l = secili;
    if (!birlestir || l.length < 2) return l;
    final pay = <String, int>{};
    for (final k in l) {
      pay[k.kategori] = (pay[k.kategori] ?? 0) + k.tutar;
    }
    final ad = l.map((k) => k.aciklama).where((a) => a.isNotEmpty).join(', ');
    return [_Kalem({'kategori': pay.entries.reduce((a, b) => b.value > a.value ? b : a).key, 'aciklama': ad.length > 160 ? '${ad.substring(0, 157)}...' : ad, 'birim': '', 'miktar': 0, 'tutar_kurus': toplam})];
  }

  Future<void> duzenle([_Kalem? k]) async {
    final y = await git<_Kalem>(context, _KalemFormu(k));
    if (y != null) setState(() => k == null ? kalemler.add(y) : kalemler[kalemler.indexOf(k)] = y);
  }

  Future<void> kaydet() => calis(() async {
    final l = _yazilacak;
    if (l.isEmpty) throw ApiHata(422, 'Önce ne aldığını ekle.');
    final odenen = odemeyiDagit(oh.hesapla(toplam), [for (final k in l) k.tutar]);
    try {
      await u.api.ekle('/harcamalar/toplu', {
        'proje_id': int.parse(proje), 'istemci_id': kimlik, 'belge_id': belge,
        'satirlar': [
          for (final (i, k) in l.indexed)
            {'kategori': k.kategori, 'aciklama': k.aciklama, 'firma': firma.text, 'miktar': k.miktar, 'birim': k.miktar > 0 ? k.birim : '', 'tutar_kurus': k.tutar, 'odenen_kurus': odenen[i], 'odeme_turu': odeme, 'tarih': tarih, 'vade': odenen[i] == k.tutar ? null : oh.vade},
        ],
      });
    } on ApiHata catch (h) {
      if (h.kod != 'tekrar') rethrow; // İlk denemede kaydedilmiş, cevabı gelmemiş.
    }
    kaydedildi = true;
    if (mounted) Navigator.pop(context, true);
    await u.degisti(l.length == 1 ? 'Fişteki harcama eklendi' : 'Fişteki ${l.length} harcama eklendi');
  });

  @override
  Widget build(BuildContext context) {
    final resim = !RegExp(r'\.(pdf|xml)$', caseSensitive: false).hasMatch(widget.ad);
    if (belge == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Fiş okunuyor')),
        body: SafeArea(child: Column(children: [
          Expanded(child: Padding(padding: const EdgeInsets.all(20), child: resim ? Image.memory(widget.veri, fit: BoxFit.contain, errorBuilder: (_, _, _) => const SizedBox()) : const Icon(Icons.description_outlined, size: 90))),
          Padding(padding: const EdgeInsets.fromLTRB(20, 0, 20, 24), child: yukHata.isEmpty
              ? const Column(spacing: 14, children: [LinearProgressIndicator(), Text('Ne aldığın, kimden aldığın ve tutar okunuyor. Yarım dakika sürebilir.', textAlign: TextAlign.center)])
              : Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 12, children: [Uyari(yukHata, kotu: true), FilledButton(onPressed: yukle, child: const Text('Tekrar dene'))])),
        ])),
      );
    }
    return FormSayfa(baslik: okundu ? 'Okunanı kontrol et' : 'Fişi elle yaz', bekle: bekle, hata: hata, yap: secili.isEmpty ? null : kaydet,
        dugme: secili.isEmpty ? 'Önce ne aldığını ekle' : '${tl(toplam)} harcamayı ekle', cocuk: [
      if (resim) Semantics(button: true, label: 'Fişi büyüt', child: InkWell(
        onTap: () => git(context, FisResmi(widget.veri)),
        child: ClipRRect(borderRadius: BorderRadius.circular(8), child: Image.memory(widget.veri, height: 130, fit: BoxFit.cover, alignment: Alignment.topCenter, errorBuilder: (_, _, _) => const SizedBox())),
      )),
      for (final x in uyarilar) Uyari(x),
      if (u.projeler.length > 1) Secici('Hangi inşaat?', proje, u.projeler, (v) => setState(() => proje = v)),
      FirmaKutu('Kimden aldın?', firma, hata: alan['firma']),
      GunKutu('Tarih', tarih, (v) => setState(() => tarih = v!)),
      Text('Ne aldın?', style: context.y.titleMedium),
      Kart(ic: EdgeInsets.zero, child: Column(children: [
        for (final k in kalemler)
          ListTile(
            contentPadding: const EdgeInsets.only(left: 4, right: 14),
            leading: Checkbox(value: k.al, semanticLabel: '${k.aciklama} ekle', onChanged: (v) => setState(() => k.al = v!)),
            title: Text(k.aciklama.isEmpty ? u.kategori(k.kategori)['ad'] as String : k.aciklama, maxLines: 2, overflow: TextOverflow.ellipsis),
            subtitle: Text('${u.kategori(k.kategori)['ad']}${k.miktar > 0 ? ' · ${sayi(k.miktar)} ${k.birim}' : ''}'),
            trailing: Text(tl(k.tutar), style: context.y.titleMedium),
            onTap: () => duzenle(k),
          ),
        ListTile(leading: const Padding(padding: EdgeInsets.all(12), child: Icon(Icons.add)), contentPadding: const EdgeInsets.only(left: 4), title: Text(kalemler.isEmpty ? 'Ne aldığını yaz' : 'Fişte olup okunmayan bir şey ekle'), onTap: duzenle),
      ])),
      if (secili.length > 1) SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Hepsini tek harcama olarak yaz'), subtitle: Text(birlestir ? 'Kategori: ${u.kategori(_yazilacak.first.kategori)['ad']}' : '${secili.length} ayrı harcama eklenecek'), value: birlestir, onChanged: (v) => setState(() => birlestir = v)),
      OdemeSecimi(oh, () => setState(() {}), alan),
      Secici('Nasıl ödendi?', odeme, u.sec('odeme_turleri'), (v) => setState(() => odeme = v)),
    ]);
  }
}

class _KalemFormu extends StatefulWidget {
  const _KalemFormu(this.k);
  final _Kalem? k;
  @override
  State<_KalemFormu> createState() => _KalemFormuState();
}

class _KalemFormuState extends State<_KalemFormu> with FormIsi {
  late final aciklama = TextEditingController(text: widget.k?.aciklama), tutar = TextEditingController(text: kutuPara(widget.k?.tutar));
  late final miktar = TextEditingController(text: (widget.k?.miktar ?? 0) > 0 ? sayi(widget.k!.miktar) : '');
  late String kat = widget.k?.kategori ?? '', birim = widget.k?.birim ?? '';
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context, dinle: false);
    return FormSayfa(baslik: widget.k == null ? 'Ne aldın?' : 'Düzelt', dugme: 'Tamam', bekle: bekle, hata: hata, yap: () => calis(() async {
      final t = paraOku(tutar.text), m = miktar.text.trim().isEmpty ? 0.0 : miktarOku(miktar.text);
      if (kat.isEmpty) throw gecersiz('kategori', 'Neye harcadığını seç.');
      if (m == null) throw gecersiz('miktar', 'Miktarı anlayamadım. Örnek: 2,5');
      if (m > 0 && birim.isEmpty) throw gecersiz('birim', 'Birimi seç: ton, m³, adet...');
      if (t == null || t == 0) throw gecersiz('tutar_kurus', 'Tutarı yaz.');
      Navigator.pop(context, _Kalem({'kategori': kat, 'aciklama': aciklama.text.trim(), 'birim': birim, 'miktar': m, 'tutar_kurus': t}));
    }), cocuk: [
      Kutu('Ne aldın?', aciklama, uzun: 160),
      Secici('Neye harcadın?', kat, u.sec('kategoriler'), (v) => setState(() => kat = v), hata: alan['kategori']),
      Row(crossAxisAlignment: CrossAxisAlignment.start, spacing: 12, children: [
        Expanded(child: Kutu('Miktar', miktar, uzun: 15, tur: sayiKlavye, hata: alan['miktar'], ipucu: 'Yoksa boş bırak')),
        Expanded(child: Secici('Birim', birim, [for (final b in u.sabit['birimler'] as List) {'id': b, 'ad': b}], (v) => setState(() => birim = v), bos: 'Yok', hata: alan['birim'])),
      ]),
      ParaKutu('Tutar (KDV dahil)', tutar, hata: alan['tutar_kurus']),
    ]);
  }
}

class FisResmi extends StatelessWidget {
  const FisResmi(this.veri, {super.key});
  final Uint8List veri;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Fiş')),
    body: InteractiveViewer(maxScale: 6, child: Center(child: Image.memory(veri))),
  );
}
