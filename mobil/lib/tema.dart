import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'bicim.dart';

const murekkep = Color(0xFF16202B), turuncu = Color(0xFFFF5A1F);

ThemeData tema(Brightness b) {
  final koyu = b == Brightness.dark;
  final r = ColorScheme(
    brightness: b,
    primary: turuncu, onPrimary: murekkep,
    secondary: koyu ? const Color(0xFFC9D2DA) : murekkep, onSecondary: koyu ? murekkep : Colors.white,
    secondaryContainer: koyu ? const Color(0xFF2F3A46) : const Color(0xFFFFE3D8), onSecondaryContainer: koyu ? Colors.white : murekkep,
    tertiary: koyu ? const Color(0xFF6FCB95) : const Color(0xFF17693F), onTertiary: koyu ? murekkep : Colors.white,
    error: koyu ? const Color(0xFFFF9187) : const Color(0xFFAB2018), onError: koyu ? murekkep : Colors.white,
    errorContainer: koyu ? const Color(0xFF45211F) : const Color(0xFFF5DEDC), onErrorContainer: koyu ? const Color(0xFFFFC9C4) : const Color(0xFF7D1610),
    surface: koyu ? const Color(0xFF0F161D) : const Color(0xFFE9ECEE), onSurface: koyu ? const Color(0xFFEEF1F3) : murekkep,
    onSurfaceVariant: koyu ? const Color(0xFFA3AEB8) : const Color(0xFF55616B),
    surfaceContainerLow: koyu ? const Color(0xFF1A232C) : Colors.white, surfaceContainer: koyu ? const Color(0xFF1A232C) : Colors.white,
    surfaceContainerHigh: koyu ? const Color(0xFF222D37) : Colors.white, surfaceContainerHighest: koyu ? const Color(0xFF2A3641) : const Color(0xFFF1F3F5),
    outline: koyu ? const Color(0xFF6C7883) : const Color(0xFF7D8992), outlineVariant: koyu ? const Color(0xFF33404B) : const Color(0xFFD3D9DE),
  );
  final sekil = RoundedRectangleBorder(borderRadius: BorderRadius.circular(8));
  const kalin = TextStyle(fontFamily: 'Barlow', fontWeight: FontWeight.w600, fontSize: 16.5);
  OutlineInputBorder kenar(Color c, [double w = 1]) => OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: c, width: w));
  final t = ThemeData(colorScheme: r, fontFamily: 'Barlow', scaffoldBackgroundColor: r.surface);
  TextStyle dar(double n) => TextStyle(fontFamily: 'BarlowCondensed', fontWeight: FontWeight.w600, fontSize: n, height: 1.1, color: r.onSurface);
  return t.copyWith(
    textTheme: t.textTheme.copyWith(
      displaySmall: dar(44), headlineMedium: dar(32), titleLarge: dar(23), titleMedium: dar(21),
      bodyLarge: t.textTheme.bodyLarge!.copyWith(fontSize: 16.5), bodyMedium: t.textTheme.bodyMedium!.copyWith(fontSize: 16, color: r.onSurface),
      bodySmall: t.textTheme.bodySmall!.copyWith(fontSize: 14, color: r.onSurfaceVariant),
    ),
    appBarTheme: AppBarTheme(backgroundColor: r.surface, foregroundColor: r.onSurface, elevation: 0, scrolledUnderElevation: 0, titleTextStyle: dar(25),
        systemOverlayStyle: koyu ? SystemUiOverlayStyle.light : SystemUiOverlayStyle.dark),
    filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(minimumSize: const Size(64, 52), shape: sekil, textStyle: kalin)),
    outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(minimumSize: const Size(64, 52), shape: sekil, textStyle: kalin, foregroundColor: r.onSurface, backgroundColor: r.surfaceContainer, side: BorderSide(color: r.outlineVariant))),
    textButtonTheme: TextButtonThemeData(style: TextButton.styleFrom(minimumSize: const Size(48, 48), textStyle: kalin, foregroundColor: koyu ? const Color(0xFFFF9A73) : const Color(0xFFB93A0A))),
    inputDecorationTheme: InputDecorationThemeData(
      filled: true, fillColor: r.surfaceContainer, contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 15),
      enabledBorder: kenar(r.outline), focusedBorder: kenar(turuncu, 2), errorBorder: kenar(r.error), focusedErrorBorder: kenar(r.error, 2), border: kenar(r.outline),
      helperStyle: TextStyle(fontSize: 14, color: r.onSurfaceVariant), errorStyle: TextStyle(fontSize: 14, color: r.error), errorMaxLines: 3, helperMaxLines: 3,
    ),
    chipTheme: ChipThemeData(
      showCheckmark: false, shape: sekil, side: BorderSide(color: r.outlineVariant), backgroundColor: r.surfaceContainer, selectedColor: r.secondary,
      labelStyle: TextStyle(fontFamily: 'Barlow', fontWeight: FontWeight.w600, fontSize: 15.5, color: WidgetStateColor.resolveWith((s) => s.contains(WidgetState.selected) ? r.onSecondary : r.onSurface)),
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
    ),
    snackBarTheme: SnackBarThemeData(behavior: SnackBarBehavior.floating, backgroundColor: murekkep, shape: sekil, contentTextStyle: const TextStyle(fontFamily: 'Barlow', fontSize: 16, color: Colors.white)),
    dialogTheme: DialogThemeData(backgroundColor: r.surfaceContainerHigh, shape: sekil, titleTextStyle: dar(24)),
    bottomSheetTheme: BottomSheetThemeData(backgroundColor: r.surface, showDragHandle: true),
    navigationBarTheme: NavigationBarThemeData(backgroundColor: r.surfaceContainer, indicatorColor: r.secondaryContainer, height: 68,
        labelTextStyle: WidgetStatePropertyAll(TextStyle(fontFamily: 'Barlow', fontWeight: FontWeight.w600, fontSize: 13.5, color: r.onSurface))),
    tabBarTheme: TabBarThemeData(labelColor: r.onSurface, unselectedLabelColor: r.onSurfaceVariant, indicatorColor: turuncu, dividerColor: r.outlineVariant,
        labelStyle: kalin, unselectedLabelStyle: const TextStyle(fontFamily: 'Barlow', fontSize: 16.5)),
    dividerTheme: DividerThemeData(color: r.outlineVariant, space: 1, thickness: 1),
    progressIndicatorTheme: const ProgressIndicatorThemeData(color: turuncu),
  );
}

