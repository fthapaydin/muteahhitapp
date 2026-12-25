import 'dart:io';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import 'api.dart';
import 'bicim.dart';
import 'fis.dart';
import 'formlar.dart';
import 'parca.dart';
import 'tema.dart';
import 'uyg.dart';

/// Her yerden harcama eklemenin yolu: fiş çek, dosya seç ya da elle yaz.
class EkleDugmesi extends StatelessWidget {
  const EkleDugmesi({super.key, this.projeId});
  final int? projeId;
  @override
  Widget build(BuildContext context) => FloatingActionButton.extended(
    heroTag: null, backgroundColor: turuncu, foregroundColor: murekkep, icon: const Icon(Icons.add), label: const Text('Harcama ekle', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 16.5)),
    onPressed: () async {
      final s = await showModalBottomSheet<String>(context: context, isScrollControlled: true, builder: (c) {
        Widget satir(String k, IconData i, String a, String b) => ListTile(leading: Icon(i, size: 28), title: Text(a, style: c.y.titleMedium), subtitle: Text(b), onTap: () => Navigator.pop(c, k));
        return SafeArea(child: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
          satir('kamera', Icons.photo_camera_outlined, 'Fiş ya da fatura çek', 'Ne aldığını ve kimden aldığını kendi yazar'),
          satir('galeri', Icons.photo_outlined, 'Galeriden fiş seç', 'Daha önce çektiğin fotoğraf'),
          satir('dosya', Icons.description_outlined, 'Dosya seç', 'PDF ya da e-Fatura'),
          satir('elle', Icons.edit_outlined, 'Elle yaz', 'Tek cümle de yeter: 5 ton demir 140 bin'),
          const Divider(),
          satir('gelir', Icons.south_west, 'Gelir ekle', 'Daire satışı, hakediş'),
          const SizedBox(height: 12),
        ])));
      });
      if (s == null || !context.mounted) return;
      if (s == 'elle') {
        await git(context, HarcamaFormu(projeId: projeId));
      } else if (s == 'gelir') {
        await git(context, GelirFormu(projeId: projeId));
      } else {
        await fisEkle(context, s, projeId: projeId);
      }
    },
  );
}

List<(String, Color, int)> katlar(Uyg u, J p) => [for (final d in Uyg.liste(p['dagilim'])) (u.kategori(d['kategori'] as String)['ad'] as String, renk(u.kategori(d['kategori'] as String)['renk'] as String), d['tutar_kurus'] as int)];

String butceYazi(J p) {
  final b = p['butce_kurus'] as int, g = p['gider_kurus'] as int;
  return b == 0 ? '' : g > b ? 'Bütçeyi ${tl(g - b, kisa: true)} aştın' : 'Bütçeden ${tl(b - g, kisa: true)} kaldı';
}

