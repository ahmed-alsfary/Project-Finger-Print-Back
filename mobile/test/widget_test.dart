import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_mobile/main.dart';

void main() {
  testWidgets('App boots', (tester) async {
    await tester.pumpWidget(const AttendanceApp());
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.byType(AttendanceApp), findsOneWidget);
  });
}
