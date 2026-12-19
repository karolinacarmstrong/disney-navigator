import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:http/http.dart' as http;

import 'park_flat_map.dart';

Future<List<Map<String, dynamic>>> fetchItems(String url) async {
  final r = await http.get(Uri.parse(url)).timeout(const Duration(seconds: 20));
  if (r.statusCode != 200) throw Exception('HTTP ${r.statusCode}');
  return (jsonDecode(r.body) as List)
      .map((e) => Map<String, dynamic>.from(e))
      .toList();
}

class ExplorePark extends StatefulWidget {
  const ExplorePark({
    super.key,
    required this.park,
    required this.api,
    this.gps,
  });
  final String park, api;
  final LatLng? gps;
  @override
  State<ExplorePark> createState() => _ExploreParkState();
}

class _ExploreParkState extends State<ExplorePark> {
  late Future<List<Map<String, dynamic>>> items;
  String filter = 'All';
  Map<String, dynamic>? selected;
  void reload() {
    items = fetchItems('${widget.api}/explore/${widget.park}');
  }

  @override
  void initState() {
    super.initState();
    reload();
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      ListTile(
        title: Text(widget.park),
        subtitle: const Text('Explore park'),
        trailing: IconButton(
          icon: const Icon(Icons.refresh),
          onPressed: () => setState(reload),
        ),
      ),
      DropdownButton<String>(
        value: filter,
        items: [
          for (final f in ['All', 'ride', 'show', 'character', 'visa_photo'])
            DropdownMenuItem(value: f, child: Text(f)),
        ],
        onChanged: (v) => setState(() => filter = v!),
      ),
      Expanded(
        child: FutureBuilder<List<Map<String, dynamic>>>(
          future: items,
          builder: (context, s) {
            if (s.hasError)
              return const Center(
                child: Text('Unable to load attractions. Refresh to retry.'),
              );
            if (!s.hasData)
              return const Center(child: CircularProgressIndicator());
            final markers = <Marker>[];
            for (final a in s.data!) {
              if (filter != 'All' && a['type'] != filter) continue;
              final p = a['map_access'];
              if (p == null) continue;
              markers.add(
                Marker(
                  point: LatLng(
                    (p['latitude'] as num).toDouble(),
                    (p['longitude'] as num).toDouble(),
                  ),
                  width: 42,
                  height: 26,
                  child: GestureDetector(
                    onTap: () => setState(() => selected = a),
                    child: Container(
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: Colors.blueGrey),
                      ),
                      child: Text(
                        a['availability'] == 'closed'
                            ? '×'
                            : a['wait_time']?.toString() ?? '–',
                        style: const TextStyle(
                          color: Colors.black87,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ),
                ),
              );
            }
            if (widget.gps != null)
              markers.add(
                Marker(
                  point: widget.gps!,
                  child: const Icon(Icons.my_location, color: Colors.blue),
                ),
              );
            return ParkFlatMap(
              park: widget.park,
              center: widget.gps ?? parkCenter(widget.park),
              gps: widget.gps,
              markers: markers,
            );
          },
        ),
      ),
      if (selected != null)
        ListTile(
          title: Text('${selected!['name']}'),
          subtitle: Text(
            'Wait: ${selected!['wait_time'] ?? 'unknown'} · ${selected!['availability']}',
          ),
        ),
      const Text(
        '© OpenStreetMap contributors · openstreetmap.org/copyright',
        style: TextStyle(fontSize: 10),
      ),
    ],
  );
}

class PreferencesPage extends StatefulWidget {
  const PreferencesPage({
    super.key,
    required this.api,
    required this.user,
    required this.initialPark,
    required this.onSaved,
  });
  final String api, user, initialPark;
  final VoidCallback onSaved;
  @override
  State<PreferencesPage> createState() => _PreferencesPageState();
}

class _PreferencesPageState extends State<PreferencesPage> {
  late String park;
  late Future<List<Map<String, dynamic>>> items;
  String query = '';
  bool busy = false;
  String get url =>
      '${widget.api}/preferences/${Uri.encodeComponent(widget.user)}/$park';
  @override
  void initState() {
    super.initState();
    park = widget.initialPark;
    items = fetchItems(url);
  }

  Future<void> save(Map<String, dynamic> item, int value) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      final r = await http
          .post(
            Uri.parse(url),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'activity_id': item['activity_id'],
              'priority': value,
            }),
          )
          .timeout(const Duration(seconds: 15));
      if (r.statusCode != 200) throw Exception('HTTP ${r.statusCode}');
      if (!mounted) return;
      setState(() => item['priority'] = value);
      widget.onSaved();
    } catch (e) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Could not save preference. Retry.')),
        );
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      const ListTile(
        title: Text('My preferences'),
        subtitle: Text('P1 Must do · P2 Want to do · P3 Optional · Skip'),
      ),
      DropdownButton<String>(
        value: park,
        items: [
          for (final p in ['MK', 'AK', 'HS', 'EPCOT'])
            DropdownMenuItem(value: p, child: Text(p)),
        ],
        onChanged: busy
            ? null
            : (v) => setState(() {
                park = v!;
                items = fetchItems(url);
              }),
      ),
      Padding(
        padding: const EdgeInsets.all(12),
        child: TextField(
          decoration: const InputDecoration(
            prefixIcon: Icon(Icons.search),
            hintText: 'Search activities',
          ),
          onChanged: (v) => setState(() => query = v.toLowerCase()),
        ),
      ),
      Expanded(
        child: FutureBuilder<List<Map<String, dynamic>>>(
          future: items,
          builder: (context, s) {
            if (s.hasError)
              return Center(
                child: TextButton(
                  onPressed: () => setState(() => items = fetchItems(url)),
                  child: const Text('Retry loading preferences'),
                ),
              );
            if (!s.hasData)
              return const Center(child: CircularProgressIndicator());
            final filtered = s.data!
                .where(
                  (a) => a['name'].toString().toLowerCase().contains(query),
                )
                .toList();
            return ListView.builder(
              itemCount: filtered.length,
              itemBuilder: (context, i) {
                final a = filtered[i];
                return Card(
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${a['name']}'),
                        Text('${a['type']} · ${a['area']}'),
                        Wrap(
                          spacing: 6,
                          children: [
                            for (final v in [1, 2, 3, 0])
                              ChoiceChip(
                                label: Text(v == 0 ? 'Skip' : 'P$v'),
                                selected: a['priority'] == v,
                                onSelected: busy ? null : (_) => save(a, v),
                              ),
                          ],
                        ),
                      ],
                    ),
                  ),
                );
              },
            );
          },
        ),
      ),
    ],
  );
}