class Genel extends StatelessWidget {
  const Genel({super.key});
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context);
    if (u.ozet == null) return const SizedBox();
    final t = u.ozet!['toplam'] as J;
    int s(String k) => t[k] as int;
    return RefreshIndicator(onRefresh: u.yukle, child: ListView(padding: const EdgeInsets.fromLTRB(16, 16, 16, 110), children: [
      if (u.projeler.isEmpty)
        Bos('İlk inşaatını ekle', metin: 'Adını yazman yeter. Sonra fişlerini çek, ne kadar harcadığını burada gör.', dugme: 'İnşaat ekle', yap: () => git(context, const ProjeFormu()))
      else ...[
        Text('Şimdiye kadar harcadığın', style: context.y.bodySmall),
        FittedBox(alignment: Alignment.centerLeft, fit: BoxFit.scaleDown, child: Text(tl(s('gider_kurus')), style: context.y.displaySmall)),
        const SizedBox(height: 14),
        Row(spacing: 14, children: [
          Expanded(child: Rakam('Borcun', tl(s('borc_kurus'), kisa: true), renk: s('borc_kurus') > 0 ? context.r.error : null)),
          Expanded(child: Rakam('Alacağın', tl(s('alacak_kurus'), kisa: true))),
          Expanded(child: Rakam('Gelirin', tl(s('gelir_kurus'), kisa: true), renk: context.r.tertiary)),
        ]),
        const SizedBox(height: 20),
        for (final p in u.projeler) Padding(padding: const EdgeInsets.only(bottom: 12), child: Kart(
          tikla: () => git(context, Insaat(p['id'] as int)),
          child: Row(spacing: 16, children: [
            Kesit(katlar: katlar(u, p), butce: p['butce_kurus'] as int, en: 78),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, spacing: 3, children: [
              Text(p['ad'] as String, style: context.y.titleLarge),
              Text(tl(p['gider_kurus'] as int), style: const TextStyle(fontWeight: FontWeight.w600)),
              if (butceYazi(p).isNotEmpty) Text(butceYazi(p), style: context.y.bodySmall!.copyWith(color: (p['gider_kurus'] as int) > (p['butce_kurus'] as int) ? context.r.error : null)),
              if (p['durum'] == 'bitti') Text('Bitti', style: context.y.bodySmall),
            ])),
          ]),
        )),
        OutlinedButton.icon(onPressed: () => git(context, const ProjeFormu()), icon: const Icon(Icons.add), label: const Text('Yeni inşaat')),
      ],
    ]));
  }
}

class Odemeler extends StatelessWidget {
  const Odemeler({super.key});
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context), y = Uyg.liste(u.ozet?['yaklasan']);
    return RefreshIndicator(onRefresh: u.yukle, child: ListView(padding: const EdgeInsets.fromLTRB(16, 16, 16, 110), children: [
      Text('Ödemeler', style: context.y.headlineMedium),
      const SizedBox(height: 14),
      if (y.isEmpty) const Kart(child: Text('Bekleyen ödeme yok.')) else Kart(ic: EdgeInsets.zero, child: Column(children: [
        for (final x in y) ListTile(
          leading: Icon(x['yon'] == 'borc' ? Icons.north_east : Icons.south_west, color: x['yon'] == 'borc' ? context.r.error : context.r.tertiary, semanticLabel: x['yon'] == 'borc' ? 'Vereceksin' : 'Alacaksın'),
          title: Text([x['firma'], x['aciklama']].firstWhere((a) => a != '', orElse: () => 'Kayıt') as String, maxLines: 1, overflow: TextOverflow.ellipsis),
          subtitle: Text('${vadeYazi(x['vade'] as String?)} · ${x['proje']}', style: TextStyle(color: x['gecikti'] == true ? context.r.error : null)),
          trailing: Text(tl(x['kalan_kurus'] as int), style: context.y.titleMedium),
          onTap: () => git(context, OdemeFormu(id: x['id'] as int, kalan: x['kalan_kurus'] as int, gelir: x['yon'] != 'borc', ad: x['firma'] == '' ? '${x['aciklama']}' : '${x['firma']}')),
        ),
      ])),
      const SizedBox(height: 24),
      Text('Firmalar ve ustalar', style: context.y.titleLarge),
      const SizedBox(height: 10),
      if (u.firmalar.isEmpty) const Text('Harcama eklerken yazdığın isimler burada toplanır.') else Kart(ic: EdgeInsets.zero, child: Column(children: [
        for (final f in u.firmalar) ListTile(
          title: Text(f['firma'] as String), subtitle: Text('Toplam ${tl(f['tutar_kurus'] as int)}'),
          trailing: (f['borc_kurus'] as int) > 0 ? Text('${tl(f['borc_kurus'] as int)} borç', style: context.y.titleMedium!.copyWith(color: context.r.error)) : const Text('Borcun yok'),
          onTap: () => git(context, Scaffold(appBar: AppBar(title: Text(f['firma'] as String)), body: Hareketler(ara: f['firma'] as String))),
        ),
      ])),
    ]));
  }
}

class Insaat extends StatelessWidget {
  const Insaat(this.id, {super.key});
  final int id;

