import 'package:flutter_test/flutter_test.dart';
import 'package:kaca_geldi/api.dart';
import 'package:kaca_geldi/bicim.dart';

class _Kasa implements Kasa {
  @override
  Future<String?> oku(String ad) async => null;
  @override
  Future<void> yaz(String ad, String? d) async {}
}

void main() {
  test('para yazıldığı gibi anlaşılır', () {
    const o = {
      '140 bin': 14000000, '1,5 milyon': 150000000, '140.000,50': 14000050, '12.50': 1250, '1.250': 125000, '0,05': 5, '250 TL': 25000, '₺1.250.000': 125000000,
      '1.25.0': null, 'abc': null, '-5': null, '1,234': null, '': null, '999999999999999': null,
    };
    o.forEach((y, k) => expect(paraOku(y), k, reason: y));
  });
  test('miktar ve yazım', () {
    expect(miktarOku('2,5'), 2.5);
    expect(miktarOku('1.250'), 1250);
    expect(tl(14000050), '140.000,50 TL');
    expect(tl(-125000000, kisa: true), '−1,25 mn TL');
    expect(tl(100000000, kisa: true), '1 mn TL');
    expect(kutuPara(0), '');
    expect(paraOku(kutuPara(123456789)), 123456789);
    expect(sayi(1250.5), '1.250,5');
    expect(sayi(100), '100');
    expect(kucuk('IŞIK İnşaat'), 'ışık inşaat');
  });
  test('verilen para satırlara dağılır', () {
    expect(odemeyiDagit(150, [100, 80]), [100, 50]);
    expect(odemeyiDagit(0, [100, 80]), [0, 0]);
    expect(odemeyiDagit(180, [100, 80]), [100, 80]);
  });
  test('şifresiz sunucu adresi kabul edilmez', () {
    expect(() => Api('http://ornek.com', _Kasa()), throwsArgumentError);
    expect(Api('https://ornek.com', _Kasa()).adres, 'https://ornek.com');
  });
}
