import 'park_shell.dart';
import 'park_flat_map.dart';
import 'navigation_gps.dart';

import 'package:flutter_map/flutter_map.dart';

import 'recommendation_refresh.dart';

import 'dart:async';

import 'location_write_queue.dart';

import 'dart:convert';

import 'gps_quality.dart';
import 'navigation_map.dart';
import 'navigation_service.dart';

import 'package:latlong2/latlong.dart';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:http/http.dart' as http;

void main() {
  runApp(const DisneyNavigatorApp());
}

class DisneyNavigatorApp extends StatefulWidget {
  const DisneyNavigatorApp({super.key});

  @override
  State<DisneyNavigatorApp> createState() => _DisneyNavigatorAppState();
}

class _DisneyNavigatorAppState extends State<DisneyNavigatorApp> {
  ThemeMode mode = ThemeMode.system;
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Park Navigator',
      debugShowCheckedModeBanner: false,
      themeMode: mode,
      theme: parkTheme(Brightness.light),
      darkTheme: parkTheme(Brightness.dark),
      home: NavigatorHome(
        themeMode: mode,
        onTheme: (value) => setState(() => mode = value),
      ),
    );
  }
}

ThemeData parkTheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;
  final scheme =
      ColorScheme.fromSeed(
        seedColor: const Color(0xFF246B8F),
        brightness: brightness,
      ).copyWith(
        surface: dark ? const Color(0xFF1D293B) : Colors.white,
        surfaceContainerLow: dark
            ? const Color(0xFF263449)
            : const Color(0xFFF4F6F8),
      );
  return ThemeData(
    colorScheme: scheme,
    useMaterial3: true,
    scaffoldBackgroundColor: dark
        ? const Color(0xFF101827)
        : const Color(0xFFF1F3F6),
  );
}

class NavigatorHome extends StatefulWidget {
  const NavigatorHome({
    super.key,
    this.themeMode = ThemeMode.system,
    this.onTheme,
  });
  final ThemeMode themeMode;
  final ValueChanged<ThemeMode>? onTheme;

  @override
  State<NavigatorHome> createState() => _NavigatorHomeState();
}