  Future<void> _menu(BuildContext context, String s, J p) async {
    final u = Uyg.of(context, dinle: false);
    try {
      if (s == 'duzenle') {
        await git(context, ProjeFormu(kayit: p));
      } else if (s == 'aktar') {
        final f = await FilePicker.pickFile(type: FileType.custom, allowedExtensions: const ['xlsx', 'csv']);
        if (f == null) return;
        final v = await u.api.yukle('/ice-aktar', await f.readAsBytes(), f.name) as J;
        if (context.mounted) await git(context, ExcelAktar(id, v));
      } else if (s == 'sil') {
        if (!await onayla(context, '${p['ad']} silinsin mi?', 'İçindeki kayıtlar da gizlenir. 30 gün içinde çöp kutusundan geri alabilirsin.', 'Sil')) return;
        await u.api.sil('/projeler/$id');
        if (context.mounted) Navigator.pop(context);
        await u.degisti('İnşaat çöp kutusuna taşındı');
      } else {
        u.soyle('Rapor hazırlanıyor');
        final veri = await u.api.indir('/projeler/$id/rapor.$s');
        final d = File('${(await getTemporaryDirectory()).path}/${'${p['ad']}'.replaceAll(RegExp(r'[\\/:*?"<>|]'), ' ').trim()} rapor.$s');
        await d.writeAsBytes(veri);
        await SharePlus.instance.share(ShareParams(files: [XFile(d.path)]));
      }
    } on ApiHata catch (h) {
      u.soyle(h.mesaj);
    }
  }

  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context);
    return Yukleyen<J>(key: ValueKey(u.surum), al: () async => await u.api.al('/projeler/$id') as J, yap: (p, _) => DefaultTabController(length: 3, child: Scaffold(
      appBar: AppBar(
        title: Text(p['ad'] as String),
        actions: [PopupMenuButton<String>(tooltip: 'Diğer işlemler', onSelected: (s) => _menu(context, s, p), itemBuilder: (_) => const [
          PopupMenuItem(value: 'duzenle', child: Text('Düzenle')),
          PopupMenuItem(value: 'xlsx', child: Text('Excel raporu')),
          PopupMenuItem(value: 'pdf', child: Text('PDF rapor')),
          PopupMenuItem(value: 'aktar', child: Text("Excel'den aktar")),
          PopupMenuItem(value: 'sil', child: Text('İnşaatı sil')),
        ])],
        bottom: const TabBar(tabs: [Tab(text: 'Durum'), Tab(text: 'Harcamalar'), Tab(text: 'Gelirler')]),
      ),
      floatingActionButton: EkleDugmesi(projeId: id),
      body: TabBarView(children: [_Durum(p), Hareketler(projeId: id), Hareketler(projeId: id, gelir: true)]),
    )));
  }
}

