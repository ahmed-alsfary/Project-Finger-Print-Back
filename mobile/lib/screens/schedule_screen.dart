import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/ui.dart';

class ScheduleScreen extends StatefulWidget {
  final S s;
  const ScheduleScreen({super.key, required this.s});

  @override
  State<ScheduleScreen> createState() => _ScheduleScreenState();
}

class _ScheduleScreenState extends State<ScheduleScreen> {
  final _api = ApiClient();
  List<dynamic> _rows = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final now = DateTime.now();
      final to = now.add(const Duration(days: 7));
      final rows = await _api.schedule(from: ymd(now), to: ymd(to));
      if (!mounted) return;
      setState(() {
        _rows = rows;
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

  @override
  Widget build(BuildContext context) {
    final s = widget.s;
    return Scaffold(
      appBar: AppBar(
        title: Text(s.schedule),
        actions: [IconButton(onPressed: _load, icon: const Icon(Icons.refresh_rounded))],
      ),
      body: _loading
          ? LoadingView(label: s.loading)
          : RefreshIndicator(
              color: AppColors.deepTeal,
              onRefresh: _load,
              child: _error != null
                  ? ListView(children: [const SizedBox(height: 80), EmptyState(icon: Icons.wifi_off_rounded, title: _error!)])
                  : _rows.isEmpty
                      ? ListView(children: [const SizedBox(height: 80), EmptyState(icon: Icons.event_busy_outlined, title: s.emptySchedule)])
                      : ListView.separated(
                          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                          itemCount: _rows.length + 1,
                          separatorBuilder: (_, __) => const SizedBox(height: 10),
                          itemBuilder: (context, i) {
                            if (i == 0) {
                              return Text(s.weekAhead, style: GoogleFonts.cairo(color: AppColors.slate, fontSize: 13));
                            }
                            final r = (_rows[i - 1] as Map).cast<String, dynamic>();
                            final isToday = r['work_date']?.toString() == ymd(DateTime.now());
                            return SoftPanel(
                              color: isToday ? AppColors.deepTeal.withValues(alpha: 0.06) : null,
                              child: Row(
                                children: [
                                  Container(
                                    width: 4,
                                    height: 48,
                                    decoration: BoxDecoration(
                                      color: isToday ? AppColors.deepTeal : AppColors.line,
                                      borderRadius: BorderRadius.circular(4),
                                    ),
                                  ),
                                  const SizedBox(width: 14),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          fmtShortDate(r['work_date']?.toString(), ar: s.ar),
                                          style: GoogleFonts.cairo(fontWeight: FontWeight.w700, fontSize: 15),
                                        ),
                                        Text(
                                          '${r['shift_name'] ?? r['shift_code'] ?? s.shift}',
                                          style: GoogleFonts.cairo(fontSize: 13, color: AppColors.slate),
                                        ),
                                      ],
                                    ),
                                  ),
                                  Text(
                                    '${fmtTime(r['start_at_utc']?.toString(), ar: s.ar)} – ${fmtTime(r['end_at_utc']?.toString(), ar: s.ar)}',
                                    style: GoogleFonts.cairo(fontWeight: FontWeight.w700, color: AppColors.tealSoft),
                                  ),
                                ],
                              ),
                            );
                          },
                        ),
            ),
    );
  }
}
