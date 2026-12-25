import 'package:material_ui/material_ui.dart';

import 'api.dart';
import 'fis.dart';
import 'giris.dart';
import 'parca.dart';
import 'sayfalar.dart';
import 'tema.dart';
import 'uyg.dart';

const _sunucu = String.fromEnvironment('SUNUCU', defaultValue: 'http://10.0.2.2:8000');

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(KacaGeldi(Uyg(Api(_sunucu, TelefonKasasi()))..basla()));
}

class KacaGeldi extends StatelessWidget {
  const KacaGeldi(this.uyg, {super.key});
  final Uyg uyg;
  @override
  Widget build(BuildContext context) => UygKapsami(
    uyg: uyg,
    child: MaterialApp(
      title: 'Kaça Geldi', debugShowCheckedModeBanner: false, navigatorKey: uyg.gezgin, scaffoldMessengerKey: uyg.haberci,
      theme: tema(Brightness.light), darkTheme: tema(Brightness.dark),
      locale: const Locale('tr'), supportedLocales: const [Locale('tr')], localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: const _Kok(),
    ),
  );
}

class _Kok extends StatelessWidget {
  const _Kok();
  @override
  Widget build(BuildContext context) {
    final u = Uyg.of(context);
    if (u.ben == null && u.acildi) return const Giris();
    if (u.ben == null || u.ozet == null) {
      return Scaffold(body: Center(child: u.hata == null ? const CircularProgressIndicator() : Bos('Bağlanamadım', metin: u.hata!.mesaj, dugme: 'Tekrar dene', yap: u.ben == null ? u.basla : u.yukle)));
    }
    return const Govde();
  }
}

class Govde extends StatefulWidget {
  const Govde({super.key});
  @override
  State<Govde> createState() => _GovdeState();
}

class _GovdeState extends State<Govde> {
  int s = 0;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && Uyg.of(context, dinle: false).projeler.isNotEmpty) kayipFis(context);
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(bottom: false, child: IndexedStack(index: s, children: const [Genel(), Odemeler(), Hesap()])),
    floatingActionButton: s == 2 || Uyg.of(context).projeler.isEmpty ? null : const EkleDugmesi(),
    bottomNavigationBar: NavigationBar(selectedIndex: s, onDestinationSelected: (i) => setState(() => s = i), destinations: const [
      NavigationDestination(icon: Icon(Icons.apartment), label: 'İnşaatlar'),
      NavigationDestination(icon: Icon(Icons.event_note), label: 'Ödemeler'),
      NavigationDestination(icon: Icon(Icons.person_outline), label: 'Hesabım'),
    ]),
  );
}
