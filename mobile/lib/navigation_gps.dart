import 'package:geolocator/geolocator.dart';

import 'gps_quality.dart';
import 'navigation_recalculation.dart';

/// Cold stream: each listener owns its subscription; cancel when leaving map.
class NavigationGps {
  static Stream<Position> positions() => checkedPositions(
    isEnabled: Geolocator.isLocationServiceEnabled,
    permission: Geolocator.checkPermission,
    source: () => Geolocator.getPositionStream(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 0,
      ),
    ),
  );

  static Stream<Position> checkedPositions({
    required Future<bool> Function() isEnabled,
    required Future<LocationPermission> Function() permission,
    required Stream<Position> Function() source,
  }) async* {
    if (!await isEnabled()) {
      throw const NavigationGpsException('Location services disabled');
    }
    final access = await permission();
    if (access != LocationPermission.always &&
        access != LocationPermission.whileInUse) {
      throw const NavigationGpsException('Location permission required');
    }
    yield* precisePositions(source());
  }

  static Stream<Position> precisePositions(
    Stream<Position> source, {
    DateTime Function()? clock,
  }) async* {
    final now = clock ?? DateTime.now;
    DateTime? lastEmission;
    await for (final position in source) {
      final time = now();
      if (GpsPolicy.evaluate(
            latitude: position.latitude,
            longitude: position.longitude,
            accuracy: position.accuracy,
            timestamp: position.timestamp,
            now: time,
          ) !=
          GpsQuality.precise) {
        continue;
      }
      if (lastEmission != null &&
          time.difference(lastEmission) <
              NavigationRecalculationPolicy.gpsInterval) {
        continue;
      }
      lastEmission = time;
      yield position;
    }
  }
}

class NavigationGpsException implements Exception {
  const NavigationGpsException(this.message);
  final String message;
}
