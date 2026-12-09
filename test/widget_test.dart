import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:aegisvault/features/vault/vault_api.dart';
import 'package:aegisvault/main.dart';

void main() {
  testWidgets('first launch offers secure vault setup', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          vaultStatusProvider.overrideWith((ref) async => {
                'initialized': false,
                'unlocked': false,
                'recovery_key_confirmed': false,
                'database_initialized': false,
              }),
        ],
        child: const AegisVaultApp(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('AEGISVAULT'), findsOneWidget);
    expect(find.text('Create your vault'), findsOneWidget);
    expect(find.text('Create secure vault'), findsOneWidget);
  });
}
