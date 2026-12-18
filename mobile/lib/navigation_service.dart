import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';

import 'navigation_route.dart';

class NavigationHttpException implements Exception {
  final int statusCode;
  const NavigationHttpException(this.statusCode);
  @override
  String toString() => 'Navigation request failed (HTTP $statusCode)';
}

class NavigationService {
  final Uri endpoint;
  final http.Client client;
  final Duration timeout;

  // The caller owns the client and must close it when no longer needed.
  NavigationService({
    required Uri baseUrl,
    required this.client,
    this.timeout = const Duration(seconds: 15),
  }) : endpoint = baseUrl.resolve('/navigation/route');

  Future<NavigationRoute> route({
    required String park,
    required LatLng origin,
    required String attraction,
  }) async {
    final response = await client
        .post(
          endpoint,
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
          },
          body: jsonEncode({
            'park': park,
            'latitude': origin.latitude,
            'longitude': origin.longitude,
            'attraction': attraction,
          }),
        )
        .timeout(timeout);
    if (response.statusCode != 200) {
      throw NavigationHttpException(response.statusCode);
    }
    final decoded = jsonDecode(utf8.decode(response.bodyBytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Invalid navigation response');
    }
    final result = NavigationRoute.fromJson(decoded);
    if (result.available &&
        (result.park != park ||
            result.attraction != attraction ||
            result.origin!.latitude != origin.latitude ||
            result.origin!.longitude != origin.longitude)) {
      throw const FormatException('Navigation response does not match request');
    }
    return result;
  }
}
