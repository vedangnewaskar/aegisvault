import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../features/dashboard/dashboard_screen.dart';
import '../features/vault/vault_api.dart';
import '../features/vault/vault_entry_screen.dart';

final appRouter = GoRouter(
  initialLocation: '/',
  routes: [
    GoRoute(path: '/', builder: (context, state) => const VaultEntryScreen()),
    GoRoute(path: '/dashboard', builder: (context, state) => const _VaultDashboard()),
  ],
);

class _VaultDashboard extends ConsumerWidget {
  const _VaultDashboard();
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return ref.watch(vaultSessionProvider)
        ? const DashboardScreen()
        : const VaultEntryScreen();
  }
}
