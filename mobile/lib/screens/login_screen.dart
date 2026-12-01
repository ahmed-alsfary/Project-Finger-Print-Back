import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../widgets/ui.dart';
import 'shell_screen.dart';

class LoginScreen extends StatefulWidget {
  final S s;
  final VoidCallback onToggleLocale;
  const LoginScreen({super.key, required this.s, required this.onToggleLocale});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _api = ApiClient();
  bool _loading = false;
  bool _obscure = true;
  String? _error;

  @override
  void dispose() {
    _phone.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _login() async {
    FocusScope.of(context).unfocus();
    if (_phone.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = widget.s.loginHint);
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await _api.login(_phone.text, _password.text);
      if (!mounted) return;
      Navigator.of(context).pushReplacement(
        PageRouteBuilder(
          pageBuilder: (_, __, ___) => ShellScreen(s: widget.s, onToggleLocale: widget.onToggleLocale),
          transitionsBuilder: (_, anim, __, child) => FadeTransition(opacity: anim, child: child),
        ),
      );
    } on ApiException catch (e) {
      setState(() => _error = e.message.isNotEmpty ? e.message : widget.s.loginFailed);
    } catch (_) {
      setState(() => _error = widget.s.connectionError);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.s;
    return Scaffold(
      body: Container(
        width: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xFFE7F3F2), AppColors.mist, Color(0xFFF3EFEA)],
          ),
        ),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 420),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Align(
                      alignment: AlignmentDirectional.topEnd,
                      child: TextButton(
                        onPressed: widget.onToggleLocale,
                        child: Text(s.ar ? 'EN' : 'عربي', style: GoogleFonts.cairo(fontWeight: FontWeight.w700)),
                      ),
                    ),
                    const SizedBox(height: 8),
                    const BrandMark(size: 72),
                    const SizedBox(height: 20),
                    Text(
                      s.appName,
                      textAlign: TextAlign.center,
                      style: GoogleFonts.cairo(fontSize: 30, fontWeight: FontWeight.w800, height: 1.2),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      s.welcomeBack,
                      textAlign: TextAlign.center,
                      style: GoogleFonts.cairo(fontSize: 15, color: AppColors.slate),
                    ),
                    const SizedBox(height: 28),
                    SoftPanel(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            s.loginHint,
                            style: GoogleFonts.cairo(fontSize: 13, color: AppColors.slate),
                          ),
                          const SizedBox(height: 16),
                          TextField(
                            controller: _phone,
                            keyboardType: TextInputType.phone,
                            textInputAction: TextInputAction.next,
                            decoration: InputDecoration(
                              labelText: s.phone,
                              prefixIcon: const Icon(Icons.phone_android_rounded),
                            ),
                          ),
                          const SizedBox(height: 14),
                          TextField(
                            controller: _password,
                            obscureText: _obscure,
                            onSubmitted: (_) => _login(),
                            decoration: InputDecoration(
                              labelText: s.password,
                              prefixIcon: const Icon(Icons.lock_outline_rounded),
                              suffixIcon: IconButton(
                                onPressed: () => setState(() => _obscure = !_obscure),
                                icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                                tooltip: _obscure ? s.showPassword : s.hidePassword,
                              ),
                            ),
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 12),
                            Text(_error!, style: GoogleFonts.cairo(color: AppColors.danger, fontSize: 13)),
                          ],
                          const SizedBox(height: 18),
                          FilledButton(
                            onPressed: _loading ? null : _login,
                            child: _loading
                                ? const SizedBox(
                                    width: 22,
                                    height: 22,
                                    child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.white),
                                  )
                                : Text(s.login),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 24),
                    Text(
                      s.tagline,
                      textAlign: TextAlign.center,
                      style: GoogleFonts.cairo(fontSize: 12, color: AppColors.slate.withValues(alpha: 0.8)),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
