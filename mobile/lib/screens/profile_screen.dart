import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/session.dart';
import '../theme/app_theme.dart';
import '../widgets/ui.dart';
import 'login_screen.dart';
import 'notifications_screen.dart';

class ProfileScreen extends StatefulWidget {
  final S s;
  final VoidCallback onToggleLocale;
  const ProfileScreen({super.key, required this.s, required this.onToggleLocale});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _api = ApiClient();
  Map<String, dynamic>? _emp;
  String _device = '';
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final dash = await _api.dashboard();
      final device = await Session.deviceId();
      if (!mounted) return;
      setState(() {
        _emp = (dash['employee'] as Map?)?.cast<String, dynamic>();
        _device = device;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loading = false);
    }
  }

  Future<void> _logout() async {
    await _api.logout();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      PageRouteBuilder(
        pageBuilder: (_, __, ___) => LoginScreen(s: widget.s, onToggleLocale: widget.onToggleLocale),
        transitionsBuilder: (_, anim, __, child) => FadeTransition(opacity: anim, child: child),
      ),
      (_) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.s;
    final name = _emp?['full_name']?.toString() ?? '—';
    final code = _emp?['employee_code']?.toString() ?? '—';

    return Scaffold(
      appBar: AppBar(title: Text(s.profile)),
      body: _loading
          ? LoadingView(label: s.loading)
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
              children: [
                SoftPanel(
                  child: Row(
                    children: [
                      Container(
                        width: 64,
                        height: 64,
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(18),
                          gradient: const LinearGradient(
                            colors: [AppColors.tealSoft, AppColors.deepTeal],
                          ),
                        ),
                        alignment: Alignment.center,
                        child: Text(
                          name.isNotEmpty ? name.characters.first : '?',
                          style: GoogleFonts.cairo(fontSize: 28, fontWeight: FontWeight.w800, color: Colors.white),
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(name, style: GoogleFonts.cairo(fontSize: 20, fontWeight: FontWeight.w800)),
                            Text('${s.employeeCode}: $code', style: GoogleFonts.cairo(color: AppColors.slate, fontSize: 13)),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                SoftPanel(
                  padding: EdgeInsets.zero,
                  child: Column(
                    children: [
                      ListTile(
                        leading: const Icon(Icons.notifications_outlined, color: AppColors.deepTeal),
                        title: Text(s.notifications, style: GoogleFonts.cairo(fontWeight: FontWeight.w600)),
                        trailing: const Icon(Icons.chevron_left_rounded),
                        onTap: () {
                          Navigator.of(context).push(
                            MaterialPageRoute(builder: (_) => NotificationsScreen(s: s)),
                          );
                        },
                      ),
                      const Divider(height: 1, color: AppColors.line),
                      ListTile(
                        leading: const Icon(Icons.language_rounded, color: AppColors.deepTeal),
                        title: Text(s.language, style: GoogleFonts.cairo(fontWeight: FontWeight.w600)),
                        trailing: Text(
                          s.ar ? 'العربية' : 'English',
                          style: GoogleFonts.cairo(color: AppColors.slate),
                        ),
                        onTap: widget.onToggleLocale,
                      ),
                      const Divider(height: 1, color: AppColors.line),
                      ListTile(
                        leading: const Icon(Icons.phone_android_rounded, color: AppColors.deepTeal),
                        title: Text(s.device, style: GoogleFonts.cairo(fontWeight: FontWeight.w600)),
                        subtitle: Text(
                          _device.length > 12 ? '${_device.substring(0, 12)}…' : _device,
                          style: GoogleFonts.cairo(fontSize: 12, color: AppColors.slate),
                        ),
                      ),
                      const Divider(height: 1, color: AppColors.line),
                      ListTile(
                        leading: const Icon(Icons.cloud_done_outlined, color: AppColors.success),
                        title: Text(s.connected, style: GoogleFonts.cairo(fontWeight: FontWeight.w600)),
                        subtitle: Text(apiBase, style: GoogleFonts.cairo(fontSize: 11, color: AppColors.slate)),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 20),
                OutlinedButton.icon(
                  onPressed: _logout,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppColors.danger,
                    side: const BorderSide(color: AppColors.danger),
                  ),
                  icon: const Icon(Icons.logout_rounded),
                  label: Text(s.logout),
                ),
              ],
            ),
    );
  }
}
