import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/ui.dart';

class HistoryScreen extends StatefulWidget {
  final S s;
  const HistoryScreen({super.key, required this.s});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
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
      final from = now.subtract(const Duration(days: 30));
      final rows = await _api.history(from: ymd(from), to: ymd(now));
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
        title: Text(s.history),
        actions: [
          IconButton(onPressed: _load, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      body: _loading
          ? LoadingView(label: s.loading)
          : RefreshIndicator(
              color: AppColors.deepTeal,
              onRefresh: _load,
              child: _error != null
                  ? ListView(
                      children: [
                        const SizedBox(height: 80),
                        EmptyState(icon: Icons.wifi_off_rounded, title: _error!),
                      ],
                    )
                  : _rows.isEmpty
                      ? ListView(
                          children: [
                            const SizedBox(height: 80),
                            EmptyState(icon: Icons.inbox_outlined, title: s.emptyHistory),
                          ],
                        )
                      : ListView.separated(
                          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                          itemCount: _rows.length + 1,
                          separatorBuilder: (_, __) => const SizedBox(height: 10),
                          itemBuilder: (context, i) {
                            if (i == 0) {
                              return Padding(
                                padding: const EdgeInsets.only(bottom: 4, top: 4),
                                child: Text(
                                  s.thisMonth,
                                  style: GoogleFonts.cairo(color: AppColors.slate, fontSize: 13),
                                ),
                              );
                            }
                            final r = (_rows[i - 1] as Map).cast<String, dynamic>();
                            final status = r['status']?.toString();
                            return SoftPanel(
                              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                              child: Row(
                                children: [
                                  Container(
                                    width: 44,
                                    height: 44,
                                    decoration: BoxDecoration(
                                      color: statusColor(status).withValues(alpha: 0.12),
                                      borderRadius: BorderRadius.circular(12),
                                    ),
                                    child: Icon(Icons.event_available_rounded, color: statusColor(status)),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          fmtShortDate(r['work_date']?.toString(), ar: s.ar),
                                          style: GoogleFonts.cairo(fontWeight: FontWeight.w700, fontSize: 15),
                                        ),
                                        const SizedBox(height: 2),
                                        Text(
                                          '${s.checkInAt} ${fmtTime(r['check_in_at_utc']?.toString(), ar: s.ar)}'
                                          '  ·  ${s.checkOutAt} ${fmtTime(r['check_out_at_utc']?.toString(), ar: s.ar)}',
                                          style: GoogleFonts.cairo(fontSize: 12, color: AppColors.slate),
                                        ),
                                      ],
                                    ),
                                  ),
                                  Column(
                                    crossAxisAlignment: CrossAxisAlignment.end,
                                    children: [
                                      StatusChip(label: s.statusLabel(status), color: statusColor(status)),
                                      const SizedBox(height: 6),
                                      Text(
                                        s.formatMinutes(r['worked_minutes'] as int?),
                                        style: GoogleFonts.cairo(fontSize: 12, color: AppColors.slate),
                                      ),
                                    ],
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
