import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'l10n/strings.dart';
import 'screens/splash_screen.dart';
import 'services/session.dart';
import 'theme/app_theme.dart';

void main() => runApp(const AttendanceApp());

class AttendanceApp extends StatefulWidget {
  const AttendanceApp({super.key});

  @override
  State<AttendanceApp> createState() => _AttendanceAppState();
}

class _AttendanceAppState extends State<AttendanceApp> {
  Locale _locale = const Locale('ar');
  bool _ready = false;

  @override
  void initState() {
    super.initState();
    _restoreLocale();
  }

  Future<void> _restoreLocale() async {
    final code = await Session.localeCode();
    if (!mounted) return;
    setState(() {
      _locale = Locale(code);
      _ready = true;
    });
  }

  Future<void> _toggleLocale() async {
    final next = _locale.languageCode == 'ar' ? 'en' : 'ar';
    await Session.setLocaleCode(next);
    setState(() => _locale = Locale(next));
  }

  @override
  Widget build(BuildContext context) {
    final s = S(_locale.languageCode == 'ar');
    if (!_ready) {
      return MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: AppTheme.light(),
        home: const Scaffold(body: SizedBox.shrink()),
      );
    }

    return MaterialApp(
      title: s.appName,
      debugShowCheckedModeBanner: false,
      locale: _locale,
      supportedLocales: const [Locale('ar'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AppTheme.light(),
      builder: (context, child) {
        return Directionality(
          textDirection: _locale.languageCode == 'ar' ? TextDirection.rtl : TextDirection.ltr,
          child: child ?? const SizedBox.shrink(),
        );
      },
      home: SplashScreen(s: s, onToggleLocale: _toggleLocale),
    );
  }
}
