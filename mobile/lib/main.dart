import 'dart:convert';

import 'package:geolocator/geolocator.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() {
  runApp(const DisneyNavigatorApp());
}

class DisneyNavigatorApp extends StatelessWidget {
  const DisneyNavigatorApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Disney Navigator',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF246B8F)),
        useMaterial3: true,
        scaffoldBackgroundColor: const Color(0xFFF5F8FA),
      ),
      home: const NavigatorHome(),
    );
  }
}

class NavigatorHome extends StatefulWidget {
  const NavigatorHome({super.key});

  @override
  State<NavigatorHome> createState() => _NavigatorHomeState();
}

class _NavigatorHomeState extends State<NavigatorHome> {
  static const String apiUrl = 'http://127.0.0.1:8000';
  bool automaticLocation = true;
  bool locationLoading = false;

  String? locationMessage;

  Position? currentPosition;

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

  final String selectedUser = 'karolina';
  String selectedPark = 'AK';
  String selectedArea = 'Discovery Island';

  bool nearbyOnly = false;
  bool loading = false;
  bool visitLoading = false;
  bool savingActivity = false;
  bool visitReady = false;

  String? errorMessage;
  String? visitMessage;

  List<dynamic> recommendations = [];
  final Set<String> completed = {};

  int _requestVersion = 0;
  int _visitorVersion = 0;

  @override
  void initState() {
    super.initState();
    initializeApp();
  }

  // ==========================================
  // TIME
  // ==========================================

  String getCurrentTime() {
    final now = DateTime.now();

    final hour = now.hour.toString().padLeft(2, '0');
    final minute = now.minute.toString().padLeft(2, '0');

    return '$hour:$minute';
  }

  // ==========================================
  // AREA NORMALIZATION
  // ==========================================

  String? areaFromCanonicalId(String park, String? areaId) {
    if (areaId == null) return null;

    final aliases = <String, String>{
      'AK_PANDORA': 'Pandora',
      'AK_DISCOVERY_ISLAND': 'Discovery Island',
      'AK_AFRICA': 'Africa',
      'AK_ASIA': 'Asia',
      'AK_OASIS': 'Oasis',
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
    };

    final area = aliases[areaId];

    if (area != null && parkAreas[park]!.contains(area)) {
      return area;
    }

    if (parkAreas[park]!.contains(areaId)) {
      return areaId;
    }

    return null;
  }

  // ==========================================
  // INITIALIZATION
  // ==========================================

  Future<void> initializeApp() async {
    final version = ++_visitorVersion;

    setState(() {
      visitReady = false;
      recommendations = [];
      errorMessage = null;
    });

    final success = await loadVisit(version);

    if (!mounted || version != _visitorVersion) return;

    if (success) {
      setState(() {
        visitReady = true;
      });

      await loadRecommendations();
    }

    if (automaticLocation) {
      await updateAutomaticLocation();
    }
  }

  // ==========================================
  // LOAD VISITOR STATE
  // ==========================================

  Future<bool> loadVisit(int version) async {
    setState(() {
      visitLoading = true;
      visitMessage = null;
    });

    final user = selectedUser;

    try {
      final response = await http
          .get(Uri.parse('$apiUrl/visits/$user'))
          .timeout(const Duration(seconds: 15));

      if (!mounted || version != _visitorVersion) {
        return false;
      }

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);

        if (data is! Map<String, dynamic>) {
          throw const FormatException('Unexpected visit response');
        }

        final savedCompleted = List<String>.from(data['completed'] ?? []);

        final savedPark = data['park']?.toString();
        final savedArea = data['area']?.toString();

        setState(() {
          completed
            ..clear()
            ..addAll(savedCompleted);

          if (savedPark != null && parkAreas.containsKey(savedPark)) {
            selectedPark = savedPark;

            selectedArea =
                areaFromCanonicalId(savedPark, savedArea) ??
                parkAreas[savedPark]!.first;
          }
        });

        return true;
      }

      if (response.statusCode == 404) {
        return await createVisit(version, user);
      }

      setState(() {
        visitMessage =
            'Could not load saved progress. '
            'HTTP ${response.statusCode}.';
      });

