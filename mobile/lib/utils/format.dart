import 'package:intl/intl.dart';

String fmtTime(String? iso, {bool ar = true}) {
  if (iso == null || iso.isEmpty) return '—';
  try {
    final dt = DateTime.parse(iso).toLocal();
    return DateFormat(ar ? 'h:mm a' : 'HH:mm').format(dt);
  } catch (_) {
    return iso;
  }
}

String fmtDate(String? iso, {bool ar = true}) {
  if (iso == null || iso.isEmpty) return '—';
  try {
    final dt = DateTime.parse(iso).toLocal();
    return DateFormat(ar ? 'EEEE d MMMM' : 'EEE, MMM d', ar ? 'ar' : 'en').format(dt);
  } catch (_) {
    return iso;
  }
}

String fmtShortDate(String? iso, {bool ar = true}) {
  if (iso == null || iso.isEmpty) return '—';
  try {
    final raw = iso.contains('T') ? iso : '${iso}T12:00:00Z';
    final dt = DateTime.parse(raw).toLocal();
    return DateFormat(ar ? 'd/M/yyyy' : 'yyyy-MM-dd').format(dt);
  } catch (_) {
    return iso;
  }
}

String ymd(DateTime d) =>
    '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
