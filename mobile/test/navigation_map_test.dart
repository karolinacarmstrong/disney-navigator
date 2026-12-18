import 'dart:async';

import 'package:geolocator/geolocator.dart';
import 'package:disney_navigator/navigation_map.dart';
import 'package:disney_navigator/navigation_gps.dart';
import 'package:disney_navigator/navigation_route.dart';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:latlong2/latlong.dart';

void main() {
  test('All four parks have overview centers', () {
    expect(parkMapCenters.keys, unorderedEquals(['AK', 'EPCOT', 'HS', 'MK']));
  });

  testWidgets('Overview does not invent a route', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: NavigationMapPage(park: 'MK', showTiles: false)),
    );
    await tester.pump();
    expect(find.byType(FlutterMap), findsOneWidget);
    expect(find.byType(PolylineLayer), findsNothing);
    expect(find.text('Park overview — no active route'), findsOneWidget);
  });

  testWidgets('Supplied route and markers are displayed', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: NavigationMapPage(
          park: 'MK',
          showTiles: false,
          origin: LatLng(28.419, -81.581),
          destination: LatLng(28.420, -81.581),
          path: [LatLng(28.419, -81.581), LatLng(28.420, -81.581)],
        ),
      ),
    );
    await tester.pump();
    expect(find.byType(PolylineLayer), findsOneWidget);
    expect(find.byIcon(Icons.my_location), findsOneWidget);
    expect(find.byIcon(Icons.location_on), findsOneWidget);
  });

  testWidgets('Unknown park has no map', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: NavigationMapPage(park: 'unknown', showTiles: false),
      ),
    );
    expect(find.text('Park map unavailable'), findsOneWidget);
    expect(find.byType(FlutterMap), findsNothing);
  });
  testWidgets('Single point route is active without a polyline', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: NavigationMapPage(
          park: 'MK',
          showTiles: false,
          path: [LatLng(28.419, -81.581)],
        ),
      ),
    );
    await tester.pump();
    expect(find.byType(PolylineLayer), findsNothing);
    expect(
      find.text('Estimated route — public access not verified'),
      findsOneWidget,
    );
    await tester.tap(find.text('Fit route'));
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('Route summary uses total estimated distance and time', (
    tester,
  ) async {
    final route = NavigationRoute.fromJson({
      'status': 'available',
      'park': 'MK',
      'attraction': 'Test attraction',
      'origin': [28.419, -81.581],
      'destination': [28.420, -81.581],
      'path_coordinates': [
        [28.419, -81.581],
        [28.420, -81.581],
      ],
      'network_distance_m': 110,
      'estimated_distance_m': 120,
      'origin_offset_m': 5,
      'destination_offset_m': 5,
      'estimated_minutes': 1.67,
      'quality': 'osm_candidate',
      'access_verified': false,
    });
    await tester.pumpWidget(
      MaterialApp(
        home: NavigationMapPage(
          park: 'MK',
          showTiles: false,
          route: route,
          origin: route.origin,
          destination: route.destination,
          path: route.path,
        ),
      ),
    );
    await tester.pump();
    expect(find.text('Test attraction'), findsOneWidget);
    expect(find.text('2 min · 120 m'), findsOneWidget);
    await tester.tap(find.text('Fit route'));
    await tester.pump();
    expect(tester.takeException(), isNull);
  });
  testWidgets('Live position moves marker and cancels on close', (
    tester,
  ) async {
    final route = NavigationRoute.fromJson({
      'status': 'available',
      'park': 'MK',
      'attraction': 'Test attraction',
      'origin': [28.419, -81.581],
      'destination': [28.420, -81.581],
      'path_coordinates': [
        [28.419, -81.581],
        [28.420, -81.581],
      ],
      'network_distance_m': 110,
      'estimated_distance_m': 120,
      'origin_offset_m': 5,
      'destination_offset_m': 5,
      'estimated_minutes': 1.67,
      'quality': 'osm_candidate',
      'access_verified': false,
    });
    var cancelled = false;
    final source = StreamController<Position>(
      onCancel: () {
        cancelled = true;
      },
    );
    await tester.pumpWidget(
      MaterialApp(
        home: NavigationMapPage(
          park: 'MK',
          showTiles: false,
          route: route,
          origin: route.origin,
          destination: route.destination,
          path: route.path,
          positionSource: () => source.stream,
          requestRoute: (_) async => route,
        ),
      ),
    );
    await tester.pump();
    source.add(
      Position(
        latitude: 28.4195,
        longitude: -81.581,
        timestamp: DateTime.now(),
        accuracy: 5,
        altitude: 0,
        altitudeAccuracy: 0,
        heading: 0,
        headingAccuracy: 0,
        speed: 0,
        speedAccuracy: 0,
      ),
    );
    await tester.pump();
    final layer = tester.widget<MarkerLayer>(find.byType(MarkerLayer));
    expect(layer.markers.first.point, const LatLng(28.4195, -81.581));
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
    expect(cancelled, isTrue);
    unawaited(source.close());
    await tester.pump();
  });
  testWidgets('Lifecycle cancels GPS and rejects obsolete route responses', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    expect(harness.sources, hasLength(1));
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(1));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    await tester.pump();
    expect(harness.cancelled, 1);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
    await tester.pump();

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump();

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    await tester.pump();
    expect(harness.sources, hasLength(2));
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(1));
    harness.requests.first.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('2 min · 120 m'), findsOneWidget);
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(2));
    harness.requests.last.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('1 min · 60 m'), findsOneWidget);
    await harness.close(tester);
    expect(harness.cancelled, 2);
  });

  testWidgets('Failed route request allows retry after cooldown', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    harness.move();
    await tester.pump();
    harness.requests.single.completeError(StateError('offline'));
    await tester.pump();
    expect(
      find.text('Could not update route — previous route shown'),
      findsOneWidget,
    );
    expect(find.text('2 min · 120 m'), findsOneWidget);
    harness.move(seconds: 5);
    await tester.pump();
    expect(harness.requests, hasLength(1));
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(2));
    harness.requests.last.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('1 min · 60 m'), findsOneWidget);
    await harness.close(tester);
  });

  testWidgets('GPS silence warns and valid position restores tracking', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    const warning =
        'GPS signal weak or unavailable — position and route may be outdated';
    await tester.pump(const Duration(seconds: 29));
    expect(find.text(warning), findsNothing);
    harness.move(accuracy: 40);
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.text(warning), findsOneWidget);
    expect(harness.requests, isEmpty);
    harness.move();
    await tester.pump();
    expect(find.text(warning), findsNothing);
    expect(harness.requests, hasLength(1));
    await tester.pump(const Duration(seconds: 29));
    expect(find.text(warning), findsNothing);
    await harness.close(tester);
  });

  testWidgets('GPS silence invalidates pending route even after recovery', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(1));
    await tester.pump(const Duration(seconds: 30));
    harness.move();
    await tester.pump();
    harness.requests.first.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('2 min · 120 m'), findsOneWidget);
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(2));
    harness.requests.last.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('1 min · 60 m'), findsOneWidget);
    await harness.close(tester);
  });

  testWidgets('GPS watchdog stops while paused and restarts on resume', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    const warning =
        'GPS signal weak or unavailable — position and route may be outdated';
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    await tester.pump();
    await tester.pump(const Duration(seconds: 60));
    expect(find.text(warning), findsNothing);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    await tester.pump();
    expect(harness.sources, hasLength(2));
    await tester.pump(const Duration(seconds: 30));
    expect(find.text(warning), findsOneWidget);
    await harness.close(tester);
  });

  testWidgets('GPS retry recovers after repeated availability failures', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    harness.sources.last.addError(
      const NavigationGpsException('Location services disabled'),
    );
    await tester.pump();
    expect(
      find.text('Location services disabled — route may be outdated'),
      findsOneWidget,
    );
    expect(harness.cancelled, 1);
    await tester.tap(find.text('Retry GPS'));
    await tester.pump();
    await tester.pump();
    expect(harness.sources, hasLength(2));
    harness.sources.last.addError(
      const NavigationGpsException('Location permission required'),
    );
    await tester.pump();
    expect(
      find.text('Location permission required — route may be outdated'),
      findsOneWidget,
    );
    expect(harness.cancelled, 2);
    await tester.tap(find.text('Retry GPS'));
    await tester.pump();
    await tester.pump();
    expect(harness.sources, hasLength(3));
    expect(find.text('Waiting for GPS…'), findsOneWidget);
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(1));
    harness.requests.single.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('1 min · 60 m'), findsOneWidget);
    expect(find.text('Retry GPS'), findsNothing);
    await harness.close(tester);
    expect(harness.cancelled, 3);
  });

  testWidgets('Unexpected GPS stream closure offers retry', (tester) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    unawaited(harness.sources.single.close());
    await tester.pump();
    expect(
      find.text('GPS unavailable — route may be outdated'),
      findsOneWidget,
    );
    expect(find.text('2 min · 120 m'), findsOneWidget);
    await tester.tap(find.text('Retry GPS'));
    await tester.pump();
    await tester.pump();
    expect(harness.sources, hasLength(2));
    await harness.close(tester);
    expect(harness.sources.last.hasListener, isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Unavailable route retains previous route with warning', (
    tester,
  ) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    harness.move();
    await tester.pump();
    harness.requests.single.complete(
      NavigationRoute.fromJson({
        'status': 'unavailable',
        'reason': 'network_route_unavailable',
      }),
    );
    await tester.pump();
    expect(
      find.text('New route unavailable — previous route shown'),
      findsOneWidget,
    );
    expect(find.text('2 min · 120 m'), findsOneWidget);
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(2));
    harness.requests.last.complete(_testRoute(60));
    await tester.pump();
    expect(find.text('1 min · 60 m'), findsOneWidget);
    expect(
      find.text('New route unavailable — previous route shown'),
      findsNothing,
    );
    await harness.close(tester);
  });

  testWidgets('Late route response after disposal is ignored', (tester) async {
    final harness = _LiveHarness();
    await tester.pumpWidget(harness.page());
    await tester.pump();
    harness.move();
    await tester.pump();
    expect(harness.requests, hasLength(1));
    await harness.close(tester);
    harness.requests.single.complete(_testRoute(60));
    await tester.pump();
    expect(tester.takeException(), isNull);
    expect(harness.cancelled, 1);
  });
}