      return false;
    } catch (error) {
      if (mounted && version == _visitorVersion) {
        setState(() {
          visitMessage =
              'Could not connect to saved visit. '
              'Check that FastAPI is running.';
        });
      }

      return false;
    } finally {
      if (mounted && version == _visitorVersion) {
        setState(() {
          visitLoading = false;
        });
      }
    }
  }

  // ==========================================
  // CREATE VISIT
  // ==========================================

  Future<bool> createVisit(int version, String user) async {
    final response = await http
        .post(
          Uri.parse('$apiUrl/visits'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'user_id': user,
            'park': selectedPark,
            'area': selectedArea,
            'completed': <String>[],
            'notifications_enabled': true,
            'active': true,
          }),
        )
        .timeout(const Duration(seconds: 15));

    if (!mounted || version != _visitorVersion) {
      return false;
    }

    if (response.statusCode != 200) {
      throw Exception('Could not create visit: ${response.statusCode}');
    }

    final data = jsonDecode(response.body);

    if (data is! Map<String, dynamic>) {
      throw const FormatException('Unexpected visit response');
    }

    setState(() {
      completed
        ..clear()
        ..addAll(List<String>.from(data['completed'] ?? []));
    });

    return true;
  }

  Future<void> updateAutomaticLocation() async {
    if (!automaticLocation || locationLoading) return;

    setState(() {
      locationLoading = true;
      locationMessage = null;
    });

    try {
      bool enabled = await Geolocator.isLocationServiceEnabled();

      if (!enabled) {
        throw Exception('Location services are disabled.');
      }

      LocationPermission permission = await Geolocator.checkPermission();

      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }

      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        throw Exception('Location permission was denied.');
      }

      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: Duration(seconds: 15),
        ),
      );

      final uri = Uri.parse('$apiUrl/location/auto').replace(
        queryParameters: {
          'latitude': position.latitude.toString(),
          'longitude': position.longitude.toString(),
        },
      );

      final response = await http.get(uri).timeout(const Duration(seconds: 15));

      if (!mounted) return;

      if (response.statusCode == 404) {
        setState(() {
          currentPosition = position;
          locationMessage = 'You are outside the registered Disney parks.';
        });

        return;
      }

      if (response.statusCode != 200) {
        throw Exception('Location API error');
      }

      final data = jsonDecode(response.body);
      final location = data['location'];

      final park = location['park']?.toString();
      final areaId = location['area_id']?.toString();

      if (park == null || !parkAreas.containsKey(park)) {
        throw Exception('Unknown park');
      }

      final area = areaFromCanonicalId(park, areaId);

      if (area == null) {
        throw Exception('Could not identify the park area');
      }

      final locationChanged = selectedPark != park || selectedArea != area;

      setState(() {
        currentPosition = position;
        selectedPark = park;
        selectedArea = area;
        locationMessage = 'Location updated automatically.';
      });

      if (locationChanged) {
        await loadRecommendations();
      }
    } catch (error) {
      if (!mounted) return;

      setState(() {
        locationMessage =
            'Automatic location unavailable. '
            'You can use manual location instead.';
      });
    } finally {
      if (mounted) {
        setState(() {
          locationLoading = false;
        });
      }
    }
  }

  // ==========================================
  // LOAD RECOMMENDATIONS
  // ==========================================

  Future<void> loadRecommendations() async {
    final version = ++_requestVersion;

    final park = selectedPark;
    final area = selectedArea;
    final user = selectedUser;
    final nearby = nearbyOnly;

    setState(() {
      loading = true;
      errorMessage = null;
    });

    try {
      final uri = Uri.parse('$apiUrl/recommendations')
          .replace(queryParameters: nearby ? {'max_walking': '10'} : null);

      final response = await http
          .post(
            uri,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'park': park,
              'area': area,
              'current_time': getCurrentTime(),
              'completed': completed.toList(),
            }),
          )
          .timeout(const Duration(seconds: 20));

      if (!mounted || version != _requestVersion || user != selectedUser) {
        return;
      }

      if (response.statusCode != 200) {
        setState(() {
          errorMessage =
              'Recommendation request failed. '
              'HTTP ${response.statusCode}.';
        });

        return;
      }

      final data = jsonDecode(response.body);

      if (data is! List) {
        throw const FormatException('Unexpected recommendation response');
      }

      setState(() {
        recommendations = data;
      });
    } catch (error) {
      if (!mounted || version != _requestVersion) {
        return;
      }

      setState(() {
        errorMessage =
            'Could not load recommendations. '
            'Check the FastAPI connection.';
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
  // CHANGE VISITOR
  // ==========================================

  Future<void> changeVisitor(String user) async {
    if (user == selectedUser) return;

    ++_requestVersion;

    setState(() {
      selectedUser = user;
      selectedPark = 'AK';
      selectedArea = 'Discovery Island';

      completed.clear();
      recommendations = [];

      loading = false;
      errorMessage = null;
      visitMessage = null;
      visitReady = false;
    });

    await initializeApp();
  }

  // ==========================================
  // CHANGE PARK
  // ==========================================

  void changePark(String park) {
    ++_requestVersion;

    setState(() {
      selectedPark = park;
      selectedArea = parkAreas[park]!.first;
      recommendations = [];
    });

    loadRecommendations();
  }

  // ==========================================
  // CHANGE AREA
  // ==========================================

  void changeArea(String area) {
    ++_requestVersion;

    setState(() {
      selectedArea = area;
      recommendations = [];
    });

    loadRecommendations();
  }

  // ==========================================
  // COMPLETE ACTIVITY
  // ==========================================

  Future<void> completeActivity(String name) async {
    if (savingActivity || !visitReady) return;

    final user = selectedUser;
    final version = _visitorVersion;

    setState(() {
      savingActivity = true;
      visitMessage = null;
    });

    try {
      final response = await http
          .post(
            Uri.parse('$apiUrl/visits/$user/completed'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'attraction': name}),
          )
          .timeout(const Duration(seconds: 15));

      if (!mounted || version != _visitorVersion || user != selectedUser) {
        return;
      }

      if (response.statusCode != 200) {
        throw Exception('Could not save activity');
      }

      final data = jsonDecode(response.body);

      if (data is! Map<String, dynamic>) {
        throw const FormatException('Unexpected progress response');
      }

      setState(() {
        completed
          ..clear()
          ..addAll(List<String>.from(data['completed'] ?? []));
      });

      await loadRecommendations();
    } catch (error) {
      if (mounted && version == _visitorVersion) {
        setState(() {
          visitMessage =
              'Could not save your progress. '
              'Please try again.';
        });
      }
    } finally {
      if (mounted && version == _visitorVersion) {
        setState(() {
          savingActivity = false;
        });
      }
    }
  }

  // ==========================================
  // RECOMMENDATION CARD
  // ==========================================

  Widget buildRecommendationCard(Map<String, dynamic> item, int index) {
    final name = item['name']?.toString() ?? 'Unknown';
    final category = item['category']?.toString() ?? '';
    final destinationArea = item['area']?.toString() ?? 'Unknown area';

    final score = item['score'];
    final walking = item['walking_minutes'];
    final wait = item['wait_time'];

    final availability = item['availability']?.toString() ?? 'unknown';
    final availabilityVerified = category == 'character'
        ? item['data_quality']?['availability_verified'] == true
        : availability == 'open';

    final reasons = item['reasons'] is List
        ? (item['reasons'] as List)
            .where(
              (reason) =>
                  reason.toString().toLowerCase() !=
                  'availability not verified',
            )
            .toList()
        : [];

    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      elevation: 1,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '#${index + 1}  $name',
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 8),

            Text(
              category.toUpperCase(),
              style: const TextStyle(
                color: Color(0xFF246B8F),
                fontWeight: FontWeight.w600,
              ),
            ),

            if (category == 'ride' ||
              category == 'special' ||
              category == 'character') ...[

              const SizedBox(height: 8),

              Row(
                children: [
                  Icon(
                    availabilityVerified
                        ? Icons.check_circle_outline
                        : Icons.help_outline,
                    size: 18,
                    color: availability == 'open'
                        ? Colors.green
                        : Colors.orange,
                  ),

                  const SizedBox(width: 6),

                  Expanded(
                    child: Text(
                      availability == 'open'
                          ? 'Reported open'
                          : 'Availability not verified',
                    ),
                  ),
                ],
              ),
            ],

            const SizedBox(height: 10),

            Row(
              children: [
                const Icon(
                  Icons.location_on_outlined,
                  size: 18,
                  color: Color(0xFF246B8F),
                ),

                const SizedBox(width: 6),

                Expanded(child: Text('Location: $destinationArea')),
              ],
            ),

            const SizedBox(height: 12),

            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                Chip(
                  avatar: const Icon(Icons.directions_walk, size: 18),
                  label: Text(
                    walking == null ? 'Walk unknown' : '$walking min walk',
                  ),
                ),

                Chip(
                  avatar: const Icon(Icons.schedule, size: 18),
                  label: Text(
                    wait == null ? 'Wait unavailable' : '$wait min wait',
                  ),
                ),

                Chip(label: Text('Score: $score')),
              ],
            ),

            const SizedBox(height: 10),

            for (final reason in reasons)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text('• $reason'),
              ),

            const SizedBox(height: 12),

            Align(
              alignment: Alignment.centerRight,
              child: FilledButton.icon(
                onPressed: savingActivity || !visitReady
                    ? null
                    : () => completeActivity(name),
                icon: const Icon(Icons.check),
                label: const Text('Mark completed'),
              ),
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
          'Disney Navigator',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        backgroundColor: const Color(0xFFDCEEF7),
        actions: [
          IconButton(
            tooltip: 'Refresh recommendations',
            onPressed: loading || !visitReady ? null : loadRecommendations,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),

      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 850),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const Text(
                'Your park companion',
                style: TextStyle(fontSize: 25, fontWeight: FontWeight.bold),
              ),

              const SizedBox(height: 8),

              const Text(
                'Find the best thing to do next.',
                style: TextStyle(fontSize: 15),
              ),

              const SizedBox(height: 20),

              SwitchListTile(
                title: const Text('Automatic location'),
                subtitle: const Text('Use GPS to identify your park and area'),
                value: automaticLocation,
                onChanged: (value) {
                  setState(() {
                    automaticLocation = value;
                  });

                  if (value) {
                    updateAutomaticLocation();
                  }
                },
              ),

              if (locationLoading) const LinearProgressIndicator(),

              if (locationMessage != null)
                Padding(
                  padding: const EdgeInsets.all(8),
                  child: Text(locationMessage!),
                ),

              const SizedBox(height: 12),

              OutlinedButton.icon(
                onPressed: locationLoading ? null : updateAutomaticLocation,
                icon: const Icon(Icons.my_location),
                label: const Text('Update my location'),
              ),

              const SizedBox(height: 24),
              
              // PARK SELECTOR
              DropdownButtonFormField<String>(
                key: ValueKey('park_$selectedUser'),
                initialValue: selectedPark,
                decoration: const InputDecoration(
                  labelText: 'Select park',
                  border: OutlineInputBorder(),
                ),
                items: parkNames.entries.map((entry) {
                  return DropdownMenuItem(
                    value: entry.key,
                    child: Text(entry.value),
                  );
                }).toList(),
                onChanged: visitLoading
                    ? null
                    : (value) {
                        if (value != null) {
                          changePark(value);
                        }
                      },
              ),

              const SizedBox(height: 16),

              // AREA SELECTOR
              DropdownButtonFormField<String>(
                key: ValueKey('${selectedUser}_$selectedPark'),
                initialValue: selectedArea,
                decoration: const InputDecoration(
                  labelText: 'Current area',
                  border: OutlineInputBorder(),
                ),
                items: parkAreas[selectedPark]!
                    .map(
                      (area) =>
                          DropdownMenuItem(value: area, child: Text(area)),
                    )
                    .toList(),
                onChanged: visitLoading
                    ? null
                    : (value) {
                        if (value != null) {
                          changeArea(value);
                        }
                      },
              ),

              const SizedBox(height: 20),

              // NEARBY FILTER
              SwitchListTile(
                title: const Text('Nearby only'),
                subtitle: const Text(
                  'Show activities within 10 minutes walking',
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
                  color: const Color(0xFFFFF3CD),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(visitMessage!),
                  ),
                ),
                const SizedBox(height: 12),
              ],

              FilledButton.icon(
                onPressed: loading || !visitReady ? null : loadRecommendations,
                icon: const Icon(Icons.auto_awesome),
                label: const Text('Find best activities'),
              ),

              const SizedBox(height: 24),

              if (loading) const Center(child: CircularProgressIndicator()),

              if (errorMessage != null)
                Card(
                  color: const Color(0xFFFFE8E8),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Text(errorMessage!),
                  ),
                ),

              if (!loading && errorMessage == null && visitReady) ...[
                const Text(
                  'Top recommendations',
                  style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
                ),

                const SizedBox(height: 16),

                if (recommendations.isEmpty)
                  const Text('No recommendations available right now.'),

                for (int i = 0; i < recommendations.length; i++)
                  buildRecommendationCard(
                    Map<String, dynamic>.from(recommendations[i]),
                    i,
                  ),
              ],

              const SizedBox(height: 24),

              Text(
                'Completed activities: ${completed.length}',
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),

              const SizedBox(height: 12),

              for (final name in completed)
                ListTile(
                  leading: const Icon(Icons.check_circle, color: Colors.green),
                  title: Text(name),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