extension Kisa on BuildContext {
  ColorScheme get r => Theme.of(this).colorScheme;
  TextTheme get y => Theme.of(this).textTheme;
}

Color renk(String h) => Color(int.parse('FF${h.substring(1)}', radix: 16));

class Kart extends StatelessWidget {
  const Kart({super.key, required this.child, this.tikla, this.ic = const EdgeInsets.all(18)});
  final Widget child;
  final VoidCallback? tikla;
  final EdgeInsets ic;
  @override
  Widget build(BuildContext context) => Material(
    color: context.r.surfaceContainer, borderRadius: BorderRadius.circular(10), clipBehavior: Clip.antiAlias,
    child: InkWell(onTap: tikla, child: Padding(padding: ic, child: child)),
  );
}

class Rakam extends StatelessWidget {
  const Rakam(this.ad, this.deger, {super.key, this.renk});
  final String ad, deger;
  final Color? renk;
  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Text(ad, style: context.y.bodySmall),
    FittedBox(fit: BoxFit.scaleDown, child: Text(deger, style: context.y.titleLarge!.copyWith(color: renk))),
  ]);
}

class Uyari extends StatelessWidget {
  const Uyari(this.metin, {super.key, this.kotu = false});
  final String metin;
  final bool kotu;
  @override
  Widget build(BuildContext context) {
    final koyu = context.r.brightness == Brightness.dark;
    return Semantics(liveRegion: true, child: Container(
      width: double.infinity, padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: kotu ? context.r.errorContainer : (koyu ? const Color(0xFF3D3318) : const Color(0xFFFFF0CC)), borderRadius: BorderRadius.circular(8)),
      child: Text(metin, style: TextStyle(color: kotu ? context.r.onErrorContainer : (koyu ? const Color(0xFFFFE4A3) : const Color(0xFF5E4300)))),
    ));
  }
}

/// Bina kesiti: her kat bir harcama kalemi, kesikli çizgi bütçe.
class Kesit extends StatelessWidget {
  const Kesit({super.key, required this.katlar, required this.butce, this.en = 120});
  final List<(String, Color, int)> katlar;
  final int butce;
  final double en;
  @override
  Widget build(BuildContext context) {
    final t = katlar.fold(0, (a, k) => a + k.$3);
    return Semantics(
      label: 'Harcama ${tl(t)}${butce > 0 ? ', bütçe ${tl(butce)}' : ''}',
      child: CustomPaint(size: Size(en, en * 1.25), painter: _KesitRessami(katlar, butce, t, context.r)),
    );
  }
}

class _KesitRessami extends CustomPainter {
  _KesitRessami(this.katlar, this.butce, this.toplam, this.r);
  final List<(String, Color, int)> katlar;
  final int butce, toplam;
  final ColorScheme r;
  @override
  void paint(Canvas c, Size s) {
    c.scale(s.width / 200);
    final tepe = [toplam, butce, 1].reduce((a, b) => a > b ? a : b);
    final olcek = 212 * (butce > 0 ? 1.0 : .82);
    var y = 232.0;
    for (final (_, renk, tutar) in katlar) {
      final h = tutar / tepe * olcek;
      y -= h;
      c.drawRect(Rect.fromLTWH(28, y, 144, h > 2.3 ? h - 1.5 : .8), Paint()..color = renk);
      if (h >= 20) {
        final ph = h * .52 < 22 ? h * .52 : 22.0;
        for (var p = 0; p < 4; p++) {
          c.drawRect(Rect.fromLTWH(43 + p * 32, y + h / 2 - ph / 2, 18, ph), Paint()..color = const Color(0x48FFFFFF));
        }
      }
    }
    if (butce > 0) {
      final by = 232 - butce / tepe * olcek;
      final f = Paint()
        ..color = toplam > butce ? r.error : r.onSurfaceVariant
        ..strokeWidth = 2;
      void kesik(Offset a, Offset b) {
        final u = (b - a).distance, yon = (b - a) / (u == 0 ? 1 : u);
        for (var d = 0.0; d < u; d += 12) {
          c.drawLine(a + yon * d, a + yon * (d + 7 < u ? d + 7 : u), f);
        }
      }
      kesik(const Offset(19, 232), Offset(19, by));
      kesik(Offset(19, by), Offset(181, by));
      kesik(Offset(181, by), const Offset(181, 232));
    }
    c.drawLine(const Offset(6, 234), const Offset(194, 234), Paint()..color = r.onSurface..strokeWidth = 4);
    for (var x = 14.0; x < 165; x += 30) {
      c.drawLine(Offset(x + 12, 237), Offset(x + 3, 246), Paint()..color = r.onSurface.withValues(alpha: .5)..strokeWidth = 1.5);
    }
  }

  @override
  bool shouldRepaint(_KesitRessami o) => o.katlar != katlar || o.butce != butce || o.r != r;
}