class _Durum extends StatelessWidget {
  const _Durum(this.p);
  final J p;
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context), g = p['gider_kurus'] as int, kar = p['kar_kurus'] as int, d = Uyg.liste(p['dagilim']);
    return ListView(padding: const EdgeInsets.fromLTRB(16, 16, 16, 110), children: [
      Row(crossAxisAlignment: CrossAxisAlignment.end, spacing: 16, children: [
        Kesit(katlar: katlar(u, p), butce: p['butce_kurus'] as int, en: 130),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, spacing: 8, children: [
          Rakam('Sana şimdiye kadar', tl(g)),
          if (butceYazi(p).isNotEmpty) Text(butceYazi(p), style: TextStyle(color: g > (p['butce_kurus'] as int) ? context.r.error : null)),
          if (p['m2_kurus'] != null) Rakam('1 metrekaresi', tl(p['m2_kurus'] as int)),
        ])),
      ]),
      const SizedBox(height: 18),
      Kart(child: Column(spacing: 14, children: [
        Row(children: [Expanded(child: Rakam('Ödediğin', tl(p['odenen_kurus'] as int))), Expanded(child: Rakam('Borcun', tl(p['borc_kurus'] as int), renk: p['borc_kurus'] == 0 ? null : context.r.error))]),
        Row(children: [Expanded(child: Rakam('Gelirin', tl(p['gelir_kurus'] as int))), Expanded(child: p['gelir_kurus'] == 0 ? const SizedBox() : Rakam(kar < 0 ? 'Zararın' : 'Kârın', tl(kar.abs()), renk: kar < 0 ? context.r.error : context.r.tertiary))]),
      ])),
      const SizedBox(height: 22),
      Text('Para nereye gitti?', style: context.y.titleLarge),
      const SizedBox(height: 10),
      if (d.isEmpty) const Text('Harcama ekledikçe bina burada yükselir.') else Kart(ic: const EdgeInsets.symmetric(vertical: 6), child: Column(children: [
        for (final x in d) Padding(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9), child: Row(spacing: 10, children: [
          Container(width: 14, height: 14, color: renk(u.kategori(x['kategori'] as String)['renk'] as String)),
          Expanded(child: Text(u.kategori(x['kategori'] as String)['ad'] as String)),
          Text('%${((x['tutar_kurus'] as int) * 100 / g).round()}', style: context.y.bodySmall),
          Text(tl(x['tutar_kurus'] as int), style: const TextStyle(fontWeight: FontWeight.w600)),
        ])),
      ])),
    ]);
  }
}

/// Harcama ya da gelir listesi: arama, borç süzgeci, aşağı indikçe devamı gelir.
class Hareketler extends StatefulWidget {
  const Hareketler({super.key, this.projeId, this.gelir = false, this.ara = ''});
  final int? projeId;
  final bool gelir;
  final String ara;
  @override
  State<Hareketler> createState() => _HareketlerState();
}

