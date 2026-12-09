import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/network/api_client.dart';
import '../../core/network/api_providers.dart';

class VaultApi {
  const VaultApi(this._client);

  final ApiClient _client;

  Future<Map<String, dynamic>> status() async =>
      Map<String, dynamic>.from(await _client.get('/api/vault/status') as Map);

  Future<Map<String, dynamic>> initialize(String password) async =>
      Map<String, dynamic>.from(
        await _client.post('/api/vault/initialize', body: {'password': password}) as Map,
      );

  Future<void> confirmRecovery(String key, String confirmation) async {
    await _client.post('/api/vault/confirm-recovery', body: {
      'recovery_key': key,
      'confirmation': confirmation,
    });
  }

  Future<void> completeSetup(String password) async {
    await _client.post('/api/vault/complete-setup', body: {'password': password});
  }

  Future<void> unlock(String password) async {
    await _client.post('/api/vault/unlock', body: {'password': password});
  }

  Future<void> lock() async {
    await _client.post('/api/vault/lock');
  }
}

final vaultApiProvider = Provider<VaultApi>((ref) => VaultApi(ref.watch(apiClientProvider)));
final vaultStatusProvider = FutureProvider<Map<String, dynamic>>((ref) => ref.watch(vaultApiProvider).status());


class VaultSession extends Notifier<bool> {
  @override
  bool build() => false;
  void markUnlocked() => state = true;
  void markLocked() => state = false;
}

final vaultSessionProvider = NotifierProvider<VaultSession, bool>(VaultSession.new);
