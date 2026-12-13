import 'dart:convert';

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
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF246B8F),
        ),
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

  String selectedPark = 'AK';
  String selectedArea = 'Discovery Island';
  bool nearbyOnly = false;

  bool loading = false;
  String? errorMessage;

  List<dynamic> recommendations = [];
  final Set<String> completed = {};

  @override
  void initState() {
    super.initState();
    loadRecommendations();
  }

  String getCurrentTime() {
    final now = DateTime.now();

    final hour = now.hour.toString().padLeft(2, '0');
    final minute = now.minute.toString().padLeft(2, '0');

    return '$hour:$minute';
  }

  Future<void> loadRecommendations() async {
    setState(() {
      loading = true;
      errorMessage = null;
    });

    try {
      final response = await http
          .post(
            Uri.parse(
              '$apiUrl/recommendations'
              '${nearbyOnly ? '?max_walking=10' : ''}',
            ),
            headers: {
              'Content-Type': 'application/json',
            },
            body: jsonEncode({
              'park': selectedPark,
              'area': selectedArea,
              'current_time': getCurrentTime(),
              'completed': completed.toList(),
            }),
          )
          .timeout(const Duration(seconds: 20));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);

        if (data is! List) {
          throw const FormatException(
            'Unexpected recommendation response',
          );
        }

        if (!mounted) return;

        setState(() {
          recommendations = data;
        });

        if (!mounted) return;

        setState(() {
          recommendations = data;
        });
      } else {
        setState(() {
          errorMessage =
              'API error: ${response.statusCode}';
        });
      }
    } catch (error) {
      setState(() {
        errorMessage =
            'Could not connect to Disney Navigator API. '
            'Check that FastAPI is running.';
      });
    } finally {
      if (mounted) {
        setState(() {
          loading = false;
        });
      }
    }
  }

  void changePark(String park) {
    setState(() {
      selectedPark = park;
      selectedArea = parkAreas[park]!.first;
      recommendations = [];
      completed.clear();
    });

    loadRecommendations();
  }

  void changeArea(String area) {
    setState(() {
      selectedArea = area;
    });

    loadRecommendations();
  }

  void completeActivity(String name) {
    setState(() {
      completed.add(name);
    });

    loadRecommendations();
  }

  Widget buildRecommendationCard(
    Map<String, dynamic> item,
    int index,
  ) {
    final name = item['name']?.toString() ?? 'Unknown';
    final category = item['category']?.toString() ?? '';
    final destinationArea = item['area']?.toString() ?? 'Unknown area';
    final score = item['score'];
    final walking = item['walking_minutes'];
    final wait = item['wait_time'];
    final availability = 
      item['availability']?.toString() ?? 'unknown';

    final reasons = item['reasons'] is List
        ? item['reasons'] as List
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
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 8),

            Text(
              category.toUpperCase(),
              style: const TextStyle(
                color: Color(0xFF246B8F),
                fontWeight: FontWeight.w600,
              ),
            ),

            if (category == 'ride' || category == 'special') ...[
              const SizedBox(height: 8),

              Row(
                children: [
                  Icon(
                    availability == 'open'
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

            const SizedBox(height: 8),

            Row(
              children: [
                const Icon(
                  Icons.location_on_outlined,
                  size: 18,
                  color: Color(0xFF246B8F),
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    'Location: $destinationArea',
                    style: const TextStyle(
                      fontSize: 14,
                    ),
                  ),
                ),
              ],
            ),            

            const SizedBox(height: 12),

            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                Chip(
                  avatar: const Icon(
                    Icons.directions_walk,
                    size: 18,
                  ),
                  label: Text(
                    walking == null
                        ? 'Walk unknown'
                        : '$walking min walk',
                  ),
                ),

                Chip(
                  avatar: const Icon(
                    Icons.schedule,
                    size: 18,
                  ),
                  label: Text(
                    wait == null
                        ? 'Wait unavailable'
                        : '$wait min wait',
                  ),
                ),

                Chip(
                  label: Text('Score: $score'),
                ),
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
                onPressed: () => completeActivity(name),
                icon: const Icon(Icons.check),
                label: const Text('Mark completed'),
              ),
            ),
          ],
        ),
      ),
    );
  }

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
            onPressed: loading ? null : loadRecommendations,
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

              const SizedBox(height: 24),

              DropdownButtonFormField<String>(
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
                onChanged: (value) {
                  if (value != null) {
                    changePark(value);
                  }
                },
              ),

              const SizedBox(height: 16),

              DropdownButtonFormField<String>(
                key: ValueKey(selectedPark),
                initialValue: selectedArea,
                decoration: const InputDecoration(
                  labelText: 'Current area',
                  border: OutlineInputBorder(),
                ),
                items: parkAreas[selectedPark]!.map((area) {
                  return DropdownMenuItem(
                    value: area,
                    child: Text(area),
                  );
                }).toList(),
                onChanged: (value) {
                  if (value != null) {
                    changeArea(value);
                  }
                },
              ),

              const SizedBox(height: 24),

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

              FilledButton.icon(
                onPressed: loading ? null : loadRecommendations,
                icon: const Icon(Icons.auto_awesome),
                label: const Text('Find best activities'),
              ),

              const SizedBox(height: 24),

              if (loading)
                const Center(
                  child: CircularProgressIndicator(),
                ),

              if (errorMessage != null)
                Card(
                  color: const Color(0xFFFFE8E8),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Text(errorMessage!),
                  ),
                ),

              if (!loading && errorMessage == null) ...[
                const Text(
                  'Top recommendations',
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 16),

                if (recommendations.isEmpty)
                  const Text(
                    'No recommendations available right now.',
                  ),

                for (int i = 0; i < recommendations.length; i++)
                  buildRecommendationCard(
                    Map<String, dynamic>.from(
                      recommendations[i],
                    ),
                    i,
                  ),
              ],

              const SizedBox(height: 24),

              Text(
                'Completed activities: ${completed.length}',
                style: const TextStyle(
                  fontWeight: FontWeight.w600,
                ),
              ),

              const SizedBox(height: 12),

              for (final name in completed)
                ListTile(
                  leading: const Icon(
                    Icons.check_circle,
                    color: Colors.green,
                  ),
                  title: Text(name),
                ),
            ],
          ),
        ),
      ),
    );
  }
}