class _HareketlerState extends State<Hareketler> with AutomaticKeepAliveClientMixin {
  late final ara = TextEditingController(text: widget.ara);
  bool borclu = false, bekle = true;
  int sayfa = 0, istek = 0, adet = 0, gorulen = -1;
  String hata = '';
  List<J> l = [];
  @override
  bool get wantKeepAlive => true;
  String get yol => widget.gelir ? '/gelirler' : '/harcamalar';

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final s = Uyg.of(context).surum;
    if (s != gorulen) {
      gorulen = s;
      al(bastan: true);
    }
  }

  Future<void> al({bool bastan = false}) async {
    final n = ++istek, s = bastan ? 1 : sayfa + 1;
    bekle = true;
    try {
      final c = await Uyg.of(context, dinle: false).api.al(yol, {'sayfa': '$s', if (widget.projeId != null) 'proje_id': '${widget.projeId}', if (ara.text.trim().isNotEmpty) 'ara': ara.text.trim(), if (borclu) 'durum': 'borclu'}) as J;
      if (!mounted || n != istek) return;
      setState(() {
        l = [if (!bastan) ...l, ...Uyg.liste(c['satirlar'])];
        sayfa = s;
        adet = c['adet'] as int;
        hata = '';
        bekle = false;
      });
    } on ApiHata catch (h) {
      if (mounted && n == istek) {
        setState(() {
          hata = h.mesaj;
          bekle = false;
        });
      }
    }
  }

  String ad(Uyg u, J x) => x['aciklama'] != '' ? x['aciklama'] as String : widget.gelir ? u.sec('gelir_turleri').firstWhere((t) => t['id'] == x['tur'])['ad'] as String : u.kategori(x['kategori'] as String)['ad'] as String;

  Future<void> ac(J x) async {
    final u = Uyg.of(context, dinle: false), kalan = x['kalan_kurus'] as int;
    final s = await showModalBottomSheet<String>(context: context, isScrollControlled: true, builder: (c) => SafeArea(child: SingleChildScrollView(padding: const EdgeInsets.fromLTRB(20, 0, 20, 16), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 10, children: [
      Text(ad(u, x), style: c.y.titleLarge),
      Text(tl(x['tutar_kurus'] as int), style: c.y.headlineMedium),
      Text([gun(x['tarih'] as String), x['firma'], if (!widget.gelir && (x['miktar'] as num) > 0) '${sayi(x['miktar'] as num)} ${x['birim']}, birimi ${tl(x['birim_fiyat_kurus'] as int)}'].where((a) => a != '').join(' · ')),
      if (x['notlar'] != '') Text(x['notlar'] as String),
      if (kalan > 0) Text('Kalan ${tl(kalan)} · ${vadeYazi(x['vade'] as String?)}', style: TextStyle(color: c.r.error, fontWeight: FontWeight.w600)),
      const SizedBox(height: 4),
      if (kalan > 0) FilledButton(onPressed: () => Navigator.pop(c, 'ode'), child: Text(widget.gelir ? 'Para aldım' : 'Ödeme yaptım')),
      if (x['belge_id'] != null) OutlinedButton.icon(onPressed: () => Navigator.pop(c, 'fis'), icon: const Icon(Icons.receipt_long_outlined), label: const Text('Fişi gör')),
      OutlinedButton(onPressed: () => Navigator.pop(c, 'duzenle'), child: const Text('Düzenle')),
      TextButton(style: TextButton.styleFrom(foregroundColor: c.r.error), onPressed: () => Navigator.pop(c, 'sil'), child: const Text('Sil')),
    ]))));
    if (s == null || !mounted) return;
    try {
      switch (s) {
        case 'ode':
          await git(context, OdemeFormu(id: x['id'] as int, kalan: kalan, gelir: widget.gelir, ad: ad(u, x)));
        case 'duzenle':
          await git(context, widget.gelir ? GelirFormu(kayit: x) : HarcamaFormu(kayit: x));
        case 'sil':
          await u.api.sil('$yol/${x['id']}');
          await u.degisti('Çöp kutusuna taşındı');
        case 'fis':
          final Uint8List v = await u.api.indir('/belgeler/${x['belge_id']}');
          if (v.length > 2 && v[0] == 0xFF && v[1] == 0xD8) {
            if (mounted) await git(context, FisResmi(v));
          } else {
            final f = File('${(await getTemporaryDirectory()).path}/fatura.${v[0] == 0x25 ? 'pdf' : 'xml'}');
            await f.writeAsBytes(v);
            await SharePlus.instance.share(ShareParams(files: [XFile(f.path)]));
          }
      }
    } on ApiHata catch (h) {
      u.soyle(h.mesaj);
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final u = Uyg.of(context);
    return Column(children: [
      Padding(padding: const EdgeInsets.fromLTRB(16, 12, 16, 8), child: Row(spacing: 10, children: [
        Expanded(child: TextField(controller: ara, maxLength: 60, textInputAction: TextInputAction.search, onChanged: (_) => al(bastan: true), decoration: const InputDecoration(hintText: 'Ara', counterText: '', prefixIcon: Icon(Icons.search)))),
        FilterChip(label: Text(widget.gelir ? 'Alacak' : 'Borç'), selected: borclu, onSelected: (v) {
          borclu = v;
          al(bastan: true);
        }),
      ])),
      Expanded(child: l.isEmpty
          ? Center(child: bekle ? const CircularProgressIndicator() : hata.isNotEmpty ? Bos('Açılamadı', metin: hata, dugme: 'Tekrar dene', yap: () => al(bastan: true)) : Bos(ara.text.isNotEmpty || borclu ? 'Bu aramada kayıt yok' : widget.gelir ? 'Henüz gelir yok' : 'Henüz harcama yok'))
          : ListView.separated(
              padding: const EdgeInsets.only(bottom: 110), itemCount: l.length + (l.length < adet ? 1 : 0), separatorBuilder: (_, _) => const Divider(),
              itemBuilder: (_, i) {
                if (i == l.length) {
                  if (!bekle && hata.isEmpty) WidgetsBinding.instance.addPostFrameCallback((_) => mounted && !bekle ? al() : null);
                  return Padding(padding: const EdgeInsets.all(20), child: Center(child: hata.isEmpty ? const CircularProgressIndicator() : TextButton(onPressed: al, child: const Text('Devamını getir'))));
                }
                final x = l[i], kalan = x['kalan_kurus'] as int;
                return ListTile(
                  tileColor: context.r.surfaceContainer,
                  leading: widget.gelir ? null : Container(width: 8, height: 40, color: renk(u.kategori(x['kategori'] as String)['renk'] as String)), minLeadingWidth: 8,
                  title: Text(ad(u, x), maxLines: 1, overflow: TextOverflow.ellipsis),
                  subtitle: Text([gun(x['tarih'] as String), if (x['firma'] != '') x['firma']].join(' · '), maxLines: 1, overflow: TextOverflow.ellipsis),
                  trailing: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
                    Text(tl(x['tutar_kurus'] as int), style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16)),
                    if (kalan > 0) Text('${tl(kalan)} kaldı', style: TextStyle(color: context.r.error, fontSize: 13.5)),
                  ]),
                  onTap: () => ac(x),
                );
              })),
    ]);
  }
}

