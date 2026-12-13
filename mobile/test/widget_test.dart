import 'package:flutter_test/flutter_test.dart';
import 'package:disney_navigator/main.dart';

void main() {
  testWidgets('Disney Navigator opens', (tester) async {
    await tester.pumpWidget(const DisneyNavigatorApp());

    expect(
      find.text('Disney Navigator'),
      findsOneWidget,
    );
  });
}