import 'package:material_ui/material_ui.dart';

import 'api.dart';

/// Uygulamanın ortak durumu: kim giriş yaptı, inşaatlar, firmalar.
class Uyg extends ChangeNotifier {
  Uyg(this.api) {
    api.kapandi = () {
      if (ben == null) return;
      ben = null;
      gezgin.currentState?.popUntil((r) => r.isFirst);
      notifyListeners();
    };
  }
  final Api api;
  final gezgin = GlobalKey<NavigatorState>();
  final haberci = GlobalKey<ScaffoldMessengerState>();
  J? ben;
  J sabit = const {};
  J? ozet;
  List<J> firmalar = const [];
  ApiHata? hata;
  bool acildi = false;

  /// Kayıt değiştikçe artar; açık sayfalar bunu izleyip tazelenir.
  int surum = 0;

  List<J> get projeler => liste(ozet?['projeler']);
  List<J> sec(String ad) => liste(sabit[ad]);
  J kategori(String id) => sec('kategoriler').firstWhere((k) => k['id'] == id, orElse: () => {'id': id, 'ad': 'Diğer', 'renk': '#7A8791'});
  static List<J> liste(dynamic l) => [for (final x in (l as List? ?? const [])) x as J];

  Future<void> basla() async {
    hata = null;
    notifyListeners();
    try {
      if (sabit.isEmpty) sabit = await api.al('/sabitler') as J;
      ben = await api.yenile();
      acildi = true;
      if (ben != null) await yukle();
    } on ApiHata catch (h) {
      hata = h;
    }
    notifyListeners();
  }

  Future<void> girdi(J kullanici) async {
    ben = kullanici;
    ozet = null;
    notifyListeners();
    await yukle();
  }

  Future<void> yukle() async {
    try {
      final c = await Future.wait([api.al('/ozet'), api.al('/firmalar')]);
      ozet = c[0] as J;
      firmalar = liste(c[1]);
      hata = null;
      surum++;
    } on ApiHata catch (h) {
      hata = h;
      if (ozet != null) soyle(h.mesaj);
    }
    notifyListeners();
  }

  void benDegisti(J k) {
    ben = k;
    notifyListeners();
  }

  Future<void> degisti(String mesaj) {
    soyle(mesaj);
    return yukle();
  }

  void soyle(String m) => haberci.currentState
    ?..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(m)));

  Future<void> cikis() async {
    await api.cikis();
    ben = ozet = null;
    gezgin.currentState?.popUntil((r) => r.isFirst);
    notifyListeners();
  }

  static Uyg of(BuildContext c, {bool dinle = true}) =>
      (dinle ? c.dependOnInheritedWidgetOfExactType<UygKapsami>() : c.getInheritedWidgetOfExactType<UygKapsami>())!.notifier!;
}

class UygKapsami extends InheritedNotifier<Uyg> {
  const UygKapsami({super.key, required Uyg uyg, required super.child}) : super(notifier: uyg);
}
