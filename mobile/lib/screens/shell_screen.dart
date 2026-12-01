import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../theme/app_theme.dart';
import 'history_screen.dart';
import 'home_screen.dart';
import 'profile_screen.dart';
import 'schedule_screen.dart';

class ShellScreen extends StatefulWidget {
  final S s;
  final VoidCallback onToggleLocale;
  const ShellScreen({super.key, required this.s, required this.onToggleLocale});

  @override
  State<ShellScreen> createState() => _ShellScreenState();
}

class _ShellScreenState extends State<ShellScreen> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final s = widget.s;
    final pages = [
      HomeScreen(s: s),
      HistoryScreen(s: s),
      ScheduleScreen(s: s),
      ProfileScreen(s: s, onToggleLocale: widget.onToggleLocale),
    ];

    return Scaffold(
      body: AnimatedSwitcher(
        duration: const Duration(milliseconds: 220),
        child: KeyedSubtree(key: ValueKey(_index), child: pages[_index]),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.home_outlined),
            selectedIcon: const Icon(Icons.home_rounded, color: AppColors.deepTeal),
            label: s.home,
          ),
          NavigationDestination(
            icon: const Icon(Icons.history_rounded),
            selectedIcon: const Icon(Icons.history_rounded, color: AppColors.deepTeal),
            label: s.history,
          ),
          NavigationDestination(
            icon: const Icon(Icons.calendar_month_outlined),
            selectedIcon: const Icon(Icons.calendar_month_rounded, color: AppColors.deepTeal),
            label: s.schedule,
          ),
          NavigationDestination(
            icon: const Icon(Icons.person_outline_rounded),
            selectedIcon: const Icon(Icons.person_rounded, color: AppColors.deepTeal),
            label: s.profile,
          ),
        ],
      ),
    );
  }
}
