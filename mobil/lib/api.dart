import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

typedef J = Map<String, dynamic>;

class ApiHata implements Exception {
  ApiHata(this.durum, this.mesaj, [this.kod = '', this.alanlar = const {}]);
  final int durum;
  final String mesaj, kod;
  final Map<String, String> alanlar;
  @override
  String toString() => mesaj;
}

/// Oturum anahtarı telefonun şifreli kasasında durur.
abstract class Kasa {
  Future<String?> oku(String ad);
  Future<void> yaz(String ad, String? deger);
}

class TelefonKasasi implements Kasa {
  static const _k = FlutterSecureStorage(iOptions: IOSOptions(accessibility: KeychainAccessibility.first_unlock_this_device));
  @override
  Future<String?> oku(String ad) => _k.read(key: ad);
  @override
  Future<void> yaz(String ad, String? deger) => deger == null ? _k.delete(key: ad) : _k.write(key: ad, value: deger);
}

/// Tekrar gönderilen kaydın ikinci kez yazılmasını önleyen kimlik.
String yeniKimlik() {
  final r = Random.secure();
  return List.generate(24, (_) => r.nextInt(16).toRadixString(16)).join();
}

class Api {
  Api(this.adres, this.kasa, {http.Client? istemci, this.kapandi}) : _http = istemci ?? http.Client() {
    final u = Uri.parse(adres);
    if (u.scheme != 'https' && !const ['localhost', '127.0.0.1', '10.0.2.2'].contains(u.host)) {
      throw ArgumentError('Sunucu adresi https ile başlamalı.');
    }
  }
  final String adres;
  final Kasa kasa;
  final http.Client _http;
  void Function()? kapandi;
  String? _erisim;
  Future<J?>? _yenileniyor;

  Uri _uri(String yol, [Map<String, String>? q]) => Uri.parse('$adres/api$yol').replace(queryParameters: q == null || q.isEmpty ? null : q);

  Future<http.Response> _gonder(http.BaseRequest Function() yap, Duration sure) async {
    final r = yap();
    r.headers['X-Istemci'] = 'mobil';
    if (_erisim != null) r.headers['Authorization'] = 'Bearer $_erisim';
    try {
      return await http.Response.fromStream(await _http.send(r).timeout(sure)).timeout(sure);
    } on Exception {
      throw ApiHata(0, 'İnternete ulaşılamadı. Bağlantını kontrol et.', 'baglanti');
    }
  }

  ApiHata _hata(http.Response c) {
    try {
      final j = jsonDecode(utf8.decode(c.bodyBytes)) as J;
      return ApiHata(c.statusCode, j['hata'] as String, j['kod'] as String? ?? '', {for (final e in (j['alanlar'] as Map? ?? {}).entries) '${e.key}': '${e.value}'});
    } catch (_) {
      return ApiHata(c.statusCode, 'Sunucu cevap vermedi. Birazdan tekrar dene.');
    }
  }

  Future<http.Response> _iste(http.BaseRequest Function() yap, {Duration sure = const Duration(seconds: 25)}) async {
    final onceki = _erisim;
    var c = await _gonder(yap, sure);
    if (c.statusCode == 401 && onceki != null) {
      // Aynı anda birkaç istek düşerse oturum bir kez yenilenir.
      if (_erisim != onceki || await yenile() != null) c = await _gonder(yap, sure);
      if (c.statusCode == 401) kapandi?.call();
    }
    if (c.statusCode >= 400) throw _hata(c);
    return c;
  }

  Future<dynamic> _json(String yontem, String yol, {Object? govde, Map<String, String>? q}) async {
    final c = await _iste(() {
      final r = http.Request(yontem, _uri(yol, q));
      if (govde != null) {
        r.headers['Content-Type'] = 'application/json';
        r.body = jsonEncode(govde);
      }
      return r;
    });
    return c.bodyBytes.isEmpty ? null : jsonDecode(utf8.decode(c.bodyBytes));
  }

  Future<dynamic> al(String yol, [Map<String, String>? q]) => _json('GET', yol, q: q);
  Future<dynamic> ekle(String yol, [Object? govde]) => _json('POST', yol, govde: govde ?? const {});
  Future<dynamic> yaz(String yol, Object govde) => _json('PUT', yol, govde: govde);
  Future<dynamic> duzelt(String yol, Object govde) => _json('PATCH', yol, govde: govde);
  Future<void> sil(String yol) => _json('DELETE', yol);
  Future<Uint8List> indir(String yol) async => (await _iste(() => http.Request('GET', _uri(yol)))).bodyBytes;

  /// Dosya yükler. Fiş okuma uzun sürebildiği için bekleme süresi geniştir.
  Future<dynamic> yukle(String yol, Uint8List veri, String ad) async {
    final c = await _iste(() => http.MultipartRequest('POST', _uri(yol))..files.add(http.MultipartFile.fromBytes('dosya', veri, filename: ad)), sure: const Duration(seconds: 170));
    return jsonDecode(utf8.decode(c.bodyBytes));
  }

  void kapat() => _http.close();

  // --- Oturum ---
  Future<J> _oturum(J v) async {
    _erisim = v['erisim'] as String;
    final y = v['yenileme'] as String?;
    if (y != null) await kasa.yaz('yenileme', y);
    return v['kullanici'] as J;
  }

  Future<J> oturumAc(String yol, J govde) async => _oturum(await ekle(yol, govde) as J);

  /// Kayıtlı oturumu açar. Oturum yoksa null döner; internet yoksa hata verir.
  Future<J?> yenile() => _yenileniyor ??= _yenile().whenComplete(() => _yenileniyor = null);
  Future<J?> _yenile() async {
    final a = await kasa.oku('yenileme');
    if (a == null) return null;
    final c = await _gonder(
      () => http.Request('POST', _uri('/hesap/yenile'))
        ..headers['Content-Type'] = 'application/json'
        ..body = jsonEncode({'yenileme': a}),
      const Duration(seconds: 25),
    );
    if (c.statusCode == 401) {
      _erisim = null;
      await kasa.yaz('yenileme', null);
      return null;
    }
    if (c.statusCode >= 400) throw _hata(c);
    return _oturum(jsonDecode(utf8.decode(c.bodyBytes)) as J);
  }

  Future<void> cikis() async {
    try {
      await ekle('/hesap/cikis');
    } on ApiHata {
      // İnternet yoksa da bu telefonda çıkış yapılır.
    }
    _erisim = null;
    await kasa.yaz('yenileme', null);
  }
}