class ExcelAktar extends StatefulWidget {
  const ExcelAktar(this.projeId, this.veri, {super.key});
  final int projeId;
  final J veri;
  @override
  State<ExcelAktar> createState() => _ExcelAktarState();
}

class _ExcelAktarState extends State<ExcelAktar> with FormIsi {
  late final l = Uyg.liste(widget.veri['satirlar']);
  final haric = <int>{}, kimlik = yeniKimlik();
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context, dinle: false), s = [for (final x in l) if (!haric.contains(x['satir'])) x];
    return FormSayfa(baslik: "Excel'den aktar", dugme: '${s.length} harcamayı ekle', bekle: bekle, hata: hata, yap: s.isEmpty ? null : () => calis(() async {
      await u.api.ekle('/harcamalar/toplu', {'proje_id': widget.projeId, 'istemci_id': kimlik, 'satirlar': [for (final x in s) {...x}..remove('satir')..remove('tarih_tahmin')]});
      if (context.mounted) Navigator.pop(context);
      await u.degisti('${s.length} harcama eklendi');
    }), cocuk: [
      Text('Toplam ${tl(s.fold(0, (a, x) => a + (x['tutar_kurus'] as int)))}', style: context.y.titleLarge),
      if ((widget.veri['atlanan_sayisi'] as int) > 0) Uyari('${widget.veri['atlanan_sayisi']} satır okunamadığı için alınmadı.'),
      for (final x in l) CheckboxListTile(
        contentPadding: EdgeInsets.zero, controlAffinity: ListTileControlAffinity.leading, value: !haric.contains(x['satir']),
        onChanged: (v) => setState(() => v! ? haric.remove(x['satir']) : haric.add(x['satir'] as int)),
        title: Text('${x['aciklama']}'.isEmpty ? u.kategori(x['kategori'] as String)['ad'] as String : '${x['aciklama']}'),
        subtitle: Text('${gun(x['tarih'] as String)} · ${u.kategori(x['kategori'] as String)['ad']}'), secondary: Text(tl(x['tutar_kurus'] as int)),
      ),
    ]);
  }
}

