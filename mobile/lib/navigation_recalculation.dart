import 'package:latlong2/latlong.dart';

import 'gps_quality.dart';

enum RecalculationDecision {
  inactive,
  invalidPosition,
  busy,
  cooldown,
  stationary,
  request,
}

/// Pure decision policy; the caller owns GPS subscriptions and HTTP requests.
class NavigationRecalculationPolicy {
  static const gpsInterval = Duration(seconds: 5);
  static const minimumInterval = Duration(seconds: 15);
  static const minimumMovementMeters = 20.0;

  static RecalculationDecision evaluate({
    required bool active,
    required bool inFlight,
    required LatLng position,
    required double accuracy,
    required DateTime timestamp,
    required DateTime now,
    required LatLng? lastRouteOrigin,
    required DateTime? lastRequestAt,
  }) {
    if (!active) return RecalculationDecision.inactive;
    if (GpsPolicy.evaluate(
          latitude: position.latitude,
          longitude: position.longitude,
          accuracy: accuracy,
          timestamp: timestamp,
          now: now,
        ) !=
        GpsQuality.precise) {
      return RecalculationDecision.invalidPosition;
    }
    if (inFlight) return RecalculationDecision.busy;
    if (lastRequestAt != null &&
        now.difference(lastRequestAt) < minimumInterval) {
      return RecalculationDecision.cooldown;
    }
    if (lastRouteOrigin != null &&
        const Distance(roundResult: false)
                .as(LengthUnit.Meter, lastRouteOrigin, position) <
            minimumMovementMeters) {
      return RecalculationDecision.stationary;
    }
    return RecalculationDecision.request;
  }
}
