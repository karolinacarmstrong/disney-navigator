import 'package:latlong2/latlong.dart';

/// A successful HTTP response can still describe an unavailable route.
class NavigationRoute {
  NavigationRoute._({
    this.reason,
    this.park,
    this.attraction,
    this.origin,
    this.destination,
    this.path = const [],
    this.networkDistanceM,
    this.estimatedDistanceM,
    this.originOffsetM,
    this.destinationOffsetM,
    this.estimatedMinutes,
    this.quality,
    this.accessVerified,
  });

  final String? reason, park, attraction, quality;
  final LatLng? origin, destination;
  final List<LatLng> path;
  final double? networkDistanceM,
      estimatedDistanceM,
      originOffsetM,
      destinationOffsetM,
      estimatedMinutes;
  final bool? accessVerified;
  bool get available => reason == null;

  factory NavigationRoute.fromJson(Map<String, dynamic> json) {
    String string(String key) {
      final value = json[key];
      if (value is! String || value.trim().isEmpty) {
        throw FormatException('Invalid $key');
      }
      return value;
    }

    double number(String key) {
      final value = json[key];
      if (value is! num || !value.isFinite || value < 0) {
        throw FormatException('Invalid $key');
      }
      return value.toDouble();
    }

    LatLng point(dynamic value) {
      if (value is! List || value.length != 2) {
        throw const FormatException('Invalid coordinate pair');
      }
      final lat = value[0];
      final lon = value[1];
      if (lat is! num ||
          lon is! num ||
          !lat.isFinite ||
          !lon.isFinite ||
          lat.abs() > 90 ||
          lon.abs() > 180) {
        throw const FormatException('Invalid coordinates');
      }
      return LatLng(lat.toDouble(), lon.toDouble());
    }

    final status = string('status');
    if (status == 'unavailable') {
      return NavigationRoute._(reason: string('reason'));
    }
    if (status != 'available') throw const FormatException('Invalid status');
    final park = string('park');
    if (!const ['AK', 'EPCOT', 'HS', 'MK'].contains(park)) {
      throw const FormatException('Invalid park');
    }
    final coordinates = json['path_coordinates'];
    if (coordinates is! List || coordinates.isEmpty) {
      throw const FormatException('Missing route geometry');
    }
    final verified = json['access_verified'];
    if (verified is! bool) {
      throw const FormatException('Invalid access_verified');
    }
    final network = number('network_distance_m');
    final estimated = number('estimated_distance_m');
    if (estimated < network) throw const FormatException('Invalid distance');
    return NavigationRoute._(
      park: park,
      attraction: string('attraction'),
      origin: point(json['origin']),
      destination: point(json['destination']),
      path: List<LatLng>.unmodifiable(coordinates.map(point)),
      networkDistanceM: network,
      estimatedDistanceM: estimated,
      originOffsetM: number('origin_offset_m'),
      destinationOffsetM: number('destination_offset_m'),
      estimatedMinutes: number('estimated_minutes'),
      quality: string('quality'),
      accessVerified: verified,
    );
  }
}
