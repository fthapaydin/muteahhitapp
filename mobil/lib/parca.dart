import 'package:material_ui/material_ui.dart';

import 'api.dart';
import 'bicim.dart';
import 'tema.dart';

/// Form işini yürütür: bekleme, hata yazısı ve alan hataları.
mixin FormIsi<T extends StatefulWidget> on State<T> {
  bool bekle = false;
  String hata = '';
  Map<String, String> alan = const {};

  Future<void> calis(Future<void> Function() is_) async {
    if (bekle) return;
    FocusScope.of(context).unfocus();
    setState(() {
      bekle = true;
      hata = '';
      alan = const {};
    });
    try {
      await is_();
    } on ApiHata catch (h) {
      if (mounted) {
        setState(() {
          hata = h.mesaj;
          alan = h.alanlar;
        });
      }
    } finally {
      if (mounted) setState(() => bekle = false);
    }
  }
}

ApiHata gecersiz(String alan, String m) => ApiHata(422, m, 'gecersiz', {alan: m});

/// Klavye açılınca da görünen, altta sabit düğmeli form sayfası.
class FormSayfa extends StatelessWidget {
  const FormSayfa({super.key, required this.baslik, required this.dugme, required this.yap, required this.bekle, required this.cocuk, this.hata = ''});
  final String baslik, dugme, hata;
  final VoidCallback? yap;
  final bool bekle;
  final List<Widget> cocuk;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(baslik)),
    body: SafeArea(
      child: Column(children: [
        Expanded(child: SingleChildScrollView(padding: const EdgeInsets.fromLTRB(16, 8, 16, 24), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 16, children: cocuk))),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, spacing: 10, children: [
            if (hata.isNotEmpty) Uyari(hata, kotu: true),
            FilledButton(onPressed: bekle ? null : yap, child: Text(bekle ? 'Bekle...' : dugme)),
          ]),
        ),
      ]),
    ),
  );
}

class Kutu extends StatelessWidget {
  const Kutu(this.ad, this.d, {super.key, this.hata, this.ipucu, this.uzun = 120, this.tur, this.gizli = false, this.satir = 1, this.degisti, this.odak = false, this.son, this.otomatik});
  final String ad;
  final TextEditingController d;
  final String? hata, ipucu, son;
  final int uzun, satir;
  final TextInputType? tur;
  final bool gizli, odak;
  final ValueChanged<String>? degisti;
  final Iterable<String>? otomatik;
  @override
  Widget build(BuildContext context) => TextField(
    controller: d, maxLength: uzun, keyboardType: tur, obscureText: gizli, maxLines: gizli ? 1 : satir, minLines: 1, autofocus: odak,
    enableSuggestions: !gizli, autocorrect: !gizli, autofillHints: otomatik, onChanged: degisti,
    textCapitalization: tur == null && !gizli ? TextCapitalization.sentences : TextCapitalization.none,
    decoration: InputDecoration(labelText: ad, helperText: ipucu, errorText: hata, counterText: '', suffixText: son),
  );
}

const sayiKlavye = TextInputType.numberWithOptions(decimal: true);

/// Para kutusu: "140 bin" yazınca altında 140.000 TL gösterir.
class ParaKutu extends StatelessWidget {
  const ParaKutu(this.ad, this.d, {super.key, this.hata, this.ipucu, this.degisti, this.odak = false});
  final String ad;
  final TextEditingController d;
  final String? hata, ipucu;
  final VoidCallback? degisti;
  final bool odak;
  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: d,
    builder: (_, _) {
      final k = d.text.isEmpty ? null : paraOku(d.text);
      return Kutu(ad, d, uzun: 20, tur: TextInputType.text, odak: odak, hata: hata, son: 'TL', degisti: (_) => degisti?.call(),
          ipucu: d.text.isEmpty ? (ipucu ?? 'Örnek: 140 bin') : k == null ? 'Bunu anlayamadım. Örnek: 140 bin' : d.text == kutuPara(k) ? ' ' : tl(k));
    },
  );
}

/// Dokununca alttan liste açan seçim kutusu.
class Secici extends StatelessWidget {
  const Secici(this.ad, this.deger, this.liste, this.degis, {super.key, this.hata, this.bos});
  final String ad, deger;
  final List<J> liste;
  final ValueChanged<String> degis;
  final String? hata, bos;
  Widget? _benek(J x) => x['renk'] == null ? null : Container(width: 18, height: 18, decoration: BoxDecoration(color: renk(x['renk'] as String), borderRadius: BorderRadius.circular(3)));
  @override
  Widget build(BuildContext context) {
    final sec = liste.where((x) => '${x['id']}' == deger).firstOrNull;
    return Semantics(
      button: true,
      child: InkWell(
        borderRadius: BorderRadius.circular(8),
        onTap: () async {
          FocusScope.of(context).unfocus();
          final v = await showModalBottomSheet<String>(
            context: context, isScrollControlled: true, useSafeArea: true,
            builder: (c) => ConstrainedBox(
              constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(c).height * .75),
              child: ListView(shrinkWrap: true, padding: const EdgeInsets.only(bottom: 20), children: [
                Padding(padding: const EdgeInsets.fromLTRB(20, 0, 20, 8), child: Text(ad, style: c.y.titleLarge)),
                if (bos != null) ListTile(title: Text(bos!), onTap: () => Navigator.pop(c, '')),
                for (final x in liste)
                  ListTile(leading: _benek(x), title: Text('${x['ad']}'), trailing: '${x['id']}' == deger ? const Icon(Icons.check) : null, onTap: () => Navigator.pop(c, '${x['id']}')),
              ]),
            ),
          );
          if (v != null) degis(v);
        },
        child: InputDecorator(
          isEmpty: sec == null && bos == null,
          decoration: InputDecoration(labelText: ad, errorText: hata, suffixIcon: const Icon(Icons.expand_more)),
          child: sec == null ? (bos == null ? null : Text(bos!)) : Row(spacing: 10, children: [?_benek(sec), Expanded(child: Text('${sec['ad']}', overflow: TextOverflow.ellipsis))]),
        ),
      ),
    );
  }
}