class Hesap extends StatelessWidget {
  const Hesap({super.key});
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context), b = u.ben;
    if (b == null) return const SizedBox();
    final p = b['plan'] as J;
    Widget satir(IconData i, String a, Widget s) => ListTile(leading: Icon(i), title: Text(a), trailing: const Icon(Icons.chevron_right), onTap: () => git(context, s));
    return ListView(padding: const EdgeInsets.all(16), children: [
      Text(b['ad'] as String, style: context.y.headlineMedium),
      Text(b['eposta'] as String, style: context.y.bodySmall),
      const SizedBox(height: 16),
      if (b['dogrulandi'] != true) const Padding(padding: EdgeInsets.only(bottom: 16), child: _Dogrula()),
      Kart(child: Column(crossAxisAlignment: CrossAxisAlignment.start, spacing: 6, children: [
        Text('${p['ad']} planı', style: context.y.titleLarge),
        if (p['bitis'] != null) Text('${gun(p['bitis'] as String)} tarihine kadar${p['deneme'] == true ? ' ücretsiz deniyorsun. Bitince para alınmaz.' : ' geçerli.'}'),
        Yukleyen<J>(key: ValueKey(u.surum), al: () async => await u.api.al('/belgeler/hak') as J, yap: (h, _) => Text('Bu ay ${h['kalan']} fiş okuma hakkın kaldı.')),
      ])),
      const SizedBox(height: 16),
      Kart(ic: EdgeInsets.zero, child: Column(children: [
        satir(Icons.badge_outlined, 'Bilgilerim', const _Profil()),
        satir(Icons.lock_outline, 'Şifre değiştir', const _Sifre()),
        satir(Icons.devices, 'Giriş yaptığım cihazlar', const _Cihazlar()),
        satir(Icons.delete_outline, 'Çöp kutusu', const Cop()),
      ])),
      const SizedBox(height: 16),
      OutlinedButton(onPressed: u.cikis, child: const Text('Çıkış yap')),
      TextButton(style: TextButton.styleFrom(foregroundColor: context.r.error), onPressed: () => git(context, const _HesapSil()), child: const Text('Hesabımı sil')),
    ]);
  }
}

class _Dogrula extends StatefulWidget {
  const _Dogrula();
  @override
  State<_Dogrula> createState() => _DogrulaState();
}

class _DogrulaState extends State<_Dogrula> with FormIsi {
  final kod = TextEditingController();
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context, dinle: false);
    return Kart(child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 10, children: [
      Text('E-postanı doğrula', style: context.y.titleLarge),
      const Text('Şifreni unutursan hesabını bu adresle geri alırsın.'),
      Kutu('6 haneli kod', kod, uzun: 6, tur: TextInputType.number, hata: hata.isEmpty ? null : hata),
      FilledButton(onPressed: bekle ? null : () => calis(() async => u.benDegisti(await u.api.ekle('/hesap/dogrula', {'kod': kod.text.trim()}) as J)), child: const Text('Doğrula')),
      TextButton(onPressed: bekle ? null : () => calis(() async {
        await u.api.ekle('/hesap/dogrulama-gonder');
        u.soyle('Kod e-postana gönderildi');
      }), child: const Text('Yeni kod gönder')),
    ]));
  }
}

class _Profil extends StatefulWidget {
  const _Profil();
  @override
  State<_Profil> createState() => _ProfilState();
}

class _ProfilState extends State<_Profil> with FormIsi {
  late final u = Uyg.of(context, dinle: false);
  late final ad = TextEditingController(text: u.ben!['ad'] as String), firma = TextEditingController(text: u.ben!['firma'] as String), tel = TextEditingController(text: u.ben!['telefon'] as String);
  @override
  Widget build(BuildContext context) => FormSayfa(baslik: 'Bilgilerim', dugme: 'Kaydet', bekle: bekle, hata: hata, yap: () => calis(() async {
    u.benDegisti(await u.api.duzelt('/hesap/ben', {'ad': ad.text, 'firma': firma.text, 'telefon': tel.text}) as J);
    if (context.mounted) Navigator.pop(context);
    u.soyle('Bilgilerin kaydedildi');
  }), cocuk: [
    Kutu('Adın soyadın', ad, uzun: 80, hata: alan['ad']),
    Kutu('Firma adın', firma, hata: alan['firma'], ipucu: 'PDF raporda görünür'),
    Kutu('Telefon', tel, uzun: 20, tur: TextInputType.phone, hata: alan['telefon']),
  ]);
}

class _Sifre extends StatefulWidget {
  const _Sifre();
  @override
  State<_Sifre> createState() => _SifreState();
}

