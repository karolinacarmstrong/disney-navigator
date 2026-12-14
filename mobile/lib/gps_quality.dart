enum GpsQuality { precise, areaOnly, unusable }

class GpsPolicy {
  static const double preciseAccuracyMeters = 25;
  static const double maximumAccuracyMeters = 50;

  static const Duration maximumAge = Duration(seconds: 120);

  static const Duration futureTolerance = Duration(seconds: 5);

  static GpsQuality evaluate({
    required double latitude,
    required double longitude,
    required double accuracy,
    required DateTime timestamp,
    required DateTime now,
  }) {
    if (!latitude.isFinite ||
        !longitude.isFinite ||
        latitude < -90 ||
        latitude > 90 ||
        longitude < -180 ||
        longitude > 180) {
      return GpsQuality.unusable;
    }

    if (!accuracy.isFinite ||
        accuracy < 0 ||
        accuracy > maximumAccuracyMeters) {
      return GpsQuality.unusable;
    }

    final age = now.difference(timestamp);

    if (age > maximumAge || age < -futureTolerance) {
      return GpsQuality.unusable;
    }

    if (accuracy <= preciseAccuracyMeters) {
      return GpsQuality.precise;
    }

    return GpsQuality.areaOnly;
  }
}
