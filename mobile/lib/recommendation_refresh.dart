import 'package:latlong2/latlong.dart';

/// Compare with the last successful ranking, not the last GPS sample.
class RecommendationRefreshPolicy {
  static const minimumInterval = Duration(seconds: 60);
  static const minimumMovementMeters = 30.0;
  String? _park;
  LatLng? _point;
  DateTime? _time;

  bool shouldRefresh({
    required String park,
    required LatLng point,
    required DateTime now,
  }) {
    final previous = _point;
    final time = _time;
    if (_park != park || previous == null || time == null) return true;
    if (now.difference(time) < minimumInterval) return false;
    return const Distance(roundResult: false)
            .as(LengthUnit.Meter, previous, point) >=
        minimumMovementMeters;
  }

  void record({
    required String park,
    required LatLng point,
    required DateTime now,
  }) {
    _park = park;
    _point = point;
    _time = now;
  }
}
