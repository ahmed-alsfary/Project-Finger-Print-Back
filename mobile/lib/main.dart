import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

// Override at build: --dart-define=API_BASE=https://finger-rumadi.cmfsa-iq.com/api/v1
const apiBase = String.fromEnvironment(
  'API_BASE',
  defaultValue: 'https://finger-rumadi.cmfsa-iq.com/api/v1',
);

void main() => runApp(const AttendanceApp());

class AttendanceApp extends StatefulWidget {
  const AttendanceApp({super.key});
  @override
  State<AttendanceApp> createState() => _AttendanceAppState();
}

class _AttendanceAppState extends State<AttendanceApp> {
  Locale locale = const Locale('ar');
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Attendance',
      locale: locale,
      theme: ThemeData(colorSchemeSeed: Colors.teal, useMaterial3: true),
      darkTheme: ThemeData(brightness: Brightness.dark, colorSchemeSeed: Colors.teal, useMaterial3: true),
      home: LoginPage(onLocale: (l) => setState(() => locale = l)),
    );
  }
}

class Api {
  static Future<Map<String, String>> headers({bool auth = true, String? deviceId, String? idem}) async {
    final h = <String, String>{'Content-Type': 'application/json'};
    if (auth) {
      final p = await SharedPreferences.getInstance();
      final t = p.getString('access_token');
      if (t != null) h['Authorization'] = 'Bearer $t';
    }
    if (deviceId != null) h['X-Device-Id'] = deviceId;
    if (idem != null) h['Idempotency-Key'] = idem;
    return h;
  }
}

class LoginPage extends StatefulWidget {
  final void Function(Locale) onLocale;
  const LoginPage({super.key, required this.onLocale});
  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final phone = TextEditingController(text: '+9647700000020');
  final otp = TextEditingController();
  String? challengeId;
  String msg = '';

  Future<void> requestOtp() async {
    final res = await http.post(Uri.parse('$apiBase/auth/login'),
        headers: await Api.headers(auth: false), body: jsonEncode({'phone_number': phone.text}));
    final body = jsonDecode(res.body);
    setState(() {
      challengeId = body['challenge_id'];
      msg = res.statusCode == 200 ? 'OTP sent (check server logs)' : (body['title'] ?? 'Error');
    });
  }

  Future<void> verify() async {
    final res = await http.post(Uri.parse('$apiBase/auth/verify-otp'),
        headers: await Api.headers(auth: false),
        body: jsonEncode({'challenge_id': challengeId, 'otp': otp.text}));
    final body = jsonDecode(res.body);
    if (res.statusCode == 200) {
      final p = await SharedPreferences.getInstance();
      await p.setString('access_token', body['access_token']);
      await p.setString('refresh_token', body['refresh_token']);
      if (!mounted) return;
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const HomePage()));
    } else {
      setState(() => msg = body['title'] ?? 'OTP failed');
    }
  }

  @override
  Widget build(BuildContext context) {
    final rtl = Localizations.maybeLocaleOf(context)?.languageCode == 'ar';
    return Directionality(
      textDirection: rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        body: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
            const Text('تسجيل الحضور', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
            TextField(controller: phone, decoration: const InputDecoration(labelText: 'Phone')),
            if (challengeId != null) TextField(controller: otp, decoration: const InputDecoration(labelText: 'OTP')),
            const SizedBox(height: 12),
            FilledButton(onPressed: challengeId == null ? requestOtp : verify, child: Text(challengeId == null ? 'Send OTP' : 'Verify')),
            TextButton(onPressed: () => widget.onLocale(const Locale('en')), child: const Text('EN')),
            Text(msg),
          ]),
        ),
      ),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  Map<String, dynamic>? dash;
  String deviceId = 'mobile-dev-1';
  String msg = '';

  @override
  void initState() {
    super.initState();
    refresh();
  }

  Future<void> refresh() async {
    final res = await http.get(Uri.parse('$apiBase/attendance/my-dashboard'), headers: await Api.headers());
    if (res.statusCode == 200) setState(() => dash = jsonDecode(res.body));
  }

  Future<void> ensureDevice() async {
    final res = await http.post(Uri.parse('$apiBase/auth/register-device'),
        headers: await Api.headers(),
        body: jsonEncode({'device_id': deviceId, 'model': 'Flutter', 'os_name': 'Android', 'app_version': '0.1.0'}));
    final body = jsonDecode(res.body);
    if (res.statusCode == 200) deviceId = body['id'] ?? deviceId;
  }

  Future<void> punch(bool checkIn) async {
    await ensureDevice();
    final path = checkIn ? 'check-in' : 'check-out';
    final res = await http.post(Uri.parse('$apiBase/attendance/$path'),
        headers: await Api.headers(deviceId: deviceId, idem: DateTime.now().millisecondsSinceEpoch.toString()),
        body: jsonEncode({'latitude': 33.3152, 'longitude': 44.3661, 'gps_accuracy_meters': 10}));
    setState(() => msg = res.body);
    await refresh();
  }

  @override
  Widget build(BuildContext context) {
    final emp = dash?['employee'] ?? {};
    final att = dash?['attendance'] ?? {};
    return Scaffold(
      appBar: AppBar(title: Text(emp['full_name']?.toString() ?? 'Attendance')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(children: [
          Text('${emp['employee_code'] ?? ''} · ${att['status'] ?? '—'}', style: const TextStyle(fontSize: 18)),
          Text('In: ${att['check_in_at_utc'] ?? '-'}'),
          Text('Out: ${att['check_out_at_utc'] ?? '-'}'),
          const Spacer(),
          SizedBox(width: double.infinity, height: 64, child: FilledButton(onPressed: () => punch(true), child: const Text('CHECK IN', style: TextStyle(fontSize: 22)))),
          const SizedBox(height: 12),
          SizedBox(width: double.infinity, height: 64, child: OutlinedButton(onPressed: () => punch(false), child: const Text('CHECK OUT', style: TextStyle(fontSize: 22)))),
          const SizedBox(height: 12),
          Text(msg, maxLines: 3, overflow: TextOverflow.ellipsis),
        ]),
      ),
    );
  }
}
