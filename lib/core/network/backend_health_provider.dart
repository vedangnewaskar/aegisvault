
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'api_providers.dart';

final backendHealthProvider =
    FutureProvider<Map<String, dynamic>>((ref) async {
  final apiClient = ref.watch(apiClientProvider);

  final response = await apiClient.get('/api/health');

  return Map<String, dynamic>.from(response as Map);
});
