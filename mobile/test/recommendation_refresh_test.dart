import 'package:flutter_test/flutter_test.dart';
import 'package:latlong2/latlong.dart';

import '../lib/recommendation_refresh.dart';

void main() {
  final start = DateTime.utc(2026, 12, 17);
  const origin = LatLng(28.42, -81.58);
  const near = LatLng(28.4201, -81.58);
  const far = LatLng(28.4204, -81.58);
  late RecommendationRefreshPolicy policy;
  setUp(() {
    policy = RecommendationRefreshPolicy();
    policy.record(park: 'MK', point: origin, now: start);
  });
  bool check(LatLng point, int seconds, {String park = 'MK'}) =>
      policy.shouldRefresh(
        park: park,
        point: point,
        now: start.add(Duration(seconds: seconds)),
      );
  test('stationary and small movement do not refresh', () {
    expect(check(origin, 600), isFalse);
    expect(check(near, 600), isFalse);
  });
  test('movement waits at least one minute', () {
    expect(check(far, 59), isFalse);
    expect(check(far, 60), isTrue);
  });
  test('park change refreshes immediately', () {
    expect(check(origin, 1, park: 'AK'), isTrue);
  });
  test('successful refresh resets movement baseline', () {
    policy.record(
      park: 'MK',
      point: far,
      now: start.add(const Duration(seconds: 60)),
    );
    expect(check(far, 180), isFalse);
  });
  test('first location refreshes', () {
    expect(
      RecommendationRefreshPolicy().shouldRefresh(
        park: 'MK',
        point: origin,
        now: start,
      ),
      isTrue,
    );
  });
}
