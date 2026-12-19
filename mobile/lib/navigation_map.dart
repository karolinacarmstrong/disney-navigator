import 'dart:async';

import 'package:geolocator/geolocator.dart';

import 'navigation_recalculation.dart';
import 'navigation_gps.dart';

import 'package:flutter/material.dart';

import 'navigation_route.dart';

import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

/// Overview centers only, not verified attraction entrances or GPS positions.
const parkMapCenters = <String, LatLng>{
  'AK': LatLng(28.358, -81.590),
  'EPCOT': LatLng(28.374, -81.549),
  'HS': LatLng(28.357, -81.560),
  'MK': LatLng(28.419, -81.581),
};

class NavigationMapPage extends StatefulWidget {
  const NavigationMapPage({
    super.key,
    required this.park,
    this.origin,
    this.destination,
    this.path = const [],
    this.showTiles = true,
    this.route,
    this.positionSource,
    this.clock,
    this.requestRoute,
  });

  final NavigationRoute? route;
  final Stream<Position> Function()? positionSource;
  final DateTime Function()? clock;
  final Future<NavigationRoute> Function(LatLng)? requestRoute;
  final String park;
  final LatLng? origin;
  final LatLng? destination;
  final List<LatLng> path;
  // Allows deterministic widget tests without external tile requests.
  final bool showTiles;

  @override
  State<NavigationMapPage> createState() => _NavigationMapPageState();
}

