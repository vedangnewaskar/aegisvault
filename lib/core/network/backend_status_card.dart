
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../theme/app_theme.dart';
import 'backend_health_provider.dart';

class BackendStatusCard extends ConsumerWidget {
  const BackendStatusCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final health = ref.watch(backendHealthProvider);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: health.when(
          loading: () => const Row(
            children: [
              SizedBox(
                width: 18,
                height: 18,
                child: CircularProgressIndicator(strokeWidth: 2),
              ),
              SizedBox(width: 12),
              Text('Connecting to backend...'),
            ],
          ),
          error: (error, stack) => Row(
            children: [
              const Icon(
                Icons.error_outline,
                color: AppColors.danger,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  'Backend error: $error',
                  style: const TextStyle(fontSize: 12),
                ),
              ),
            ],
          ),
          data: (data) {
            final status = data['status'] == 'healthy';

            return Row(
              children: [
                Icon(
                  status ? Icons.check_circle : Icons.warning,
                  color: status
                      ? AppColors.success
                      : AppColors.warning,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    status
                        ? 'Backend connected • Version ${data['version'] ?? 'Unknown'}'
                        : 'Backend health check failed',
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}
