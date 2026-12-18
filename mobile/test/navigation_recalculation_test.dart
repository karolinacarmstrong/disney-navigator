import 'package:disney_navigator/navigation_recalculation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:latlong2/latlong.dart';

void main() {
  final now = DateTime.utc(2026, 12, 15, 18);
  const origin = LatLng(28.417, -81.581);
  const moved = LatLng(28.4173, -81.581);

  RecalculationDecision decide({
    bool active = true,
    bool busy = false,
    LatLng position = moved,
    LatLng? previous = origin,
    double accuracy = 10,
    int age = 0,
    int? secondsSinceRequest = 15,
  }) => NavigationRecalculationPolicy.evaluate(
    active: active,
    inFlight: busy,
    position: position,
    accuracy: accuracy,
    timestamp: now.subtract(Duration(seconds: age)),
    now: now,
    lastRouteOrigin: previous,
    lastRequestAt: secondsSinceRequest == null
        ? null
        : now.subtract(Duration(seconds: secondsSinceRequest)),
  );

  test('inactive session never requests', () {
    expect(decide(active: false), RecalculationDecision.inactive);
  });
  test('imprecise GPS is rejected', () {
    expect(decide(accuracy: 25.01), RecalculationDecision.invalidPosition);
  });
  test('stale and future GPS are rejected', () {
    expect(decide(age: 121), RecalculationDecision.invalidPosition);
    expect(decide(age: -6), RecalculationDecision.invalidPosition);
  });
  test('invalid coordinates are rejected', () {
    expect(
      decide(position: const LatLng(91, 0)),
      RecalculationDecision.invalidPosition,
    );
  });
  test('pending request prevents another', () {
    expect(decide(busy: true), RecalculationDecision.busy);
  });
  test('cooldown applies even after failure without a route', () {
    expect(
      decide(previous: null, secondsSinceRequest: 14),
      RecalculationDecision.cooldown,
    );
  });
  test('stationary and small movement do not recalculate', () {
    expect(decide(position: origin), RecalculationDecision.stationary);
    expect(
      decide(position: const LatLng(28.4171, -81.581)),
      RecalculationDecision.stationary,
    );
  });
  test('movement after cooldown requests a route', () {
    expect(decide(accuracy: 25), RecalculationDecision.request);
  });
  test('first valid position can request immediately', () {
    expect(
      decide(previous: null, secondsSinceRequest: null),
      RecalculationDecision.request,
    );
  });
}