class GunKutu extends StatelessWidget {
  const GunKutu(this.ad, this.deger, this.degis, {super.key, this.hata, this.bosOlur = false, this.ileri = false});
  final String ad;
  final String? deger, hata;
  final ValueChanged<String?> degis;
  final bool bosOlur, ileri;
  @override
  Widget build(BuildContext context) => InkWell(
    borderRadius: BorderRadius.circular(8),
    onTap: () async {
      FocusScope.of(context).unfocus();
      final son = DateTime(bugun().year + (ileri ? 10 : 0), ileri ? 12 : bugun().month, ileri ? 31 : bugun().day);
      var ilk = deger == null ? bugun() : DateTime.parse(deger!);
      if (ilk.isAfter(son)) ilk = son;
      final v = await showDatePicker(context: context, initialDate: ilk, firstDate: DateTime(2000), lastDate: son);
      if (v != null) degis(iso(v));
    },
    child: InputDecorator(
      isEmpty: deger == null,
      decoration: InputDecoration(labelText: ad, errorText: hata, helperText: bosOlur ? 'Boş bırakabilirsin' : null,
          suffixIcon: bosOlur && deger != null ? IconButton(tooltip: 'Günü sil', icon: const Icon(Icons.close), onPressed: () => degis(null)) : const Icon(Icons.calendar_today, size: 20)),
      child: deger == null ? null : Text(gun(deger)),
    ),
  );
}

class Cipler extends StatelessWidget {
  const Cipler(this.ad, this.secenek, this.deger, this.degis, {super.key});
  final String ad, deger;
  final Map<String, String> secenek;
  final ValueChanged<String> degis;
  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start, spacing: 8, children: [
    if (ad.isNotEmpty) Text(ad, style: context.y.titleMedium),
    Wrap(spacing: 8, runSpacing: 8, children: [for (final e in secenek.entries) ChoiceChip(label: Text(e.value), selected: deger == e.key, onSelected: (_) => degis(e.key))]),
  ]);
}

Future<bool> onayla(BuildContext context, String baslik, String metin, String dugme, {String vazgec = 'Vazgeç'}) async =>
    await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(title: Text(baslik), content: Text(metin), actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: Text(vazgec)),
        FilledButton(onPressed: () => Navigator.pop(c, true), child: Text(dugme)),
      ]),
    ) ??
    false;

Future<T?> git<T>(BuildContext c, Widget s) => Navigator.push<T>(c, MaterialPageRoute(builder: (_) => s));

class Bos extends StatelessWidget {
  const Bos(this.baslik, {super.key, this.metin, this.dugme, this.yap});
  final String baslik;
  final String? metin, dugme;
  final VoidCallback? yap;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(28),
    child: Column(mainAxisSize: MainAxisSize.min, spacing: 12, children: [
      Text(baslik, style: context.y.titleLarge, textAlign: TextAlign.center),
      if (metin != null) Text(metin!, textAlign: TextAlign.center, style: TextStyle(color: context.r.onSurfaceVariant)),
      if (dugme != null) FilledButton(onPressed: yap, child: Text(dugme!)),
    ]),
  );
}

/// Sunucudan okur; beklerken çark, olmazsa neden ve "Tekrar dene" gösterir.
class Yukleyen<T> extends StatefulWidget {
  const Yukleyen({super.key, required this.al, required this.yap});
  final Future<T> Function() al;
  final Widget Function(T veri, Future<void> Function() yenile) yap;
  @override
  State<Yukleyen<T>> createState() => _YukleyenState<T>();
}

class _YukleyenState<T> extends State<Yukleyen<T>> {
  T? veri;
  String? hata;
  @override
  void initState() {
    super.initState();
    yenile();
  }

  Future<void> yenile() async {
    try {
      final v = await widget.al();
      if (!mounted) return;
      setState(() {
        veri = v;
        hata = null;
      });
    } on ApiHata catch (h) {
      if (mounted) setState(() => hata = h.mesaj);
    }
  }

  @override
  Widget build(BuildContext context) => veri != null
      ? widget.yap(veri as T, yenile)
      : Center(child: hata == null ? const Padding(padding: EdgeInsets.all(40), child: CircularProgressIndicator()) : Bos('Açılamadı', metin: hata, dugme: 'Tekrar dene', yap: yenile));
}
