import 'dart:convert';

import 'package:http/http.dart' as http;

import 'location_service.dart';
import 'session.dart';

const apiBase = String.fromEnvironment(
  'API_BASE',
  defaultValue: 'https://finger-rumadi.cmfsa-iq.com/api/v1',
);

class ApiException implements Exception {
  final int status;
  final String message;
  final dynamic body;
  ApiException(this.status, this.message, [this.body]);
  @override
  String toString() => message;
}

class ApiClient {
  Future<Map<String, String>> _headers({
    bool auth = true,
    String? deviceId,
    String? idem,
  }) async {
    final h = <String, String>{'Content-Type': 'application/json', 'Accept': 'application/json'};
    if (auth) {
      final t = await Session.accessToken();
      if (t != null) h['Authorization'] = 'Bearer $t';
    }
    if (deviceId != null) h['X-Device-Id'] = deviceId;
    if (idem != null) h['Idempotency-Key'] = idem;
    return h;
  }

  dynamic _decode(http.Response res) {
    if (res.body.isEmpty) return null;
    try {
      return jsonDecode(res.body);
    } catch (_) {
      return res.body;
    }
  }

  Future<dynamic> _handle(http.Response res) async {
    final body = _decode(res);
    if (res.statusCode >= 200 && res.statusCode < 300) return body;
    String msg = 'Request failed';
    if (body is Map) {
      msg = (body['title'] ?? body['detail'] ?? body['message'] ?? msg).toString();
    }
    throw ApiException(res.statusCode, msg, body);
  }

  Future<Map<String, dynamic>> login(String phone, String password) async {
    final res = await http.post(
      Uri.parse('$apiBase/auth/login'),
      headers: await _headers(auth: false),
      body: jsonEncode({'phone_number': phone.trim(), 'password': password}),
    );
    final body = await _handle(res) as Map<String, dynamic>;
    await Session.saveTokens(body['access_token'], body['refresh_token']);
    return body;
  }

  Future<void> logout() async {
    try {
      await http.post(Uri.parse('$apiBase/auth/logout'), headers: await _headers());
    } catch (_) {}
    await Session.clear();
  }

  Future<String> registerDevice() async {
    final existing = await Session.serverDeviceId();
    final body = <String, dynamic>{
      'model': 'Flutter',
      'os_name': 'Android',
      'app_version': '0.2.0',
    };
    if (existing != null && existing.isNotEmpty) {
      body['device_id'] = existing;
    }
    final res = await http.post(
      Uri.parse('$apiBase/auth/register-device'),
      headers: await _headers(),
      body: jsonEncode(body),
    );
    final data = await _handle(res) as Map<String, dynamic>;
    final serverId = data['id']?.toString();
    if (serverId != null && serverId.isNotEmpty) {
      await Session.saveServerDeviceId(serverId);
      return serverId;
    }
    return await Session.deviceId();
  }

  Future<Map<String, dynamic>> dashboard() async {
    final res = await http.get(
      Uri.parse('$apiBase/attendance/my-dashboard'),
      headers: await _headers(),
    );
    return await _handle(res) as Map<String, dynamic>;
  }

  Future<List<dynamic>> history({String? from, String? to}) async {
    final q = <String, String>{};
    if (from != null) q['from_date'] = from;
    if (to != null) q['to_date'] = to;
    final uri = Uri.parse('$apiBase/attendance/my-history').replace(queryParameters: q.isEmpty ? null : q);
    final res = await http.get(uri, headers: await _headers());
    final body = await _handle(res);
    return body is List ? body : [];
  }

  Future<List<dynamic>> schedule({required String from, required String to}) async {
    final uri = Uri.parse('$apiBase/shifts/my-schedule').replace(queryParameters: {
      'from_date': from,
      'to_date': to,
    });
    final res = await http.get(uri, headers: await _headers());
    final body = await _handle(res);
    return body is List ? body : [];
  }

  Future<List<dynamic>> notifications() async {
    final res = await http.get(Uri.parse('$apiBase/notifications'), headers: await _headers());
    final body = await _handle(res);
    return body is List ? body : [];
  }

  Future<void> markNotificationRead(String id) async {
    final res = await http.post(
      Uri.parse('$apiBase/notifications/$id/read'),
      headers: await _headers(),
    );
    await _handle(res);
  }

  Future<Map<String, dynamic>> punch({
    required bool checkIn,
    PunchLocation? location,
  }) async {
    final deviceId = await registerDevice();
    final loc = location ?? await LocationService().currentForPunch();
    final path = checkIn ? 'check-in' : 'check-out';
    final res = await http.post(
      Uri.parse('$apiBase/attendance/$path'),
      headers: await _headers(
        deviceId: deviceId,
        idem: DateTime.now().millisecondsSinceEpoch.toString(),
      ),
      body: jsonEncode({
        'latitude': loc.latitude,
        'longitude': loc.longitude,
        'gps_accuracy_meters': loc.accuracyMeters,
        'mock_location_suspected': loc.mockSuspected,
      }),
    );
    return await _handle(res) as Map<String, dynamic>;
  }
}
