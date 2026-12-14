import 'package:flutter_test/flutter_test.dart';

import 'package:disney_navigator/gps_quality.dart';

void main() {
  final now = DateTime.utc(2026, 12, 13, 18);

  GpsQuality evaluate({
    double latitude = 28.417,
    double longitude = -81.581,
    double accuracy = 10,
    int ageSeconds = 0,
  }) {
    return GpsPolicy.evaluate(
      latitude: latitude,
      longitude: longitude,
      accuracy: accuracy,
      timestamp: now.subtract(Duration(seconds: ageSeconds)),
      now: now,
    );
  }

  group('GPS accuracy', () {
    for (final accuracy in [0.0, 10.0, 25.0]) {
      test('$accuracy meters is precise', () {
        expect(evaluate(accuracy: accuracy), GpsQuality.precise);
      });
    }

    for (final accuracy in [25.01, 35.0, 50.0]) {
      test('$accuracy meters allows area only', () {
        expect(evaluate(accuracy: accuracy), GpsQuality.areaOnly);
      });
    }

    for (final accuracy in [50.01, 100.0, -1.0, double.nan, double.infinity]) {
      test('$accuracy meters is unusable', () {
        expect(evaluate(accuracy: accuracy), GpsQuality.unusable);
      });
    }
  });

  group('GPS timestamp', () {
    for (final age in [0, 60, 120, -5]) {
      test('Age $age seconds is accepted', () {
        expect(evaluate(ageSeconds: age), GpsQuality.precise);
      });
    }

    for (final age in [121, 300, -6]) {
      test('Age $age seconds is rejected', () {
        expect(evaluate(ageSeconds: age), GpsQuality.unusable);
      });
    }
  });

  group('GPS coordinates', () {
    for (final latitude in [91.0, -91.0, double.nan, double.infinity]) {
      test('Invalid latitude $latitude', () {
        expect(evaluate(latitude: latitude), GpsQuality.unusable);
      });
    }

    for (final longitude in [181.0, -181.0, double.nan, double.infinity]) {
      test('Invalid longitude $longitude', () {
        expect(evaluate(longitude: longitude), GpsQuality.unusable);
      });
    }
  });
}
