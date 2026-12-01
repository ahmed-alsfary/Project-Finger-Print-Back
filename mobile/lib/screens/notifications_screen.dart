import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/ui.dart';

class NotificationsScreen extends StatefulWidget {
  final S s;
  const NotificationsScreen({super.key, required this.s});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  final _api = ApiClient();
  List<dynamic> _rows = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final rows = await _api.notifications();
      if (!mounted) return;
      setState(() {
        _rows = rows;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loading = false);
    }
  }

  Future<void> _open(Map<String, dynamic> n) async {
    final id = n['id']?.toString();
    if (id != null && n['is_read'] != true) {
      try {
        await _api.markNotificationRead(id);
        await _load();
      } catch (_) {}
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.s;
    return Scaffold(
      appBar: AppBar(title: Text(s.notifications)),
      body: _loading
          ? LoadingView(label: s.loading)
          : RefreshIndicator(
              color: AppColors.deepTeal,
              onRefresh: _load,
              child: _rows.isEmpty
                  ? ListView(
                      children: [
                        const SizedBox(height: 80),
                        EmptyState(icon: Icons.notifications_none_rounded, title: s.emptyNotifications),
                      ],
                    )
                  : ListView.separated(
                      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                      itemCount: _rows.length,
                      separatorBuilder: (_, __) => const SizedBox(height: 10),
                      itemBuilder: (context, i) {
                        final n = (_rows[i] as Map).cast<String, dynamic>();
                        final title = s.ar
                            ? (n['title_ar'] ?? n['title_en'] ?? '').toString()
                            : (n['title_en'] ?? n['title_ar'] ?? '').toString();
                        final body = s.ar
                            ? (n['body_ar'] ?? n['body_en'] ?? '').toString()
                            : (n['body_en'] ?? n['body_ar'] ?? '').toString();
                        final unread = n['is_read'] != true;
                        return InkWell(
                          onTap: () => _open(n),
                          borderRadius: BorderRadius.circular(20),
                          child: SoftPanel(
                            color: unread ? AppColors.deepTeal.withValues(alpha: 0.05) : null,
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Icon(
                                  unread ? Icons.mark_email_unread_outlined : Icons.mark_email_read_outlined,
                                  color: unread ? AppColors.deepTeal : AppColors.slate,
                                ),
                                const SizedBox(width: 12),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        title.isEmpty ? s.notifications : title,
                                        style: GoogleFonts.cairo(
                                          fontWeight: unread ? FontWeight.w800 : FontWeight.w600,
                                          fontSize: 15,
                                        ),
                                      ),
                                      if (body.isNotEmpty) ...[
                                        const SizedBox(height: 4),
                                        Text(body, style: GoogleFonts.cairo(fontSize: 13, color: AppColors.slate)),
                                      ],
                                      const SizedBox(height: 6),
                                      Text(
                                        fmtDate(n['created_at_utc']?.toString(), ar: s.ar),
                                        style: GoogleFonts.cairo(fontSize: 11, color: AppColors.slate),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}