NavigationRoute _testRoute(int distance) => NavigationRoute.fromJson({
  'status': 'available',
  'park': 'MK',
  'attraction': 'Test attraction',
  'origin': [distance == 120 ? 28.419 : 28.4195, -81.581],
  'destination': [28.420, -81.581],
  'path_coordinates': [
    [distance == 120 ? 28.419 : 28.4195, -81.581],
    [28.420, -81.581],
  ],
  'network_distance_m': distance - 10,
  'estimated_distance_m': distance,
  'origin_offset_m': 5,
  'destination_offset_m': 5,
  'estimated_minutes': distance / 72,
  'quality': 'osm_candidate',
  'access_verified': false,
});

class _LiveHarness {
  DateTime now = DateTime.utc(2026, 12, 16);
  final sources = <StreamController<Position>>[];
  final requests = <Completer<NavigationRoute>>[];
  int cancelled = 0;

  Widget page() {
    final route = _testRoute(120);
    return MaterialApp(
      home: NavigationMapPage(
        park: 'MK',
        showTiles: false,
        route: route,
        origin: route.origin,
        destination: route.destination,
        path: route.path,
        clock: () => now,
        positionSource: () {
          final source = StreamController<Position>(
            sync: true,
            onCancel: () {
              cancelled++;
              return Future<void>.value();
            },
          );
          sources.add(source);
          return source.stream;
        },
        requestRoute: (_) {
          final request = Completer<NavigationRoute>.sync();
          requests.add(request);
          return request.future;
        },
      ),
    );
  }

  void move({int seconds = 20, double accuracy = 5}) {
    now = now.add(Duration(seconds: seconds));
    sources.last.add(
      Position(
        latitude: 28.4195,
        longitude: -81.581,
        timestamp: now,
        accuracy: accuracy,
        altitude: 0,
        altitudeAccuracy: 0,
        heading: 0,
        headingAccuracy: 0,
        speed: 0,
        speedAccuracy: 0,
      ),
    );
  }

  Future<void> close(WidgetTester tester) async {
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
    for (final source in sources) {
      unawaited(source.close());
    }
    await tester.pump();
  }
}
