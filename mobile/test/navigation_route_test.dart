import 'package:disney_navigator/navigation_route.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> fixture() => {
  'status': 'available',
  'park': 'AK',
  'attraction': 'Example',
  'origin': [28.35, -81.59],
  'destination': [28.351, -81.59],
  'path_coordinates': [
    [28.35001, -81.59],
    [28.35099, -81.59],
  ],
  'network_distance_m': 109,
  'estimated_distance_m': 111,
  'origin_offset_m': 1,
  'destination_offset_m': 1,
  'estimated_minutes': 1.54,
  'quality': 'osm_candidate',
  'access_verified': false,
};

void main() {
  test('Parses route and preserves coordinate order and offsets', () {
    final route = NavigationRoute.fromJson(fixture());
    expect(route.available, isTrue);
    expect(route.path.first.latitude, 28.35001);
    expect(route.path.first.longitude, -81.59);
    expect(route.origin!.latitude, 28.35);
    expect(route.estimatedDistanceM, 111);
    expect(route.networkDistanceM, 109);
    expect(route.originOffsetM, 1);
    expect(route.destinationOffsetM, 1);
    expect(route.estimatedMinutes, 1.54);
    expect(route.accessVerified, isFalse);
    expect(() => route.path.clear(), throwsUnsupportedError);
  });
  test('Unavailable responses have no invented geometry', () {
    for (final reason in [
      'origin_outside_routable_area',
      'entrance_unavailable',
      'network_route_unavailable',
    ]) {
      final route = NavigationRoute.fromJson({
        'status': 'unavailable',
        'reason': reason,
      });
      expect(route.available, isFalse);
      expect(route.reason, reason);
      expect(route.path, isEmpty);
      expect(route.estimatedMinutes, isNull);
    }
  });
  test('Accepts a single point for a coincident route', () {
    final route = NavigationRoute.fromJson(
      fixture()
        ..['path_coordinates'] = [
          [28.35, -81.59],
        ],
    );
    expect(route.path.length, 1);
  });
  test('Rejects invalid coordinates and missing geometry', () {
    for (final value in [
      null,
      [],
      [
        [91, 0],
      ],
      [
        [0, double.nan],
      ],
      [
        [0],
      ],
      [
        ['28', 0],
      ],
    ]) {
      expect(
        () => NavigationRoute.fromJson(fixture()..['path_coordinates'] = value),
        throwsFormatException,
      );
    }
  });
  test('Rejects malformed status and metadata', () {
    for (final change in <Map<String, dynamic>>[
      {'status': 'unknown'},
      {'status': 'unavailable'},
      {'park': 'XX'},
      {'estimated_minutes': -1},
      {'estimated_distance_m': 1},
      {'access_verified': 'false'},
      {'network_distance_m': double.infinity},
    ]) {
      expect(
        () => NavigationRoute.fromJson({...fixture(), ...change}),
        throwsFormatException,
      );
    }
  });
}
