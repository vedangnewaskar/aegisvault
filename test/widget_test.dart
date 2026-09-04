import 'package:flutter_test/flutter_test.dart';
import 'package:aegisvault/main.dart';

void main() {
  testWidgets('AegisVault app loads', (WidgetTester tester) async {
    await tester.pumpWidget(const AegisVaultApp());

    expect(find.text('AegisVault'), findsWidgets);
  });
}