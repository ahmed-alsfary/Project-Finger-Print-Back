import 'dart:async';

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/location_service.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/ui.dart';
import 'notifications_screen.dart';

class HomeScreen extends StatefulWidget {
  final S s;
  const HomeScreen({super.key, required this.s});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _api = ApiClient();
  Map<String, dynamic>? _dash;
  bool _loading = true;
  bool _punching = false;
  String? _error;
  late DateTime _now;
  Timer? _clock;

  @override
  void initState() {
    super.initState();
    _now = DateTime.now();
    _clock = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() => _now = DateTime.now());
    });
    _load();
  }

  @override
  void dispose() {
    _clock?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final d = await _api.dashboard();
      if (!mounted) return;
      setState(() {
        _dash = d;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = widget.s.connectionError;
        _loading = false;
      });
    }
  }

  String _friendlyError(Object e) {
    final s = widget.s;
    if (e is LocationException) {
      switch (e.code) {
        case 'GPS_OFF':
          return s.gpsOff;
        case 'GPS_DENIED':
          return s.gpsDenied;
        case 'GPS_DENIED_FOREVER':
          return s.gpsDeniedForever;
        default:
          return e.message;
      }
    }
    if (e is ApiException) {
      final body = e.body;
      String? code;
      if (body is Map) {
        final detail = body['detail'];
        if (detail is Map) code = detail['code']?.toString();
        code ??= body['code']?.toString();
      }
      switch (code) {
        case 'OUTSIDE_GEOFENCE':
          return s.outsideFence;
        case 'MOCK_LOCATION':
          return s.mockLocation;
        case 'GPS_REQUIRED':
        case 'GPS_INVALID':
        case 'GPS_ACCURACY':
          return s.gpsDenied;
        default:
          return e.message.isNotEmpty ? e.message : s.punchFail;
      }
    }
    return s.punchFail;
  }

  Future<void> _punch(bool checkIn) async {
    setState(() => _punching = true);
    final messenger = ScaffoldMessenger.of(context);
    messenger.showSnackBar(
      SnackBar(content: Text(widget.s.locating), duration: const Duration(seconds: 20)),
    );
    try {
      final loc = await LocationService().currentForPunch();
      await _api.punch(checkIn: checkIn, location: loc);
      if (!mounted) return;
      messenger.hideCurrentSnackBar();
      messenger.showSnackBar(
        SnackBar(content: Text(widget.s.punchOk), backgroundColor: AppColors.success),
      );
      await _load();
    } catch (e) {
      if (!mounted) return;
      messenger.hideCurrentSnackBar();
      messenger.showSnackBar(
        SnackBar(content: Text(_friendlyError(e)), backgroundColor: AppColors.danger),
      );
    } finally {
      if (mounted) setState(() => _punching = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.s;
    final emp = (_dash?['employee'] as Map?)?.cast<String, dynamic>() ?? {};
    final att = (_dash?['attendance'] as Map?)?.cast<String, dynamic>() ?? {};
    final shift = (_dash?['shift'] as Map?)?.cast<String, dynamic>();
    final status = att['status']?.toString();
    final name = emp['full_name']?.toString() ?? '—';
    final code = emp['employee_code']?.toString() ?? '';
    final canCheckIn = status == null || status == 'NotCheckedIn';
    final canCheckOut = status == 'CheckedIn' || status == 'Late';

    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFFE8F4F3), AppColors.mist],
          ),
        ),
        child: SafeArea(
          child: _loading && _dash == null
              ? LoadingView(label: s.loading)
              : RefreshIndicator(
                  color: AppColors.deepTeal,
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  s.greetingForHour(_now.hour),
                                  style: GoogleFonts.cairo(fontSize: 14, color: AppColors.slate),
                                ),
                                Text(
                                  name,
                                  style: GoogleFonts.cairo(
                                    fontSize: 24,
                                    fontWeight: FontWeight.w800,
                                    height: 1.2,
                                  ),
                                ),
                                if (code.isNotEmpty)
                                  Text(
                                    code,
                                    style: GoogleFonts.cairo(fontSize: 13, color: AppColors.tealSoft),
                                  ),
                              ],
                            ),
                          ),
                          IconButton.filledTonal(
                            onPressed: () {
                              Navigator.of(context).push(
                                MaterialPageRoute(builder: (_) => NotificationsScreen(s: s)),
                              );
                            },
                            style: IconButton.styleFrom(backgroundColor: Colors.white),
                            icon: const Icon(Icons.notifications_none_rounded, color: AppColors.ink),
                          ),
                        ],
                      ),
                      if (_error != null) ...[
                        const SizedBox(height: 12),
                        SoftPanel(
                          color: AppColors.danger.withValues(alpha: 0.08),
                          child: Text(_error!, style: GoogleFonts.cairo(color: AppColors.danger)),
                        ),
                      ],
                      const SizedBox(height: 18),
                      SoftPanel(
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 22),
                        child: Column(
                          children: [
                            Text(
                              '${_now.hour.toString().padLeft(2, '0')}:${_now.minute.toString().padLeft(2, '0')}',
                              style: GoogleFonts.cairo(
                                fontSize: 48,
                                fontWeight: FontWeight.w800,
                                height: 1,
                                letterSpacing: 1.5,
                                color: AppColors.ink,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              fmtDate(_now.toIso8601String(), ar: s.ar),
                              style: GoogleFonts.cairo(color: AppColors.slate, fontSize: 13),
                            ),
                            const SizedBox(height: 16),
                            StatusChip(label: s.statusLabel(status), color: statusColor(status)),
                          ],
                        ),
                      ),
                      const SizedBox(height: 14),
                      SoftPanel(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(s.todayStatus, style: GoogleFonts.cairo(fontWeight: FontWeight.w700, fontSize: 15)),
                            const SizedBox(height: 12),
                            Row(
                              children: [
                                Expanded(
                                  child: _TimeBlock(
                                    label: s.checkInAt,
                                    value: fmtTime(att['check_in_at_utc']?.toString(), ar: s.ar),
                                  ),
                                ),
                                Container(width: 1, height: 40, color: AppColors.line),
                                Expanded(
                                  child: _TimeBlock(
                                    label: s.checkOutAt,
                                    value: fmtTime(att['check_out_at_utc']?.toString(), ar: s.ar),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 14),
                            Text(
                              shift == null
                                  ? s.noShift
                                  : '${s.shift}: ${shift['name'] ?? shift['code'] ?? '—'}'
                                      '  ·  ${fmtTime(shift['start_at_utc']?.toString(), ar: s.ar)}'
                                      ' – ${fmtTime(shift['end_at_utc']?.toString(), ar: s.ar)}',
                              style: GoogleFonts.cairo(fontSize: 13, color: AppColors.slate),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 14),
                      Row(
                        children: [
                          MetricTile(
                            label: s.worked,
                            value: s.formatMinutes(att['worked_minutes'] as int?),
                            icon: Icons.schedule_rounded,
                          ),
                          const SizedBox(width: 10),
                          MetricTile(
                            label: s.late,
                            value: s.formatMinutes(att['late_minutes'] as int?),
                            icon: Icons.timelapse_rounded,
                          ),
                        ],
                      ),
                      const SizedBox(height: 22),
                      AnimatedOpacity(
                        opacity: _punching ? 0.7 : 1,
                        duration: const Duration(milliseconds: 200),
                        child: Column(
                          children: [
                            SizedBox(
                              width: double.infinity,
                              height: 60,
                              child: FilledButton(
                                onPressed: (_punching || !canCheckIn) ? null : () => _punch(true),
                                style: FilledButton.styleFrom(
                                  backgroundColor: AppColors.deepTeal,
                                  disabledBackgroundColor: AppColors.deepTeal.withValues(alpha: 0.35),
                                ),
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    const Icon(Icons.login_rounded),
                                    const SizedBox(width: 10),
                                    Text(s.checkIn, style: GoogleFonts.cairo(fontSize: 18, fontWeight: FontWeight.w800)),
                                  ],
                                ),
                              ),
                            ),
                            const SizedBox(height: 12),
                            SizedBox(
                              width: double.infinity,
                              height: 60,
                              child: OutlinedButton(
                                onPressed: (_punching || !canCheckOut) ? null : () => _punch(false),
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: AppColors.copper,
                                  side: BorderSide(
                                    color: canCheckOut ? AppColors.copper : AppColors.line,
                                    width: 1.5,
                                  ),
                                ),
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    const Icon(Icons.logout_rounded),
                                    const SizedBox(width: 10),
                                    Text(s.checkOut, style: GoogleFonts.cairo(fontSize: 18, fontWeight: FontWeight.w800)),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
        ),
      ),
    );
  }
}

class _TimeBlock extends StatelessWidget {
  final String label;
  final String value;
  const _TimeBlock({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppColors.slate)),
        const SizedBox(height: 4),
        Text(value, style: GoogleFonts.cairo(fontSize: 20, fontWeight: FontWeight.w800)),
      ],
    );
  }
}
