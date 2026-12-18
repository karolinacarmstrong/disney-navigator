import 'package:flutter_test/flutter_test.dart';
import 'package:disney_navigator/main.dart';

void main() {
  testWidgets('Park Navigator opens', (tester) async {
    await tester.pumpWidget(const DisneyNavigatorApp());

    expect(find.text('Park Navigator'), findsOneWidget);
  });
}