class _NavigationMapPageState extends State<NavigationMapPage>
    with WidgetsBindingObserver {
  final MapController _controller = MapController();
  bool _ready = false;
  StreamSubscription<Position>? _subscription;
  NavigationRoute? _route;
  LatLng? _origin;
  DateTime? _lastRequest;
  bool _busy = false;
  bool _gpsFailed = false;
  bool _gpsStale = false;
  Timer? _gpsWatchdog;
  int _freshnessEpoch = 0;
  static const _gpsSilenceLimit = Duration(seconds: 30);

  void _armGpsWatchdog() {
    _gpsWatchdog?.cancel();
    _gpsWatchdog = Timer(_gpsSilenceLimit, () {
      if (!mounted || !_active || _gpsFailed) return;
      setState(() {
        _gpsStale = true;
        ++_freshnessEpoch;
        if (_message == 'Updating route…') _message = null;
      });
    });
  }

  String? _message;
  int _generation = 0;
  bool _active = false;
  Future<void> _cancellation = Future<void>.value();
  DateTime _now() => widget.clock?.call() ?? DateTime.now();

  List<LatLng> get _path => _route?.path ?? widget.path;
  LatLng? get _destination => _route?.destination ?? widget.destination;

  @override
  void initState() {
    super.initState();
    _route = widget.route;
    _origin = widget.origin;
    WidgetsBinding.instance.addObserver(this);
    _lastRequest = _now();
    final state = WidgetsBinding.instance.lifecycleState;
    if (state == null || state == AppLifecycleState.resumed) {
      _active = true;
      _startGps();
    }
  }

  void _startGps() {
    if (!_active ||
        _subscription != null ||
        _route?.available != true ||
        widget.requestRoute == null ||
        widget.positionSource == null) {
      return;
    }
    final generation = _generation;
    _armGpsWatchdog();
    try {
      _subscription = widget.positionSource!().listen(
        (position) {
          if (_active && generation == _generation) {
            unawaited(_onPosition(position));
          }
        },
        onError: (Object error) {
          if (mounted && _active && generation == _generation) {
            _gpsFailure(error);
          }
        },
        onDone: () {
          if (mounted && _active && generation == _generation) {
            _subscription = null;
            if (!_gpsFailed) _gpsFailure(null);
          }
        },
      );
    } catch (error) {
      if (mounted) _gpsFailure(error);
    }
  }

  void _gpsFailure(Object? error) {
    final reason = error is NavigationGpsException
        ? error.message
        : 'GPS unavailable';
    ++_generation;
    _stopGps();
    setState(() {
      _gpsFailed = true;
      _gpsStale = false;
      _message = '$reason — route may be outdated';
    });
  }

  void _retryGps() {
    if (!_active || !_gpsFailed) return;
    setState(() {
      _gpsFailed = false;
      _message = 'Waiting for GPS…';
    });
    unawaited(_resumeGps(++_generation));
  }

  void _stopGps() {
    _gpsWatchdog?.cancel();
    _gpsWatchdog = null;
    final subscription = _subscription;
    _subscription = null;
    if (subscription != null) {
      _cancellation = subscription.cancel().catchError((Object _) {});
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final active = state == AppLifecycleState.resumed;
    if (active == _active) return;
    _active = active;
    final generation = ++_generation;
    if (!active) {
      _stopGps();
      if (_route?.available == true && widget.positionSource != null) {
        setState(() => _message = 'Navigation paused — route may be outdated');
      }
    } else {
      unawaited(_resumeGps(generation));
    }
  }

  Future<void> _resumeGps(int generation) async {
    await _cancellation;
    if (!mounted || !_active || generation != _generation) return;
    setState(() {
      _gpsFailed = false;
      _gpsStale = false;
      if (widget.positionSource != null && _route?.available == true) {
        _message = 'Waiting for GPS…';
      }
    });
    _startGps();
  }

  Future<void> _onPosition(Position position) async {
    if (!mounted || !_active) return;
    final point = LatLng(position.latitude, position.longitude);
    final now = _now();
    final decision = NavigationRecalculationPolicy.evaluate(
      active: _active,
      inFlight: _busy,
      position: point,
      accuracy: position.accuracy,
      timestamp: position.timestamp,
      now: now,
      lastRouteOrigin: _route?.origin,
      lastRequestAt: _lastRequest,
    );
    if (decision == RecalculationDecision.invalidPosition) return;
    _armGpsWatchdog();
    setState(() {
      _gpsStale = false;
      _origin = point;
      if (_message == 'Waiting for GPS…') _message = null;
    });
    if (decision != RecalculationDecision.request) return;
    final generation = _generation;
    final freshnessEpoch = _freshnessEpoch;
    setState(() {
      _busy = true;
      _lastRequest = now;
      _message = 'Updating route…';
    });
    try {
      final route = await widget.requestRoute!(point);
      if (!mounted ||
          generation != _generation ||
          freshnessEpoch != _freshnessEpoch) {
        return;
      }
      setState(() {
        if (route.available) {
          _route = route;
          _message = null;
        } else {
          _message = 'New route unavailable — previous route shown';
        }
      });
    } catch (_) {
      if (mounted &&
          generation == _generation &&
          freshnessEpoch == _freshnessEpoch) {
        setState(
          () => _message = 'Could not update route — previous route shown',
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  List<LatLng> get _routePoints => [..._path, ?_origin, ?_destination];

  CameraFit? get _routeFit {
    final points = _routePoints;
    if (points.isEmpty || points.every((p) => p == points.first)) {
      return null;
    }
    return CameraFit.coordinates(
      coordinates: points,
      padding: const EdgeInsets.all(48),
      maxZoom: 18,
    );
  }

  void _fitRoute(LatLng center) {
    final fit = _routeFit;
    if (fit != null) {
      _controller.fitCamera(fit);
    } else {
      _controller.move(_routePoints.firstOrNull ?? center, 18);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _active = false;
    ++_generation;
    _stopGps();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final center = parkMapCenters[widget.park];
    if (center == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Park map')),
        body: const Center(child: Text('Park map unavailable')),
      );
    }
    return Scaffold(
      appBar: AppBar(title: Text('Park map — ${widget.park}')),
      body: Column(
        children: [
          Expanded(
            child: FlutterMap(
              mapController: _controller,
              options: MapOptions(
                initialCenter: _routePoints.firstOrNull ?? center,
                initialZoom: _routePoints.isEmpty ? 16 : 18,
                initialCameraFit: _routeFit,
                minZoom: 12,
                maxZoom: 19,
                onMapReady: () {
                  if (mounted) setState(() => _ready = true);
                },
              ),
              children: [
                if (widget.showTiles)
                  TileLayer(
                    urlTemplate:
                        'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                    userAgentPackageName: 'com.example.disney_navigator',
                    maxNativeZoom: 19,
                  ),
                if (_path.length >= 2)
                  PolylineLayer(
                    polylines: [
                      Polyline(
                        points: _path,
                        color: Colors.blue,
                        strokeWidth: 5,
                      ),
                    ],
                  ),
                MarkerLayer(
                  markers: [
                    if (_origin != null)
                      Marker(
                        point: _origin!,
                        child: const Icon(
                          Icons.my_location,
                          color: Colors.blue,
                        ),
                      ),
                    if (_destination != null)
                      Marker(
                        point: _destination!,
                        child: const Icon(Icons.location_on, color: Colors.red),
                      ),
                  ],
                ),
              ],
            ),
          ),
          const Text(
            '© OpenStreetMap contributors — openstreetmap.org/copyright',
          ),
          Text(
            _path.isNotEmpty
                ? 'Estimated route — public access not verified'
                : 'Park overview — no active route',
          ),
          if (_route case final route? when route.available) ...[
            Text(route.attraction!, textAlign: TextAlign.center),
            if (route.attraction == 'Walt Disney World Railroad')
              const Text(
                'Boarding location: Frontierland Station',
                textAlign: TextAlign.center,
              ),
            if (route.quality == 'nearby_access')
              const Text(
                'Route ends near destination — final access not mapped',
                textAlign: TextAlign.center,
              ),
            if (route.quality == 'approximate_access')
              const Text(
                'Approximate destination — entrance not verified',
                textAlign: TextAlign.center,
              ),
            Text(
              '${route.estimatedMinutes!.ceil()} min · '
              '${route.estimatedDistanceM!.round()} m',
              key: const Key('route-summary'),
            ),
          ],
          if (_gpsStale && _active)
            const Text(
              'GPS signal weak or unavailable — position and route may be outdated',
            ),
          if (_message != null) Text(_message!),
          if (_gpsFailed && _active)
            TextButton(onPressed: _retryGps, child: const Text('Retry GPS')),
          TextButton.icon(
            onPressed: !_ready
                ? null
                : () {
                    if (_path.isNotEmpty) {
                      _fitRoute(center);
                    } else {
                      _controller.move(center, 16);
                    }
                  },
            icon: const Icon(Icons.center_focus_strong),
            label: Text(_path.isEmpty ? 'Center park' : 'Fit route'),
          ),
        ],
      ),
    );
  }
}
