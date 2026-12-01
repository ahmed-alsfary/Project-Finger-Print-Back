import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

class Session {
  static const _tokenKey = 'access_token';
  static const _refreshKey = 'refresh_token';
  static const _deviceKey = 'device_id';
  static const _serverDeviceKey = 'server_device_id';
  static const _localeKey = 'locale_code';

  static Future<SharedPreferences> get _p => SharedPreferences.getInstance();

  static Future<bool> hasToken() async {
    final t = (await _p).getString(_tokenKey);
    return t != null && t.isNotEmpty;
  }

  static Future<String?> accessToken() async => (await _p).getString(_tokenKey);

  static Future<void> saveTokens(String access, String refresh) async {
    final p = await _p;
    await p.setString(_tokenKey, access);
    await p.setString(_refreshKey, refresh);
  }

  static Future<void> clear() async {
    final p = await _p;
    await p.remove(_tokenKey);
    await p.remove(_refreshKey);
  }

  static Future<String> clientDeviceKey() async {
    final p = await _p;
    var id = p.getString(_deviceKey);
    if (id == null || id.isEmpty) {
      id = const Uuid().v4();
      await p.setString(_deviceKey, id);
    }
    return id;
  }

  static Future<String?> serverDeviceId() async => (await _p).getString(_serverDeviceKey);

  static Future<void> saveServerDeviceId(String id) async {
    await (await _p).setString(_serverDeviceKey, id);
  }

  static Future<String> deviceId() async {
    return await serverDeviceId() ?? await clientDeviceKey();
  }

  static Future<String> localeCode() async => (await _p).getString(_localeKey) ?? 'ar';

  static Future<void> setLocaleCode(String code) async {
    await (await _p).setString(_localeKey, code);
  }
}