class _NavigatorHomeState extends State<NavigatorHome>
    with WidgetsBindingObserver {
  static const String apiUrl = 'http://127.0.0.1:8000';
  static const String visitId = 'karolina';

  final Map<String, List<String>> parkAreas = {
    'AK': [
      'Oasis',
      'Discovery Island',
      'Pandora',
      'Africa',
      'Asia',
      'Theater in the Wild',
    ],
    'EPCOT': [
      'World Celebration',
      'World Discovery',
      'World Nature',
      'Mexico',
      'Norway',
      'China',
      'Germany',
      'Italy',
      'America',
      'Japan',
      'Morocco',
      'France',
      'United Kingdom',
      'Canada',
      'Showcase Plaza',
      'Outpost',
    ],
    'HS': [
      'Hollywood Boulevard',
      'Echo Lake',
      'Commissary Lane',
      'Grand Avenue',
      'Galaxys Edge',
      'Toy Story Land',
      'Animation Courtyard',
      'Sunset Boulevard',
    ],
    'MK': [
      'Main Street USA',
      'Hub',
      'Adventureland',
      'Frontierland',
      'Liberty Square',
      'Fantasyland',
      'Tomorrowland',
    ],
  };

  final Map<String, String> parkNames = {
    'AK': 'Animal Kingdom',
    'EPCOT': 'EPCOT',
    'HS': 'Hollywood Studios',
    'MK': 'Magic Kingdom',
  };

  final Map<String, String> canonicalAreas = {
    'AK_OASIS': 'Oasis',
    'AK_DISCOVERY_ISLAND': 'Discovery Island',
    'AK_PANDORA': 'Pandora',
    'AK_AFRICA': 'Africa',
    'AK_ASIA': 'Asia',
    'AK_THEATER': 'Theater in the Wild',
    'HS_HOLLYWOOD': 'Hollywood Boulevard',
    'HS_ECHO_LAKE': 'Echo Lake',
    'HS_COMMISSARY': 'Commissary Lane',
    'HS_GRAND_AVENUE': 'Grand Avenue',
    'HS_GALAXYS_EDGE': 'Galaxys Edge',
    'HS_TOY_STORY': 'Toy Story Land',
    'HS_ANIMATION': 'Animation Courtyard',
    'HS_SUNSET': 'Sunset Boulevard',
    'MK_MAIN_STREET': 'Main Street USA',
    'MK_HUB': 'Hub',
    'MK_ADVENTURELAND': 'Adventureland',
    'MK_FRONTIERLAND': 'Frontierland',
    'MK_LIBERTY_SQUARE': 'Liberty Square',
    'MK_FANTASYLAND': 'Fantasyland',
    'MK_TOMORROWLAND': 'Tomorrowland',
    'EPCOT_CELEBRATION': 'World Celebration',
    'EPCOT_DISCOVERY': 'World Discovery',
    'EPCOT_NATURE': 'World Nature',
    'EPCOT_MEXICO': 'Mexico',
    'EPCOT_NORWAY': 'Norway',
    'EPCOT_CHINA': 'China',
    'EPCOT_GERMANY': 'Germany',
    'EPCOT_ITALY': 'Italy',
    'EPCOT_AMERICA': 'America',
    'EPCOT_JAPAN': 'Japan',
    'EPCOT_MOROCCO': 'Morocco',
    'EPCOT_FRANCE': 'France',
    'EPCOT_UK': 'United Kingdom',
    'EPCOT_CANADA': 'Canada',
    'EPCOT_SHOWCASE_PLAZA': 'Showcase Plaza',
    'EPCOT_OUTPOST': 'Outpost',
  };

  int _tab = 0;
  String selectedPark = 'AK';
  String selectedArea = 'Discovery Island';

  bool automaticLocation = true;
  bool nearbyOnly = false;
  bool loading = false;
  bool locationLoading = false;
  bool visitLoading = false;
  bool savingActivity = false;
  bool visitReady = false;
  bool manualLocationExpanded = false;
  bool _appActive = true;

  String? errorMessage;
  String? locationMessage;
  String? visitMessage;

  Position? currentPosition;

  GpsQuality evaluatePosition(Position position) {
    return GpsPolicy.evaluate(
      latitude: position.latitude,
      longitude: position.longitude,
      accuracy: position.accuracy,
      timestamp: position.timestamp,
      now: DateTime.now(),
    );
  }

  void invalidateAutomaticPosition(String message) {
    ++_requestVersion;

    setState(() {
      currentPosition = null;
      recommendations = [];
      loading = false;
      errorMessage = null;
      locationMessage = message;
    });
  }

  bool _showRecommendationMap = false;
  String? _selectedMapName;
  List<dynamic> recommendations = [];
  List<Map<String, dynamic>> completedActivities = [];
  List<String> unresolvedActivities = [];

  List<Map<String, dynamic>> completedForPark(String park) =>
      completedActivities.where((item) => item['park'] == park).toList();

  void readProgress(Map<String, dynamic> data) {
    final items = (data['completed_activities'] as List)
        .map((item) => Map<String, dynamic>.from(item as Map))
        .toList();
    final unresolved = List<String>.from(data['unresolved_activities'] as List);
    completedActivities = items;
    unresolvedActivities = unresolved;
  }

  Timer? _locationTimer;
  final _refreshPolicy = RecommendationRefreshPolicy();

  int _requestVersion = 0;
  int _locationVersion = 0;

  final _locationWrites = LocationWriteQueue();
  bool _manualLocationSaved = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);

    initializeApp();
    startAutomaticUpdates();
  }

  // ==========================================
  // APP LIFECYCLE
  // ==========================================

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;

    if (!_appActive) {
      ++_requestVersion;
      ++_locationVersion;

      setState(() {
        loading = false;
        locationLoading = false;

        if (automaticLocation) {
          currentPosition = null;
          recommendations = [];
        }
      });

      return;
    }

    if (automaticLocation) {
      updateAutomaticLocation();
    } else if (visitReady && !loading) {
      if (_manualLocationSaved) {
        loadRecommendations();
      } else {
        saveManualLocation();
      }
    }
  }

  void startAutomaticUpdates() {
    _locationTimer?.cancel();

    _locationTimer = Timer.periodic(const Duration(seconds: 60), (_) {
      if (_appActive &&
          automaticLocation &&
          !locationLoading &&
          !loading &&
          !_directionsLoading &&
          !savingActivity) {
        updateAutomaticLocation();
      }
    });
  }

  @override
  void dispose() {
    _locationTimer?.cancel();

    WidgetsBinding.instance.removeObserver(this);

    super.dispose();
  }

  // ==========================================
  // INITIALIZATION
  // ==========================================

  Future<void> initializeApp() async {
    await loadVisit();

    if (!mounted) return;

    if (automaticLocation) {
      await updateAutomaticLocation();
    } else if (visitReady && !loading) {
      await saveManualLocation();
    }
  }

  // ==========================================
  // TIME
  // ==========================================

  // ==========================================
  // LOAD VISIT
  // ==========================================

  Future<void> loadVisit() async {
    setState(() {
      visitLoading = true;
      visitMessage = null;
    });

    try {
      final response = await http
          .get(Uri.parse('$apiUrl/visits/$visitId'))
          .timeout(const Duration(seconds: 15));

      if (!mounted) return;

      if (response.statusCode == 404) {
        await createVisit();
        return;
      }

      if (response.statusCode != 200) {
        throw Exception('Could not load visit');
      }

      final data = jsonDecode(response.body);

      if (data is! Map<String, dynamic>) {
        throw const FormatException('Unexpected visit response');
      }

      final savedPark = data['park']?.toString();
      final savedArea = data['area']?.toString();

      setState(() {
        readProgress(data);

        if (savedPark != null && parkAreas.containsKey(savedPark)) {
          selectedPark = savedPark;

          final mappedArea = canonicalAreas[savedArea];

          selectedArea =
              mappedArea != null && parkAreas[savedPark]!.contains(mappedArea)
              ? mappedArea
              : parkAreas[savedPark]!.first;
        }

        visitReady = true;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        visitReady = false;
        visitMessage =
            'Could not load saved progress. '
            'Check that FastAPI is running.';
      });
    } finally {
      if (mounted) {
        setState(() {
          visitLoading = false;
        });
      }
    }
  }

  // ==========================================
  // CREATE VISIT
  // ==========================================

  Future<void> createVisit() async {
    final response = await http
        .post(
          Uri.parse('$apiUrl/visits'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'user_id': visitId,
            'park': selectedPark,
            'area': selectedArea,
            'completed': <String>[],
            'notifications_enabled': true,
            'active': true,
          }),
        )
        .timeout(const Duration(seconds: 15));

    if (!mounted) return;

    if (response.statusCode != 200) {
      throw Exception('Could not create visit');
    }

    setState(() {
      visitReady = true;
    });
  }

  // ==========================================
  // GPS
  // ==========================================

  Future<void> updateAutomaticLocation({bool forceRefresh = false}) async {
    if (!automaticLocation || locationLoading || !_appActive) {
      return;
    }

    final version = ++_locationVersion;

    setState(() {
      locationLoading = true;

      if (currentPosition != null &&
          evaluatePosition(currentPosition!) == GpsQuality.unusable) {
        currentPosition = null;
        loading = false;
        ++_requestVersion;
      }
    });

    try {
      final enabled = await Geolocator.isLocationServiceEnabled();

      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      if (!enabled) {
        invalidateAutomaticPosition(
          'Location services are disabled. '
          'Enable GPS or select your location manually.',
        );
        return;
      }

      var permission = await Geolocator.checkPermission();

      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }

      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      if (permission == LocationPermission.deniedForever) {
        invalidateAutomaticPosition(
          'Location permission is blocked. '
          'Enable location permission in your device settings '
          'or select your location manually.',
        );
        return;
      }

      if (permission == LocationPermission.denied) {
        invalidateAutomaticPosition(
          'Location permission denied. '
          'You can select your location manually.',
        );
        return;
      }

      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: Duration(seconds: 15),
        ),
      );

      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      if (evaluatePosition(position) == GpsQuality.unusable) {
        invalidateAutomaticPosition(
          'GPS position is inaccurate or outdated. '
          'Try again or select your location manually.',
        );
        return;
      }

      final uri = Uri.parse('$apiUrl/location/auto').replace(
        queryParameters: {
          'latitude': position.latitude.toString(),
          'longitude': position.longitude.toString(),
        },
      );

      final response = await http.get(uri).timeout(const Duration(seconds: 15));

      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      if (response.statusCode == 404) {
        invalidateAutomaticPosition(
          'GPS location is outside a supported park area '
          'or could not be identified reliably. '
          'Try again or select your location manually.',
        );

        return;
      }

      if (response.statusCode != 200) {
        throw Exception('Location API error');
      }

      final data = jsonDecode(response.body);

      if (data is! Map<String, dynamic>) {
        throw const FormatException('Unexpected location response');
      }

      final location = data['location'];

      if (location is! Map) {
        throw const FormatException('Missing location data');
      }

      final park = location['park']?.toString();
      final areaId = location['area_id']?.toString();

      if (park == null || !parkAreas.containsKey(park)) {
        throw Exception('Unknown park');
      }

      final area = canonicalAreas[areaId];

      if (area == null || !parkAreas[park]!.contains(area)) {
        throw Exception('Unknown area');
      }

      final boundaryDistance = location['distance_meters'];

      if (boundaryDistance is! num ||
          !boundaryDistance.isFinite ||
          boundaryDistance <= position.accuracy) {
        invalidateAutomaticPosition(
          'GPS location is too close to an area boundary. '
          'Try again or select your location manually.',
        );
        return;
      }

      // Save accepted GPS location to the visitor database.
      if (visitReady) {
        final saveResponse = await _locationWrites.enqueue<http.Response>(
          isCurrent: () =>
              mounted &&
              automaticLocation &&
              version == _locationVersion &&
              evaluatePosition(position) != GpsQuality.unusable,
          operation: () => http.post(
            Uri.parse('$apiUrl/visits/$visitId/location'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'park': park,
              'latitude': position.latitude,
              'longitude': position.longitude,
            }),
          ),
        );

        if (saveResponse == null) return;

        if (saveResponse.statusCode != 200) {
          throw Exception(
            'Could not save GPS location: '
            '${saveResponse.statusCode}',
          );
        }
      }

      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      final quality = evaluatePosition(position);

      if (quality == GpsQuality.unusable) {
        invalidateAutomaticPosition(
          'GPS position expired. Please update your location.',
        );
        return;
      }

      final parkChanged = selectedPark != park;
      final shouldRefresh =
          forceRefresh ||
          recommendations.isEmpty ||
          _refreshPolicy.shouldRefresh(
            park: park,
            point: LatLng(position.latitude, position.longitude),
            now: DateTime.now(),
          );
      if (parkChanged) ++_requestVersion;

      setState(() {
        currentPosition = position;
        selectedPark = park;
        selectedArea = area;
        if (parkChanged) {
          recommendations = [];
          loading = false;
        }

        final mode = quality == GpsQuality.precise
            ? 'GPS routing'
            : 'Area estimate';

        locationMessage =
            '$mode: ${parkNames[park]} - $area '
            '(${position.accuracy.round()} m accuracy)';
      });

      if (visitReady && shouldRefresh) {
        await loadRecommendations();
      }
    } catch (error) {
      if (!mounted || !automaticLocation || version != _locationVersion) {
        return;
      }

      String message;

      if (error is TimeoutException) {
        message =
            'Location request timed out. '
            'Try again or select your location manually.';
      } else if (error is http.ClientException) {
        message =
            'Could not connect to Disney Navigator server. '
            'Check your internet connection and try again.';
      } else {
        message =
            'Automatic location unavailable. '
            'Try again or select your location manually.';
      }

      invalidateAutomaticPosition(message);
    } finally {
      if (mounted && version == _locationVersion) {
        setState(() {
          locationLoading = false;
        });
      }
    }
  }

  // ==========================================
  // RECOMMENDATIONS
  // ==========================================

  Future<void> loadRecommendations() async {
    if (!visitReady || !mounted || !_appActive) return;

    if (!automaticLocation && !_manualLocationSaved) return;

    final position = currentPosition;

    if (automaticLocation &&
        (position == null ||
            evaluatePosition(position) == GpsQuality.unusable)) {
      invalidateAutomaticPosition(
        'Waiting for a valid GPS location. '
        'Update your location or use manual selection.',
      );
      return;
    }

    final useGps =
        automaticLocation &&
        position != null &&
        evaluatePosition(position) == GpsQuality.precise;

    final version = ++_requestVersion;
    final park = selectedPark;
    final area = selectedArea;

    setState(() {
      loading = true;
      errorMessage = null;
    });

    try {
      final endpoint = useGps ? 'recommendations/gps' : 'recommendations';

      final uri = Uri.parse('$apiUrl/$endpoint')
          .replace(queryParameters: {'ranked': 'true', 'user_id': visitId});

      final response = await http
          .post(
            uri,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'park': park,
              if (useGps) ...{
                'latitude': position.latitude,
                'longitude': position.longitude,
              } else
                'area': area,
              'completed': completedForPark(park)
                  .map((item) => item['name'])
                  .toList(),
            }),
          )
          .timeout(const Duration(seconds: 20));

      if (!mounted || version != _requestVersion) return;

      if (response.statusCode != 200) {
        throw Exception('API error ${response.statusCode}');
      }

      final data = jsonDecode(response.body);
      dynamic items = data;

      if (useGps) {
        if (data is! Map || data['location'] is! Map) {
          throw const FormatException('Unexpected GPS response');
        }

        final location = data['location'] as Map;

        if (location['park'] != park ||
            canonicalAreas[location['area_id']] != area) {
          throw const FormatException('GPS area mismatch');
        }

        items = data['recommendations'];
      }

      if (items is! List) {
        throw const FormatException('Unexpected recommendation response');
      }

      if (automaticLocation &&
          (position == null ||
              evaluatePosition(position) == GpsQuality.unusable)) {
        invalidateAutomaticPosition(
          'GPS position expired. Please update your location.',
        );
        return;
      }

      setState(() {
        recommendations = items;
        if (automaticLocation && position != null) {
          _refreshPolicy.record(
            park: park,
            point: LatLng(position.latitude, position.longitude),
            now: DateTime.now(),
          );
        }
      });
    } catch (error) {
      if (!mounted || version != _requestVersion) return;

      setState(() {
        errorMessage =
            'Could not load updated recommendations. '
            'Check your internet connection and try again.';
      });
    } finally {
      if (mounted && version == _requestVersion) {
        setState(() {
          loading = false;
        });
      }
    }
  }

  // ==========================================
  // MANUAL LOCATION
  // ==========================================

  Future<void> saveManualLocation() async {
    if (!mounted || !visitReady || automaticLocation) return;

    final version = ++_locationVersion;
    final park = selectedPark;
    final area = selectedArea;

    ++_requestVersion;

    setState(() {
      _manualLocationSaved = false;
      locationLoading = true;
      loading = false;
      currentPosition = null;
      recommendations = [];
      errorMessage = null;
      locationMessage = 'Saving manual location...';
    });

    try {
      final response = await _locationWrites.enqueue<http.Response>(
        isCurrent: () =>
            mounted && !automaticLocation && version == _locationVersion,
        operation: () => http.post(
          Uri.parse('$apiUrl/visits/$visitId/location/manual'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'park': park, 'area': area}),
        ),
      );

      if (response == null) return;

      if (!mounted || automaticLocation || version != _locationVersion) {
        return;
      }

      if (response.statusCode != 200) {
        throw Exception('Could not save manual location');
      }

      final data = jsonDecode(response.body);

      if (data is! Map ||
          data['park'] != park ||
          canonicalAreas[data['area']] != area ||
          !data.containsKey('latitude') ||
          !data.containsKey('longitude') ||
          !data.containsKey('location_updated_at') ||
          data['latitude'] != null ||
          data['longitude'] != null ||
          data['location_updated_at'] != null) {
        throw Exception('Invalid manual location response');
      }

      setState(() {
        locationLoading = false;
        _manualLocationSaved = true;
        locationMessage = 'Manual location saved.';
      });

      await loadRecommendations();
    } catch (error) {
      if (!mounted || automaticLocation || version != _locationVersion) {
        return;
      }

      setState(() {
        locationLoading = false;
        recommendations = [];
        locationMessage =
            'Could not save manual location. '
            'Check your connection and select the location again.';
      });
    }
  }

  void changePark(String park) {
    ++_locationVersion;
    ++_requestVersion;

    setState(() {
      automaticLocation = false;
      currentPosition = null;
      locationLoading = false;
      selectedPark = park;
      selectedArea = parkAreas[park]!.first;
      recommendations = [];
      locationMessage = 'Manual location selected.';
    });

    saveManualLocation();
  }

  void changeArea(String area) {
    ++_locationVersion;
    ++_requestVersion;

    setState(() {
      automaticLocation = false;
      currentPosition = null;
      locationLoading = false;
      selectedArea = area;
      recommendations = [];
      locationMessage = 'Manual location selected.';
    });

    saveManualLocation();
  }

  // ==========================================
  // COMPLETED ACTIVITIES
  // ==========================================

  Future<void> completeActivity(String name) => changeProgress(
    () => http.post(
      Uri.parse('$apiUrl/visits/$visitId/completed'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'attraction': name, 'park': selectedPark}),
    ),
  );

  Future<void> undoActivity(String id) => changeProgress(
    () => http.delete(
      Uri.parse('$apiUrl/visits/$visitId/completed/${Uri.encodeComponent(id)}'),
    ),
  );

  Future<void> resetPark(String park) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Reset completed activities?'),
        content: Text(
          'Reset all completed activities in ${parkNames[park]}? Other parks will not be affected.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Reset'),
          ),
        ],
      ),
    );
    if (!mounted || confirmed != true) return;
    await changeProgress(
      () => http.delete(
        Uri.parse('$apiUrl/visits/$visitId/completed')
            .replace(queryParameters: {'park': park}),
      ),
    );
  }

  Future<void> changeProgress(Future<http.Response> Function() request) async {
    if (savingActivity || !visitReady) return;

    setState(() {
      savingActivity = true;
      visitMessage = null;
    });

    try {
      final response = await request().timeout(const Duration(seconds: 15));

      if (response.statusCode != 200) {
        throw Exception('Could not save activity');
      }

      final data = jsonDecode(response.body);

      if (!mounted) return;

      setState(() {
        readProgress(data);
        ++_requestVersion;
        recommendations = [];
        loading = false;
      });

      await loadRecommendations();
    } catch (error) {
      if (!mounted) return;

      setState(() {
        visitMessage = 'Could not save your progress.';
      });
    } finally {
      if (mounted) {
        setState(() {
          savingActivity = false;
        });
      }
    }
  }

  // ==========================================
  // RECOMMENDATION CARD
  // ==========================================

  bool _directionsLoading = false;

  Future<void> openDirections(String attraction) async {
    if (_directionsLoading || !_appActive || !mounted) return;
    final position = currentPosition;
    if (!automaticLocation ||
        locationLoading ||
        position == null ||
        evaluatePosition(position) != GpsQuality.precise) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Directions require a recent, precise GPS location.'),
        ),
      );
      return;
    }
    final park = selectedPark;
    final version = _locationVersion;
    final client = http.Client();
    setState(() => _directionsLoading = true);
    try {
      final route =
          await NavigationService(
            baseUrl: Uri.parse(apiUrl),
            client: client,
          ).route(
            park: park,
            origin: LatLng(position.latitude, position.longitude),
            attraction: attraction,
          );
      if (!mounted ||
          !_appActive ||
          !automaticLocation ||
          selectedPark != park ||
          version != _locationVersion ||
          currentPosition != position ||
          evaluatePosition(position) != GpsQuality.precise) {
        return;
      }
      if (!route.available) {
        final message = switch (route.reason) {
          'entrance_unavailable' => 'No mapped entrance for this attraction.',
          'origin_outside_routable_area' =>
            'Your location is outside the mapped walking area.',
          'network_route_unavailable' =>
            'No connected walking route is available.',
          _ => 'Directions unavailable.',
        };
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(message)));
        return;
      }
      await Navigator.of(context).push<void>(
        MaterialPageRoute<void>(
          builder: (_) => NavigationMapPage(
            park: park,
            origin: route.origin,
            destination: route.destination,
            path: route.path,
            route: route,
            positionSource: NavigationGps.positions,
            requestRoute: (origin) => NavigationService(
              baseUrl: Uri.parse(apiUrl),
              client: client,
            ).route(park: park, origin: origin, attraction: attraction),
          ),
        ),
      );
    } catch (_) {
      if (mounted &&
          _appActive &&
          version == _locationVersion &&
          selectedPark == park) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Could not load directions. Please try again.'),
          ),
        );
      }
    } finally {
      client.close();
      if (mounted) setState(() => _directionsLoading = false);
    }
  }

  Future<void> browseDestinations() async {
    final park = selectedPark;
    final area = selectedArea;
    final position = currentPosition;
    final useGps =
        automaticLocation &&
        position != null &&
        evaluatePosition(position) == GpsQuality.precise;
    final version = _locationVersion;
    try {
      final response = await http
          .post(
            Uri.parse('$apiUrl/attractions/${useGps ? "gps" : "browse"}'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'park': park,
              if (useGps) ...{
                'latitude': position.latitude,
                'longitude': position.longitude,
              } else
                'area': area,
              'completed': <String>[],
            }),
          )
          .timeout(const Duration(seconds: 20));
      if (!mounted ||
          !_appActive ||
          park != selectedPark ||
          version != _locationVersion)
        return;
      if (response.statusCode != 200) throw Exception('Catalog unavailable');
      final data = jsonDecode(response.body) as Map;
      final items = (data['attractions'] as List).cast<Map>();
      final name = await showDialog<String>(
        context: context,
        builder: (context) {
          String query = '';
          bool nearby = false;
          return StatefulBuilder(
            builder: (context, update) {
              final visible = items.where((item) {
                final minutes = item['walking_minutes'];
                return item['name'].toString().toLowerCase().contains(query) &&
                    (!nearby || (minutes is num && minutes <= 10));
              }).toList();
              return AlertDialog(
                title: const Text('Browse attractions'),
                content: SizedBox(
                  width: double.maxFinite,
                  height: 420,
                  child: Column(
                    children: [
                      TextField(
                        decoration: const InputDecoration(
                          labelText: 'Search attractions',
                        ),
                        onChanged: (value) =>
                            update(() => query = value.toLowerCase()),
                      ),
                      SwitchListTile(
                        title: const Text('Within 10 minutes'),
                        value: nearby,
                        onChanged: (value) => update(() => nearby = value),
                      ),
                      const Text(
                        'Listed independently of opening status and recommendations.',
                      ),
                      Expanded(
                        child: ListView.builder(
                          itemCount: visible.length,
                          itemBuilder: (context, index) {
                            final item = visible[index];
                            final minutes = item['walking_minutes'];
                            return ListTile(
                              title: Text(item['name'].toString()),
                              subtitle: Text(
                                '${item["area"]} · ${minutes == null ? "Walk unknown" : "$minutes min estimated"} · Score: ${item["score"]} · Wait: ${item["wait_time"] ?? "unknown"} · ${item["availability"]}',
                              ),
                              trailing: item['mapped_destination'] == true
                                  ? TextButton(
                                      onPressed: () => Navigator.pop(
                                        context,
                                        item['name'].toString(),
                                      ),
                                      child: const Text('Directions'),
                                    )
                                  : const Text('Not mapped'),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(context),
                    child: const Text('Close'),
                  ),
                ],
              );
            },
          );
        },
      );
      if (name != null && mounted && _appActive && selectedPark == park) {
        await openDirections(name);
      }
    } catch (_) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Could not load attractions. Please try again.'),
          ),
        );
    }
  }

  Widget buildRecommendationMap() {
    final markers = <Marker>[];
    int? selected;
    for (var i = 0; i < recommendations.length; i++) {
      final item = recommendations[i];
      final access = item['map_access'];
      if (access is! Map) continue;
      final lat = access['latitude'];
      final lon = access['longitude'];
      if (lat is! num ||
          lon is! num ||
          !lat.isFinite ||
          !lon.isFinite ||
          lat.abs() > 90 ||
          lon.abs() > 180)
        continue;
      final name = item['name']?.toString();
      if (name == null) continue;
      if (name == _selectedMapName) selected = i;
      final color =
          item['availability'] == 'closed' ||
              item['availability'] == 'unavailable'
          ? Colors.grey
          : switch (int.tryParse('${item['priority']}')) {
              1 => const Color(0xFFDC2626),
              2 => const Color(0xFFCA8A04),
              3 => const Color(0xFF16A34A),
              _ => Colors.grey,
            };
      markers.add(
        Marker(
          point: LatLng(lat.toDouble(), lon.toDouble()),
          width: 36,
          height: 36,
          child: Semantics(
            button: true,
            label: 'Recommendation ${i + 1}: $name',
            child: GestureDetector(
              onTap: () => setState(() => _selectedMapName = name),
              child: Container(
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: color,
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: Colors.white,
                    width: name == _selectedMapName ? 4 : 2,
                  ),
                ),
                child: Text(
                  '${i + 1}',
                  style: const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),
          ),
        ),
      );
    }
    final count = markers.length;
    final position = currentPosition;
    final gps =
        automaticLocation &&
            position != null &&
            evaluatePosition(position) == GpsQuality.precise
        ? LatLng(position.latitude, position.longitude)
        : null;
    if (gps != null) {
      markers.add(
        Marker(
          point: gps,
          child: const Icon(Icons.my_location, color: Colors.blue),
        ),
      );
    }
    final center = switch (selectedPark) {
      'AK' => const LatLng(28.358, -81.590),
      'EPCOT' => const LatLng(28.374, -81.549),
      'HS' => const LatLng(28.357, -81.560),
      _ => const LatLng(28.419, -81.581),
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          height: 360,
          child: ParkFlatMap(
            park: selectedPark,
            center: gps ?? center,
            gps: gps,
            markers: markers,
          ),
        ),
        const Text(
          '© OpenStreetMap contributors — openstreetmap.org/copyright',
        ),
        Text(
          '$count of ${recommendations.length} activities mapped. Pins indicate mapped access, not verified entrances.',
        ),
        if (selected != null)
          buildRecommendationCard(
            Map<String, dynamic>.from(recommendations[selected]),
            selected,
          ),
      ],
    );
  }

  Widget buildRecommendationCard(Map<String, dynamic> item, int index) {
    final name = item['name']?.toString() ?? 'Unknown';
    final priority = int.tryParse('${item['priority']}');
    final closed = item['availability'] == 'closed';
    final scheme = Theme.of(context).colorScheme;
    final dark = scheme.brightness == Brightness.dark;
    final accent = closed
        ? Colors.grey
        : switch (priority) {
            1 => dark ? const Color(0xFFF87171) : const Color(0xFFDC2626),
            2 => dark ? const Color(0xFFFACC15) : const Color(0xFFCA8A04),
            3 => dark ? const Color(0xFF4ADE80) : const Color(0xFF16834E),
            _ => Colors.grey,
          };
    final walking = item['walking_minutes'];
    final wait = item['wait_time'];
    final estimated =
        item['walking_quality'] == 'area_estimate' ||
        item['walking_quality'] == 'intra_area_estimate';
    Widget metric(IconData icon, String value, String label) => Container(
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(
        color: scheme.surfaceContainerLow,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        children: [
          Icon(icon, size: 18),
          Text(value, style: const TextStyle(fontWeight: FontWeight.bold)),
          Text(label),
        ],
      ),
    );
    return Card(
      color: scheme.surface,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: scheme.outlineVariant),
      ),
      margin: const EdgeInsets.only(bottom: 10),
      clipBehavior: Clip.antiAlias,
      child: Container(
        decoration: BoxDecoration(
          border: Border(left: BorderSide(color: accent, width: 5)),
        ),
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Semantics(
                  label: 'Priority ${priority ?? "unknown"}',
                  child: Text(
                    '#${index + 1}',
                    style: TextStyle(
                      color: accent,
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    name,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Column(
                  children: [
                    Text(
                      '${item['score'] ?? "—"}',
                      style: TextStyle(
                        color: accent,
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const Text('Score'),
                  ],
                ),
              ],
            ),
            if (closed) const Text('Closed'),
            if (!closed && item['availability'] != 'open')
              const Text('Availability not verified'),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: metric(
                    Icons.directions_walk,
                    walking == null
                        ? 'Unknown'
                        : '${estimated ? "~" : ""}$walking min',
                    'Walk',
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: metric(
                    Icons.schedule,
                    wait == null ? 'Unknown' : '$wait min',
                    'Wait',
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed:
                        _directionsLoading || !visitReady || locationLoading
                        ? null
                        : () => openDirections(name),
                    child: const Text('Directions'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton(
                    onPressed: savingActivity || !visitReady || locationLoading
                        ? null
                        : () => completeActivity(name),
                    child: const Text('Completed'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  // ==========================================
  // MAIN INTERFACE
  // ==========================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'Park Navigator',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        backgroundColor: const Color(0xFF17304E),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            tooltip: 'Refresh recommendations',
            onPressed: loading || !visitReady ? null : loadRecommendations,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),

      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.explore_outlined),
            label: 'Today',
          ),
          NavigationDestination(
            icon: Icon(Icons.map_outlined),
            label: 'Explore',
          ),
          NavigationDestination(icon: Icon(Icons.checklist), label: 'My Plan'),
          NavigationDestination(
            icon: Icon(Icons.settings_outlined),
            label: 'Settings',
          ),
        ],
      ),
      body: _tab == 1
          ? ExplorePark(
              key: ValueKey(selectedPark),
              park: selectedPark,
              api: apiUrl,
              gps:
                  automaticLocation &&
                      currentPosition != null &&
                      evaluatePosition(currentPosition!) == GpsQuality.precise
                  ? LatLng(
                      currentPosition!.latitude,
                      currentPosition!.longitude,
                    )
                  : null,
            )
          : _tab == 2
          ? PreferencesPage(
              api: apiUrl,
              user: visitId,
              initialPark: selectedPark,
              onSaved: loadRecommendations,
            )
          : _tab == 3
          ? ListView(
              padding: const EdgeInsets.all(20),
              children: [
                const Text('Appearance'),
                for (final mode in ThemeMode.values)
                  RadioListTile<ThemeMode>(
                    title: Text(mode.name),
                    value: mode,
                    groupValue: widget.themeMode,
                    onChanged: (v) {
                      if (v != null) widget.onTheme?.call(v);
                    },
                  ),
                ListTile(
                  title: const Text('Location and progress'),
                  subtitle: const Text('Manage in Today'),
                  onTap: () => setState(() => _tab = 0),
                ),
              ],
            )
          : Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 850),
                child: ListView(
                  key: const PageStorageKey('park_recommendations'),
                  padding: const EdgeInsets.all(20),
                  children: [
                    const Text(
                      'Your park companion',
                      style: TextStyle(
                        fontSize: 25,
                        fontWeight: FontWeight.bold,
                      ),
                    ),

                    const SizedBox(height: 8),

                    const Text(
                      'Find the best thing to do next.',
                      style: TextStyle(fontSize: 15),
                    ),

                    const SizedBox(height: 20),

                    SwitchListTile(
                      title: const Text('Automatic location'),
                      subtitle: const Text(
                        'Use GPS to identify your park and area',
                      ),
                      value: automaticLocation,
                      onChanged: (value) {
                        ++_locationVersion;
                        ++_requestVersion;

                        setState(() {
                          automaticLocation = value;
                          currentPosition = null;
                          locationLoading = false;
                          loading = false;
                          recommendations = [];
                          locationMessage = value
                              ? 'Waiting for GPS location.'
                              : 'Manual location selected.';
                        });

                        if (value) {
                          updateAutomaticLocation();
                        } else {
                          saveManualLocation();
                        }
                      },
                    ),

                    SizedBox(
                      height: 4,
                      child: locationLoading
                          ? const LinearProgressIndicator()
                          : null,
                    ),

                    if (locationMessage != null)
                      Padding(
                        padding: const EdgeInsets.all(8),
                        child: Text(locationMessage!),
                      ),

                    const SizedBox(height: 12),

                    OutlinedButton.icon(
                      onPressed: locationLoading || !visitReady
                          ? null
                          : automaticLocation
                          ? () => updateAutomaticLocation(forceRefresh: true)
                          : saveManualLocation,
                      icon: const Icon(Icons.my_location),
                      label: Text(
                        automaticLocation
                            ? 'Update my location'
                            : 'Save manual location',
                      ),
                    ),

                    const SizedBox(height: 16),

                    ExpansionTile(
                      key: const PageStorageKey<String>(
                        'manual_location_expansion',
                      ),
                      title: const Text('Set location manually'),
                      leading: const Icon(Icons.edit_location_alt_outlined),
                      initiallyExpanded: false,
                      onExpansionChanged: (expanded) {
                        setState(() {
                          manualLocationExpanded = expanded;
                        });
                      },
                      children: [
                        Padding(
                          padding: const EdgeInsets.all(12),
                          child: Column(
                            children: [
                              DropdownButtonFormField<String>(
                                key: ValueKey('park_$selectedPark'),
                                initialValue: selectedPark,
                                decoration: const InputDecoration(
                                  labelText: 'Select park',
                                  border: OutlineInputBorder(),
                                ),
                                items: parkNames.entries
                                    .map(
                                      (entry) => DropdownMenuItem(
                                        value: entry.key,
                                        child: Text(entry.value),
                                      ),
                                    )
                                    .toList(),
                                onChanged: (value) {
                                  if (value != null) {
                                    changePark(value);
                                  }
                                },
                              ),

                              const SizedBox(height: 16),

                              DropdownButtonFormField<String>(
                                key: ValueKey('${selectedPark}_$selectedArea'),
                                initialValue: selectedArea,
                                decoration: const InputDecoration(
                                  labelText: 'Current area',
                                  border: OutlineInputBorder(),
                                ),
                                items: parkAreas[selectedPark]!
                                    .map(
                                      (area) => DropdownMenuItem(
                                        value: area,
                                        child: Text(area),
                                      ),
                                    )
                                    .toList(),
                                onChanged: (value) {
                                  if (value != null) {
                                    changeArea(value);
                                  }
                                },
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),

                    const SizedBox(height: 16),

                    OutlinedButton.icon(
                      onPressed:
                          visitReady && !locationLoading && !_directionsLoading
                          ? browseDestinations
                          : null,
                      icon: const Icon(Icons.search),
                      label: const Text('Browse all attractions / Nearby'),
                    ),

                    SwitchListTile(
                      title: const Text('Nearby only'),
                      subtitle: const Text(
                        'Restrict main list to 10 minutes; others remain below',
                      ),
                      value: nearbyOnly,
                      onChanged: (value) {
                        setState(() {
                          nearbyOnly = value;
                        });

                        loadRecommendations();
                      },
                    ),

                    const SizedBox(height: 12),

                    if (visitLoading) ...[
                      const LinearProgressIndicator(),
                      const SizedBox(height: 12),
                    ],

                    if (visitMessage != null) ...[
                      Card(
                        color: Theme.of(context).colorScheme.secondaryContainer,
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Text(
                            visitMessage!,
                            style: TextStyle(
                              color: Theme.of(context)
                                  .colorScheme
                                  .onSecondaryContainer,
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],

                    FilledButton.icon(
                      onPressed: loading || !visitReady
                          ? null
                          : loadRecommendations,
                      icon: const Icon(Icons.auto_awesome),
                      label: const Text('Find best activities'),
                    ),

                    const SizedBox(height: 24),

                    SizedBox(
                      height: 4,
                      child: loading ? const LinearProgressIndicator() : null,
                    ),

                    if (errorMessage != null)
                      Card(
                        color: Theme.of(context).colorScheme.errorContainer,
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Text(
                            errorMessage!,
                            style: TextStyle(
                              color: Theme.of(context)
                                  .colorScheme
                                  .onErrorContainer,
                            ),
                          ),
                        ),
                      ),

                    if (visitReady &&
                        (recommendations.isNotEmpty ||
                            (!loading && errorMessage == null))) ...[
                      const Text(
                        'Nearby recommendations',
                        style: TextStyle(
                          fontSize: 22,
                          fontWeight: FontWeight.bold,
                        ),
                      ),

                      const SizedBox(height: 16),

                      if (recommendations.isEmpty)
                        const Text('No recommendations available right now.'),

                      SegmentedButton<bool>(
                        segments: const [
                          ButtonSegment(
                            value: false,
                            label: Text('List'),
                            icon: Icon(Icons.list),
                          ),
                          ButtonSegment(
                            value: true,
                            label: Text('Map'),
                            icon: Icon(Icons.map),
                          ),
                        ],
                        selected: {_showRecommendationMap},
                        onSelectionChanged: (value) => setState(
                          () => _showRecommendationMap = value.first,
                        ),
                      ),
                      const SizedBox(height: 12),
                      if (_showRecommendationMap) buildRecommendationMap(),
                      if (!_showRecommendationMap) ...[
                        for (int i = 0; i < recommendations.length; i++)
                          if (recommendations[i]['primary'] == true &&
                              (!nearbyOnly ||
                                  (recommendations[i]['walking_minutes']
                                          is num &&
                                      recommendations[i]['walking_minutes'] <=
                                          10)))
                            buildRecommendationCard(
                              Map<String, dynamic>.from(recommendations[i]),
                              i,
                            ),
                        ExpansionTile(
                          key: PageStorageKey<String>('other_$selectedPark'),
                          title: const Text('Other activities in this area'),
                          initiallyExpanded: true,
                          children: [
                            for (int i = 0; i < recommendations.length; i++)
                              if (recommendations[i]['current_area'] == true &&
                                  (recommendations[i]['primary'] != true ||
                                      (nearbyOnly &&
                                          !(recommendations[i]['walking_minutes']
                                                  is num &&
                                              recommendations[i]['walking_minutes'] <=
                                                  10))))
                                buildRecommendationCard(
                                  Map<String, dynamic>.from(recommendations[i]),
                                  i,
                                ),
                          ],
                        ),
                        ExpansionTile(
                          key: PageStorageKey<String>(
                            'other_regions_$selectedPark',
                          ),
                          title: const Text(
                            'Other regions — scores and queues',
                          ),
                          children: [
                            for (int i = 0; i < recommendations.length; i++)
                              if (recommendations[i]['current_area'] != true &&
                                  (recommendations[i]['primary'] != true ||
                                      (nearbyOnly &&
                                          !(recommendations[i]['walking_minutes']
                                                  is num &&
                                              recommendations[i]['walking_minutes'] <=
                                                  10))))
                                buildRecommendationCard(
                                  Map<String, dynamic>.from(recommendations[i]),
                                  i,
                                ),
                          ],
                        ),
                      ],
                    ],

                    const SizedBox(height: 24),

                    ExpansionTile(
                      key: PageStorageKey<String>('completed_$selectedPark'),
                      title: Text(
                        'Completed activities: ${completedForPark(selectedPark).length}',
                      ),
                      initiallyExpanded: false,
                      children: [
                        if (completedForPark(selectedPark).isEmpty)
                          const ListTile(
                            title: Text('No completed activities'),
                          ),
                        for (final item in completedForPark(selectedPark))
                          ListTile(
                            leading: const Icon(
                              Icons.check_circle,
                              color: Colors.green,
                            ),
                            title: Text(item['name'].toString()),
                            trailing: TextButton(
                              onPressed: savingActivity || !visitReady
                                  ? null
                                  : () => undoActivity(
                                      item['activity_id'].toString(),
                                    ),
                              child: const Text('Undo'),
                            ),
                          ),
                        if (completedForPark(selectedPark).isNotEmpty)
                          OutlinedButton(
                            onPressed: savingActivity || !visitReady
                                ? null
                                : () => resetPark(selectedPark),
                            child: const Text('Reset park progress'),
                          ),
                      ],
                    ),
                    if (unresolvedActivities.isNotEmpty)
                      Text(
                        '${unresolvedActivities.length} legacy activities could not be assigned to a park.',
                      ),
                  ],
                ),
              ),
            ),
    );
  }
}
