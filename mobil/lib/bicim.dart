/// Para her yerde kuruş (tam sayı) dolaşır. Kurallar web'deki bicim.ts ile aynıdır.
library;

const _aylar = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];

String _binlik(int n) => n.toString().replaceAllMapped(RegExp(r'(\d)(?=(\d{3})+$)'), (m) => '${m[1]}.');

String tl(int kurus, {bool kisa = false}) {
  final eksi = kurus < 0 ? '−' : '', m = kurus.abs();
  if (kisa && m >= 100000000) {
    return '$eksi${(m / 100000000).toStringAsFixed(2).replaceFirst(RegExp(r'\.?0+$'), '').replaceAll('.', ',')} mn TL';
  }
  if (kisa && m >= 10000000) return '$eksi${(m / 100000).round()} bin TL';
  final k = m % 100;
  return '$eksi${_binlik(m ~/ 100)}${k > 0 ? ',${k.toString().padLeft(2, '0')}' : ''} TL';
}

/// Form kutusundaki hâli: 14000050 -> "140.000,50"
String kutuPara(int? kurus) => kurus == null || kurus == 0 ? '' : tl(kurus).replaceAll(' TL', '');

int? _parcala(String yazi, int hane) {
  final s = yazi.toLowerCase().replaceAll(RegExp(r'[\s\u00a0₺]|tl|lira'), '');
  if (s.length > 20) return null;
  BigInt on(int n) => BigInt.from(10).pow(n);
  BigInt? v;
  final c = RegExp(r'^([0-9]+)(?:[.,]([0-9]{1,3}))?(bin|milyon)$').firstMatch(s);
  if (c != null) {
    final k = c[2] ?? '';
    v = BigInt.parse('${c[1]}$k') * BigInt.from(c[3] == 'bin' ? 1000 : 1000000) * on(hane) ~/ on(k.length);
  } else {
    // 140.000,50 | 140000,50 | 140000.50: noktadan sonra 3 hane varsa binliktir.
    final m = RegExp(r'^([0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,([0-9]+))?$').firstMatch(s) ?? RegExp(r'^([0-9]+)\.([0-9]{1,2})$').firstMatch(s);
    final k = m?[2] ?? '';
    if (m == null || k.length > hane) return null;
    v = BigInt.parse(m[1]!.replaceAll('.', '')) * on(hane) + BigInt.parse('0${k.padRight(hane, '0')}');
  }
  return v > on(13) ? null : v.toInt();
}

/// "140 bin", "1,5 milyon", "140.000,50" -> kuruş. Anlaşılmazsa null.
int? paraOku(String s) => _parcala(s, 2);
double? miktarOku(String s) {
  final v = _parcala(s, 3);
  return v == null || v > 1000000000000 ? null : v / 1000;
}

String sayi(num n) {
  final p = n.toStringAsFixed(3).replaceFirst(RegExp(r'\.?0+$'), '').split('.');
  return _binlik(int.parse(p[0])) + (p.length > 1 ? ',${p[1]}' : '');
}

String iso(DateTime d) => '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
DateTime bugun() {
  final d = DateTime.now();
  return DateTime(d.year, d.month, d.day);
}

String gun(String? t) {
  if (t == null || t.isEmpty) return '';
  final d = DateTime.parse(t.substring(0, 10));
  return '${d.day} ${_aylar[d.month - 1]}${d.year == DateTime.now().year ? '' : ' ${d.year}'}';
}

String vadeYazi(String? t) {
  if (t == null) return 'Günü yok';
  final a = DateTime.parse(t), b = bugun();
  final f = DateTime.utc(a.year, a.month, a.day).difference(DateTime.utc(b.year, b.month, b.day)).inDays;
  if (f == 0) return 'Bugün';
  if (f == 1) return 'Yarın';
  if (f < 0) return '${-f} gün geçti';
  return f < 30 ? '$f gün kaldı' : gun(t);
}

String kucuk(String s) => s.replaceAll('İ', 'i').replaceAll('I', 'ı').toLowerCase();

/// Verilen parayı satırlara sırayla dağıtır: önce ilk satırlar tam ödenmiş sayılır.
List<int> odemeyiDagit(int odenen, List<int> tutarlar) {
  var kalan = odenen;
  return [
    for (final t in tutarlar)
      () {
        final p = kalan < t ? kalan : t;
        kalan -= p;
        return p;
      }(),
  ];
}