class _SifreState extends State<_Sifre> with FormIsi {
  final eski = TextEditingController(), yeni = TextEditingController();
  @override
  Widget build(BuildContext context) => FormSayfa(baslik: 'Şifre değiştir', dugme: 'Şifreyi değiştir', bekle: bekle, hata: hata, yap: () => calis(() async {
    final u = Uyg.of(context, dinle: false);
    await u.api.ekle('/hesap/sifre', {'eski': eski.text, 'yeni': yeni.text});
    if (context.mounted) Navigator.pop(context);
    u.soyle('Şifren değişti, diğer cihazlar çıkış yaptı');
  }), cocuk: [
    Kutu('Şimdiki şifren', eski, uzun: 128, gizli: true, hata: alan['eski']),
    Kutu('Yeni şifren', yeni, uzun: 128, gizli: true, hata: alan['yeni'], ipucu: 'En az 8 karakter, harf ve rakam'),
  ]);
}

class _HesapSil extends StatefulWidget {
  const _HesapSil();
  @override
  State<_HesapSil> createState() => _HesapSilState();
}

class _HesapSilState extends State<_HesapSil> with FormIsi {
  final sifre = TextEditingController();
  @override
  Widget build(BuildContext context) => FormSayfa(baslik: 'Hesabımı sil', dugme: 'Hesabımı kalıcı olarak sil', bekle: bekle, hata: hata, yap: () => calis(() async {
    final u = Uyg.of(context, dinle: false);
    await u.api.ekle('/hesap/sil', {'sifre': sifre.text});
    await u.cikis();
  }), cocuk: [
    const Uyari('Bütün inşaatların, harcamaların, gelirlerin ve fişlerin hemen silinir. Geri alınamaz.', kotu: true),
    Kutu('Onaylamak için şifreni yaz', sifre, uzun: 128, gizli: true, hata: alan['sifre']),
  ]);
}

class _Cihazlar extends StatelessWidget {
  const _Cihazlar();
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context, dinle: false);
    return Scaffold(appBar: AppBar(title: const Text('Giriş yaptığım cihazlar')), body: Yukleyen<List<J>>(al: () async => Uyg.liste(await u.api.al('/hesap/oturumlar')), yap: (l, yenile) => ListView(children: [
      for (final o in l) ListTile(
        title: Text(const {'web': 'Web sitesi', 'mobil': 'Telefon uygulaması', 'masaustu': 'Masaüstü uygulaması'}[o['istemci']] ?? 'Cihaz'),
        subtitle: Text(o['bu'] == true ? 'Bu cihaz' : 'Son kullanım ${gun(o['son_kullanim'] as String)}'),
        trailing: o['bu'] == true ? null : TextButton(child: const Text('Çıkış yaptır'), onPressed: () async {
          try {
            await u.api.sil('/hesap/oturumlar/${o['id']}');
            await yenile();
          } on ApiHata catch (h) {
            u.soyle(h.mesaj);
          }
        }),
      ),
    ])));
  }
}

class Cop extends StatelessWidget {
  const Cop({super.key});
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context, dinle: false);
    return Scaffold(appBar: AppBar(title: const Text('Çöp kutusu')), body: Yukleyen<List<J>>(al: () async => Uyg.liste(await u.api.al('/cop')), yap: (l, yenile) => l.isEmpty
        ? const Center(child: Bos('Çöp kutusu boş', metin: 'Sildiklerin 30 gün burada durur.'))
        : ListView(children: [
            for (final x in l) ListTile(
              title: Text(x['ad'] as String), subtitle: Text('${const {'insaat': 'İnşaat', 'harcama': 'Harcama', 'gelir': 'Gelir'}[x['tur']]}${x['tutar_kurus'] == null ? '' : ' · ${tl(x['tutar_kurus'] as int)}'}'),
              trailing: TextButton(child: const Text('Geri al'), onPressed: () async {
                try {
                  await u.api.ekle('/cop/${x['tur']}/${x['id']}/geri-al');
                  await yenile();
                  await u.degisti('Geri alındı');
                } on ApiHata catch (h) {
                  u.soyle(h.mesaj);
                }
              }),
            ),
          ])));
  }
}
